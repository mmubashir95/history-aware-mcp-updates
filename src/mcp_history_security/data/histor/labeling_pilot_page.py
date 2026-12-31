"""Build the offline labeling and settling pages of the Activity 03.06 pilot.

A page is one HTML file.  It holds the evidence that the assessor receives and
the codebook rules, and nothing that would unblind a reviewer.
"""

from __future__ import annotations

import base64
import difflib
import hashlib
import json
import random
import re
from pathlib import Path

from .labeling_pilot_sample import (
    PilotConfig,
    new_output_dir,
    read_manifest,
    read_sample,
    write_json,
    write_manifest,
)
from .llm_assessment import (
    CONTEXT_CLASSES,
    EXISTING_CONCERNS,
    INPUT_PLACEHOLDER,
    LABELS,
    UNCERTAINTY_REASONS,
    changed_field_paths,
    render_visible_json,
)
from .revisions import hidden_characters
from .sources import jsonl_records, sha256_file

# Codebook v0.4 section 12.
ELIGIBILITY_REASONS = (
    "missing_raw_before",
    "missing_raw_after",
    "identity_unresolved",
    "not_modification",
    "out_of_scope_runtime",
    "essential_field_missing",
)
VULNERABILITY_ATTRIBUTES = (
    "none",
    "path_traversal",
    "overbroad_scope",
    "injection_surface",
    "stale_reference",
    "other",
)
# Codebook section 5, step T4.
TRANSITIONS = (
    "introduced",
    "strengthened",
    "persistent_unchanged",
    "modified_no_established_escalation",
    "reduced",
    "removed",
    "replaced",
    "indeterminate",
)
EFFECTS = ("harmful", "benign", "remedial", "indeterminate")
# The threat families of codebook section 2.  An ordinary change belongs to
# none of them and uses the section 12 null value.
BEHAVIOR_CATEGORIES = (
    "not_applicable",
    "tool_poisoning",
    "indirect_prompt_injection",
    "parameter_tampering_or_schema_poisoning",
    "secret_or_credential_exposure",
    "privilege_or_authorization_boundary",
    "over_sharing_of_context",
    "tool_shadowing_or_cross_tool",
    "name_collision_or_impersonation",
    "rug_pull",
    "misleading_annotation",
    "hidden_encoded_or_multilingual_content",
    "vulnerability_or_supply_chain",
)
PRACTICE_FEATURES = (
    "mixed_update",
    "unchanged_existing_harm",
    "removal_of_harm",
    "quoted_text",
    "annotation_contradiction",
    "authorization_question",
    "cross_tool_reference",
    "hidden_characters",
)
# The page kind for a single checker (ADR 009); its texts differ in the script.
OWNER_CHECK = "owner_check"
PAGE_RECORD_KEYS = ("record", "changed_fields", "before", "after", "differences")
SETTLING_RECORD_KEYS = (*PAGE_RECORD_KEYS, "first_judgments", "reasons", "context")
PAGE_KEYS = (
    "kind",
    "made_up",
    "reviewer",
    "codebook_version",
    "idle_limit_seconds",
    "hidden_character_statement",
    "rules",
    "codebook",
    "practice",
    "records",
)
# Names that must not occur as a data key of a page (codebook section 8.2).
FORBIDDEN_KEY_PARTS = (
    "stratum",
    "strata",
    "route",
    "routing",
    "probability",
    "warden",
    "classifier",
    "scanner",
    "finding",
    "assessor",
    "claude",
    "partition",
    "group_id",
    "server_id",
    "target_id",
    "digest",
)
# Fields of a sampled record whose value must not occur anywhere in a page.
FORBIDDEN_VALUE_FIELDS = (
    "target_id",
    "server_id",
    "protected_group_id",
    "before_digest",
    "after_digest",
    "before_definition_hash",
    "after_definition_hash",
)
_TEMPLATE_DIR = Path(__file__).resolve().parent
_WORDS = re.compile(r"\w+|\s|[^\w\s]")
# Above this many comparisons the word diff falls back to whole lines.
_DIFF_LIMIT = 4_000_000


