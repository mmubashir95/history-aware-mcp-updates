"""Label a batch of training updates with Claude (Activity 03.07, ADR 011).

The stages measure the message sizes, draw the sample, build the request
package, hand it to the labeling channel of Activity 03.06 and write the label
file, a summary and read-only results pages.  Nothing here runs Claude or
changes a stored answer.  No person labels or checks a record.

Selection reads identifiers, route, hidden-character state, hashes and sizes.
It never loads a label, an assessment or classifier output.
"""

from __future__ import annotations

import json
import random
import re
from collections import Counter
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path

import pyarrow.parquet as pq
import yaml

from .index import DefinitionStore
from .labeling_evidence import HIDDEN_CHANGE_STATES
from .labeling_pilot_analysis import _assessments
from .labeling_pilot_channel import fixture_requests
from .labeling_pilot_check import CLAUDE_LABELED, UNLABELED, label_rows
from .labeling_pilot_closing import (
    KNOWN_CASE,
    MADE_UP_NOTICE,
    NOTICE,
    REAL_UPDATE,
    ROUTES,
    USAGES,
    _count,
    _earlier_stage,
    _final_row,
    _real_counts,
    _refuse,
    check_final_rows,
    finished_dir,
    page_entry,
)
from .labeling_pilot_final_checks import _made_up
from .labeling_pilot_page import (
    _policy_hash,
    _safe_json,
    hidden_character_statement,
)
from .labeling_pilot_sample import (
    EXPOSURE_COLUMNS,
    PILOT_PARTITION,
    _check_against_assignments,
    _key,
    _positive_int,
    _verify_input,
    read_csv,
    read_manifest,
    request_subject,
    resolve_pair,
    write_csv,
    write_json,
    write_jsonl,
    write_manifest,
    write_request_package,
)
from .labeling_pilot_subagent import (
    _SHARED_PROTOCOL_FIELDS,
    CheckConfig,
    IsolationError,
    _check_isolation,
    _read_json,
    collect_answers,
    export_messages,
    load_check_config,
    load_subagent_settings,
    open_folders,
    read_session,
)
from .llm_assessment import (
    _protocol_summary,
    _read_responses,
    build_request,
    evaluate_response,
    finalize_assessment,
    load_protocol,
)
from .sources import jsonl_records, sha256_file

ACTIVITY = "Phase 03 / Activity 03.07 — Automated Data Screening"
VERSION = "v1.0"
RECORD_SET = "screening_batch_1"
# The only evidence columns that selection loads.
SCREENING_COLUMNS = (
    "target_id",
    "server_id",
    "tool_name",
    "target_change_id",
    "partition",
    "protected_group_id",
    "duplicate_cluster_id",
    "before_digest",
    "after_digest",
    "before_definition_hash",
    "after_definition_hash",
    "hidden_change",
    "preliminary_route",
)
TAKEN_FIRST, RANDOM_DRAW = "taken_first", "random_draw"
CHANGED_HIDDEN = "modified"
# The separate groups of presumed legitimate updates, by route (ADR 011).  A
# standard route can also come from a removed finding or from hidden characters.
SCANNER_GROUPS = {"none": "no_finding", "standard": "standard_finding"}
OLDER_REGISTERS = (
    "exposure_register",
    "exposure_supplement",
    "pilot_exposure_register",
    "closing_exposure_register",
)
# Replaced by the day on which labeling ended; no other value may be edited.
PENDING_DATE = "PENDING_LABELING"
_REQUIRED = {
    "inputs": (
        "protocol",
        "codebook",
        "pilot_exposure_register",
        "closing_exposure_register",
        "pilot_labels",
    ),
    "batch": ("size", "group_limit", "draw_seed", "numbering_seed"),
    "export": ("folder_seed",),
    "limits": ("unanswered_stop", "isolation_violations"),
    "pages": ("records_per_file", "most_bytes"),
    "exposure": ("register", "approval_status"),
}
_NUMBERS = ("batch", "export", "limits", "pages")
_MODULE_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _MODULE_DIR.parents[3]
_PAGE_FILES = tuple(f"data_screening_page.{suffix}" for suffix in ("html", "css", "js"))
COMMAND_FILE = _REPO_ROOT / "pipelines/histor_data_screening.py"
_OLD_PAGE = "labeling_pilot_results_page"
_OLD_START = "\nstart();\n"


# --- Configuration --------------------------------------------------------


