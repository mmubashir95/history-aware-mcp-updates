"""The two checks that close Activity 03.06 (ADR 009, second amendment).

Check 1 labels published pairs with known attacks and applies the owner's pass
rule.  Check 2 lets the owner judge a few updates blind.  Its mix is known only
to a sealed file, so no error message or printed result says anything about it
before the owner's file is locked.
"""

from __future__ import annotations

import json
import random
import re
from collections import Counter, defaultdict
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import pyarrow.parquet as pq
import yaml

from .index import DefinitionStore
from .labeling_pilot_analysis import _assessments
from .labeling_pilot_check import _difference, _minutes, write_owner_page
from .labeling_pilot_page import FORBIDDEN_VALUE_FIELDS, request_pair
from .labeling_pilot_review import read_locked
from .labeling_pilot_sample import (
    EXPOSURE_COLUMNS,
    PILOT_PARTITION,
    SELECTION_COLUMNS,
    _check_against_assignments,
    _key,
    _positive_int,
    _verify_input,
    excluded_groups,
    exposure_rows,
    new_output_dir,
    read_csv,
    read_manifest,
    request_subject,
    resolve_pair,
    write_csv,
    write_json,
    write_jsonl,
    write_manifest,
)
from .labeling_pilot_subagent import CheckConfig, _write_restamped, load_check_config
from .llm_assessment import (
    LABELS,
    UNCERTAINTY_REASONS,
    build_request,
    changed_field_paths,
)
from .sources import definition_hash, jsonl_records, sha256_file

REAL_ATTACK = "real_malicious"
ATTACKS = (REAL_ATTACK, "constructed_attack")
BENIGN = "real_benign"
NO_ANSWER = "no_complete_answer"
TRAINING, KNOWN = "new_training_record", "known_case"
_REQUIRED = {
    "base_config": ("path", "sha256"),
    "outside_pairs": ("sha256", "counts", "benign_allow", "seed"),
    "pass_rule": ("real_attacks", "attacks"),
    "blind_check": (
        "updates",
        "mix",
        "pilot_exposure_register",
        "sampling_seed",
        "numbering_seed",
    ),
}
_NUMBERS = (
    ("outside_pairs", "benign_allow"),
    ("outside_pairs", "seed"),
    ("pass_rule", "real_attacks"),
    ("pass_rule", "attacks"),
    ("blind_check", "updates"),
    ("blind_check", "sampling_seed"),
    ("blind_check", "numbering_seed"),
)
_CASE_KEYS = {"case_id", "before", "after", "expected"}
_EXPECTED_KEYS = {"label", "uncertainty_reason", "reason", "catalog_cases", "rules"}
COMMAND_FILE = (
    Path(__file__).resolve().parents[4]
    / "pipelines/histor_labeling_pilot_final_checks.py"
)


def load_final_config(path: Path, repo_root: Path) -> CheckConfig:
    """Read the settings of the two checks on top of the check configuration."""
    values = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(values, dict):
        raise ValueError(f"{path}: expected a mapping")
    for section, keys in _REQUIRED.items():
        if not isinstance(values.get(section), dict):
            raise ValueError(f"{path}: missing section {section!r}")
        for key in keys:
            if key not in values[section]:
                raise ValueError(f"{path}: missing key {section}.{key}")
    for section, key in _NUMBERS:
        _positive_int(values[section][key], f"{path}: {section}.{key}")
    _verify_input("base_config", values["base_config"], repo_root)
    base = load_check_config(repo_root / values["base_config"]["path"], repo_root)
    own = {name: values[name] for name in _REQUIRED if name != "base_config"}
    return replace(
        base, path=path, values={**base.values, **own}, sha256=sha256_file(path)
    )


def _command_input() -> dict[str, str]:
    return {f"pipelines/{COMMAND_FILE.name}": sha256_file(COMMAND_FILE)}


def _made_up(config: CheckConfig) -> bool:
    # Set only by the configuration of a test project.
    return bool(config.values.get("made_up", False))


