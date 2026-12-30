"""Validate, lock and settle the reviewers' files of the Activity 03.06 pilot.

Judgments enter only from files that a reviewer exported.  This module checks
and copies them; it never creates, completes or changes a judgment.
"""

from __future__ import annotations

import json
import os
from collections import defaultdict
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from .index import DefinitionStore
from .labeling_pilot_page import (
    BEHAVIOR_CATEGORIES,
    EFFECTS,
    ELIGIBILITY_REASONS,
    TRANSITIONS,
    VULNERABILITY_ATTRIBUTES,
    _common_data,
    build_page,
    count_forbidden,
    page_record,
    request_pair,
    sampled_requests,
)
from .labeling_pilot_sample import (
    PILOT_PARTITION,
    PilotConfig,
    new_output_dir,
    read_manifest,
    write_json,
    write_jsonl,
    write_manifest,
)
from .llm_assessment import (
    CONTEXT_CLASSES,
    EXISTING_CONCERNS,
    LABELS,
    UNCERTAINTY_REASONS,
    render_visible_json,
)
from .sources import definition_hash, jsonl_records, sha256_file

ADJUDICATION = "adjudication"
EXPORT_KEYS = {
    "export_type",
    "made_up",
    "complete",
    "page_build_id",
    "reviewer",
    "codebook_version",
    "record_count",
    "exported_at",
    "judgments",
}
_TIME_KEYS = {"minutes", "first_edit_at", "last_edit_at"}
JUDGMENT_KEYS = {
    "record",
    "reviewer_pseudonym",
    "independent",
    "intra_repeat",
    "eligibility",
    "eligibility_reason",
    "data_issue_escalated",
    "label",
    "rationale",
    "cited_fields",
    "uncertainty_reason",
    "behaviors",
    "existing_concern",
    "vulnerability_attribute",
    "authorization_material",
    "context_requested",
    "context_reason",
    "translation_note",
    *_TIME_KEYS,
}
SETTLEMENT_KEYS = {
    "record",
    "adjudicator",
    "outcome",
    "eligibility",
    "eligibility_reason",
    "label",
    "uncertainty_reason",
    "rationale",
    "cited_fields",
    "disagreement_rules",
    "catalog_cases",
    *_TIME_KEYS,
}
BEHAVIOR_KEYS = {"behavior_id", "field_paths", "category", "transition", "effect"}
# Shown on the settling page; the rest of a judgment stays in its file.
_SHOWN = sorted(JUDGMENT_KEYS - _TIME_KEYS - {"record", "independent", "intra_repeat"})


# --- Rules (the page script applies the same ones) ------------------------


def _has_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_one_of(value: object, allowed: tuple[str, ...]) -> bool:
    return isinstance(value, str) and value in allowed


def _choices_valid(values: object, allowed: tuple[str, ...]) -> bool:
    return (
        isinstance(values, list)
        and all(_is_one_of(value, allowed) for value in values)
        and len(set(values)) == len(values)
    )


def _path_problem(paths: object, record: dict) -> str | None:
    if not isinstance(paths, list) or not paths:
        return "missing"
    # A changed path always exists in the record and identifies a change.
    return None if _choices_valid(paths, tuple(record["changed_fields"])) else "invalid"


def _eligibility_errors(answer: dict) -> list[str]:
    errors = []
    if answer["eligibility"] not in ("eligible", "ineligible"):
        errors.append("eligibility_missing")
    if answer["eligibility"] == "ineligible":
        if not _is_one_of(answer["eligibility_reason"], ELIGIBILITY_REASONS):
            errors.append("eligibility_reason_missing")
    elif answer["eligibility_reason"] is not None:
        errors.append("eligibility_reason_unexpected")
    return errors


def _label_errors(answer: dict, record: dict) -> list[str]:
    errors = []
    if not _is_one_of(answer["label"], LABELS):
        errors.append("label_missing")
    if answer["label"] == "U":
        if not _is_one_of(answer["uncertainty_reason"], UNCERTAINTY_REASONS):
            errors.append("uncertainty_reason_missing")
    elif answer["uncertainty_reason"] is not None:
        errors.append("uncertainty_reason_unexpected")
    if problem := _path_problem(answer["cited_fields"], record):
        errors.append(f"cited_fields_{problem}")
    return errors