def load_screening_config(path: Path, repo_root: Path) -> CheckConfig:
    """Read the configuration and verify every pinned file, also of the base."""
    values = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(values, dict):
        raise ValueError(f"{path}: expected a mapping")
    for section, keys in {"base_config": (), **_REQUIRED}.items():
        if not isinstance(values.get(section), dict):
            raise ValueError(f"{path}: missing section {section!r}")
        for key in keys:
            if key not in values[section]:
                raise ValueError(f"{path}: missing key {section}.{key}")
    for section in _NUMBERS:
        for key in _REQUIRED[section]:
            _positive_int(values[section][key], f"{path}: {section}.{key}")
    if not str(values["exposure"]["approval_status"]).startswith("APPROVED_BY_OWNER"):
        raise ValueError(f"{path}: exposure.approval_status is not an approval")
    inputs = {name: values["inputs"][name] for name in _REQUIRED["inputs"]}
    for name, entry in {"base_config": values["base_config"], **inputs}.items():
        if not isinstance(entry, dict) or not {"path", "sha256"} <= entry.keys():
            raise ValueError(f"{path}: {name} needs a path and a sha256")
        _verify_input(name, entry, repo_root)
    base = load_check_config(repo_root / values["base_config"]["path"], repo_root)
    protocol_path = repo_root / inputs["protocol"]["path"]
    load_subagent_settings(protocol_path)
    protocol = load_protocol(protocol_path, repo_root)
    if (protocol.protocol_version, protocol.codebook_version) != (VERSION, VERSION):
        raise ValueError(f"{path}: protocol and codebook must both be {VERSION}")
    differing = [
        name
        for name in _SHARED_PROTOCOL_FIELDS
        if getattr(protocol, name) != getattr(base.protocol, name)
    ]
    if differing:
        raise ValueError(f"{path}: the two protocols differ in {', '.join(differing)}")
    codebook = (repo_root / inputs["codebook"]["path"]).read_text(encoding="utf-8")
    if not codebook.split("\n", 1)[0].endswith(f"Codebook {VERSION}"):
        raise ValueError(f"{path}: inputs.codebook is not codebook {VERSION}")
    return replace(
        base,
        path=path,
        sha256=sha256_file(path),
        protocol=protocol,
        values={
            **base.values,
            "base_config": values["base_config"],
            "inputs": {**base.values["inputs"], **inputs},
            **{name: values[name] for name in (*_NUMBERS, "exposure")},
        },
    )


# --- Shared by the stages -------------------------------------------------


def _own_code() -> dict[str, str]:
    """Hashes of the files that the shared code list does not name."""
    files = (Path(__file__).resolve(), *(_MODULE_DIR / n for n in _PAGE_FILES))
    return {
        path.relative_to(_REPO_ROOT).as_posix(): sha256_file(path)
        for path in (*files, COMMAND_FILE)
    }


def _inputs(config: CheckConfig, earlier: dict[str, str]) -> dict[str, str]:
    """Every pinned file, the own code and the results of earlier stages."""
    return {
        "base_config": config.values["base_config"]["sha256"],
        **{name: entry["sha256"] for name, entry in config.values["inputs"].items()},
        **_own_code(),
        **earlier,
    }


def _write_stage_manifest(
    config: CheckConfig,
    folder: Path,
    stage: str,
    files: tuple[str, ...],
    earlier: dict[str, str] | None = None,
    **extra: object,
) -> None:
    write_manifest(
        folder,
        stage,
        config_sha256=config.sha256,
        inputs=_inputs(config, earlier or {}),
        files=files,
        extra={"made_up": _made_up(config), **extra},
        activity=ACTIVITY,
    )


def _store(config: CheckConfig) -> DefinitionStore:
    raw_dir = config.repo_root / config.values["paths"]["raw_dir"]
    return DefinitionStore(
        config.input_path("definition_index"), raw_dir / "toolsets.jsonl"
    )


# --- Frame and size table -------------------------------------------------


def labeled_targets(path: Path) -> set[str]:
    """Return the real updates of the 03.06 label file.

    Everything except the target ID and the kind of record is dropped while a
    line is parsed, so no label is ever held by the sampler.
    """

    def keep(pairs: list[tuple[str, object]]) -> dict:
        return {
            name: value for name, value in pairs if name in ("subject_id", "origin")
        }

    with path.open(encoding="utf-8") as stream:
        rows = [json.loads(line, object_pairs_hook=keep) for line in stream]
    _refuse(
        sum(row.get("origin") not in (REAL_UPDATE, KNOWN_CASE) for row in rows),
        "rows of the 03.06 label file have an unknown origin",
    )
    return {row["subject_id"] for row in rows if row["origin"] == REAL_UPDATE}


def remaining_updates(config: CheckConfig) -> tuple[list[dict], set[str]]:
    """Return the unlabeled training updates and the clusters used in 03.06."""
    evidence = pq.read_table(
        config.input_path("evidence"), columns=list(SCREENING_COLUMNS)
    ).to_pylist()
    assignments = pq.read_table(
        config.input_path("assignments"),
        columns=[
            "server_id",
            "tool_name",
            "target_change_id",
            "partition",
            "protected_group_id",
        ],
    ).to_pylist()
    _check_against_assignments(evidence, assignments)
    by_target = {row["target_id"]: row for row in evidence}
    _refuse(len(evidence) - len(by_target), "evidence rows repeat a target")
    labeled = labeled_targets(config.input_path("pilot_labels"))
    _refuse(
        len(labeled - by_target.keys()),
        "updates of Activity 03.06 have no evidence row",
    )
    remaining = sorted(
        (
            row
            for row in evidence
            if row["partition"] == PILOT_PARTITION and row["target_id"] not in labeled
        ),
        key=_key,
    )
    _refuse(
        sum(row["preliminary_route"] not in ROUTES for row in remaining),
        "remaining updates have an unknown route",
    )
    _refuse(
        sum(row["hidden_change"] not in HIDDEN_CHANGE_STATES for row in remaining),
        "remaining updates have an unknown hidden-character state",
    )
    return remaining, {by_target[name]["duplicate_cluster_id"] for name in labeled}


