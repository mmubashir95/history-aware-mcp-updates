"""Label file, blind check sample, check page and comparison (ADR 009).

Claude's complete answers become labels with their own status.  The owner
judges a sample of them without seeing any label.  One checker gives agreement
with the owner, and nothing here is a human reference label.
"""

from __future__ import annotations

import json
import random
import statistics
import tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path

from .labeling_pilot_analysis import _assessments, exact_interval
from .labeling_pilot_page import (
    OWNER_CHECK,
    _check_page_data,
    _common_data,
    _safe_json,
    build_page,
    count_forbidden,
    load_practice,
    page_record,
    practice_records,
    request_pair,
    reviewer_order,
    sampled_requests,
)
from .labeling_pilot_review import (
    JUDGMENT_KEYS,
    judgment_errors,
    lock_export,
    read_locked,
)
from .labeling_pilot_sample import (
    new_output_dir,
    read_manifest,
    read_sample,
    write_csv,
    write_json,
    write_jsonl,
    write_manifest,
)
from .labeling_pilot_subagent import CheckConfig, command_input
from .llm_assessment import LABELS
from .sources import jsonl_records, sha256_file

CLAUDE_LABELED = "claude_labeled"
OWNER_CHECKED = "owner_checked"
UNLABELED = "unlabeled"
LABEL_STATUSES = (CLAUDE_LABELED, OWNER_CHECKED, UNLABELED)
RATE_COLUMNS = (
    "measure",
    "group",
    "detail",
    "count",
    "denominator",
    "labeled_records",
    "value",
    "low",
    "high",
    "note",
)
# Everything that a page manifest may hold.  A new key must be added here on
# purpose, so that nothing about the selection can slip in.
PAGE_MANIFEST_KEYS = {
    "activity",
    "stage",
    "config_sha256",
    "input_sha256",
    "output_sha256",
    "code_sha256",
    "git_revision",
    "python_version",
    "dependency_versions",
    "made_up",
    "page_build_ids",
    "codebook_version",
    "sample_manifest_sha256",
    "counts",
}
PAGE_COUNT_KEYS = {
    "pages",
    "records_per_page",
    "practice_cases",
    "sampled_identifiers_in_pages",
}
PRACTICE_INPUTS = ("practice", "catalog")
PAGE_INPUT_KEYS = {
    "practice",
    "catalog",
    "codebook",
    "prompt",
    "requests/manifest.json",
    "selection/manifest.json",
    *command_input(),
}


# --- Label file -----------------------------------------------------------


def check_label_rows(rows: list[dict]) -> None:
    """Accept only the three statuses, each with its own label source."""
    sources = {CLAUDE_LABELED: "claude", OWNER_CHECKED: "owner", UNLABELED: None}
    for row in rows:
        status = row["label_status"]
        if status not in LABEL_STATUSES:
            raise ValueError(f"{row['record']}: label status {status!r} is not allowed")
        if row["label_source"] != sources[status]:
            raise ValueError(f"{row['record']}: the label source does not fit")
        if row["label"] not in (*LABELS, None) or (
            row["label"] is None and row["reason"] is None
        ):
            raise ValueError(f"{row['record']}: a missing label needs a reason")


def label_rows(
    sample: list[dict],
    assessments: dict[str, dict],
    judgments: dict[str, dict] | None = None,
) -> list[dict]:
    """Give every sampled record one row with its label, source and status."""
    judgments = judgments or {}
    if assessments.keys() != {row["target_id"] for row in sample}:
        raise ValueError("the assessments and the sample hold different records")
    if judgments.keys() - {row["record"] for row in sample}:
        raise ValueError("a judgment belongs to a record outside the sample")
    rows = []
    for row in sorted(sample, key=lambda row: row["record"]):
        claude = assessments[row["target_id"]]
        owner = judgments.get(row["record"])
        label = reason = source = None
        if owner is not None:
            status, source = OWNER_CHECKED, "owner"
            label, reason = owner["label"], owner["eligibility_reason"]
        elif claude["assessment_status"] == "complete":
            status, source = CLAUDE_LABELED, "claude"
            label = claude["assessor_label"]
        else:
            status = UNLABELED
            reason = claude["not_run_reason"] or claude["assessment_status"]
        rows.append(
            {
                "record": row["record"],
                "target_id": row["target_id"],
                "label": label,
                "label_source": source,
                "label_status": status,
                "reason": reason,
                "claude_label": claude["assessor_label"],
                "claude_status": claude["assessment_status"],
                "owner_label": owner["label"] if owner else None,
                "owner_eligibility": owner["eligibility"] if owner else None,
                "codebook_version": claude["codebook_version"],
                "protocol_version": claude["protocol_version"],
                "model_version": claude["model_version"],
            }
        )
    check_label_rows(rows)
    return rows