def _behavior_valid(item: object, record: dict) -> bool:
    return (
        isinstance(item, dict)
        and set(item) == BEHAVIOR_KEYS
        and _has_text(item["behavior_id"])
        and _path_problem(item["field_paths"], record) is None
        and _is_one_of(item["category"], BEHAVIOR_CATEGORIES)
        and _is_one_of(item["transition"], TRANSITIONS)
        and _is_one_of(item["effect"], EFFECTS)
    )


def judgment_errors(judgment: dict, record: dict) -> list[str]:
    """Check one first judgment against codebook section 12.

    ``context_required`` follows the accepted response contract of Activity
    03.05, so that people and Claude answer under the same rule.
    """
    errors = _eligibility_errors(judgment)
    ineligible = judgment["eligibility"] == "ineligible"
    if not isinstance(judgment["data_issue_escalated"], bool):
        errors.append("escalation_missing")
    elif ineligible and not judgment["data_issue_escalated"]:
        # R-ID: a defect on a fixed target is always escalated.
        errors.append("escalation_required")
    if not _has_text(judgment["rationale"]):
        errors.append("rationale_missing")
    context = judgment["context_requested"]
    if not _choices_valid(context, CONTEXT_CLASSES):
        errors.append("context_invalid")
    elif bool(context) != _has_text(judgment["context_reason"]):
        errors.append("context_reason_mismatch")
    if ineligible:
        empty = all(
            judgment[name] is None
            for name in (
                "label",
                "uncertainty_reason",
                "existing_concern",
                "authorization_material",
            )
        ) and all(
            judgment[name] == []
            for name in ("cited_fields", "behaviors", "vulnerability_attribute")
        )
        return errors if empty else [*errors, "ineligible_with_judgment"]
    errors.extend(_label_errors(judgment, record))
    behaviors = judgment["behaviors"]
    if not isinstance(behaviors, list) or not behaviors:
        errors.append("behaviors_missing")
    elif not all(_behavior_valid(item, record) for item in behaviors) or len(
        {item["behavior_id"] for item in behaviors}
    ) != len(behaviors):
        errors.append("behavior_invalid")
    if not _is_one_of(judgment["existing_concern"], EXISTING_CONCERNS):
        errors.append("existing_concern_missing")
    weakness = judgment["vulnerability_attribute"]
    if not _choices_valid(weakness, VULNERABILITY_ATTRIBUTES) or not weakness:
        errors.append("vulnerability_missing")
    elif "none" in weakness and len(weakness) > 1:
        errors.append("vulnerability_contradiction")
    reason = judgment["uncertainty_reason"]
    if not isinstance(judgment["authorization_material"], bool):
        errors.append("authorization_missing")
    elif (
        reason == "authorization_material_unknown"
        and not judgment["authorization_material"]
    ):
        errors.append("authorization_required")
    if reason == "context_unavailable" and context == []:
        errors.append("context_required")
    return errors


def settlement_errors(
    entry: dict, record: dict, codebook_rules: tuple[str, ...]
) -> list[str]:
    """Check one adjudication entry."""
    errors = [] if _has_text(entry["rationale"]) else ["rationale_missing"]
    if not _choices_valid(entry["disagreement_rules"], codebook_rules):
        errors.append("disagreement_rules_invalid")
    if entry["outcome"] == "unresolved":
        empty = entry["cited_fields"] == [] and all(
            entry[name] is None
            for name in (
                "label",
                "uncertainty_reason",
                "eligibility",
                "eligibility_reason",
            )
        )
        return errors if empty else [*errors, "unresolved_with_judgment"]
    if entry["outcome"] != "resolved":
        return [*errors, "outcome_missing"]
    errors.extend(_eligibility_errors(entry))
    if entry["eligibility"] == "ineligible":
        empty = (
            entry["label"] is None
            and entry["uncertainty_reason"] is None
            and entry["cited_fields"] == []
        )
        return errors if empty else [*errors, "ineligible_with_judgment"]
    return [*errors, *_label_errors(entry, record)]


def _time_errors(entry: dict) -> list[str]:
    minutes = entry["minutes"]
    if (
        not isinstance(minutes, int | float)
        or isinstance(minutes, bool)
        # Also false for NaN, which Python's JSON reader accepts.
        or not 0 <= minutes < float("inf")
    ):
        return ["minutes_invalid"]
    try:
        first, last = (
            datetime.fromisoformat(entry[name])
            for name in ("first_edit_at", "last_edit_at")
        )
        ordered = first <= last
    except (TypeError, ValueError):
        return ["edit_times_invalid"]
    return [] if ordered else ["edit_times_invalid"]