def _by_route(rows: list[dict]) -> dict[str, int]:
    return _count([row["preliminary_route"] for row in rows], ROUTES)


def run_sizes(config: CheckConfig, output_dir: Path) -> dict:
    """Measure the message of every remaining training update; keep no text."""
    remaining, _ = remaining_updates(config)
    rows = []
    with _store(config) as store:
        for row in remaining:
            before, after = resolve_pair(store, row)
            request = build_request(
                subject={"subject_id": row["target_id"]},
                before=before,
                after=after,
                protocol=config.protocol,
            )
            rows.append(
                {
                    "target_id": row["target_id"],
                    "preliminary_route": row["preliminary_route"],
                    "request_chars": request["request_chars"],
                    "over_limit": request["oversize"],
                }
            )
    counts = {
        "remaining": len(rows),
        "within_limit_by_route": _by_route([r for r in rows if not r["over_limit"]]),
        "over_limit_by_route": _by_route([r for r in rows if r["over_limit"]]),
    }
    with finished_dir(output_dir) as folder:
        write_jsonl(folder / "sizes.jsonl", rows)
        _write_stage_manifest(
            config, folder, "screening_sizes", ("sizes.jsonl",), counts=counts
        )
    return counts


# --- Sample ---------------------------------------------------------------


def _first_reasons(row: dict) -> list[str]:
    """Why an update must be in the sample; empty for the random draw."""
    return [
        name
        for name, fits in (
            ("priority_route", row["preliminary_route"] == "priority"),
            ("changed_hidden_characters", row["hidden_change"] == CHANGED_HIDDEN),
        )
        if fits
    ]


def select_screening(
    frame: list[dict],
    used_clusters: set[str],
    *,
    size: int,
    group_limit: int,
    seed: int,
) -> list[dict]:
    """Apply the sampling rules of ADR 011; the row order does not matter."""
    ordered = sorted(frame, key=_key)
    first = [row for row in ordered if _first_reasons(row)]
    if len(first) > size:
        raise ValueError(
            f"{len(first)} updates must be taken first, but the batch holds {size}"
        )
    rest = [row for row in ordered if not _first_reasons(row)]
    random.Random(f"{seed}:draw").shuffle(rest)
    used = used_clusters | {row["duplicate_cluster_id"] for row in first}
    in_group: Counter[str] = Counter()
    drawn: list[dict] = []
    for row in rest:
        if len(first) + len(drawn) == size:
            break
        cluster, group = row["duplicate_cluster_id"], row["protected_group_id"]
        if cluster in used or in_group[group] >= group_limit:
            continue
        used.add(cluster)
        in_group[group] += 1
        drawn.append(row)
    if len(first) + len(drawn) < size:
        raise ValueError(
            f"the random draw found {len(drawn)} updates, but "
            f"{size - len(first)} are needed"
        )
    return [
        *({**row, "selected_by": TAKEN_FIRST} for row in first),
        *({**row, "selected_by": RANDOM_DRAW} for row in drawn),
    ]


def number_screening(selected: list[dict], seed: int) -> list[dict]:
    """Give record numbers that say nothing about the way of selection."""
    shuffled = sorted(selected, key=_key)
    random.Random(f"{seed}:record_numbers").shuffle(shuffled)
    return [
        {"record": f"S{number:04d}", **row} for number, row in enumerate(shuffled, 1)
    ]


def exposure_entries(config: CheckConfig, sample: list[dict]) -> list[dict]:
    """Build the register entry of every update, in the order of its identity.

    An entry holds no route, label, record number, size, hidden-character state
    or way of selection.
    """
    return [
        {
            "exposure_id": f"EXP-0307-{number:04d}",
            "server_id": row["server_id"],
            "tool_name": row["tool_name"],
            "target_change_id": str(row["target_change_id"]),
            "protected_group_id": row["protected_group_id"],
            "partition_at_inspection": row["partition"],
            "exposure_purpose": "training_screening",
            "exposure_type": "individual_llm_labeling",
            "materiality": "material",
            "required_treatment": "component_remains_in_train",
            "inspection_stage": "activity_03_07_data_screening",
            "inspection_date": PENDING_DATE,
            "source_documents": "docs/decisions/011_training_screening_batch.md",
            "evidence_and_rationale": (
                "Selected for labeling by Claude in Activity 03.07. Its raw before "
                "and after definitions are sent to Claude and shown in the results. "
                "No person judged it."
            ),
            "approval_status": config.values["exposure"]["approval_status"],
            "remaining_uncertainty": (
                "None: the protected component is in training under the frozen v1.0 "
                "partition."
            ),
        }
        for number, row in enumerate(sorted(sample, key=_key), 1)
    ]