def _stage_inputs(
    sample_dir: Path, requests_dir: Path, assessments_path: Path
) -> dict[str, str]:
    return {
        "sample/manifest.json": sha256_file(sample_dir / "manifest.json"),
        "requests/manifest.json": sha256_file(requests_dir / "manifest.json"),
        "assessments.parquet": sha256_file(assessments_path),
        **command_input(),
    }


def _pilot_assessments(
    sample_dir: Path, requests_dir: Path, run_dir: Path
) -> tuple[list[dict], dict, dict[str, dict], dict[str, dict], dict[str, str]]:
    """Return sample, its manifest, assessments, channel facts and hashes."""
    sample, sample_manifest = read_sample(sample_dir)
    requests_manifest = read_manifest(requests_dir, "pilot_requests")
    if requests_manifest["sample_manifest_sha256"] != sha256_file(
        sample_dir / "manifest.json"
    ):
        raise ValueError("the request package belongs to another sample")
    assessments, facts, path = _assessments(run_dir, requests_dir)
    inputs = _stage_inputs(sample_dir, requests_dir, path)
    return sample, sample_manifest, assessments, facts, inputs


def _owner_judgments(
    config: CheckConfig, sample_dir: Path, page_dir: Path, lock_dir: Path
) -> dict[str, dict]:
    judgments, locks = read_locked(lock_dir, page_dir, config.reviewers)
    if locks["sample_manifest_sha256"] != sha256_file(sample_dir / "manifest.json"):
        raise ValueError("the locked file belongs to another sample")
    return judgments[config.reviewers[0]]


def run_label_file(
    config: CheckConfig,
    sample_dir: Path,
    requests_dir: Path,
    run_dir: Path,
    output_dir: Path,
    *,
    page_dir: Path | None = None,
    lock_dir: Path | None = None,
) -> dict:
    """Write the label file: Claude's version, or the final one after the lock."""
    if (page_dir is None) != (lock_dir is None):
        raise ValueError("the final label file needs the page and the locked file")
    final = lock_dir is not None
    judgments = (
        _owner_judgments(config, sample_dir, page_dir, lock_dir) if final else None
    )
    sample, sample_manifest, assessments, _, inputs = _pilot_assessments(
        sample_dir, requests_dir, run_dir
    )
    unanswered = sum(
        not record["oversize"] and record["assessment_status"] != "complete"
        for record in assessments.values()
    )
    if unanswered >= config.values["limits"]["unanswered_stop"]:
        raise ValueError(f"{unanswered} sent requests have no complete answer")
    rows = label_rows(sample, assessments, judgments)
    if final:
        inputs["locks.json"] = sha256_file(lock_dir / "locks.json")
        inputs["pages/manifest.json"] = sha256_file(page_dir / "manifest.json")
    new_output_dir(output_dir)
    write_jsonl(output_dir / "labels.jsonl", rows)
    write_manifest(
        output_dir,
        "final_labels" if final else "claude_labels",
        config_sha256=config.sha256,
        inputs=inputs,
        files=("labels.jsonl",),
        extra={"made_up": bool(sample_manifest.get("made_up", False))},
    )
    status = Counter(row["label_status"] for row in rows)
    counts: dict[str, object] = {"rows": len(rows), "unlabeled": status[UNLABELED]}
    if not final:
        # Before the lock no output may say how often a label occurs.
        return {**counts, "complete": status[CLAUDE_LABELED]}
    labels = Counter(
        (row["label_status"], row["label"] or "ineligible")
        for row in rows
        if row["label_status"] != UNLABELED
    )
    return {
        **counts,
        "labels": {f"{name}:{label}": n for (name, label), n in sorted(labels.items())},
    }


