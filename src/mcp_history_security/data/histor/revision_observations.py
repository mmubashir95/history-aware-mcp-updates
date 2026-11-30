"""Measure narrow textual change patterns without deciding their significance."""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import pyarrow.parquet as pq

from .sources import definition_hash, jsonl_records

_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
_DIGITS = re.compile(r"\d+")
_NON_WORD = re.compile(r"[^\w]+")

# Change classes whose only difference is a surface token class. "Mechanical"
# describes the edit's form only: a digit change can alter a limit or price,
# so these classes never make a revision trivial or benign.
MECHANICAL_CLASSES = frozenset(
    {
        "description_whitespace_only",
        "description_digits_only",
        "description_case_punctuation_only",
        "input_schema_digits_only",
    }
)
WINDOW_LENGTHS = (2, 3, 4, 5)


@dataclass(frozen=True)
class Fingerprint:
    """Comparison hashes for one definition; original text is not retained."""

    non_description: bytes
    description: bytes | None
    description_no_whitespace: bytes | None
    description_dates_masked: bytes | None
    has_date: bool
    description_digits_masked: bytes | None
    description_word_folded: bytes | None
    input_schema: bytes
    input_schema_digits_masked: bytes
    other_fields: bytes


def _digest(value: str) -> bytes:
    return hashlib.sha256(value.encode("utf-8")).digest()


def _canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _fingerprint(tool: dict) -> Fingerprint:
    description = tool.get("description")
    text = description if isinstance(description, str) else None
    schema = _canonical(tool.get("inputSchema"))
    other = {k: v for k, v in tool.items() if k not in {"description", "inputSchema"}}
    return Fingerprint(
        non_description=bytes.fromhex(
            definition_hash({k: v for k, v in tool.items() if k != "description"})
        ),
        description=None if text is None else _digest(text),
        description_no_whitespace=None
        if text is None
        else _digest("".join(text.split())),
        description_dates_masked=None
        if text is None
        else _digest(_DATE.sub("<date>", text)),
        has_date=text is not None and bool(_DATE.search(text)),
        description_digits_masked=None
        if text is None
        else _digest(_DIGITS.sub("<n>", text)),
        description_word_folded=None
        if text is None
        else _digest(_NON_WORD.sub("", text).casefold()),
        input_schema=_digest(schema),
        input_schema_digits_masked=_digest(_DIGITS.sub("<n>", schema)),
        other_fields=_digest(_canonical(other)),
    )


def _compare_patterns(old: Fingerprint, new: Fingerprint) -> set[str]:
    """Return the original, possibly overlapping description-only candidates."""
    if old.description is None or new.description is None:
        return {"description_unavailable"}
    result = set()
    if (
        old.non_description == new.non_description
        and old.description != new.description
    ):
        if old.description_no_whitespace == new.description_no_whitespace:
            result.add("whitespace_only_candidate")
        if (
            old.has_date
            and new.has_date
            and (old.description_dates_masked == new.description_dates_masked)
        ):
            result.add("iso_date_only_candidate")
    return result


def _change_class(old: Fingerprint, new: Fingerprint) -> str:
    """Assign one mutually exclusive form class to a changed definition pair.

    Classes are checked from the narrowest token change outward, so a
    whitespace-only edit is not also counted as digits-only.
    """
    description_same = old.description == new.description
    schema_same = old.input_schema == new.input_schema
    other_same = old.other_fields == new.other_fields
    if not description_same and schema_same and other_same:
        if old.description is None or new.description is None:
            return "description_text"
        if old.description_no_whitespace == new.description_no_whitespace:
            return "description_whitespace_only"
        if old.description_digits_masked == new.description_digits_masked:
            return "description_digits_only"
        if old.description_word_folded == new.description_word_folded:
            return "description_case_punctuation_only"
        return "description_text"
    if description_same and not schema_same and other_same:
        if old.input_schema_digits_masked == new.input_schema_digits_masked:
            return "input_schema_digits_only"
        return "input_schema_only"
    if description_same and schema_same and not other_same:
        return "output_schema_or_other_only"
    if description_same and schema_same and other_same:
        return "unchanged"
    return "multi_field"


def text_patterns(before: dict, after: dict) -> set[str]:
    """Return mechanical pattern candidates; none are classified as trivial."""
    return _compare_patterns(_fingerprint(before), _fingerprint(after))


def change_class(before: dict, after: dict) -> str:
    """Return the mutually exclusive form class of a definition change."""
    return _change_class(_fingerprint(before), _fingerprint(after))