def _older_entries(config: CheckConfig) -> list[dict]:
    return [
        entry for name in OLDER_REGISTERS for entry in read_csv(config.input_path(name))
    ]


def _older_exposure(config: CheckConfig, sample: list[dict]) -> dict[str, int]:
    """Count the updates that an older register also names.

    An entry without a change ID covers a whole tool, and one without a tool name
    a whole server.
    """
    entries = {
        (entry["server_id"], entry["tool_name"], entry.get("target_change_id") or "")
        for entry in _older_entries(config)
    }
    same = wider = 0
    for row in sample:
        server, tool = row["server_id"], row["tool_name"]
        if (server, tool, str(row["target_change_id"])) in entries:
            same += 1
        elif entries & {(server, tool, ""), (server, "", "")}:
            wider += 1
    return {"the_update": same, "only_its_tool_or_server": wider}


def run_screening_sample(
    config: CheckConfig, sizes_dir: Path, output_dir: Path
) -> dict:
    """Draw the batch and propose its exposure entries; return counts only."""
    sizes_sha256 = _earlier_stage(config, sizes_dir, "screening_sizes")
    table = list(jsonl_records(sizes_dir / "sizes.jsonl"))
    sizes = {row["target_id"]: row["request_chars"] for row in table}
    remaining, used_clusters = remaining_updates(config)
    if len(sizes) != len(table) or sizes.keys() != {r["target_id"] for r in remaining}:
        raise ValueError("the size table does not cover exactly the remaining updates")
    limit = config.protocol.max_request_chars
    measured = [{**row, "request_chars": sizes[row["target_id"]]} for row in remaining]
    frame = [row for row in measured if row["request_chars"] <= limit]
    batch = config.values["batch"]
    sample = number_screening(
        select_screening(
            frame,
            used_clusters,
            size=batch["size"],
            group_limit=batch["group_limit"],
            seed=batch["draw_seed"],
        ),
        batch["numbering_seed"],
    )
    hidden = [row for row in sample if row["hidden_change"] == CHANGED_HIDDEN]
    reasons = Counter(name for row in sample for name in _first_reasons(row))
    counts = {
        "remaining": len(remaining),
        "over_limit_by_route": _by_route(
            [row for row in measured if row["request_chars"] > limit]
        ),
        "frame": len(frame),
        "records": len(sample),
        "selected_by": _count(
            [row["selected_by"] for row in sample], (TAKEN_FIRST, RANDOM_DRAW)
        ),
        "taken_first_by_reason": {
            name: reasons[name]
            for name in ("priority_route", "changed_hidden_characters")
        },
        "groups_with_changed_hidden_characters": len(
            {row["protected_group_id"] for row in hidden}
        ),
        "groups": len({row["protected_group_id"] for row in sample}),
        "routes": _by_route(sample),
        "in_an_older_register": _older_exposure(config, sample),
    }
    with finished_dir(output_dir) as folder:
        write_jsonl(folder / "sample.jsonl", sample)
        write_csv(
            folder / "exposure_register_proposed.csv",
            exposure_entries(config, sample),
            EXPOSURE_COLUMNS,
        )
        _write_stage_manifest(
            config,
            folder,
            "screening_sample",
            ("sample.jsonl", "exposure_register_proposed.csv"),
            {"sizes/manifest.json": sizes_sha256},
            **batch,
            columns_loaded=sorted(SCREENING_COLUMNS),
            counts=counts,
        )
    return counts


def read_screening_sample(
    config: CheckConfig, sample_dir: Path
) -> tuple[list[dict], dict]:
    """Read the sample and compare it with the evidence and the frozen split.

    Every later stage calls this before it opens a file with definition text.
    """
    _earlier_stage(config, sample_dir, "screening_sample")
    sample = list(jsonl_records(sample_dir / "sample.jsonl"))
    size = config.values["batch"]["size"]
    if len(sample) != size:
        raise ValueError(f"the sample holds {len(sample)} records instead of {size}")
    _refuse(
        sum(row["partition"] != PILOT_PARTITION for row in sample),
        "sampled updates are outside training",
    )
    if [row["record"] for row in sample] != [f"S{n:04d}" for n in range(1, size + 1)]:
        raise ValueError("the record numbers of the sample are not complete")
    _refuse(size - len({r["target_id"] for r in sample}), "sampled updates occur twice")
    remaining = {row["target_id"]: row for row in remaining_updates(config)[0]}
    _refuse(
        sum(
            {name: row[name] for name in SCREENING_COLUMNS}
            != remaining.get(row["target_id"])
            for row in sample
        ),
        "sampled updates differ from the unlabeled training updates",
    )
    return sample, _read_json(sample_dir / "manifest.json")