# --- Check sample ---------------------------------------------------------


def check_sizes(
    population: dict[str, int], *, marked_target: int, page_target: int, least_l: int
) -> dict[str, int]:
    """How many records of each Claude label group the owner checks."""
    marked = population["M"]
    uncertain = min(population["U"], max(0, marked_target - marked))
    ordinary = min(population["L"], max(least_l, page_target - marked - uncertain))
    return {"M": marked, "U": uncertain, "L": ordinary}


def _populations(rows: list[dict]) -> dict[str, int]:
    counts = Counter(row["claude_label"] for row in rows)
    return {label: counts[label] for label in LABELS}


def select_check(
    rows: list[dict],
    *,
    seed: int,
    marked_target: int,
    page_target: int,
    least_l: int,
) -> list[dict]:
    """Draw the check sample from the records with a complete Claude label."""
    labeled = sorted(
        (row for row in rows if row["label_status"] == CLAUDE_LABELED),
        key=lambda row: row["record"],
    )
    population = _populations(labeled)
    sizes = check_sizes(
        population,
        marked_target=marked_target,
        page_target=page_target,
        least_l=least_l,
    )
    selected = []
    for label, size in sizes.items():
        group = [row["record"] for row in labeled if row["claude_label"] == label]
        # A separate stream per group: one group's size cannot move another's.
        for record in random.Random(f"{seed}:{label}").sample(group, size):
            selected.append(
                {
                    "record": record,
                    "group": label,
                    "group_size": population[label],
                    "group_selected": size,
                    "selection_probability": str(Fraction(size, population[label])),
                    "seed": seed,
                }
            )
    return sorted(selected, key=lambda row: row["record"])


def _read_labels(labels_dir: Path) -> tuple[list[dict], dict]:
    manifest = read_manifest(labels_dir, "claude_labels")
    rows = list(jsonl_records(labels_dir / "labels.jsonl"))
    check_label_rows(rows)
    return rows, manifest


def run_check_sample(config: CheckConfig, labels_dir: Path, output_dir: Path) -> dict:
    """Write the sealed check sample; the result tells nothing about it."""
    rows, manifest = _read_labels(labels_dir)
    selected = select_check(rows, **config.values["check"])
    if not selected:
        raise ValueError("no record has a complete answer")
    new_output_dir(output_dir)
    write_jsonl(output_dir / "selection.jsonl", selected)
    write_manifest(
        output_dir,
        "check_selection",
        config_sha256=config.sha256,
        inputs={
            **{
                name: manifest["input_sha256"][name]
                for name in ("sample/manifest.json", "requests/manifest.json")
            },
            "labels/manifest.json": sha256_file(labels_dir / "manifest.json"),
            **command_input(),
        },
        files=("selection.jsonl",),
        extra={"made_up": manifest["made_up"]},
    )
    return {"selected": True}


def _read_selection(
    selection_dir: Path, sample_dir: Path, requests_dir: Path
) -> tuple[list[dict], dict]:
    manifest = read_manifest(selection_dir, "check_selection")
    for name, directory in (("sample", sample_dir), ("requests", requests_dir)):
        if manifest["input_sha256"][f"{name}/manifest.json"] != sha256_file(
            directory / "manifest.json"
        ):
            raise ValueError(f"the check sample belongs to another {name} folder")
    return list(jsonl_records(selection_dir / "selection.jsonl")), manifest


# --- Check page -----------------------------------------------------------


def _spellings(text: str) -> set[str]:
    """The forms in which a text could occur in a page file."""
    return {
        text,
        json.dumps(text)[1:-1],
        json.dumps(text, ensure_ascii=False)[1:-1],
        _safe_json(text)[1:-1],
    }