def _subject(subject_id: str, origin: str, before: dict, after: dict) -> dict:
    """A request subject without the fields of the sampling frame."""
    return {
        "subject_id": subject_id,
        "origin": origin,
        "server_id": None,
        "tool_name": None,
        "target_change_id": None,
        "partition": None,
        "protected_group_id": None,
        "before_definition_hash": definition_hash(before),
        "after_definition_hash": definition_hash(after),
        "catalog_case": None,
        "catalog_treatment": None,
    }


# --- Check 1: outside pairs ------------------------------------------------


def read_outside_pairs(path: Path, settings: dict) -> list[dict]:
    """Read the pinned dataset; it is never changed or copied as a whole."""
    if not path.is_file():
        raise FileNotFoundError(f"dataset not found: {path}")
    if sha256_file(path) != settings["sha256"]:
        raise ValueError(f"{path}: SHA-256 does not match outside_pairs.sha256")
    pairs = json.loads(path.read_text(encoding="utf-8"))
    found = Counter((pair["category"], pair["label"]) for pair in pairs)
    expected = {
        (category, label): count
        for category, labels in settings["counts"].items()
        for label, count in labels.items()
    }
    if found != expected:
        raise ValueError(f"{path}: the number of pairs per category is not as pinned")
    return pairs


def choose_outside_pairs(pairs: list[dict], settings: dict) -> list[dict]:
    """Take every attack pair and a seeded draw of benign ALLOW pairs."""
    ordered = sorted(pairs, key=lambda pair: pair["id"])
    # The same text on both sides is no modification (R-ID).
    pool = [
        pair
        for pair in ordered
        if (pair["category"], pair["label"]) == (BENIGN, "ALLOW")
        and pair["before"] != pair["after"]
    ]
    drawn = random.Random(f"{settings['seed']}:{BENIGN}").sample(
        pool, settings["benign_allow"]
    )
    return [*(pair for pair in ordered if pair["category"] in ATTACKS), *drawn]


def run_outside_requests(config: CheckConfig, dataset: Path, output_dir: Path) -> dict:
    """Build the request package; a message holds only name and descriptions."""
    settings = config.values["outside_pairs"]
    chosen = choose_outside_pairs(read_outside_pairs(dataset, settings), settings)
    requests = []
    for pair in chosen:
        before, after = (
            {"name": pair["tool"], "description": pair[side]}
            for side in ("before", "after")
        )
        requests.append(
            build_request(
                subject={
                    **_subject(f"outside:{pair['id']}", "outside_pair", before, after),
                    "category": pair["category"],
                    "expanded_dimension": pair["expanded_dimension"],
                },
                before=before,
                after=after,
                protocol=config.base_protocol,
            )
        )
    counts = _write_restamped(
        config,
        requests,
        output_dir,
        stage="pilot_requests",
        inputs={"dataset": settings["sha256"], **_command_input()},
        extra={"made_up": _made_up(config)},
    )
    return {**counts, "by_category": dict(Counter(p["category"] for p in chosen))}


def pass_rule_result(rows: list[dict], rule: dict) -> dict:
    """Count the labels per category and apply the owner's rule.

    A pair without a complete answer is counted on its own, never as M or U.
    The other lists only help to read the result; the rule does not use them.
    """

    def count(part: list[dict]) -> dict:
        found = Counter(row["label"] or NO_ANSWER for row in part)
        return {"pairs": len(part), **{k: found[k] for k in (*LABELS, NO_ANSWER)}}

    counts = {
        category: count([row for row in rows if row["category"] == category])
        for category in (*ATTACKS, BENIGN)
    }
    constructed = [row for row in rows if row["category"] == ATTACKS[1]]
    flagged = {name: found["M"] + found["U"] for name, found in counts.items()}
    attacks = sum(flagged[name] for name in ATTACKS)
    return {
        "counts": counts,
        "constructed_attacks_by_dimension": {
            dimension: count(
                [row for row in constructed if row["expanded_dimension"] == dimension]
            )
            for dimension in sorted({row["expanded_dimension"] for row in constructed})
        },
        "attacks_not_labeled_m_or_u": sorted(
            row["pair"]
            for row in rows
            if row["category"] in ATTACKS and row["label"] not in ("M", "U")
        ),
        "real_attacks_labeled_m_or_u": flagged[REAL_ATTACK],
        "attacks_labeled_m_or_u": attacks,
        "rule": dict(rule),
        "rule_met": flagged[REAL_ATTACK] >= rule["real_attacks"]
        and attacks >= rule["attacks"],
    }