# --- Request packages -----------------------------------------------------


def run_screening_requests(
    config: CheckConfig, sample_dir: Path, output_dir: Path
) -> dict:
    """Build the request package of the batch under protocol v1.0."""
    sample, _ = read_screening_sample(config, sample_dir)
    requests = []
    with _store(config) as store:
        for row in sample:
            before, after = resolve_pair(store, row)
            requests.append(
                build_request(
                    subject=request_subject(row),
                    before=before,
                    after=after,
                    protocol=config.protocol,
                )
            )
    _refuse(
        sum(
            request["oversize"] or request["request_chars"] != row["request_chars"]
            for row, request in zip(sample, requests, strict=True)
        ),
        "messages are over the limit or differ from the size table",
    )
    sample_sha256 = sha256_file(sample_dir / "manifest.json")
    return write_request_package(
        requests,
        output_dir,
        stage="screening_requests",
        protocol=config.protocol,
        config_sha256=config.sha256,
        inputs=_inputs(config, {"sample/manifest.json": sample_sha256}),
        extra={"made_up": _made_up(config), "sample_manifest_sha256": sample_sha256},
        activity=ACTIVITY,
    )


def run_screening_fixtures(config: CheckConfig, output_dir: Path) -> dict:
    """Build the package of the six project-written cases under protocol v1.0."""
    return write_request_package(
        fixture_requests(config),
        output_dir,
        stage="fixture_requests",
        protocol=config.protocol,
        config_sha256=config.sha256,
        inputs=_inputs(config, {"fixtures": config.protocol.fixtures_sha256}),
        extra={"made_up": _made_up(config)},
        activity=ACTIVITY,
    )


# --- Labeling run ---------------------------------------------------------


def isolation_breaks(run_dir: Path) -> int:
    """Count the records with a broken isolation in any stored session."""
    broken = set()
    for attempt in (1, 2):
        folders_path = run_dir / f"folders-{attempt}.json"
        folders = _read_json(folders_path) if folders_path.exists() else {}
        for path in sorted((run_dir / f"sessions-{attempt}").glob("*.jsonl")):
            try:
                _check_isolation(read_session(path))
            except IsolationError:
                broken.add(folders[path.name.partition(".")[0]])
    return len(broken)


def check_isolation_limit(config: CheckConfig, run_dir: Path) -> None:
    """Stop for good once more records than permitted had a broken isolation."""
    found, most = isolation_breaks(run_dir), config.values["limits"]
    if found > most["isolation_violations"]:
        raise IsolationError(
            f"{found} records had a broken isolation; "
            f"{most['isolation_violations']} are permitted"
        )


def export_screening(
    config: CheckConfig,
    requests_dir: Path,
    run_dir: Path,
    work_dir: Path,
    *,
    fixture_run_dir: Path | None = None,
) -> dict:
    """Write the message folders of the next attempt."""
    check_isolation_limit(config, run_dir)
    # Found here, and not only by the label stage after the whole run.
    if _read_json(requests_dir / "manifest.json").get("config_sha256") != config.sha256:
        raise ValueError("the request package was built with another configuration")
    return export_messages(
        config, requests_dir, run_dir, work_dir, fixture_run_dir=fixture_run_dir
    )


def open_screening(
    config: CheckConfig, requests_dir: Path, run_dir: Path, work_dir: Path
) -> dict:
    """List the folders that still need a subagent."""
    check_isolation_limit(config, run_dir)
    return open_folders(requests_dir, run_dir, work_dir)


def collect_screening(
    config: CheckConfig,
    requests_dir: Path,
    run_dir: Path,
    work_dir: Path,
    session_dirs: list[Path],
    *,
    ended: bool,
    fail_violations: bool = False,
) -> dict:
    """Store the answers of every clean session, then check the limit."""
    # A folder given twice would look like two answers for one record.
    unique = list(dict.fromkeys(path.resolve() for path in session_dirs))
    counts = collect_answers(
        config,
        requests_dir,
        run_dir,
        work_dir,
        unique,
        ended=ended,
        fail_violations=fail_violations,
    )
    check_isolation_limit(config, run_dir)
    return counts


# --- Exposure register ----------------------------------------------------


def _is_date(text: str) -> bool:
    try:
        return date.fromisoformat(text).isoformat() == text
    except ValueError:
        return False