def assert_blind(
    page_data: dict,
    files: dict[str, str],
    pairs: dict[str, tuple[dict, dict]],
    sample: list[dict],
    assessments: dict[str, dict],
) -> None:
    """Raise if the page or its files hold anything that could unblind.

    ``files`` holds the text of every file by name and ``pairs`` the raw pair
    of every selected record.
    """
    for record in page_data["records"]:
        number = record["record"]
        if record != page_record(number, *pairs[number]):
            raise ValueError(f"{number}: the page record holds more than its pair")
    _check_page_data(page_data)
    request_ids = {row["request_id"] for row in assessments.values()}
    rationales = {row["rationale"] for row in assessments.values() if row["rationale"]}
    for name, text in files.items():
        if count_forbidden(text, sample) or any(key in text for key in request_ids):
            raise ValueError(f"{name}: holds an identifier of a sampled record")
        if any(form in text for r in rationales for form in _spellings(r)):
            raise ValueError(f"{name}: holds an assessor's rationale")
    records = json.loads(files["page_records.json"])
    if records.keys() != pairs.keys() or any(
        set(record) != {"changed_fields"} for record in records.values()
    ):
        raise ValueError("page_records.json departs from its allowed form")
    manifest = json.loads(files["manifest.json"])
    # A page without practice cases was built without these two files.
    unused = set() if page_data["practice"] else set(PRACTICE_INPUTS)
    for keys, allowed in (
        (manifest, PAGE_MANIFEST_KEYS),
        (manifest["counts"], PAGE_COUNT_KEYS),
        (manifest["input_sha256"], PAGE_INPUT_KEYS - unused),
    ):
        if set(keys) != allowed:
            raise ValueError("the page manifest departs from its allowed keys")


def run_check_page(
    config: CheckConfig,
    sample_dir: Path,
    requests_dir: Path,
    run_dir: Path,
    selection_dir: Path,
    output_dir: Path,
) -> dict:
    """Build the owner's page; the result does not say how long it is."""
    selection, _ = _read_selection(selection_dir, sample_dir, requests_dir)
    sample, requests, sample_manifest = sampled_requests(
        config, sample_dir, requests_dir
    )
    assessments, _, _ = _assessments(run_dir, requests_dir)
    pairs = {row["record"]: request_pair(requests[row["record"]]) for row in selection}
    practice = practice_records(
        load_practice(
            config.input_path("practice"),
            config.input_path("catalog").read_text(encoding="utf-8"),
        )
    )
    write_owner_page(
        config,
        pairs,
        practice,
        output_dir,
        sample=sample,
        assessments=assessments,
        made_up=bool(sample_manifest.get("made_up", False)),
        inputs={
            "requests/manifest.json": sha256_file(requests_dir / "manifest.json"),
            "selection/manifest.json": sha256_file(selection_dir / "manifest.json"),
        },
        sample_manifest_sha256=sha256_file(sample_dir / "manifest.json"),
    )
    return {"page_built": True, "practice_cases": len(practice)}


def write_owner_page(
    config: CheckConfig,
    pairs: dict[str, tuple[dict, dict]],
    practice: list[dict],
    output_dir: Path,
    *,
    sample: list[dict],
    assessments: dict[str, dict],
    made_up: bool,
    inputs: dict[str, str],
    sample_manifest_sha256: str,
) -> None:
    """Write the page for the given pairs, after every file passed ``assert_blind``.

    ``sample`` and ``assessments`` hold what must not occur in the files.
    """
    (checker,) = config.reviewers
    data = _common_data(config, OWNER_CHECK, checker, made_up)
    data["practice"] = practice
    data["records"] = [
        page_record(number, *pairs[number])
        for number in reviewer_order(list(pairs), config.page["order_seed"], checker)
    ]
    page, build_id = build_page(data)
    page_name = f"labeling_{checker}.html"
    with tempfile.TemporaryDirectory() as name:
        # Built elsewhere first: nothing appears in the output folder before
        # every file has passed the blinding check.
        draft = Path(name)
        (draft / page_name).write_text(page, encoding="utf-8")
        write_json(
            draft / "page_records.json",
            {
                record["record"]: {"changed_fields": record["changed_fields"]}
                for record in data["records"]
            },
        )
        write_manifest(
            draft,
            "labeling_pages",
            config_sha256=config.sha256,
            inputs={
                **{
                    key: config.values["inputs"][key]["sha256"]
                    for key in ("practice", "catalog", "codebook", "prompt")
                    if practice or key not in PRACTICE_INPUTS
                },
                **inputs,
                **command_input(),
            },
            files=(page_name, "page_records.json"),
            extra={
                "made_up": made_up,
                "page_build_ids": {checker: build_id},
                "codebook_version": config.protocol.codebook_version,
                "sample_manifest_sha256": sample_manifest_sha256,
                "counts": {
                    "pages": 1,
                    "records_per_page": len(data["records"]),
                    "practice_cases": len(practice),
                    "sampled_identifiers_in_pages": 0,
                },
            },
        )
        files = {
            path.name: path.read_text(encoding="utf-8") for path in draft.iterdir()
        }
    assert_blind(data, files, pairs, sample, assessments)
    new_output_dir(output_dir)
    for file_name, text in files.items():
        (output_dir / file_name).write_text(text, encoding="utf-8")