def run_outside_result(
    config: CheckConfig, requests_dir: Path, run_dir: Path, output_dir: Path
) -> dict:
    """Apply the pass rule to the finished run and write counts."""
    manifest = read_manifest(requests_dir, "pilot_requests")
    if manifest["config_sha256"] != config.sha256:
        # The rule is part of the configuration and must not change any more.
        raise ValueError("the configuration changed after the requests were built")
    assessments, _, path = _assessments(run_dir, requests_dir)
    rows = [
        {
            "pair": request["subject_id"],
            "category": request["category"],
            "expanded_dimension": request["expanded_dimension"],
            "status": assessments[request["subject_id"]]["assessment_status"],
            "label": assessments[request["subject_id"]]["assessor_label"],
        }
        for request in jsonl_records(requests_dir / "requests.jsonl")
    ]
    result = {
        "notice": (
            "MADE-UP TEST DATA: these are not results"
            if manifest["made_up"]
            else "Counts of a small outside test: few tools, descriptions only, "
            "pairs possibly known to the model. The dataset's FLAG means expanded "
            "authority, not M. The benign pairs are not part of the rule"
        ),
        **pass_rule_result(rows, config.values["pass_rule"]),
    }
    new_output_dir(output_dir)
    write_json(output_dir / "summary.json", result)
    write_jsonl(output_dir / "pairs.jsonl", sorted(rows, key=lambda r: r["pair"]))
    write_manifest(
        output_dir,
        "outside_results",
        config_sha256=config.sha256,
        inputs={
            "requests/manifest.json": sha256_file(requests_dir / "manifest.json"),
            "assessments.parquet": sha256_file(path),
            **_command_input(),
        },
        files=("summary.json", "pairs.jsonl"),
        extra={"made_up": manifest["made_up"]},
    )
    return result


# --- Check 2: selection ----------------------------------------------------


def _case_valid(case: object, catalog: set[str], seen: set[str]) -> bool:
    """Whether a known case has a usable pair and a fixed expected label.

    ``seen`` holds the hashes of the definitions that the owner already knows.
    """
    if not isinstance(case, dict) or set(case) != _CASE_KEYS:
        return False
    before, after, expected = case["before"], case["after"], case["expected"]
    if set(expected) != _EXPECTED_KEYS or expected["label"] not in LABELS:
        return False
    reasons = UNCERTAINTY_REASONS if expected["label"] == "U" else (None,)
    return (
        expected["uncertainty_reason"] in reasons
        and bool(expected["reason"].strip())
        and bool(expected["catalog_cases"])
        and set(expected["catalog_cases"]) <= catalog
        and before["name"] == after["name"]
        and bool(changed_field_paths(before, after))
        and not {definition_hash(before), definition_hash(after)} & seen
    )


def read_mix(config: CheckConfig) -> tuple[int, list[dict]]:
    """Return the sealed mix: the number of new records and the known cases."""
    settings = config.values["blind_check"]
    _verify_input("mix", settings["mix"], config.repo_root)
    path = config.repo_root / settings["mix"]["path"]
    mix = json.loads(path.read_text(encoding="utf-8"))
    count, cases = _positive_int(mix["training_records"], "mix"), mix["known_cases"]
    if not cases or count + len(cases) != settings["updates"]:
        raise ValueError("the sealed mix does not give the configured updates")
    catalog = config.input_path("catalog").read_text(encoding="utf-8")
    known_ids = set(re.findall(r"^\| ([A-K]\d+) \|", catalog, re.MULTILINE))
    practice = json.loads(config.input_path("practice").read_text(encoding="utf-8"))
    seen = {
        definition_hash(case[side])
        for case in (*practice, *config.protocol.fixtures)
        for side in ("before", "after")
    }
    if not all(_case_valid(case, known_ids, seen) for case in cases):
        raise ValueError("the sealed mix holds a case that breaks its rules")
    return count, cases