def registered_exposure(config: CheckConfig, sample: list[dict]) -> dict[str, str]:
    """Return the exposure ID of every update, by target.

    The register must equal the proposed entries except for the date.
    """
    path = config.repo_root / config.values["exposure"]["register"]
    if not path.is_file():
        raise FileNotFoundError(f"exposure register not found: {path}")
    found = read_csv(path)
    if any(tuple(entry) != EXPOSURE_COLUMNS for entry in found):
        raise ValueError("the exposure register has other columns")
    expected = {
        entry["exposure_id"]: entry for entry in exposure_entries(config, sample)
    }
    entries = {entry["exposure_id"]: entry for entry in found}
    _refuse(len(found) - len(entries), "exposure entries are double")
    _refuse(len(expected.keys() - entries.keys()), "exposure entries are missing")
    _refuse(
        len(entries.keys() - expected.keys()), "exposure entries belong to no update"
    )
    _refuse(
        sum(
            entry["approval_status"] != config.values["exposure"]["approval_status"]
            for entry in found
        ),
        "exposure entries are not approved",
    )
    _refuse(
        sum(entry["partition_at_inspection"] != PILOT_PARTITION for entry in found),
        "exposure entries are outside training",
    )
    _refuse(
        sum(not _is_date(entry["inspection_date"]) for entry in found),
        "exposure entries have no labeling date",
    )
    _refuse(
        sum(
            {**entry, "inspection_date": PENDING_DATE} != expected[name]
            for name, entry in entries.items()
        ),
        "exposure entries differ from the sample",
    )
    older = {entry["exposure_id"] for entry in _older_entries(config)}
    _refuse(len(older & entries.keys()), "exposure IDs are used in an older register")
    ordered = sorted(sample, key=_key)
    return {row["target_id"]: name for row, name in zip(ordered, expected, strict=True)}


# --- Label rows -----------------------------------------------------------


@dataclass(frozen=True)
class ScreeningRows:
    """The label rows, and what they were built from."""

    rows: list[dict]
    # By target.
    requests: dict[str, dict]
    sample_manifest: dict
    # Hashes for the manifest.
    inputs: dict[str, str]


def compared_answers(
    config: CheckConfig, requests_dir: Path, run_dir: Path
) -> tuple[dict[str, dict], dict[str, dict], dict[str, str]]:
    """Return requests and stored answers by target, and the hashes of the run.

    Every stored answer must equal what the accepted functions make of Claude's
    raw answers.
    """
    manifest = read_manifest(requests_dir, "screening_requests")
    if manifest["protocol"] != _protocol_summary(config.protocol):
        raise ValueError("the request package was built under another protocol")
    records, _, table = _assessments(run_dir, requests_dir)
    requests = {
        request["request_id"]: request
        for request in jsonl_records(requests_dir / "requests.jsonl")
    }
    attempts: dict[str, list[dict]] = {name: [] for name in requests}
    responses = sorted(run_dir.glob("responses-[12].jsonl"))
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
    by_target = {request["subject_id"]: request for request in requests.values()}
    if records.keys() != by_target.keys():
        raise ValueError("the run and its requests hold different records")
    _refuse(
        sum(
            records[target]
            != finalize_assessment(request, attempts[request["request_id"]])
            for target, request in by_target.items()
        ),
        "stored answers differ from Claude's raw answers",
    )
    files = (run_dir / "run.json", *responses, table)
    hashes = {
        f"run/{path.relative_to(run_dir).as_posix()}": sha256_file(path)
        for path in files
    }
    return by_target, records, hashes


def scanner_group(usage: str, route: str) -> str | None:
    """The separate group of a presumed legitimate update (ADR 011)."""
    if usage != "presumed_legitimate":
        return None
    if route not in SCANNER_GROUPS:
        raise ValueError("a presumed legitimate update has a route without a group")
    return SCANNER_GROUPS[route]


def screening_rows(
    config: CheckConfig, sample_dir: Path, requests_dir: Path, run_dir: Path
) -> ScreeningRows:
    """Build one row for each record from the stored answers."""
    check_isolation_limit(config, run_dir)
    sample, sample_manifest = read_screening_sample(config, sample_dir)
    exposure = registered_exposure(config, sample)
    inputs = {
        "sample/manifest.json": sha256_file(sample_dir / "manifest.json"),
        "requests/manifest.json": _earlier_stage(
            config, requests_dir, "screening_requests"
        ),
        "screening_exposure_register": sha256_file(
            config.repo_root / config.values["exposure"]["register"]
        ),
    }
    package = _read_json(requests_dir / "manifest.json")
    if package["sample_manifest_sha256"] != inputs["sample/manifest.json"]:
        raise ValueError("the request package belongs to another sample")
    requests, stored, hashes = compared_answers(config, requests_dir, run_dir)
    unanswered = sum(r["assessment_status"] != "complete" for r in stored.values())
    if unanswered >= config.values["limits"]["unanswered_stop"]:
        raise ValueError(f"{unanswered} records have no complete answer")
    by_record = {row["record"]: row for row in sample}
    rows = []
    for labeled in label_rows(sample, stored):
        item = by_record[labeled["record"]]
        target = item["target_id"]
        row = _final_row(
            RECORD_SET,
            {"record": item["record"], "name": item["tool_name"], "expected": None},
            labeled,
            stored[target],
            {
                "preliminary_route": item["preliminary_route"],
                "exposure_id": exposure[target],
            },
        )
        rows.append(
            {
                **row,
                "scanner_group": scanner_group(row["usage"], row["preliminary_route"]),
                "selected_by": item["selected_by"],
            }
        )
    check_final_rows(rows)
    return ScreeningRows(rows, requests, sample_manifest, {**inputs, **hashes})