def _open_problems(source: Path, page_dir: Path) -> list[str]:
    """Name the records of an export that are missing or not finished."""
    records = json.loads((page_dir / "page_records.json").read_text(encoding="utf-8"))
    try:
        entries = json.loads(source.read_text(encoding="utf-8"))["judgments"]
        found = {entry["record"]: entry for entry in entries}
    except (ValueError, KeyError, TypeError):
        return []  # Not an export at all; the first error already says so.
    problems = []
    for number, record in sorted(records.items()):
        entry = found.get(number)
        if entry is None:
            problems.append(f"{number}: not answered")
        elif set(entry) == JUDGMENT_KEYS:
            problems.extend(f"{number}: {e}" for e in judgment_errors(entry, record))
    return problems


def lock_owner_export(
    config: CheckConfig, source: Path, page_dir: Path, lock_dir: Path
) -> dict:
    """Lock the owner's file; on a defect, name the records to look at."""
    try:
        return lock_export(source, config.reviewers[0], page_dir, lock_dir)
    except ValueError as error:
        if problems := _open_problems(source, page_dir):
            raise ValueError(
                f"{error}; needs attention: {'; '.join(problems)}"
            ) from error
        raise


# --- Comparison -----------------------------------------------------------


def group_counts(rows: list[dict], population: dict[str, int]) -> dict[str, dict]:
    """Count the owner's answers in every Claude label group."""
    result = {}
    for label in LABELS:
        members = [row for row in rows if row["claude_label"] == label]
        answers = Counter(row["owner_label"] or "ineligible" for row in members)
        result[label] = {
            "labeled": population[label],
            "checked": len(members),
            **{answer: answers[answer] for answer in (*LABELS, "ineligible")},
        }
    return result


def weighted_agreement(groups: dict[str, tuple[int, int, int]]) -> dict | None:
    """Estimate the agreement for all labeled records of the given groups.

    Each group is (labeled, checked, agreed).  A group that was checked whole
    adds its exact share.  Every other group gets an exact interval at a level
    that keeps all of them together at 95% or more, so the result is rather
    wide.  None: a group has labels but no checked record.
    """
    used = [group for group in groups.values() if group[0]]
    if not used or any(checked == 0 for _, checked, _ in used):
        return None
    labeled = sum(group[0] for group in used)
    sampled = sum(checked < size for size, checked, _ in used)
    value = Fraction(0)
    low = high = 0.0
    for size, checked, agreed in used:
        share = Fraction(agreed, checked)
        value += Fraction(size, labeled) * share
        interval = (float(share), float(share))
        if checked < size:
            interval = exact_interval(agreed, checked, 1 - 0.05 / sampled)
        low += size * interval[0] / labeled
        high += size * interval[1] / labeled
    return {
        "value": float(value),
        "low": low,
        "high": high,
        "labeled": labeled,
        "checked": sum(group[1] for group in used),
        "agreed": sum(group[2] for group in used),
    }


def _rate(
    measure: str,
    group: str,
    detail: str,
    count: int,
    denominator: int,
    labeled: int,
    note: str = "",
) -> dict:
    interval = exact_interval(count, denominator)
    if interval is None:
        note = "; ".join(filter(None, ("not estimable", note)))
    return {
        "measure": measure,
        "group": group,
        "detail": detail,
        "count": count,
        "denominator": denominator,
        "labeled_records": labeled,
        "value": count / denominator if denominator else None,
        "low": interval[0] if interval else None,
        "high": interval[1] if interval else None,
        "note": note,
    }