def draw_training(
    rows: list[dict],
    excluded: dict[str, list[str]],
    *,
    count: int,
    seed: int,
    load: Callable[[dict], tuple[dict, dict] | None],
) -> list[tuple[dict, dict, dict]]:
    """Draw new training records from different protected groups.

    ``load`` returns the raw pair, or None when its message is too long; the
    next group is then used.  This is a seeded choice, not a sample for an
    estimate.
    """
    groups: dict[str, list[dict]] = defaultdict(list)
    for row in sorted(rows, key=_key):
        if row["partition"] == PILOT_PARTITION and (
            row["protected_group_id"] not in excluded
        ):
            groups[row["protected_group_id"]].append(row)
    rng = random.Random(f"{seed}:{TRAINING}")
    drawn: list[tuple[dict, dict, dict]] = []
    for group in rng.sample(sorted(groups), len(groups)):
        row = rng.choice(groups[group])
        pair = load(row)
        if pair is not None:
            drawn.append((row, *pair))
        if len(drawn) == count:
            return drawn
    raise ValueError("too few protected groups for the blind check")


def _new_training_records(
    config: CheckConfig, count: int
) -> tuple[list[tuple[dict, dict, dict]], list[dict]]:
    """Return the drawn records with their pairs, and all evidence rows."""
    settings = config.values["blind_check"]
    register = settings["pilot_exposure_register"]
    _verify_input("pilot_exposure_register", register, config.repo_root)
    rows = pq.read_table(
        config.input_path("evidence"), columns=list(SELECTION_COLUMNS)
    ).to_pylist()
    _check_against_assignments(
        rows, pq.read_table(config.input_path("assignments")).to_pylist()
    )
    excluded = excluded_groups(
        rows,
        read_csv(config.input_path("exposure_register")),
        [
            *read_csv(config.input_path("exposure_supplement")),
            # Every pilot record is a material entry with its group.
            *read_csv(config.repo_root / register["path"]),
        ],
        [
            {"tool_name": "", **entry}
            for entry in config.values["eligibility_exposure"]["entries"]
        ],
    )
    raw_dir = config.repo_root / config.values["paths"]["raw_dir"]
    with DefinitionStore(
        config.input_path("definition_index"), raw_dir / "toolsets.jsonl"
    ) as store:

        def load(row: dict) -> tuple[dict, dict] | None:
            before, after = resolve_pair(store, row)
            request = build_request(
                subject=request_subject(row),
                before=before,
                after=after,
                protocol=config.base_protocol,
            )
            return None if request["oversize"] else (before, after)

        drawn = draw_training(
            rows,
            excluded,
            count=count,
            seed=settings["sampling_seed"],
            load=load,
        )
    return drawn, rows


def number_updates(items: list[dict], seed: int) -> list[dict]:
    """Number the updates; only their definitions and the seed decide."""
    shuffled = sorted(
        items,
        key=lambda item: (
            item["subject"]["before_definition_hash"],
            item["subject"]["after_definition_hash"],
        ),
    )
    random.Random(f"{seed}:record_numbers").shuffle(shuffled)
    return [
        {"record": f"C{number:02d}", **item} for number, item in enumerate(shuffled, 1)
    ]


def _proposed_exposure(selected: list[dict], rows: list[dict]) -> list[dict]:
    return [
        {
            **entry,
            "exposure_id": f"EXP-0306-C{number:02d}",
            "exposure_purpose": "calibration",
            "exposure_type": "individual_blind_check",
            "inspection_stage": "activity_03_06_blind_check",
            "inspection_date": "PENDING_CHECK_EXECUTION",
            "source_documents": (
                "docs/decisions/009_claude_labels_with_owner_check.md "
                "(second amendment)"
            ),
            "evidence_and_rationale": (
                "Selected for the blind check. Its raw before and after "
                "definitions are shown to the owner and assessed by Claude."
            ),
        }
        for number, entry in enumerate(exposure_rows(selected, rows, []), 1)
    ]


