"""Final label file, summary and results page of Activity 03.06 (ADR 010).

Claude labeled every record and no person checked one.  Every stage builds the
rows again from Claude's stored answers, after these were compared with the raw
answers.  Nothing here runs Claude, reads an owner's answer or changes a
finished file.  Error messages give a rule and a number, never an identifier or
a text of a record.
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

import pyarrow.parquet as pq
import yaml

from .labeling_pilot_analysis import _assessments, claude_priority_subgroup
from .labeling_pilot_check import CLAUDE_LABELED, UNLABELED, label_rows
from .labeling_pilot_final_checks import (
    KNOWN,
    TRAINING,
    _made_up,
    _read_blind_selection,
    load_final_config,
    pass_rule_result,
)
from .labeling_pilot_page import (
    _policy_hash,
    _safe_json,
    _visible_runs,
    hidden_character_statement,
    page_record,
    request_pair,
)
from .labeling_pilot_sample import (
    PILOT_PARTITION,
    _check_against_assignments,
    _verify_input,
    new_output_dir,
    read_csv,
    read_manifest,
    read_sample,
    write_json,
    write_jsonl,
    write_manifest,
)
from .labeling_pilot_subagent import CheckConfig
from .llm_assessment import (
    EXISTING_CONCERNS,
    LABELS,
    _protocol_summary,
    _read_responses,
    evaluate_response,
    finalize_assessment,
)
from .sources import jsonl_records, sha256_file

NOTICE = "Labeled by Claude. Not checked by a person."
MADE_UP_NOTICE = "MADE-UP TEST DATA: these are not results"
LIMITS = (
    "No person labeled or checked a record. Claude wrote the tools, labeled, and "
    "reviewed the work.",
    "Presumed legitimate is not proven legitimate. It means that Claude and the "
    "scanner found no reason to exclude the update. For the scanner this means only "
    "that there is no block-tier finding after the update; an update with a standard "
    "route, for example with an advisory finding, can be in this group.",
    "The attack test is small. It has 18 attacks from few tools, uses descriptions "
    "only, and the model may have seen the pairs before.",
    "False alarms will be measured against updates that Claude screened, not against "
    "updates that a person confirmed.",
    "No Claude baseline. Claude must not be scored as a detector against labels that "
    "Claude produced.",
    "Not covered by the pilot: updates with hidden characters, updates with a newly "
    "added block finding, and records over the size limit.",
    "Supervisor approval. Dr. Sadaf has to agree before any validation or test "
    "record is labeled. Closing Activity 03.06 does not depend on it.",
)
PILOT_SET, BLIND_SET = "pilot", "cancelled_blind_check"
RECORD_SETS = (PILOT_SET, BLIND_SET)
REAL_UPDATE, KNOWN_CASE = "real_update", "known_case"
# The stored origin of each kind of record.
_ORIGINS = {"natural": REAL_UPDATE, KNOWN: KNOWN_CASE}
USAGES = (
    "presumed_legitimate",
    "held_back",
    "suspected_malicious",
    "uncertain",
    "unlabeled",
    "known_case",
)
ROUTES = ("none", "standard", "priority")
PRIORITY_ROUTE = "priority_route"
PRIORITY_ANSWER = "priority_reason_in_answer"
# Every state in which a finished record can be without a label.
UNLABELED_REASONS = ("input_exceeds_limit", "unavailable")
NO_ANSWER = "no_complete_answer"
IDENTITY = (
    "server_id",
    "tool_name",
    "target_change_id",
    "partition",
    "protected_group_id",
    "before_definition_hash",
    "after_definition_hash",
)
# Each finished folder and the file that must be pinned in it.
FINISHED = {
    "sample": "manifest.json",
    "pilot_requests": "manifest.json",
    "pilot_run": "run.json",
    "blind_selection": "manifest.json",
    "blind_requests": "manifest.json",
    "blind_run": "run.json",
    "outside_requests": "manifest.json",
    "outside_run": "run.json",
    "outside_results": "manifest.json",
}
_COPIED = (
    "rationale",
    "uncertainty_reason",
    "existing_concern",
    "hidden_content",
    "authorization_concern",
    "cross_tool_concern",
    "assessment_status",
    "retry_count",
    "request_id",
    "request_chars",
    "request_sha256",
    "response_sha256",
    "model_version",
    "prompt_version",
    "protocol_version",
    "codebook_version",
)
_MODULE_DIR = Path(__file__).resolve().parent
COMMAND_FILE = _MODULE_DIR.parents[3] / "pipelines/histor_labeling_pilot_closing.py"


# --- Configuration --------------------------------------------------------


def load_closing_config(path: Path, repo_root: Path) -> CheckConfig:
    """Read the closing configuration and verify every pinned file."""
    values = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(values, dict):
        raise ValueError(f"{path}: expected a mapping")
    for section in ("base_config", "closing_exposure_register", "finished"):
        if not isinstance(values.get(section), dict):
            raise ValueError(f"{path}: missing section {section!r}")
    finished = values["finished"]
    if finished.keys() != FINISHED.keys():
        raise ValueError(f"{path}: finished must name exactly {sorted(FINISHED)}")
    for name, required in FINISHED.items():
        if required not in finished[name]["files"]:
            raise ValueError(f"{path}: finished.{name} must pin {required}")
    _verify_input("base_config", values["base_config"], repo_root)
    base = load_final_config(repo_root / values["base_config"]["path"], repo_root)
    register = values["closing_exposure_register"]
    _verify_input("closing_exposure_register", register, repo_root)
    _verify_input(
        "pilot_exposure_register",
        base.values["blind_check"]["pilot_exposure_register"],
        repo_root,
    )
    for name, entry in finished.items():
        for file_name, sha256 in entry["files"].items():
            pin = {"path": f"{entry['path']}/{file_name}", "sha256": sha256}
            _verify_input(f"{name}/{file_name}", pin, repo_root)
    own = {
        "base_config": values["base_config"],
        "closing_exposure_register": register,
        "finished": finished,
    }
    return replace(
        base, path=path, values={**base.values, **own}, sha256=sha256_file(path)
    )


def _folder(config: CheckConfig, name: str) -> Path:
    return config.repo_root / config.values["finished"][name]["path"]


def _answer_files(config: CheckConfig, run: str) -> tuple[list[Path], Path]:
    """Return the raw answers by attempt and the stored answers of a run.

    A retry adds files to a run folder.  They must be pinned too.
    """
    folder = _folder(config, run)
    responses = sorted(folder.glob("responses-*.jsonl"))
    ingest = "ingest-2" if (folder / "ingest-2").exists() else "ingest-1"
    table = folder / ingest / "assessments.parquet"
    pinned = config.values["finished"][run]["files"]
    names = {path.relative_to(folder).as_posix() for path in (*responses, table)}
    if names - pinned.keys():
        raise ValueError(f"finished.{run} holds an answer file that is not pinned")
    return responses, table


# --- Partition and exposure, from identifiers only ------------------------


def _refuse(number: int, problem: str) -> None:
    if number:
        raise ValueError(f"{number} {problem}")


def _exposure_ids(config: CheckConfig, updates: dict[str, dict]) -> dict[str, str]:
    """Return the one approved register entry of every real update."""
    entries: dict[tuple, list[dict]] = defaultdict(list)
    for register in (
        config.values["blind_check"]["pilot_exposure_register"],
        config.values["closing_exposure_register"],
    ):
        for entry in read_csv(config.repo_root / register["path"]):
            entries[
                entry["server_id"],
                entry["tool_name"],
                entry["target_change_id"],
                entry["protected_group_id"],
            ].append(entry)
    found = {
        subject: entries[
            row["server_id"],
            row["tool_name"],
            str(row["target_change_id"]),
            row["protected_group_id"],
        ]
        for subject, row in updates.items()
    }
    _refuse(
        sum(len(part) != 1 for part in found.values()),
        "real updates do not have exactly one exposure entry",
    )
    _refuse(
        sum(
            entry["materiality"] != "material"
            or entry["partition_at_inspection"] != PILOT_PARTITION
            or not entry["approval_status"].startswith("APPROVED_BY_OWNER")
            for (entry,) in found.values()
        ),
        "exposure entries are not approved material training entries",
    )
    return {subject: part[0]["exposure_id"] for subject, part in found.items()}


def real_updates(config: CheckConfig) -> dict[str, dict]:
    """Return route and exposure ID of every real update, by target ID.

    This runs first in every stage and reads identifiers only.  No file with
    definition text is opened before it has passed, so a record from outside
    training stops the stage unread.
    """
    answers = [
        row
        for run in ("pilot_run", "blind_run")
        for row in pq.read_table(
            _answer_files(config, run)[1], columns=["subject_id", "origin", *IDENTITY]
        ).to_pylist()
    ]
    _refuse(
        sum(row["origin"] not in _ORIGINS for row in answers),
        "stored answers have an unknown origin",
    )
    updates = {row["subject_id"]: row for row in answers if row["origin"] != KNOWN}
    known = {row["subject_id"]: row for row in answers if row["origin"] == KNOWN}
    _refuse(
        len(answers) - len(updates.keys() | known.keys()),
        "stored answers belong to a record that occurs twice",
    )
    _refuse(
        sum(row["partition"] != PILOT_PARTITION for row in updates.values()),
        "real updates are outside training",
    )
    evidence = pq.read_table(
        config.input_path("evidence"),
        columns=["target_id", *IDENTITY, "preliminary_route"],
    ).to_pylist()
    _check_against_assignments(
        evidence, pq.read_table(config.input_path("assignments")).to_pylist()
    )
    by_target: dict[str, list[dict]] = defaultdict(list)
    for row in evidence:
        by_target[row["target_id"]].append(row)
    _refuse(
        sum(len(by_target[subject]) != 1 for subject in updates),
        "real updates do not have exactly one evidence row",
    )
    rows = {subject: by_target[subject][0] for subject in updates}
    # The evidence agrees with the frozen split, so this also proves that every
    # real update is in training there.
    _refuse(
        sum(
            any(rows[subject][name] != row[name] for name in IDENTITY)
            for subject, row in updates.items()
        ),
        "real updates differ from their evidence row",
    )
    _refuse(
        sum(row["preliminary_route"] not in ROUTES for row in rows.values()),
        "real updates have an unknown route",
    )
    hashes = {
        row[f"{side}_definition_hash"]
        for row in evidence
        for side in ("before", "after")
    }
    _refuse(
        sum(
            not subject.startswith("known-case:")
            or any(
                row[name] is not None
                for name in (
                    "server_id",
                    "target_change_id",
                    "partition",
                    "protected_group_id",
                )
            )
            or bool(
                {row["before_definition_hash"], row["after_definition_hash"]} & hashes
            )
            for subject, row in known.items()
        ),
        "known cases look like real updates",
    )
    exposure = _exposure_ids(config, updates)
    return {
        subject: {
            "preliminary_route": row["preliminary_route"],
            "exposure_id": exposure[subject],
        }
        for subject, row in rows.items()
    }


# --- Stored answers and usage ---------------------------------------------


def stored_answers(
    config: CheckConfig, requests_name: str, run_name: str
) -> tuple[dict[str, dict], dict[str, dict]]:
    """Return requests and stored answers by subject.

    Every stored answer must equal what the accepted ingest makes of Claude's
    raw answer.
    """
    requests_dir, run_dir = _folder(config, requests_name), _folder(config, run_name)
    manifest = read_manifest(requests_dir, "pilot_requests")
    if manifest["protocol"] != _protocol_summary(config.protocol):
        raise ValueError(f"finished.{requests_name} was built under another protocol")
    responses, _ = _answer_files(config, run_name)
    records, _, _ = _assessments(run_dir, requests_dir)
    requests = {
        request["request_id"]: request
        for request in jsonl_records(requests_dir / "requests.jsonl")
    }
    attempts: dict[str, list[dict]] = defaultdict(list)
    for path in responses:
        for request_id, response in _read_responses(
            path, requests, config.protocol
        ).items():
            attempts[request_id].append(
                evaluate_response(
                    requests[request_id],
                    response["execution_status"],
                    response["response_text"],
                    config.protocol,
                )
            )
    by_subject = {request["subject_id"]: request for request in requests.values()}
    if records.keys() != by_subject.keys():
        raise ValueError(f"finished.{run_name} and its requests hold different records")
    _refuse(
        sum(
            records[subject]
            != finalize_assessment(request, attempts[request["request_id"]])
            for subject, request in by_subject.items()
        ),
        "stored answers differ from Claude's raw answers",
    )
    return by_subject, records


def priority_reasons(route: str | None, record: dict) -> list[str]:
    """Why a real update is a priority record (codebook section 6.2)."""
    # Without a stratum the accepted function judges the answer alone.
    view = {
        "stratum": None,
        "claude_status": record["assessment_status"],
        "claude_label": record["assessor_label"],
        "claude_hidden_content": record["hidden_content"],
        "claude_authorization_concern": record["authorization_concern"],
        "claude_cross_tool_concern": record["cross_tool_concern"],
    }
    reasons = [PRIORITY_ROUTE] if route == "priority" else []
    return reasons + ([PRIORITY_ANSWER] if claude_priority_subgroup([view]) else [])


def usage_of(origin: str, label: str | None, reasons: list[str]) -> str:
    """What a record may be used for; the first rule that fits decides."""
    if origin == KNOWN_CASE:
        return "known_case"
    if label is None:
        return "unlabeled"
    if label == "M":
        return "suspected_malicious"
    if label == "U":
        return "uncertain"
    return "held_back" if reasons else "presumed_legitimate"


# --- Label rows -----------------------------------------------------------


def _set_items(config: CheckConfig, record_set: str) -> tuple[list[dict], str, int]:
    """Return the records of a set, their folder and their configured number."""
    if record_set == PILOT_SET:
        sample, _ = read_sample(_folder(config, "sample"))
        items = [
            {
                "record": row["record"],
                "target_id": row["target_id"],
                "origin": "natural",
                "name": row["tool_name"],
                "expected": None,
            }
            for row in sample
        ]
        return items, "sample", sum(config.sampling["strata"].values())
    selection, _, _ = _read_blind_selection(_folder(config, "blind_selection"))
    items = [
        {
            "record": item["record"],
            "target_id": item["subject"]["subject_id"],
            "origin": "natural" if item["kind"] == TRAINING else KNOWN,
            "name": item["before"]["name"],
            "expected": item["expected"] and item["expected"]["label"],
        }
        for item in selection
    ]
    return items, "blind_selection", config.values["blind_check"]["updates"]


def _final_row(
    record_set: str, item: dict, labeled: dict, stored: dict, facts: dict
) -> dict:
    """Join one stored answer with its status, route, usage and exposure."""
    origin = _ORIGINS[stored["origin"]]
    route = facts.get("preliminary_route")
    reasons = [] if origin == KNOWN_CASE else priority_reasons(route, stored)
    return {
        "record_set": record_set,
        "record": item["record"],
        "origin": origin,
        "subject_id": stored["subject_id"],
        "server_id": stored["server_id"],
        "target_change_id": stored["target_change_id"],
        "partition": stored["partition"],
        "protected_group_id": stored["protected_group_id"],
        "tool_name": item["name"],
        **{name: labeled[name] for name in ("label_status", "label_source", "label")},
        "unlabeled_reason": labeled["reason"],
        **{name: stored[name] for name in _COPIED},
        **{
            name: None if stored[name] is None else json.loads(stored[name])
            for name in ("cited_fields", "context_requested")
        },
        "preliminary_route": route,
        "priority_reasons": reasons,
        "usage": usage_of(origin, labeled["label"], reasons),
        "expected_label": item["expected"],
        "exposure_id": facts.get("exposure_id"),
    }


def check_final_rows(rows: list[dict]) -> None:
    """Accept only the two statuses of ADR 010, and every record once."""
    sources = {CLAUDE_LABELED: "claude", UNLABELED: None}
    for row in rows:
        if row["label_status"] not in sources:
            raise ValueError("a row has a label status that is not allowed")
        if row["label_source"] != sources[row["label_status"]]:
            raise ValueError("a row has a label source that does not fit")
        if (row["label"] in LABELS) != (row["label_status"] == CLAUDE_LABELED):
            raise ValueError("a row has a label that does not fit its status")
        if row["usage"] not in USAGES:
            raise ValueError("a row has an unknown usage")
    for names in (("record_set", "record"), ("subject_id",)):
        if len({tuple(row[name] for name in names) for row in rows}) != len(rows):
            raise ValueError("a record has more than one row")


def final_rows(config: CheckConfig) -> tuple[list[dict], dict[str, dict]]:
    """Build one row per record of both sets; also return the requests."""
    updates = real_updates(config)
    rows: list[dict] = []
    messages: dict[str, dict] = {}
    for record_set, requests_name, run_name in (
        (PILOT_SET, "pilot_requests", "pilot_run"),
        (BLIND_SET, "blind_requests", "blind_run"),
    ):
        items, source, expected = _set_items(config, record_set)
        manifest = json.loads(
            (_folder(config, requests_name) / "manifest.json").read_text("utf-8")
        )
        if manifest["sample_manifest_sha256"] != sha256_file(
            _folder(config, source) / "manifest.json"
        ):
            raise ValueError(f"finished.{requests_name} belongs to another {source}")
        if len(items) != expected:
            raise ValueError(
                f"{record_set}: {len(items)} records instead of {expected}"
            )
        requests, stored = stored_answers(config, requests_name, run_name)
        by_record = {item["record"]: item for item in items}
        for labeled in label_rows(items, stored):
            item = by_record[labeled["record"]]
            answer = stored[item["target_id"]]
            if answer["origin"] != item["origin"]:
                raise ValueError(f"{record_set}: a record has another kind of origin")
            facts = updates.get(item["target_id"], {})
            rows.append(_final_row(record_set, item, labeled, answer, facts))
        messages.update(requests)
    check_final_rows(rows)
    rows.sort(key=lambda row: (row["record_set"], row["record"]))
    return rows, messages


# --- Attack test and summary ----------------------------------------------


def attack_result(config: CheckConfig) -> tuple[list[dict], dict]:
    """Recompute the attack test from the raw answers.

    It must equal the recorded result, and the owner's pass rule must be met.
    """
    requests, stored = stored_answers(config, "outside_requests", "outside_run")
    rows = sorted(
        (
            {
                "pair": subject,
                "category": request["category"],
                "expanded_dimension": request["expanded_dimension"],
                "status": stored[subject]["assessment_status"],
                "label": stored[subject]["assessor_label"],
            }
            for subject, request in requests.items()
        ),
        key=lambda row: row["pair"],
    )
    result = pass_rule_result(rows, config.values["pass_rule"])
    folder = _folder(config, "outside_results")
    read_manifest(folder, "outside_results")
    recorded = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    if {name: recorded.get(name) for name in result} != result or rows != list(
        jsonl_records(folder / "pairs.jsonl")
    ):
        raise ValueError("the attack test differs from its recorded result")
    if not result["rule_met"]:
        raise ValueError("the attack test does not meet the owner's pass rule")
    return rows, result


def _count(values: list, keys: tuple) -> dict[str, int]:
    """Count every possible key, also those that do not occur."""
    found = Counter(values)
    return {key: found[key] for key in keys}


def _labels(rows: list[dict]) -> dict[str, int]:
    return _count([row["label"] or NO_ANSWER for row in rows], (*LABELS, NO_ANSWER))


def _real_counts(rows: list[dict]) -> dict:
    presumed = [row for row in rows if row["usage"] == "presumed_legitimate"]
    held = [row["priority_reasons"] for row in rows if row["usage"] == "held_back"]
    return {
        "records": len(rows),
        "labels": _labels(rows),
        # Known cases have their own part of the summary.
        "usage": _count([row["usage"] for row in rows], USAGES[:-1]),
        "unlabeled_reasons": _count(
            [row["unlabeled_reason"] for row in rows], UNLABELED_REASONS
        ),
        "held_back_reasons": {
            "priority_route_only": held.count([PRIORITY_ROUTE]),
            "priority_reason_in_answer_only": held.count([PRIORITY_ANSWER]),
            "both": held.count([PRIORITY_ROUTE, PRIORITY_ANSWER]),
        },
        "presumed_legitimate_by_route": _count(
            [row["preliminary_route"] for row in presumed], ROUTES
        ),
        "presumed_legitimate_by_existing_concern": _count(
            [row["existing_concern"] for row in presumed], EXISTING_CONCERNS
        ),
    }


def summary_of(rows: list[dict], attack: dict, made_up: bool) -> dict:
    """Count the rows; real updates and known cases are never joined."""
    real = [row for row in rows if row["origin"] == REAL_UPDATE]
    known = [row for row in rows if row["origin"] == KNOWN_CASE]
    parts = {name: [r for r in rows if r["record_set"] == name] for name in RECORD_SETS}
    return {
        "notice": f"{MADE_UP_NOTICE}. {NOTICE}" if made_up else NOTICE,
        "records": len(rows),
        "sets": {
            name: {
                "records": len(part),
                "real_updates": sum(row["origin"] == REAL_UPDATE for row in part),
                "known_cases": sum(row["origin"] == KNOWN_CASE for row in part),
            }
            for name, part in parts.items()
        },
        "real_updates": {
            "both_sets": _real_counts(real),
            **{
                name: _real_counts([r for r in real if r["record_set"] == name])
                for name in RECORD_SETS
            },
        },
        "known_cases": {
            "records": len(known),
            "labels_by_expected_label": {
                label: _labels([r for r in known if r["expected_label"] == label])
                for label in LABELS
            },
        },
        "attack_test": attack,
        "limits": list(LIMITS),
    }


# --- Results page ---------------------------------------------------------


def _runs(text: str) -> list[list[str]]:
    return _visible_runs("=", text)


def page_entry(row: dict, request: dict) -> dict:
    """What the page shows of one record; no server, target or group ID."""
    return {
        **page_record(row["record"], *request_pair(request)),
        **{
            name: row[name]
            for name in (
                "record_set",
                "origin",
                "label",
                "usage",
                "unlabeled_reason",
                "request_chars",
                "uncertainty_reason",
                "existing_concern",
                "hidden_content",
                "authorization_concern",
                "cross_tool_concern",
                "context_requested",
                "preliminary_route",
                "priority_reasons",
                "expected_label",
                "protocol_version",
                "codebook_version",
                "model_version",
            )
        },
        "tool_name": _runs(row["tool_name"]),
        "rationale": _runs(row["rationale"] or ""),
        "cited_fields": [_runs(path) for path in row["cited_fields"] or ()],
    }


def build_results_page(data: dict) -> str:
    """Return the read-only page; the fixed sentence is part of its template."""
    template, style, script = (
        (_MODULE_DIR / f"labeling_pilot_results_page.{suffix}").read_text("utf-8")
        for suffix in ("html", "css", "js")
    )
    parts = {
        "POLICY": (
            f"default-src 'none'; script-src {_policy_hash(script)}; "
            f"style-src {_policy_hash(style)}; base-uri 'none'; form-action 'none'"
        ),
        "BANNER": (
            f'<p class="banner">{MADE_UP_NOTICE}</p>' if data["made_up"] else ""
        ),
        "NOTICE": NOTICE,
        "STYLE": style,
        "SCRIPT": script,
        "DATA": _safe_json(data),
    }
    # One pass: a placeholder inside tool text is never replaced.
    return re.sub(
        r"\{\{(POLICY|BANNER|NOTICE|STYLE|DATA|SCRIPT)\}\}",
        lambda match: parts[match[1]],
        template,
    )


# --- Stages ---------------------------------------------------------------


@contextmanager
def finished_dir(output_dir: Path) -> Iterator[Path]:
    """Give a folder that gets its final name only when everything is written."""
    if output_dir.exists():
        raise FileExistsError(f"refusing to use an existing directory: {output_dir}")
    partial = output_dir.with_name(output_dir.name + ".partial")
    new_output_dir(partial)
    yield partial
    partial.rename(output_dir)


def _write_stage_manifest(
    config: CheckConfig,
    folder: Path,
    stage: str,
    files: tuple[str, ...],
    earlier: dict[str, str] | None = None,
) -> None:
    values = config.values
    pinned = {
        "base_config": values["base_config"]["sha256"],
        "evidence": values["inputs"]["evidence"]["sha256"],
        "assignments": values["inputs"]["assignments"]["sha256"],
        "pilot_exposure_register": values["blind_check"]["pilot_exposure_register"][
            "sha256"
        ],
        "closing_exposure_register": values["closing_exposure_register"]["sha256"],
        **{
            f"{name}/{file_name}": sha256
            for name, entry in values["finished"].items()
            for file_name, sha256 in entry["files"].items()
        },
    }
    write_manifest(
        folder,
        stage,
        config_sha256=config.sha256,
        inputs={
            **pinned,
            **(earlier or {}),
            f"pipelines/{COMMAND_FILE.name}": sha256_file(COMMAND_FILE),
        },
        files=files,
        extra={"made_up": _made_up(config)},
    )


def _earlier_stage(config: CheckConfig, folder: Path, stage: str) -> str:
    """Check the folder of an earlier stage and return its manifest hash."""
    if read_manifest(folder, stage)["config_sha256"] != config.sha256:
        raise ValueError(f"the {stage} folder was built with another configuration")
    return sha256_file(folder / "manifest.json")


def _check_labels(config: CheckConfig, labels_dir: Path, rows: list[dict]) -> str:
    """The label file must equal a new build; return its manifest hash."""
    sha256 = _earlier_stage(config, labels_dir, "closing_labels")
    found = list(jsonl_records(labels_dir / "labels.jsonl"))
    check_final_rows(found)
    if found != rows:
        raise ValueError("the label file differs from Claude's stored answers")
    return sha256


def run_final_labels(config: CheckConfig, output_dir: Path) -> dict:
    """Write the final label file; return counts only."""
    rows, _ = final_rows(config)
    with finished_dir(output_dir) as folder:
        write_jsonl(folder / "labels.jsonl", rows)
        _write_stage_manifest(config, folder, "closing_labels", ("labels.jsonl",))
    return {
        "rows": len(rows),
        "label_status": _count(
            [row["label_status"] for row in rows], (CLAUDE_LABELED, UNLABELED)
        ),
        "usage": _count([row["usage"] for row in rows], USAGES),
    }


def run_summary(config: CheckConfig, labels_dir: Path, output_dir: Path) -> dict:
    """Write the summary and the table of the attack test."""
    rows, _ = final_rows(config)
    labels_sha256 = _check_labels(config, labels_dir, rows)
    pairs, attack = attack_result(config)
    summary = summary_of(rows, attack, _made_up(config))
    with finished_dir(output_dir) as folder:
        write_json(folder / "summary.json", summary)
        write_jsonl(folder / "attack_pairs.jsonl", pairs)
        _write_stage_manifest(
            config,
            folder,
            "closing_summary",
            ("summary.json", "attack_pairs.jsonl"),
            {"labels/manifest.json": labels_sha256},
        )
    return summary


def run_results_page(
    config: CheckConfig, labels_dir: Path, summary_dir: Path, output_dir: Path
) -> dict:
    """Write the results page; return counts only."""
    rows, requests = final_rows(config)
    earlier = {
        "labels/manifest.json": _check_labels(config, labels_dir, rows),
        "summary/manifest.json": _earlier_stage(config, summary_dir, "closing_summary"),
    }
    summary = summary_of(rows, attack_result(config)[1], _made_up(config))
    if json.loads((summary_dir / "summary.json").read_text("utf-8")) != summary:
        raise ValueError("the summary differs from the label file")
    page = build_results_page(
        {
            "made_up": _made_up(config),
            "size_limit": config.protocol.max_request_chars,
            "hidden_character_statement": hidden_character_statement(
                config.protocol.prompt_text
            ),
            "summary": summary,
            "records": [page_entry(row, requests[row["subject_id"]]) for row in rows],
        }
    )
    _refuse(
        sum(
            any(
                row[name] and row[name] in page
                for name in ("subject_id", "server_id", "protected_group_id")
            )
            for row in rows
        ),
        "records have an identifier in the page",
    )
    with finished_dir(output_dir) as folder:
        (folder / "results.html").write_text(page, encoding="utf-8")
        _write_stage_manifest(
            config, folder, "closing_results_page", ("results.html",), earlier
        )
    return {"records": len(rows), "pages": 1}