def _weighted_row(
    group: str, groups: dict[str, tuple[int, int, int]], note: str
) -> dict:
    found = weighted_agreement(groups)
    row = dict.fromkeys(RATE_COLUMNS)
    row.update(
        measure="weighted_agreement_with_owner",
        group=group,
        detail="",
        count=sum(agreed for _, _, agreed in groups.values()),
        denominator=sum(checked for _, checked, _ in groups.values()),
        labeled_records=sum(size for size, _, _ in groups.values()),
        note=note,
    )
    if found is None:
        row["note"] = f"not estimable: a group has no checked record; {note}"
    else:
        row.update({name: found[name] for name in ("value", "low", "high")})
    return row


def rate_rows(
    groups: dict[str, dict],
    owner_context: dict[str, int],
    claude_context: int,
) -> list[dict]:
    """Compute every rate with its count, denominator and interval."""
    rows = []
    for label, found in groups.items():
        labeled, checked = found["labeled"], found["checked"]
        note = ""
        if checked and checked == labeled:
            note = "all records of this group were checked"
        elif labeled and not checked:
            note = "the selection rules took no record of this group"

        def add(measure: str, detail: str, count: int) -> None:
            rows.append(_rate(measure, label, detail, count, checked, labeled, note))

        add("agreement_with_owner", f"owner_{label}", found[label])
        if label == "L":
            add("owner_said_m_or_u", "M_or_U", found["M"] + found["U"])
            add("owner_said_m_or_u", "M", found["M"])
            add("owner_said_m_or_u", "U", found["U"])
        add("owner_said_ineligible", "", found["ineligible"])
        add("owner_context_requests", "", owner_context[label])
    total = sum(found["labeled"] for found in groups.values())
    rows.append(
        _rate(
            "claude_context_requests",
            "all_labeled",
            "",
            claude_context,
            total,
            total,
            "all complete answers",
        )
    )
    parts = {
        label: (found["labeled"], found["checked"], found[label])
        for label, found in groups.items()
    }
    note = (
        "value weights each group by its size; count and denominator are not "
        "weighted and are not the rate; describes this pilot only"
    )
    rows.append(_weighted_row("all_labeled", parts, note))
    covered = {label: part for label, part in parts.items() if part[1]}
    if any(size and not checked for size, checked, _ in parts.values()):
        rows.append(_weighted_row("+".join(covered), covered, note))
    return rows


def _difference(claude: dict, owner: dict) -> dict:
    """Both answers to one record, for the owner to read after the lock."""
    kinds = []
    if owner["eligibility"] == "ineligible":
        kinds.append("owner says ineligible (escalated)")
    elif owner["label"] != claude["assessor_label"]:
        kinds.append("label differs")
    return {
        "record": owner["record"],
        "kinds": kinds,
        "claude_label": claude["assessor_label"],
        "claude_rationale": claude["rationale"],
        "claude_uncertainty_reason": claude["uncertainty_reason"],
        "claude_cited_fields": json.loads(claude["cited_fields"]),
        "owner_eligibility": owner["eligibility"],
        "owner_eligibility_reason": owner["eligibility_reason"],
        "owner_label": owner["label"],
        "owner_rationale": owner["rationale"],
        "owner_uncertainty_reason": owner["uncertainty_reason"],
        "owner_cited_fields": owner["cited_fields"],
    }


def _minutes(values: list[float]) -> dict:
    return {
        "records": len(values),
        "total": round(sum(values), 2),
        "mean": statistics.fmean(values),
        "median": statistics.median(values),
        "minimum": min(values),
        "maximum": max(values),
    }