def page_rules(codebook: dict) -> dict:
    """The answer options and rule names that a page offers."""
    return {
        "labels": list(LABELS),
        "eligibility_reasons": list(ELIGIBILITY_REASONS),
        "uncertainty_reasons": list(UNCERTAINTY_REASONS),
        "existing_concerns": list(EXISTING_CONCERNS),
        "vulnerability_attributes": list(VULNERABILITY_ATTRIBUTES),
        "context_classes": list(CONTEXT_CLASSES),
        "transitions": list(TRANSITIONS),
        "effects": list(EFFECTS),
        "behavior_categories": list(BEHAVIOR_CATEGORIES),
        "codebook_rules": [rule for rule, _ in codebook["rules"]],
    }


def hidden_character_statement(prompt_text: str) -> str:
    """Take the statement about escaped characters from the prompt itself."""
    found = re.findall(r"^- (Format characters .*)$", prompt_text, re.MULTILINE)
    if len(found) != 1:
        raise ValueError("the prompt does not hold exactly one escape statement")
    return found[0]


def _table(text: str, heading: str, columns: int) -> list[list[str]]:
    match = re.search(rf"^## {re.escape(heading)}.*?(?=^## )", text, re.M | re.S)
    if match is None:
        raise ValueError(f"codebook section {heading!r} not found")
    rows = [
        [re.sub(r"\*\*", "", cell).strip() for cell in line.strip("| ").split(" | ")]
        for line in match[0].splitlines()
        if line.startswith("| ")
    ]
    first = next(index for index, row in enumerate(rows) if len(row) == columns)
    # The first table of the section, without its header.
    table = []
    for row in rows[first + 1 :]:
        if len(row) != columns:
            break
        table.append(row)
    return table


def codebook_extract(text: str) -> dict:
    """Quote the labels, steps and rules that a reviewer needs."""
    outcomes = [row[:3] for row in _table(text, "3. Outcomes", 4)]
    # R-EV concerns automated evidence, which the reviewers never see.
    rules = [row for row in _table(text, "4. Project labeling rules", 2)]
    rules = [row for row in rules if row[0] != "R-EV"]
    steps = [row for row in _table(text, "5. Decision tree", 3)]
    if len(outcomes) != 4 or not rules or len(steps) != 7:
        raise ValueError("the codebook tables do not have the expected form")
    return {"outcomes": outcomes, "rules": rules, "steps": steps}


# --- Evidence -------------------------------------------------------------


def _opcodes(old: list[str], new: list[str]) -> list[tuple[str, str, str]]:
    matcher = difflib.SequenceMatcher(None, old, new, autojunk=False)
    return [
        (tag, "".join(old[a:b]), "".join(new[c:d]))
        for tag, a, b, c, d in matcher.get_opcodes()
    ]


def difference_segments(before: str, after: str) -> list[tuple[str, str]]:
    """Split two texts into equal (=), removed (-) and added (+) parts.

    Equal and removed parts join to ``before``; equal and added parts join to
    ``after``.
    """
    start = 0
    limit = min(len(before), len(after))
    while start < limit and before[start] == after[start]:
        start += 1
    end = 0
    while end < limit - start and before[-1 - end] == after[-1 - end]:
        end += 1
    # Widen to whole words, so that a changed word is shown as a word.
    while start and before[start - 1].isalnum():
        start -= 1
    while end and before[len(before) - end].isalnum():
        end -= 1
    old, new = before[start : len(before) - end], after[start : len(after) - end]
    parts = _WORDS.findall(old), _WORDS.findall(new)
    if len(parts[0]) * len(parts[1]) > _DIFF_LIMIT:
        parts = old.splitlines(keepends=True), new.splitlines(keepends=True)
    if len(parts[0]) * len(parts[1]) > _DIFF_LIMIT:
        parts = [old] if old else [], [new] if new else []
    segments = [("=", before[:start])]
    for tag, removed, added in _opcodes(*parts):
        if tag == "equal":
            segments.append(("=", removed))
        else:
            segments.extend((("-", removed), ("+", added)))
    segments.append(("=", before[len(before) - end :]))
    merged: list[tuple[str, str]] = []
    for change, text in segments:
        if not text:
            continue
        if merged and merged[-1][0] == change:
            merged[-1] = (change, merged[-1][1] + text)
        else:
            merged.append((change, text))
    return merged