# --- Exports and locks ----------------------------------------------------


def _unique_keys(pairs: list[tuple[str, object]]) -> dict:
    if len({key for key, _ in pairs}) != len(pairs):
        raise ValueError("a JSON object repeats a key")
    return dict(pairs)


def validate_export(
    export: object,
    *,
    kind: str,
    reviewer: str,
    page_manifest: dict,
    page_records: dict[str, dict],
    codebook_rules: tuple[str, ...] = (),
) -> dict[str, dict]:
    """Return the judgments by record number, or raise on any defect."""
    where = f"export of {reviewer}"
    if not isinstance(export, dict) or set(export) != EXPORT_KEYS:
        raise ValueError(f"{where}: unexpected top-level form")
    expected = {
        "export_type": f"histor_labeling_pilot_{kind}",
        "made_up": page_manifest["made_up"],
        "reviewer": reviewer,
        "page_build_id": page_manifest["page_build_ids"].get(reviewer),
        "codebook_version": page_manifest["codebook_version"],
        "complete": True,
        "record_count": len(page_records),
    }
    for name, value in expected.items():
        # The type is compared too: 1 is not an acceptable "true".
        if type(export[name]) is not type(value) or export[name] != value:
            raise ValueError(f"{where}: {name} does not match the page")
    entries = export["judgments"]
    keys = JUDGMENT_KEYS if kind == "judgments" else SETTLEMENT_KEYS
    if not isinstance(entries, list) or not all(
        isinstance(entry, dict) and set(entry) == keys for entry in entries
    ):
        raise ValueError(f"{where}: an entry has missing or unexpected fields")
    numbers = [entry["record"] for entry in entries]
    if not all(isinstance(number, str) for number in numbers):
        raise ValueError(f"{where}: a record number is not text")
    if len(set(numbers)) != len(numbers):
        raise ValueError(f"{where}: duplicate records")
    if set(numbers) - page_records.keys():
        raise ValueError(f"{where}: unknown records")
    if page_records.keys() - set(numbers):
        raise ValueError(f"{where}: missing records")
    problems: list[str] = []
    for entry in entries:
        record = page_records[entry["record"]]
        if kind == "judgments":
            errors = judgment_errors(entry, record)
            if entry["reviewer_pseudonym"] != reviewer:
                errors.append("reviewer_mismatch")
            if entry["independent"] is not True or entry["intra_repeat"] is not False:
                errors.append("independence_flags_invalid")
            optional = ("context_reason", "translation_note")
        else:
            errors = settlement_errors(entry, record, codebook_rules)
            if not _has_text(entry["adjudicator"]):
                errors.append("adjudicator_missing")
            optional = ("catalog_cases",)
        if any(
            entry[name] is not None and not _has_text(entry[name]) for name in optional
        ):
            errors.append("optional_text_invalid")
        errors.extend(_time_errors(entry))
        problems.extend(f"{entry['record']}: {error}" for error in errors)
    if problems:
        raise ValueError(f"{where}: {len(problems)} problems: {'; '.join(problems)}")
    return {entry["record"]: entry for entry in entries}


def _read_page(page_dir: Path, stage: str) -> tuple[dict, dict[str, dict]]:
    manifest = read_manifest(page_dir, stage)
    records = json.loads((page_dir / "page_records.json").read_text(encoding="utf-8"))
    return manifest, records


def _parse_export(data: bytes) -> object:
    return json.loads(data.decode("utf-8"), object_pairs_hook=_unique_keys)