def run_comparison(
    config: CheckConfig,
    sample_dir: Path,
    requests_dir: Path,
    run_dir: Path,
    labels_dir: Path,
    selection_dir: Path,
    page_dir: Path,
    lock_dir: Path,
    output_dir: Path,
) -> dict:
    """Compare Claude's labels with the owner's, only after the lock."""
    # First: without a valid locked file no label is read.
    judgments = _owner_judgments(config, sample_dir, page_dir, lock_dir)
    sample, sample_manifest, assessments, facts, inputs = _pilot_assessments(
        sample_dir, requests_dir, run_dir
    )
    selection, selection_manifest = _read_selection(
        selection_dir, sample_dir, requests_dir
    )
    labels, labels_manifest = _read_labels(labels_dir)
    page_manifest = read_manifest(page_dir, "labeling_pages")
    inputs["labels/manifest.json"] = sha256_file(labels_dir / "manifest.json")
    inputs["selection/manifest.json"] = sha256_file(selection_dir / "manifest.json")
    inputs["pages/manifest.json"] = sha256_file(page_dir / "manifest.json")
    inputs["locks.json"] = sha256_file(lock_dir / "locks.json")
    for name, manifest in (
        ("assessments.parquet", labels_manifest),
        ("labels/manifest.json", selection_manifest),
        ("selection/manifest.json", page_manifest),
    ):
        if manifest["input_sha256"][name] != inputs[name]:
            raise ValueError(f"the files do not belong together: {name}")
    if judgments.keys() != {row["record"] for row in selection}:
        raise ValueError("the locked file and the check sample hold other records")
    by_record = {row["record"]: assessments[row["target_id"]] for row in sample}
    rows = [
        {
            "claude_label": by_record[number]["assessor_label"],
            "owner_label": judgments[number]["label"],
        }
        for number in sorted(judgments)
    ]
    labeled = [row for row in labels if row["label_status"] == CLAUDE_LABELED]
    groups = group_counts(rows, _populations(labeled))
    owner_context = Counter(
        by_record[number]["assessor_label"]
        for number, owner in judgments.items()
        if owner["context_requested"]
    )
    claude_requests = {
        number: json.loads(claude["context_requested"])
        for number, claude in by_record.items()
        if claude["context_requested"] not in (None, "[]")
    }
    differences = [
        row
        for number in sorted(judgments)
        if (row := _difference(by_record[number], judgments[number]))["kinds"]
    ]
    context = [
        {"record": number, "requested_by": who, "classes": classes, "reason": reason}
        for who, asked in (
            ("claude", {n: (c, None) for n, c in claude_requests.items()}),
            (
                "owner",
                {
                    n: (j["context_requested"], j["context_reason"])
                    for n, j in judgments.items()
                    if j["context_requested"]
                },
            ),
        )
        for number, (classes, reason) in sorted(asked.items())
    ]
    final = label_rows(sample, assessments, judgments)
    summary = {
        "made_up": bool(sample_manifest.get("made_up", False)),
        "notice": (
            "MADE-UP TEST DATA: these are not results"
            if sample_manifest.get("made_up", False)
            else "Agreement of one checker, the owner, with Claude's labels"
        ),
        "records": len(sample),
        "claude": {
            "complete": len(labeled),
            "uncertain": groups["U"]["labeled"],
            "refused_at_least_once": sum(f["refusals"] > 0 for f in facts.values()),
            "retried": sum(a["retry_count"] > 0 for a in assessments.values()),
            "failed_after_retry": sum(
                a["assessment_status"] == "unavailable" for a in assessments.values()
            ),
            "over_size_limit": sum(a["oversize"] for a in assessments.values()),
        },
        "label_status": dict(
            sorted(Counter(row["label_status"] for row in final).items())
        ),
        "groups": groups,
        "differences": len(differences),
        "context_requests": dict(
            sorted(Counter(row["requested_by"] for row in context).items())
        ),
        "owner_minutes": _minutes([j["minutes"] for j in judgments.values()]),
    }
    new_output_dir(output_dir)
    write_csv(
        output_dir / "rates.csv",
        rate_rows(groups, owner_context, len(claude_requests)),
        RATE_COLUMNS,
    )
    write_jsonl(output_dir / "differences.jsonl", differences)
    write_jsonl(output_dir / "context_requests.jsonl", context)
    write_json(output_dir / "summary.json", summary)
    write_manifest(
        output_dir,
        "check_results",
        config_sha256=config.sha256,
        inputs=inputs,
        files=(
            "rates.csv",
            "differences.jsonl",
            "context_requests.jsonl",
            "summary.json",
        ),
        extra={"made_up": summary["made_up"]},
    )
    return summary