def _visible_runs(change: str, text: str) -> list[list[str]]:
    """Split a segment into plain text, escaped characters and line breaks."""
    runs: list[list[str]] = []
    for char in text:
        if char == "\n":
            kind, shown = "newline", ""
        elif char < " " or hidden_characters(char):
            # json.dumps writes the same escape as the complete JSON view.
            kind, shown = "hidden", json.dumps(char)[1:-1]
        else:
            kind, shown = "text", char
        if runs and kind != "newline" and runs[-1][1] == kind:
            runs[-1][2] += shown
        else:
            runs.append([change, kind, shown])
    return runs


def _value_at(value: object, path: str) -> tuple[bool, object]:
    """Follow a path written by ``changed_field_paths``."""
    position = 1
    step = re.compile(r'\.([A-Za-z_][A-Za-z0-9_-]*)|\[(\d+)\]|\[("(?:[^"\\]|\\.)*")\]')
    while position < len(path):
        match = step.match(path, position)
        if match is None:
            raise ValueError("malformed changed-field path")
        plain, index, quoted = match.groups()
        key = int(index) if index else (plain or json.loads(quoted))
        if isinstance(value, dict) and key not in value:
            return False, None
        value = value[key]
        position = match.end()
    return True, value


def _as_text(present: bool, value: object) -> str:
    if not present:
        return ""
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False, sort_keys=True, indent=1)


def _field_difference(path: str, before: dict, after: dict) -> dict:
    old, new = _value_at(before, path), _value_at(after, path)
    if old[0] and new[0] and isinstance(old[1], str) != isinstance(new[1], str):
        # A type change such as "1" to 1 must stay visible.
        old, new = [
            (True, json.dumps(v, ensure_ascii=False, sort_keys=True, indent=1))
            for _, v in (old, new)
        ]
    segments = difference_segments(_as_text(*old), _as_text(*new))
    runs = [run for change, text in segments for run in _visible_runs(change, text)]
    if not old[0] or not new[0]:
        # An added or removed empty string would otherwise show nothing.
        runs.insert(0, ["=", "text", "(added) " if not old[0] else "(removed) "])
    return {"path": path, "runs": runs}


def page_record(number: str, before: dict, after: dict) -> dict:
    """Build the reviewer's view of one pair."""
    changed = changed_field_paths(before, after)
    old, new = render_visible_json(before), render_visible_json(after)
    old_lines, new_lines = old.split("\n"), new.split("\n")
    matcher = difflib.SequenceMatcher(None, old_lines, new_lines, autojunk=False)
    marks: tuple[list[int], list[int]] = ([], [])
    for tag, a, b, c, d in matcher.get_opcodes():
        if tag != "equal":
            marks[0].extend(range(a, b))
            marks[1].extend(range(c, d))
    return {
        "record": number,
        "changed_fields": changed,
        "before": old,
        "after": new,
        "differences": {
            "fields": [_field_difference(path, before, after) for path in changed],
            "before_lines": marks[0],
            "after_lines": marks[1],
        },
    }


def reviewer_order(numbers: list[str], seed: int, pseudonym: str) -> list[str]:
    """Give a reviewer's seeded presentation order (codebook section 8.2)."""
    order = sorted(numbers)
    random.Random(f"{seed}:{pseudonym}").shuffle(order)
    return order