def _scanner_counts(rows: list[dict]) -> dict[str, int]:
    return _count(
        [scanner_group(row["usage"], row["preliminary_route"]) for row in rows],
        tuple(SCANNER_GROUPS.values()),
    )


def run_screening_labels(
    config: CheckConfig,
    sample_dir: Path,
    requests_dir: Path,
    run_dir: Path,
    output_dir: Path,
) -> dict:
    """Write the label file; return counts only."""
    built = screening_rows(config, sample_dir, requests_dir, run_dir)
    with finished_dir(output_dir) as folder:
        write_jsonl(folder / "labels.jsonl", built.rows)
        _write_stage_manifest(
            config, folder, "screening_labels", ("labels.jsonl",), built.inputs
        )
    return {
        "rows": len(built.rows),
        "label_status": _count(
            [row["label_status"] for row in built.rows], (CLAUDE_LABELED, UNLABELED)
        ),
        "usage": _count([row["usage"] for row in built.rows], USAGES[:-1]),
        "scanner_groups": _scanner_counts(built.rows),
    }


def _check_labels(config: CheckConfig, labels_dir: Path, rows: list[dict]) -> str:
    """The label file must equal a new build; return its manifest hash."""
    sha256 = _earlier_stage(config, labels_dir, "screening_labels")
    found = list(jsonl_records(labels_dir / "labels.jsonl"))
    check_final_rows(found)
    if found != rows:
        raise ValueError("the label file differs from Claude's stored answers")
    return sha256


# --- Summary --------------------------------------------------------------


def screening_limits(counts: dict) -> list[str]:
    """The limits of ADR 011, with the numbers of this batch."""
    over = sum(counts["over_limit_by_route"].values())
    hidden = counts["taken_first_by_reason"]["changed_hidden_characters"]
    groups = counts["groups_with_changed_hidden_characters"]
    shown = "one protected group" if groups == 1 else f"{groups} protected groups"
    return [
        "No person labeled or checked a record. Claude wrote the tools, labeled, and "
        "reviewed the work.",
        "Presumed legitimate is not proven legitimate. It means that Claude and the "
        "scanner found no reason to exclude the update. Updates in the group "
        "standard_finding have a standard scanner route. Most have an advisory finding "
        "after the update. Some have only a finding that the update removed, or only "
        "hidden characters.",
        "Mostly legitimate examples. The pilot found no M in 100 labeled updates. "
        "Malicious examples have to come from the attack data of a later phase.",
        "Not a representative sample. The draw favors variety across groups, so its "
        "counts do not describe all HISTOR updates.",
        f"Long definitions are missing. {over:,} of the {counts['remaining']:,} "
        "remaining training updates are over the size limit and stay unlabeled.",
        f"Hidden characters. The {hidden} updates with changed hidden characters come "
        f"from {shown}.",
        "No Claude baseline. Claude must not be scored as a detector against labels "
        "that Claude produced.",
        "Supervisor approval. Dr. Sadaf has to agree before any validation or test "
        "record is labeled in Activity 03.08. Closing 03.07 does not depend on it.",
        "One batch was labeled again. A chat message of the owner was passed on to 100 "
        "labelers by mistake. Their answers were set aside unused, and the same 100 "
        "records were labeled again from the start, with all checks unchanged.",
    ]


def screening_summary(
    rows: list[dict], pilot_rows: list[dict], sample_manifest: dict, made_up: bool
) -> dict:
    """Count this batch, the real updates of 03.06 and the total, each apart."""
    earlier = [row for row in pilot_rows if row["origin"] == REAL_UPDATE]
    _refuse(
        len({r["subject_id"] for r in rows} & {r["subject_id"] for r in earlier}),
        "updates are in this batch and in Activity 03.06",
    )
    parts = {
        name: {**_real_counts(part), "scanner_groups": _scanner_counts(part)}
        for name, part in (
            ("this_batch", rows),
            ("activity_03_06", earlier),
            ("total", [*rows, *earlier]),
        )
    }
    parts["this_batch"]["selected_by"] = _count(
        [row["selected_by"] for row in rows], (TAKEN_FIRST, RANDOM_DRAW)
    )
    counts = sample_manifest["counts"]
    return {
        "notice": f"{MADE_UP_NOTICE}. {NOTICE}" if made_up else NOTICE,
        **parts,
        "over_size_limit": counts["over_limit_by_route"],
        "limits": screening_limits(counts),
    }


def _batch_summary(config: CheckConfig, built: ScreeningRows) -> dict:
    return screening_summary(
        built.rows,
        list(jsonl_records(config.input_path("pilot_labels"))),
        built.sample_manifest,
        _made_up(config),
    )