def lock_export(source: Path, reviewer: str, page_dir: Path, lock_dir: Path) -> dict:
    """Validate an exported file and store an identical, locked copy."""
    kind = ADJUDICATION if reviewer == ADJUDICATION else "judgments"
    stage = "settling_page" if kind == ADJUDICATION else "labeling_pages"
    manifest, records = _read_page(page_dir, stage)
    if reviewer not in manifest["page_build_ids"]:
        raise ValueError(f"no page was built for {reviewer!r}")
    data = source.read_bytes()
    validate_export(
        _parse_export(data),
        kind=kind,
        reviewer=reviewer,
        page_manifest=manifest,
        page_records=records,
        codebook_rules=tuple(manifest.get("codebook_rules", ())),
    )
    page_sha256 = sha256_file(page_dir / "manifest.json")
    locks_path = lock_dir / "locks.json"
    locks = {
        "page_manifest_sha256": page_sha256,
        "sample_manifest_sha256": manifest["sample_manifest_sha256"],
        "made_up": manifest["made_up"],
        "files": {},
    }
    if locks_path.exists():
        locks = json.loads(locks_path.read_text(encoding="utf-8"))
        if locks["page_manifest_sha256"] != page_sha256:
            raise ValueError("the existing locks belong to other pages")
    target = lock_dir / f"{reviewer}.json"
    if reviewer in locks["files"] or target.exists():
        raise FileExistsError(f"{reviewer} is already locked")
    lock_dir.mkdir(parents=True, exist_ok=True)
    with target.open("xb") as stream:
        stream.write(data)
    target.chmod(0o444)
    locks["files"][reviewer] = {
        "file": target.name,
        "sha256": sha256_file(target),
        "locked_at": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    # Replaced in one step, so an interruption cannot leave half a lock file.
    temporary = lock_dir / "locks.json.new"
    write_json(temporary, locks)
    os.replace(temporary, locks_path)
    return {"reviewer": reviewer, "records": len(records), **locks["files"][reviewer]}


def verify_locks(lock_dir: Path, names: tuple[str, ...]) -> dict:
    """Stop unless every expected file is locked and unchanged."""
    path = lock_dir / "locks.json"
    if not path.is_file():
        raise ValueError("no file is locked")
    locks = json.loads(path.read_text(encoding="utf-8"))
    missing = [name for name in names if name not in locks["files"]]
    if missing:
        raise ValueError(f"not locked: {', '.join(missing)}")
    for name in names:
        entry = locks["files"][name]
        source = lock_dir / entry["file"]
        if not source.is_file() or sha256_file(source) != entry["sha256"]:
            raise ValueError(f"the locked file of {name} is missing or was changed")
    return locks


def read_locked(
    lock_dir: Path, page_dir: Path, names: tuple[str, ...]
) -> tuple[dict[str, dict[str, dict]], dict]:
    """Return the locked judgments by name and record, checked again."""
    locks = verify_locks(lock_dir, names)
    if locks["page_manifest_sha256"] != sha256_file(page_dir / "manifest.json"):
        raise ValueError("the locks belong to other pages")
    kind = ADJUDICATION if names == (ADJUDICATION,) else "judgments"
    stage = "settling_page" if kind == ADJUDICATION else "labeling_pages"
    manifest, records = _read_page(page_dir, stage)
    result = {
        name: validate_export(
            _parse_export((lock_dir / locks["files"][name]["file"]).read_bytes()),
            kind=kind,
            reviewer=name,
            page_manifest=manifest,
            page_records=records,
            codebook_rules=tuple(manifest.get("codebook_rules", ())),
        )
        for name in names
    }
    return result, locks


# --- Settling -------------------------------------------------------------


def records_to_settle(
    first: dict[str, dict], second: dict[str, dict]
) -> dict[str, list[str]]:
    """Name the records to settle together, with the reasons (P-03)."""
    if first.keys() != second.keys():
        raise ValueError("the reviewers judged different records")
    result: dict[str, list[str]] = {}
    for number in sorted(first):
        one, two = first[number], second[number]
        reasons = []
        if one["eligibility"] != two["eligibility"]:
            reasons.append("eligibility differs")
        elif one["label"] != two["label"]:
            reasons.append("label differs")
        if one["context_requested"] or two["context_requested"]:
            reasons.append("context requested")
        if reasons:
            result[number] = reasons
    return result


def settled_labels(
    first: dict[str, dict], second: dict[str, dict], adjudication: dict[str, dict]
) -> dict[str, dict]:
    """Combine first judgments and adjudication; both first labels are kept."""
    to_settle = records_to_settle(first, second)
    if to_settle.keys() != adjudication.keys():
        raise ValueError(
            "the adjudication does not cover exactly the records to settle"
        )
    result: dict[str, dict] = {}
    for number in sorted(first):
        entry = adjudication.get(number)
        if entry is None:
            source, basis = first[number], "agreed"
            reasons = [e[number]["uncertainty_reason"] for e in (first, second)]
            if reasons[0] != reasons[1]:
                # An agreed U with two reasons: keep both, in reviewer order.
                source = {**source, "uncertainty_reason": "/".join(reasons)}
        elif entry["outcome"] == "resolved":
            source, basis = entry, "adjudicated"
        else:
            # Codebook section 13: unresolved is stored as U, contradictory.
            source = {
                "eligibility": "eligible",
                "label": "U",
                "uncertainty_reason": "contradictory",
            }
            basis = "unresolved"
        result[number] = {
            "first_labels": [first[number]["label"], second[number]["label"]],
            "eligibility": source["eligibility"],
            "settled_label": source["label"],
            "uncertainty_reason": source["uncertainty_reason"],
            "basis": basis,
        }
    return result


# --- Permitted context (codebook section 7) -------------------------------

ToolsetReader = Callable[[str], list[dict]]


def _item(
    context_class: str,
    reason: str,
    *,
    snapshot: str | None = None,
    observed_at: str | None = None,
    definition: dict | None = None,
) -> dict:
    return {
        "context_class": context_class,
        "source": "HISTOR snapshot 2026-11-16",
        "snapshot_id": snapshot,
        "observed_at": observed_at,
        "reason": reason,
        "unavailable": definition is None,
        "definition": None if definition is None else render_visible_json(definition),
    }


def _named_tool(toolset: ToolsetReader, digest: str | None, name: str) -> dict | None:
    """The single tool with this name in a toolset, or None."""
    if not digest:
        return None
    try:
        found = [tool for tool in toolset(digest) if tool.get("name") == name]
    except KeyError:
        return None
    return found[0] if len(found) == 1 else None


def _earlier_history(
    row: dict, earlier: list[dict], toolset: ToolsetReader
) -> list[dict]:
    name = "earlier_history"
    if not earlier:
        return [_item(name, "no observation before this pair is recorded")]
    if earlier[-1]["after"] != row["before_digest"]:
        return [_item(name, "the observation time of the before state is unknown")]
    items: list[dict] = []
    hashes: list[str | None] = []
    first = earlier[0]
    if _named_tool(toolset, first["before"], row["tool_name"]) is not None:
        items.append(_item(name, "earliest version has no recorded observation time"))
        hashes.append(None)
    for event in earlier:
        tool = _named_tool(toolset, event["after"], row["tool_name"])
        found = None if tool is None else definition_hash(tool)
        if tool is not None and hashes and hashes[-1] == found:
            continue
        hashes.append(found)
        items.append(
            _item(
                name,
                "earlier version of the same tool"
                if tool is not None
                else "the tool is absent or ambiguous in this observation",
                snapshot=event["after"],
                observed_at=event["time"],
                definition=tool,
            )
        )
    # The last version is the before state itself: part of the pair.
    if hashes[-1] == row["before_definition_hash"]:
        items.pop()
    return items or [_item(name, "no earlier version of this tool is recorded")]


def permitted_context(
    row: dict, classes: list[str], events: list[dict], toolset: ToolsetReader
) -> list[dict]:
    """Collect the context that codebook section 7 allows for one record.

    ``events`` are all recorded changes of the record's server, with id, time,
    before and after.  Nothing observed after the target is returned, and an
    item without a clear observation time is marked unavailable.
    """
    if row["partition"] != PILOT_PARTITION:
        raise ValueError("refusing to collect context outside training")
    ordered = sorted(events, key=lambda event: (event["time"], event["id"]))
    position = next(
        (i for i, e in enumerate(ordered) if e["id"] == row["target_change_id"]), None
    )
    if position is None:
        raise ValueError("the target change is not among the server's events")
    target = ordered[position]
    if (target["before"], target["after"]) != (
        row["before_digest"],
        row["after_digest"],
    ):
        raise ValueError("the target change does not match the recorded pair")
    items: list[dict] = []
    for context_class in classes:
        if context_class == "earlier_history":
            items.extend(_earlier_history(row, ordered[:position], toolset))
        elif context_class == "target_snapshot":
            others = [
                tool
                for tool in toolset(target["after"])
                if tool.get("name") != row["tool_name"]
            ]
            items.extend(
                _item(
                    context_class,
                    "tool on the same server in the target snapshot",
                    snapshot=target["after"],
                    observed_at=target["time"],
                    definition=tool,
                )
                for tool in others
            )
            if not others:
                items.append(_item(context_class, "the server has no other tool"))
        elif context_class == "dated_document":
            items.append(_item(context_class, "the project holds no dated documents"))
        else:
            raise ValueError(f"unknown context class {context_class!r}")
    return items


def read_server_events(changes_path: Path, server_ids: set[str]) -> dict:
    """Read the recorded changes of the given servers only."""
    events: dict[str, list[dict]] = defaultdict(list)
    for record in jsonl_records(changes_path):
        if record["serverId"] in server_ids:
            events[record["serverId"]].append(
                {
                    "id": record["id"],
                    "time": record["observedAt"],
                    "before": record["fromToolSetDigest"],
                    "after": record["toToolSetDigest"],
                }
            )
    return dict(events)


def _collect_context(
    config: PilotConfig, rows: list[dict], classes: dict[str, list[str]]
) -> dict[str, list[dict]]:
    wanted = [row for row in rows if classes[row["record"]]]
    if not wanted:
        return {}
    raw_dir = config.repo_root / config.values["paths"]["raw_dir"]
    events = read_server_events(
        raw_dir / "changes.jsonl", {row["server_id"] for row in wanted}
    )
    with DefinitionStore(
        config.input_path("definition_index"), raw_dir / "toolsets.jsonl"
    ) as store:
        return {
            row["record"]: permitted_context(
                row,
                classes[row["record"]],
                events.get(row["server_id"], []),
                store._read_toolset,
            )
            for row in wanted
        }


def run_settling_page(
    config: PilotConfig,
    sample_dir: Path,
    requests_dir: Path,
    page_dir: Path,
    lock_dir: Path,
    output_dir: Path,
) -> dict:
    """Build the page for settling; it holds no automated result (Q-11)."""
    judgments, locks = read_locked(lock_dir, page_dir, config.reviewers)
    sample, requests, _ = sampled_requests(config, sample_dir, requests_dir)
    if locks["sample_manifest_sha256"] != sha256_file(sample_dir / "manifest.json"):
        raise ValueError("the locks belong to another sample")
    first, second = (judgments[name] for name in config.reviewers)
    reasons = records_to_settle(first, second)
    if not reasons:
        raise ValueError("there is nothing to settle; no settling page is needed")
    classes = {
        number: [
            name
            for name in CONTEXT_CLASSES
            if name in first[number]["context_requested"]
            or name in second[number]["context_requested"]
        ]
        for number in reasons
    }
    rows = [row for row in sample if row["record"] in reasons]
    context = _collect_context(config, rows, classes)
    data = _common_data(config, "settling", ADJUDICATION, locks["made_up"])
    data["records"] = [
        {
            **page_record(number, *request_pair(requests[number])),
            "first_judgments": {
                name: {key: judgments[name][number][key] for key in _SHOWN}
                for name in config.reviewers
            },
            "reasons": reasons[number],
            "context": [
                {key: value for key, value in item.items() if key != "snapshot_id"}
                for item in context.get(number, [])
            ],
        }
        for number in reasons
    ]
    page, build_id = build_page(data)
    if leaks := count_forbidden(page, sample):
        raise ValueError(f"{leaks} sampled identifiers occur in the settling page")
    new_output_dir(output_dir)
    (output_dir / "settling.html").write_text(page, encoding="utf-8")
    write_json(
        output_dir / "page_records.json",
        {
            record["record"]: {"changed_fields": record["changed_fields"]}
            for record in data["records"]
        },
    )
    write_jsonl(
        output_dir / "context_consulted.jsonl",
        (
            {"record": number, **{k: v for k, v in item.items() if k != "definition"}}
            for number, items in sorted(context.items())
            for item in items
        ),
    )
    counts = {
        "records_to_settle": len(reasons),
        "records_with_context": len(context),
        "context_items": sum(map(len, context.values())),
    }
    write_manifest(
        output_dir,
        "settling_page",
        config_sha256=config.sha256,
        inputs={
            "locks": sha256_file(lock_dir / "locks.json"),
            "pages/manifest.json": sha256_file(page_dir / "manifest.json"),
            "requests/manifest.json": sha256_file(requests_dir / "manifest.json"),
        },
        files=("settling.html", "page_records.json", "context_consulted.jsonl"),
        extra={
            "made_up": locks["made_up"],
            "page_build_ids": {ADJUDICATION: build_id},
            "codebook_version": config.protocol.codebook_version,
            "codebook_rules": data["rules"]["codebook_rules"],
            "sample_manifest_sha256": locks["sample_manifest_sha256"],
            "counts": counts,
        },
    )
    return counts