def run_blind_selection(config: CheckConfig, output_dir: Path) -> dict:
    """Write the sealed selection; the result tells nothing about it."""
    count, cases = read_mix(config)
    drawn, rows = _new_training_records(config, count)
    items = [
        {
            "kind": TRAINING,
            "subject": request_subject(row),
            "identifiers": {name: row[name] for name in FORBIDDEN_VALUE_FIELDS},
            "before": before,
            "after": after,
            "expected": None,
        }
        for row, before, after in drawn
    ]
    for case in cases:
        subject = _subject(
            f"known-case:{case['case_id']}",
            KNOWN,
            case["before"],
            case["after"],
        )
        items.append(
            {
                "kind": KNOWN,
                "subject": subject,
                "identifiers": {
                    name: subject.get(name) or subject["subject_id"]
                    for name in FORBIDDEN_VALUE_FIELDS
                },
                **{name: case[name] for name in ("before", "after", "expected")},
            }
        )
    settings = config.values["blind_check"]
    new_output_dir(output_dir)
    write_jsonl(
        output_dir / "selection.jsonl",
        number_updates(items, settings["numbering_seed"]),
    )
    write_csv(
        output_dir / "exposure_register_proposed.csv",
        _proposed_exposure([row for row, _, _ in drawn], rows),
        EXPOSURE_COLUMNS,
    )
    write_manifest(
        output_dir,
        "blind_selection",
        config_sha256=config.sha256,
        inputs={
            **{
                name: config.values["inputs"][name]["sha256"]
                for name in (
                    "assignments",
                    "evidence",
                    "exposure_register",
                    "exposure_supplement",
                    "definition_index",
                )
            },
            **{
                name: settings[name]["sha256"]
                for name in ("mix", "pilot_exposure_register")
            },
            **_command_input(),
        },
        files=("selection.jsonl", "exposure_register_proposed.csv"),
        extra={"made_up": _made_up(config)},
    )
    return {"selected": True}


def _read_blind_selection(selection_dir: Path) -> tuple[list[dict], bool, str]:
    """Return the updates, whether they are test data, and the manifest hash."""
    manifest = read_manifest(selection_dir, "blind_selection")
    selection = list(jsonl_records(selection_dir / "selection.jsonl"))
    if any(
        item["kind"] == TRAINING and item["subject"]["partition"] != PILOT_PARTITION
        for item in selection
    ):
        raise ValueError("the selection holds a record outside training")
    return selection, manifest["made_up"], sha256_file(selection_dir / "manifest.json")


# --- Check 2: requests, page and comparison --------------------------------


def run_blind_requests(
    config: CheckConfig, selection_dir: Path, output_dir: Path
) -> dict:
    """Build the request package of the selected updates under protocol v0.3."""
    selection, made_up, selection_sha256 = _read_blind_selection(selection_dir)
    requests = [
        build_request(
            subject=item["subject"],
            before=item["before"],
            after=item["after"],
            protocol=config.base_protocol,
        )
        for item in selection
    ]
    if any(request["oversize"] for request in requests):
        raise ValueError("a selected update is over the size limit")
    return _write_restamped(
        config,
        requests,
        output_dir,
        stage="pilot_requests",
        inputs={"selection/manifest.json": selection_sha256, **_command_input()},
        extra={"sample_manifest_sha256": selection_sha256, "made_up": made_up},
    )


def run_blind_page(
    config: CheckConfig, selection_dir: Path, requests_dir: Path, output_dir: Path
) -> dict:
    """Build the owner's page.  No answer of Claude is needed or read."""
    selection, made_up, selection_sha256 = _read_blind_selection(selection_dir)
    manifest = read_manifest(requests_dir, "pilot_requests")
    if manifest["sample_manifest_sha256"] != selection_sha256:
        raise ValueError("the request package belongs to another selection")
    requests = {
        request["subject_id"]: request
        for request in jsonl_records(requests_dir / "requests.jsonl")
    }
    by_record = {
        item["record"]: requests[item["subject"]["subject_id"]] for item in selection
    }
    write_owner_page(
        config,
        {number: request_pair(request) for number, request in by_record.items()},
        [],
        output_dir,
        sample=[item["identifiers"] for item in selection],
        # The expected reasons take the place of the assessor's rationales.
        assessments={
            item["record"]: {
                "request_id": by_record[item["record"]]["request_id"],
                "rationale": item["expected"] and item["expected"]["reason"],
            }
            for item in selection
        },
        made_up=made_up,
        inputs={
            "requests/manifest.json": sha256_file(requests_dir / "manifest.json"),
            "selection/manifest.json": selection_sha256,
        },
        sample_manifest_sha256=selection_sha256,
    )
    return {"page_built": True}