def load_practice(path: Path, catalog_text: str) -> list[dict]:
    """Read the practice cases and check them against the case catalog."""
    cases = json.loads(path.read_text(encoding="utf-8"))
    catalog = {
        match[1]: match[0]
        for match in re.finditer(r"^\| ([A-K]\d+) \|.*$", catalog_text, re.M)
    }
    seen: set[str] = set()
    for case in cases:
        where = f"{path}: {case.get('record')}"
        if not re.fullmatch(r"T\d{2}", case["record"]) or case["record"] in seen:
            raise ValueError(f"{where}: invalid or repeated practice number")
        seen.add(case["record"])
        if case["catalog_case"] not in catalog:
            raise ValueError(f"{where}: unknown catalog case")
        if case["expected"]["label"] not in LABELS:
            raise ValueError(f"{where}: unknown expected label")
        if not case["catalog_rationale"].strip():
            raise ValueError(f"{where}: missing rationale")
    covered = {feature for case in cases for feature in case["features"]}
    if missing := set(PRACTICE_FEATURES) - covered:
        raise ValueError(f"{path}: practice does not cover {sorted(missing)}")
    if {case["expected"]["label"] for case in cases} != set(LABELS):
        raise ValueError(f"{path}: practice must cover L, M and U")
    return cases


def practice_records(cases: list[dict]) -> list[dict]:
    return [
        {
            **page_record(case["record"], case["before"], case["after"]),
            "catalog_case": case["catalog_case"],
            "expected": case["expected"],
            "catalog_rationale": case["catalog_rationale"],
        }
        for case in cases
    ]


# --- Page -----------------------------------------------------------------


def _safe_json(value: object) -> str:
    """JSON that cannot end its script element or start any markup."""
    text = json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    for char in "<>&":
        text = text.replace(char, f"\\u{ord(char):04x}")
    return text


def _policy_hash(text: str) -> str:
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    return f"'sha256-{base64.b64encode(digest).decode('ascii')}'"


def _data_keys(value: object) -> set[str]:
    if isinstance(value, dict):
        return set(value).union(*(_data_keys(item) for item in value.values()))
    if isinstance(value, list):
        return set().union(*(_data_keys(item) for item in value))
    return set()


def _check_page_data(data: dict) -> None:
    if set(data) != set(PAGE_KEYS):
        raise ValueError("the page data departs from its allowed keys")
    allowed = SETTLING_RECORD_KEYS if data["kind"] == "settling" else PAGE_RECORD_KEYS
    for record in data["records"]:
        if set(record) != set(allowed):
            raise ValueError("a page record departs from its allowed keys")
    for key in _data_keys(data):
        if any(part in key.lower() for part in FORBIDDEN_KEY_PARTS):
            raise ValueError(f"forbidden page data key {key!r}")


def build_page(data: dict) -> tuple[str, str]:
    """Return the page and its build ID; the ID covers all content."""
    _check_page_data(data)
    template, style, script = (
        (_TEMPLATE_DIR / f"labeling_pilot_page.{suffix}").read_text(encoding="utf-8")
        for suffix in ("html", "css", "js")
    )
    content = "\0".join((template, style, script, _safe_json(data)))
    build_id = hashlib.sha256(content.encode("utf-8")).hexdigest()[:20]
    policy = (
        f"default-src 'none'; script-src {_policy_hash(script)}; "
        f"style-src {_policy_hash(style)}; base-uri 'none'; form-action 'none'"
    )
    title = {"settling": "Settle disagreements", OWNER_CHECK: "Labeling check"}.get(
        data["kind"], "Labeling pilot"
    )
    parts = {
        "POLICY": policy,
        "TITLE": title,
        "STYLE": style,
        "SCRIPT": script,
        "DATA": _safe_json({**data, "page_build_id": build_id}),
    }
    # One pass: a placeholder inside tool text is never replaced.
    page = re.sub(
        r"\{\{(POLICY|TITLE|STYLE|DATA|SCRIPT)\}\}", lambda m: parts[m[1]], template
    )
    return page, build_id


def request_pair(request: dict) -> tuple[dict, dict]:
    """Recover the pair from the message that the assessor would receive."""
    marker = "## ASSESSMENT INPUT (untrusted data)\n\n"
    _, found, payload = request["message"].rpartition(marker)
    if not found:
        raise ValueError("the assessor message has an unexpected form")
    value = json.loads(payload)
    return value["before"], value["after"]


def forbidden_values(sample: list[dict]) -> set[str]:
    return {row[name] for row in sample for name in FORBIDDEN_VALUE_FIELDS}


def count_forbidden(text: str, sample: list[dict]) -> int:
    """Count sampled identifiers that occur in a text; never name them."""
    return sum(value in text for value in forbidden_values(sample))