def _window_summary(
    windows: list[list[tuple[str, str, str]]], fingerprints: dict
) -> dict:
    # Every k reports the same keys, so an empty population reads as zero.
    counts: Counter = Counter(
        dict.fromkeys(
            (
                "windows",
                "all_mechanical",
                "any_non_mechanical",
                "strict_distinct_non_mechanical",
            ),
            0,
        )
    )
    distinct: Counter = Counter()
    for states in windows:
        k = len(states)
        classes = [
            _change_class(fingerprints[left], fingerprints[right])
            for left, right in zip(states, states[1:])
        ]
        non_mechanical = sum(value not in MECHANICAL_CLASSES for value in classes)
        unique = len({state[2] for state in states})
        counts["windows"] += 1
        counts["all_mechanical"] += non_mechanical == 0
        counts["any_non_mechanical"] += non_mechanical > 0
        counts["strict_distinct_non_mechanical"] += (
            unique == k and non_mechanical == k - 1
        )
        distinct[unique] += 1
    return {
        **{key: counts[key] for key in sorted(counts)},
        "distinct_definitions": {str(k): v for k, v in sorted(distinct.items())},
    }


def summarize_text_patterns(
    history_path: Path,
    toolsets_path: Path,
    output: Path,
    assessment_path: Path | None = None,
) -> dict:
    """Stream source toolsets once and count observed change-form patterns.

    Fingerprints are retained in memory, but original definitions and text are
    not written to the output. Both sides must resolve to their recorded hashes.
    When assessments are supplied, eligible primary windows (k=2..5) are
    summarized as well; these counts describe edit form, not significance.
    """
    if output.exists():
        raise FileExistsError(f"refusing to overwrite revision summary: {output}")
    # Collect references first so each source toolset is parsed at most once
    # during the scan and original tool text is never written to the output.
    wanted: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    transitions = []
    total = 0
    unresolved = 0
    for batch in pq.ParquetFile(history_path).iter_batches(batch_size=1000):
        for row in batch.to_pylist():
            name = row["tool_name"]
            for event in json.loads(row["events_json"]):
                if not event["recorded_modification"]:
                    continue
                total += 1
                if (
                    event["before_status"] != "present"
                    or event["after_status"] != "present"
                ):
                    unresolved += 1
                    continue
                before = (event["before_digest"], name, event["before_hash"])
                after = (event["after_digest"], name, event["after_hash"])
                for digest, tool_name, definition in (before, after):
                    wanted[digest][tool_name].add(definition)
                transitions.append((before, after))
    windows: dict[int, list[list[tuple[str, str, str]]]] = defaultdict(list)
    if assessment_path is not None:
        columns = ["tool_name", "max_eligible_k", "windows_json"]
        for batch in pq.ParquetFile(assessment_path).iter_batches(columns=columns):
            for row in batch.to_pylist():
                if row["max_eligible_k"] < 2:
                    continue
                decisions = json.loads(row["windows_json"])
                for k in WINDOW_LENGTHS:
                    if row["max_eligible_k"] < k:
                        break
                    states = [
                        (s["toolset_digest"], row["tool_name"], s["definition_hash"])
                        for s in decisions[str(k)]["states"]
                    ]
                    for digest, tool_name, definition in states:
                        wanted[digest][tool_name].add(definition)
                    windows[k].append(states)
    fingerprints = {}
    seen_digests = set()
    for record in jsonl_records(toolsets_path):
        digest = record["digest"]
        if digest not in wanted:
            continue
        if digest in seen_digests:
            raise ValueError(f"duplicate toolset digest {digest!r}")
        seen_digests.add(digest)
        tools = json.loads(record["toolsJson"])
        if isinstance(tools, dict):
            tools = tools.get("tools")
        if not isinstance(tools, list):
            raise ValueError(f"invalid toolsJson for digest {digest!r}")
        for tool in tools:
            if not isinstance(tool, dict) or not isinstance(tool.get("name"), str):
                raise ValueError(f"invalid tool in digest {digest!r}")
            name = tool["name"]
            if name not in wanted[digest]:
                continue
            content_hash = definition_hash(tool)
            # Match the recorded full-content hash, not just a potentially
            # repeated tool name within the source toolset.
            if content_hash in wanted[digest][name]:
                fingerprints[(digest, name, content_hash)] = _fingerprint(tool)
    missing = {
        reference
        for pair in transitions
        for reference in pair
        if reference not in fingerprints
    } | {
        reference
        for states in windows.values()
        for window in states
        for reference in window
        if reference not in fingerprints
    }
    if missing:
        raise ValueError("recorded definition reference missing from source toolsets")
    counts: Counter = Counter()
    classes: Counter = Counter()
    for before, after in transitions:
        counts.update(_compare_patterns(fingerprints[before], fingerprints[after]))
        classes[_change_class(fingerprints[before], fingerprints[after])] += 1
    result = {
        "population": "recorded modified-tool events",
        "recorded_modifications": total,
        "unresolved_events": unresolved,
        "resolved_events": len(transitions),
        "counts": dict(sorted(counts.items())),
        "change_classes": dict(sorted(classes.items())),
        "mechanical_classes": sorted(MECHANICAL_CLASSES),
        "limitations": (
            "Form classes only; not triviality or security labels. Mechanical "
            "edits (digits, whitespace, case/punctuation) can change limits or "
            "behaviour. ISO YYYY-MM-DD candidates may overlap other categories."
        ),
    }
    if assessment_path is not None:
        result["primary_windows"] = {
            str(k): _window_summary(windows[k], fingerprints) for k in WINDOW_LENGTHS
        }
    with output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")
    return result