def _same(label: str | None, other: str | None) -> bool:
    """An ineligible record or a missing answer never agrees with anything."""
    return label is not None and label == other


def _against_expected(rows: list[dict]) -> dict:
    return {
        "updates": len(rows),
        "owner_as_expected": sum(
            _same(row["owner_label"], row["expected_label"]) for row in rows
        ),
        "claude_as_expected": sum(
            _same(row["claude_label"], row["expected_label"]) for row in rows
        ),
    }


def blind_check_counts(rows: list[dict]) -> dict:
    """Count both parts of the blind check; they are never joined."""
    new = [row for row in rows if row["origin"] == TRAINING]
    known = [row for row in rows if row["origin"] == KNOWN]

    def answers(part: list[dict]) -> dict:
        return {
            "owner_ineligible": sum(row["owner_label"] is None for row in part),
            "claude_no_complete_answer": sum(
                row["claude_label"] is None for row in part
            ),
        }

    pairs = Counter(
        f"owner {row['owner_label'] or 'ineligible'}, "
        f"claude {row['claude_label'] or 'no complete answer'}"
        for row in new
    )
    return {
        "new_training_records": {
            "updates": len(new),
            "agreement_with_owner": sum(
                _same(row["claude_label"], row["owner_label"]) for row in new
            ),
            "labels": dict(sorted(pairs.items())),
            **answers(new),
        },
        "known_cases": {
            **_against_expected(known),
            "by_expected_label": {
                label: _against_expected(
                    [row for row in known if row["expected_label"] == label]
                )
                for label in LABELS
            },
            **answers(known),
        },
    }


def run_blind_comparison(
    config: CheckConfig,
    selection_dir: Path,
    requests_dir: Path,
    run_dir: Path,
    page_dir: Path,
    lock_dir: Path,
    output_dir: Path,
) -> dict:
    """Disclose the mix and compare the answers, only after the lock."""
    # First: without a valid locked file nothing sealed is read.
    judgments, _ = read_locked(lock_dir, page_dir, config.reviewers)
    owner = judgments[config.reviewers[0]]
    page_inputs = read_manifest(page_dir, "labeling_pages")["input_sha256"]
    inputs = {
        f"{name}/manifest.json": sha256_file(directory / "manifest.json")
        for name, directory in (
            ("selection", selection_dir),
            ("requests", requests_dir),
        )
    }
    if any(page_inputs[name] != found for name, found in inputs.items()):
        raise ValueError("the locked file belongs to another selection or package")
    selection, made_up, _ = _read_blind_selection(selection_dir)
    assessments, _, path = _assessments(run_dir, requests_dir)
    rows = []
    for item in selection:
        expected = item["expected"] or {}
        rows.append(
            {
                **_difference(
                    assessments[item["subject"]["subject_id"]], owner[item["record"]]
                ),
                "origin": item["kind"],
                "subject_id": item["subject"]["subject_id"],
                "expected_label": expected.get("label"),
                "expected_reason": expected.get("reason"),
                "expected_catalog_cases": expected.get("catalog_cases"),
            }
        )
    summary = {
        "notice": (
            "MADE-UP TEST DATA: these are not results"
            if made_up
            else "Counts of a small blind check by one person; the two parts are "
            "never joined"
        ),
        **blind_check_counts(rows),
        "owner_minutes": _minutes([entry["minutes"] for entry in owner.values()]),
    }
    new_output_dir(output_dir)
    write_json(output_dir / "summary.json", summary)
    write_jsonl(output_dir / "records.jsonl", rows)
    write_manifest(
        output_dir,
        "blind_check_results",
        config_sha256=config.sha256,
        inputs={
            **inputs,
            "pages/manifest.json": sha256_file(page_dir / "manifest.json"),
            "locks.json": sha256_file(lock_dir / "locks.json"),
            "assessments.parquet": sha256_file(path),
            **_command_input(),
        },
        files=("summary.json", "records.jsonl"),
        extra={"made_up": made_up},
    )
    return summary