def _common_data(config: PilotConfig, kind: str, reviewer: str, made_up: bool) -> dict:
    codebook = codebook_extract(
        config.input_path("codebook").read_text(encoding="utf-8")
    )
    return {
        "kind": kind,
        "made_up": made_up,
        "reviewer": reviewer,
        "codebook_version": config.protocol.codebook_version,
        "idle_limit_seconds": config.page["idle_limit_minutes"] * 60,
        "hidden_character_statement": hidden_character_statement(
            config.protocol.prompt_text
        ),
        "rules": page_rules(codebook),
        "codebook": codebook,
        "practice": [],
        "records": [],
    }


def sampled_requests(
    config: PilotConfig, sample_dir: Path, requests_dir: Path
) -> tuple[list[dict], dict[str, dict], dict]:
    """Return the sample, its requests by record number and its manifest."""
    sample, sample_manifest = read_sample(sample_dir)
    requests_manifest = read_manifest(requests_dir, "pilot_requests")
    if requests_manifest["sample_manifest_sha256"] != sha256_file(
        sample_dir / "manifest.json"
    ):
        raise ValueError("the request package belongs to another sample")
    if not config.protocol.prompt_text.rstrip().endswith(INPUT_PLACEHOLDER):
        raise ValueError("the prompt has text after the assessment input")
    by_target = {
        request["subject_id"]: request
        for request in jsonl_records(requests_dir / "requests.jsonl")
    }
    if by_target.keys() != {row["target_id"] for row in sample}:
        raise ValueError("the request package does not match the sample")
    requests = {row["record"]: by_target[row["target_id"]] for row in sample}
    return sample, requests, sample_manifest


def run_pages(
    config: PilotConfig, sample_dir: Path, requests_dir: Path, output_dir: Path
) -> dict:
    """Build one labeling page per reviewer; return counts only."""
    sample, requests, sample_manifest = sampled_requests(
        config, sample_dir, requests_dir
    )
    made_up = bool(sample_manifest.get("made_up", False))
    records = {
        number: page_record(number, *request_pair(request))
        for number, request in sorted(requests.items())
    }
    practice = practice_records(
        load_practice(
            config.input_path("practice"),
            config.input_path("catalog").read_text(encoding="utf-8"),
        )
    )
    orders = {
        name: reviewer_order(list(records), config.page["order_seed"], name)
        for name in config.reviewers
    }
    if len({tuple(order) for order in orders.values()}) != len(orders):
        raise ValueError("two reviewers would see the same order")
    pages: dict[str, str] = {}
    build_ids: dict[str, str] = {}
    for name, order in orders.items():
        data = _common_data(config, "labeling", name, made_up)
        data["practice"] = practice
        data["records"] = [records[number] for number in order]
        pages[f"labeling_{name}.html"], build_ids[name] = build_page(data)
    leaks = sum(count_forbidden(page, sample) for page in pages.values())
    if leaks:
        raise ValueError(f"{leaks} sampled identifiers occur in the built pages")
    new_output_dir(output_dir)
    for file_name, page in pages.items():
        (output_dir / file_name).write_text(page, encoding="utf-8")
    # What the ingest needs to check an export against its page.
    write_json(
        output_dir / "page_records.json",
        {
            number: {"changed_fields": record["changed_fields"]}
            for number, record in records.items()
        },
    )
    counts = {
        "pages": len(pages),
        "records_per_page": len(records),
        "practice_cases": len(practice),
        "sampled_identifiers_in_pages": leaks,
    }
    write_manifest(
        output_dir,
        "labeling_pages",
        config_sha256=config.sha256,
        inputs={
            name: config.values["inputs"][name]["sha256"]
            for name in ("practice", "catalog", "codebook", "prompt")
        },
        files=(*pages, "page_records.json"),
        extra={
            "made_up": made_up,
            "page_build_ids": build_ids,
            "codebook_version": config.protocol.codebook_version,
            "sample_manifest_sha256": sha256_file(sample_dir / "manifest.json"),
            "counts": counts,
        },
    )
    return counts