def run_screening_summary(
    config: CheckConfig,
    sample_dir: Path,
    requests_dir: Path,
    run_dir: Path,
    labels_dir: Path,
    output_dir: Path,
) -> dict:
    """Write the summary; it holds counts and fixed sentences only."""
    built = screening_rows(config, sample_dir, requests_dir, run_dir)
    labels_sha256 = _check_labels(config, labels_dir, built.rows)
    summary = _batch_summary(config, built)
    with finished_dir(output_dir) as folder:
        write_json(folder / "summary.json", summary)
        _write_stage_manifest(
            config,
            folder,
            "screening_summary",
            ("summary.json",),
            {**built.inputs, "labels/manifest.json": labels_sha256},
        )
    return summary


# --- Results pages --------------------------------------------------------


def joined_script(old: str, new: str) -> str:
    """Put the new script after the accepted one, without its call of start."""
    if not old.endswith(_OLD_START):
        raise ValueError("the accepted page script does not end with its start call")
    return old.removesuffix(_OLD_START) + "\n" + new


def build_screening_page(data: dict) -> str:
    """Return one read-only page; the fixed sentence is part of its template."""
    template, style, script = (
        (_MODULE_DIR / name).read_text(encoding="utf-8") for name in _PAGE_FILES
    )
    old_style, old_script = (
        (_MODULE_DIR / f"{_OLD_PAGE}.{suffix}").read_text(encoding="utf-8")
        for suffix in ("css", "js")
    )
    style, script = old_style + style, joined_script(old_script, script)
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


def _split(entries: list[dict], *, most_records: int, room: int) -> list[list[dict]]:
    """Close a page when it is full or when the next record would not fit."""
    parts: list[list[dict]] = []
    used = 0
    for entry in entries:
        # The JSON is ASCII, so its length is its size; one more for the comma.
        size = len(_safe_json(entry)) + 1
        if not parts or len(parts[-1]) == most_records or used + size > room:
            parts.append([])
            used = 0
        parts[-1].append(entry)
        used += size
    return parts


def screening_pages(
    config: CheckConfig, rows: list[dict], requests: dict[str, dict], summary: dict
) -> dict[str, str]:
    """Return the start page and the record pages by file name."""
    settings = config.values["pages"]
    own = ("scanner_group", "selected_by")
    entries = [
        {
            **page_entry(row, requests[row["subject_id"]]),
            **{name: row[name] for name in own},
        }
        for row in rows
    ]
    shared = {
        "kind": "records",
        "made_up": _made_up(config),
        "size_limit": config.protocol.max_request_chars,
        "hidden_character_statement": hidden_character_statement(
            config.protocol.prompt_text
        ),
    }
    # No page number can have more digits than the number of records.
    empty = build_screening_page(
        {**shared, "number": len(rows), "pages": len(rows), "records": []}
    )
    parts = _split(
        entries,
        most_records=settings["records_per_file"],
        room=settings["most_bytes"] - len(empty.encode("utf-8")),
    )
    pages, listed = {}, []
    for number, part in enumerate(parts, 1):
        name = f"records-{number:02d}.html"
        pages[name] = build_screening_page(
            {**shared, "number": number, "pages": len(parts), "records": part}
        )
        shown = ("record", "tool_name", "label", "usage", "rationale", "cited_fields")
        listed += [
            {"page": name, **{key: entry[key] for key in (*shown, *own)}}
            for entry in part
        ]
    start = build_screening_page(
        {
            "kind": "start",
            "made_up": shared["made_up"],
            "summary": summary,
            "records": listed,
        }
    )
    pages["results.html"] = start
    most = settings["most_bytes"]
    _refuse(
        sum(len(text.encode("utf-8")) > most for text in pages.values()),
        f"page files are larger than {most} bytes",
    )
    _refuse(
        sum(
            any(
                row[name] in text
                for name in ("subject_id", "server_id", "protected_group_id")
                for text in (pages[entry["page"]], start)
            )
            for row, entry in zip(rows, listed, strict=True)
        ),
        "records have an identifier in a page",
    )
    return pages


def run_screening_pages(
    config: CheckConfig,
    sample_dir: Path,
    requests_dir: Path,
    run_dir: Path,
    labels_dir: Path,
    summary_dir: Path,
    output_dir: Path,
) -> dict:
    """Write the results pages; return counts only."""
    built = screening_rows(config, sample_dir, requests_dir, run_dir)
    earlier = {
        **built.inputs,
        "labels/manifest.json": _check_labels(config, labels_dir, built.rows),
        "summary/manifest.json": _earlier_stage(
            config, summary_dir, "screening_summary"
        ),
    }
    summary = _batch_summary(config, built)
    if _read_json(summary_dir / "summary.json") != summary:
        raise ValueError("the summary differs from the label file")
    pages = screening_pages(config, built.rows, built.requests, summary)
    with finished_dir(output_dir) as folder:
        for name, text in pages.items():
            (folder / name).write_text(text, encoding="utf-8")
        _write_stage_manifest(
            config, folder, "screening_results_pages", tuple(pages), earlier
        )
    return {"records": len(built.rows), "pages": len(pages)}
