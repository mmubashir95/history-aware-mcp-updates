"""Prepare Activity 03.04 labeling evidence from accepted, frozen artifacts.

This is deliberately an integration layer.  It consumes the accepted Activity
03.01 target evidence and the frozen Activity 03.03 assignments; it never
executes a scanner or classifier and never assigns a semantic label.
"""

from __future__ import annotations

import csv
import json
import platform
import subprocess
from collections import Counter
from importlib.metadata import version
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from .sources import sha256_file

EXPECTED_ASSIGNMENT_SHA256 = (
    "16772f55fcf11ec2a11b94b4ea265fbf541d755a1aaa46a3648cf29624d547f9"
)
PARTITIONS = ("train", "validation", "test")
# r8 hidden-character transition contract (Activity 03.01 summary.json).  r8
# records occurrence transitions only; no value is a semantic Unicode
# determination, so every value except ``none`` is unresolved evidence.
HIDDEN_CHANGE_STATES = frozenset(
    {
        "none",
        "introduced",
        "modified",
        "persistent_unchanged",
        "removed",
        "indeterminate",
    }
)
HIDDEN_REASON = "hidden_character_evidence_pending_semantic_assessment"
# Annotation-only detail carried for later authorized assessment (REV-004).
# Like every evidence and route field here, none may be a model feature (§14).
CARRIED_EVIDENCE_DETAIL = (
    "warden_state",
    "warden_before_findings",
    "warden_after_findings",
    "classifier_before_findings",
    "hidden_added_code_points",
    "hidden_modified_subtype",
)
CARRIED_MAPPING_DETAIL = (
    "target_timestamp",
    "before_definition_status",
    "after_definition_status",
)
CARRIED_ASSIGNMENT_DETAIL = (
    "material_exposure_ids",
    "primary_cohort",
    "source_identity",
)
REQUIRED_EVIDENCE_COLUMNS = {
    *CARRIED_EVIDENCE_DETAIL,
    "server_id",
    "tool_name",
    "target_change_id",
    "mapping_status",
    "warden_coverage",
    "warden_new",
    "warden_persistent",
    "warden_modified",
    "warden_removed",
    "warden_new_block",
    "warden_new_advise",
    "warden_after_block",
    "warden_after_advise",
    "classifier_before_coverage",
    "classifier_after_coverage",
    "classifier_comparison",
    "classifier_new",
    "classifier_modified",
    "classifier_persistent",
    "classifier_removed",
    "classifier_after_findings",
    "classifier_state",
    "hidden_change",
    "hidden_fields",
}
REQUIRED_MAPPING_COLUMNS = {
    *CARRIED_MAPPING_DETAIL,
    "server_id",
    "tool_name",
    "target_change_id",
    "before_digest",
    "after_digest",
    "before_definition_hash",
    "after_definition_hash",
    "mapping_status",
}
REQUIRED_ASSIGNMENT_COLUMNS = {
    *CARRIED_ASSIGNMENT_DETAIL,
    "server_id",
    "tool_name",
    "target_change_id",
    "partition",
    "protected_group_id",
    "existing_duplicate_cluster_id",
    "duplicate_representative",
    "secondary_cohort",
    "eligible_history_length",
    "target_id",
}
CODE_FILES = (
    Path(__file__),
    Path(__file__).resolve().parents[4] / "pipelines" / "histor_labeling_evidence.py",
)


def _key(row: dict) -> tuple[str, str, int]:
    return row["server_id"], row["tool_name"], row["target_change_id"]


def _read(path: Path, required: set[str]) -> list[dict]:
    table = pq.read_table(path)
    missing = required - set(table.column_names)
    if missing:
        raise ValueError(f"{path} lacks required columns: {sorted(missing)}")
    rows = table.to_pylist()
    keys = [_key(row) for row in rows]
    if len(keys) != len(set(keys)):
        raise ValueError(f"{path} has duplicate target identities")
    return rows


def _positive(row: dict, name: str) -> bool:
    value = row.get(name)
    return isinstance(value, int) and value > 0


def _route(evidence: dict) -> tuple[str, list[str], list[str]]:
    """Apply only codebook §6.2 conditions observable in r8 evidence.

    Classifier absence is recorded as insufficient evidence but does not mean a
    negative finding.  It is not itself ``coverage_complete = false`` because
    that codebook condition refers to the independent WARDEN comparison
    coverage field available to this activity.
    """
    priority: list[str] = []
    standard: list[str] = []
    if _positive(evidence, "warden_new_block"):
        priority.append("introduced_block")
    if _positive(evidence, "warden_after_block"):
        priority.append("after_block")
    if _positive(evidence, "warden_new_advise"):
        standard.append("introduced_advisory")
    if _positive(evidence, "warden_modified"):
        standard.append("modified")
    if _positive(evidence, "warden_after_advise"):
        standard.append("persistent_advisory")
    if _positive(evidence, "warden_removed"):
        standard.append("removed")
    if evidence["hidden_change"] != "none":
        # Any hidden-character state other than ``none`` (including persistent,
        # removed, indeterminate and unknown values) is unresolved: §6.2 routes
        # ``unexplained`` characters and unknown combinations to standard.  It
        # is review evidence only, never a malicious judgment.
        standard.append(HIDDEN_REASON)
    if evidence["classifier_state"] == "finding" or _positive(
        evidence, "classifier_after_findings"
    ):
        standard.append("classifier_finding")
    if evidence["warden_coverage"] != "both_scanned":
        standard.append("coverage_complete_false")
    if priority:
        return "priority", priority + standard, standard
    if standard:
        return "standard", standard, standard
    return "none", [], []


def _write_csv(path: Path, rows: list[dict]) -> None:
    columns = list(rows[0]) if rows else ["partition", "metric", "targets"]
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def _git(*args: str) -> str:
    """Return git output, or an explicit marker when git is unavailable."""
    try:
        result = subprocess.run(
            ["git", *args],
            check=True,
            capture_output=True,
            text=True,
            cwd=Path(__file__).resolve().parent,
        )
    except (OSError, subprocess.CalledProcessError) as error:
        return f"unavailable: {error}"
    # Trailing newline only: porcelain status columns start with a space.
    return result.stdout.rstrip("\n")


def _input_hashes(
    evidence_dir: Path, partition_dir: Path, expected_assignment_sha256: str
) -> dict[str, str]:
    manifest_path = evidence_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected = manifest.get("outputs_sha256")
    if not isinstance(expected, dict):
        raise ValueError("r8 manifest lacks output hashes")
    required_files = {
        "target_screening_evidence.parquet",
        "target_mapping_verification.parquet",
        "summary.json",
        "warden_target_analysis.csv",
        "classifier_coverage.csv",
        "hidden_character_analysis.csv",
    }
    if not required_files <= set(expected):
        raise ValueError("r8 manifest lacks required authoritative outputs")
    hashes: dict[str, str] = {}
    for name, digest in expected.items():
        path = evidence_dir / name
        if not path.is_file():
            raise ValueError(f"required r8 artifact is missing: {path}")
        actual = sha256_file(path)
        if actual != digest:
            raise ValueError(f"r8 hash mismatch: {path}")
        hashes[f"r8/{name}"] = actual
    assignment = partition_dir / "partition_assignments.parquet"
    if not assignment.is_file():
        raise ValueError(f"frozen assignments missing: {assignment}")
    actual = sha256_file(assignment)
    if actual != expected_assignment_sha256:
        raise ValueError("frozen assignment SHA-256 does not match v1.0 record")
    hashes["frozen/partition_assignments.parquet"] = actual
    return hashes


def run_labeling_evidence_preparation(
    evidence_dir: Path,
    partition_dir: Path,
    output_dir: Path,
    *,
    command: list[str] | None = None,
    expected_assignment_sha256: str = EXPECTED_ASSIGNMENT_SHA256,
) -> dict:
    """Write deterministic, labeling-ready evidence joined to frozen partitions.

    ``expected_assignment_sha256`` exists only so small test fixtures can be
    gated; the CLI always uses the frozen v1.0 value.
    """
    hashes = _input_hashes(evidence_dir, partition_dir, expected_assignment_sha256)
    evidence = _read(
        evidence_dir / "target_screening_evidence.parquet", REQUIRED_EVIDENCE_COLUMNS
    )
    mapping = _read(
        evidence_dir / "target_mapping_verification.parquet", REQUIRED_MAPPING_COLUMNS
    )
    assignments = _read(
        partition_dir / "partition_assignments.parquet", REQUIRED_ASSIGNMENT_COLUMNS
    )
    evidence_by_key = {_key(row): row for row in evidence}
    mapping_by_key = {_key(row): row for row in mapping}
    assignment_by_key = {_key(row): row for row in assignments}
    target_keys = set(evidence_by_key)
    if set(mapping_by_key) != target_keys:
        raise ValueError("r8 evidence and mapping target identity sets differ")
    if set(assignment_by_key) != target_keys:
        raise ValueError(
            "frozen assignments and r8 evidence target identity sets differ"
        )
    if any(row["mapping_status"] != "verified" for row in mapping):
        raise ValueError("r8 contains an unverified target mapping")
    if any(row["partition"] not in PARTITIONS for row in assignments):
        raise ValueError("frozen assignments contain an invalid partition")
    unknown_hidden = {row["hidden_change"] for row in evidence} - HIDDEN_CHANGE_STATES
    if unknown_hidden:
        # Reject at the boundary; _route would still fail closed to standard.
        raise ValueError(f"unknown hidden_change values: {sorted(unknown_hidden)}")

    output_dir.mkdir(parents=True, exist_ok=True)
    records: list[dict] = []
    for key in sorted(target_keys):
        item, mapped, assigned = (
            evidence_by_key[key],
            mapping_by_key[key],
            assignment_by_key[key],
        )
        route, reasons, standard_reasons = _route(item)
        classifier_complete = item["classifier_comparison"] == "comparable"
        record = {
            "target_id": assigned["target_id"],
            "server_id": item["server_id"],
            "tool_name": item["tool_name"],
            "target_change_id": item["target_change_id"],
            "partition": assigned["partition"],
            "protected_group_id": assigned["protected_group_id"],
            "duplicate_cluster_id": assigned["existing_duplicate_cluster_id"],
            "representative": assigned["duplicate_representative"],
            "secondary_cohort": assigned["secondary_cohort"],
            "eligible_history_length": assigned["eligible_history_length"],
            "before_digest": mapped["before_digest"],
            "after_digest": mapped["after_digest"],
            "before_definition_hash": mapped["before_definition_hash"],
            "after_definition_hash": mapped["after_definition_hash"],
            "mapping_status": mapped["mapping_status"],
            "warden_coverage": item["warden_coverage"],
            "warden_new": item["warden_new"],
            "warden_persistent": item["warden_persistent"],
            "warden_modified": item["warden_modified"],
            "warden_removed": item["warden_removed"],
            "warden_new_block": item["warden_new_block"],
            "warden_new_advise": item["warden_new_advise"],
            "warden_after_block": item["warden_after_block"],
            "warden_after_advise": item["warden_after_advise"],
            "classifier_before_coverage": item["classifier_before_coverage"],
            "classifier_after_coverage": item["classifier_after_coverage"],
            "classifier_comparison": item["classifier_comparison"],
            "classifier_complete_pair": classifier_complete,
            "classifier_new": item["classifier_new"],
            "classifier_modified": item["classifier_modified"],
            "classifier_persistent": item["classifier_persistent"],
            "classifier_removed": item["classifier_removed"],
            "classifier_after_findings": item["classifier_after_findings"],
            "classifier_state": item["classifier_state"],
            "hidden_change": item["hidden_change"],
            "hidden_fields": item["hidden_fields"],
            **{name: item[name] for name in CARRIED_EVIDENCE_DETAIL},
            **{name: mapped[name] for name in CARRIED_MAPPING_DETAIL},
            **{name: assigned[name] for name in CARRIED_ASSIGNMENT_DETAIL},
            "existing_candidate_queue": (
                item["warden_state"] == "finding"
                or item["classifier_state"] == "finding"
                or _positive(item, "classifier_after_findings")
                or item["hidden_change"] in {"introduced", "modified"}
            ),
            "preliminary_route": route,
            "routing_reasons": json.dumps(reasons, separators=(",", ":")),
            "standard_routing_reasons": json.dumps(
                standard_reasons, separators=(",", ":")
            ),
            "review_obligation": {
                "priority": "mandatory_individual",
                "standard": "sampled_population",
                "none": "none",
            }[route],
            "gpt_assessment_status": "not_run",
            "claude_assessment_status": "not_run",
            "assessment_pending": "initial_pending",
            "semantic_label": None,
            "weak_legitimate_label": None,
            "human_verified": False,
            "label_status": "unlabeled",
            "evidence_source": "activity_03_01_r8",
            "source_reference": "target_screening_evidence.parquet",
        }
        records.append(record)
    pq.write_table(
        pa.Table.from_pylist(records),
        output_dir / "labeling_evidence.parquet",
        compression="zstd",
    )

    metric_rows: list[dict] = []
    for partition in (*PARTITIONS, "overall"):
        rows = (
            records
            if partition == "overall"
            else [r for r in records if r["partition"] == partition]
        )
        metrics = {
            "targets": len(rows),
            "introduced_warden_targets": sum(_positive(r, "warden_new") for r in rows),
            "introduced_block_targets": sum(
                _positive(r, "warden_new_block") for r in rows
            ),
            "modified_warden_targets": sum(
                _positive(r, "warden_modified") for r in rows
            ),
            "modified_only_warden_targets": sum(
                not _positive(r, "warden_new") and _positive(r, "warden_modified")
                for r in rows
            ),
            "introduced_or_modified_warden_targets": sum(
                _positive(r, "warden_new") or _positive(r, "warden_modified")
                for r in rows
            ),
            "persistent_warden_targets": sum(
                _positive(r, "warden_persistent") for r in rows
            ),
            "removed_warden_targets": sum(_positive(r, "warden_removed") for r in rows),
            "after_block_targets": sum(
                _positive(r, "warden_after_block") for r in rows
            ),
            "hidden_character_changed_targets": sum(
                r["hidden_change"] in {"introduced", "modified"} for r in rows
            ),
            "classifier_complete_pairs": sum(
                r["classifier_complete_pair"] for r in rows
            ),
            "classifier_insufficient_targets": sum(
                r["classifier_state"] == "insufficient_coverage" for r in rows
            ),
            "priority_review": sum(r["preliminary_route"] == "priority" for r in rows),
            "standard_review": sum(r["preliminary_route"] == "standard" for r in rows),
            "no_current_route": sum(r["preliminary_route"] == "none" for r in rows),
            "secondary_cohort_targets": sum(r["secondary_cohort"] for r in rows),
            "existing_candidate_queue_targets": sum(
                r["existing_candidate_queue"] for r in rows
            ),
        }
        metric_rows.extend(
            {"partition": partition, "metric": name, "targets": value}
            for name, value in metrics.items()
        )
    _write_csv(output_dir / "evidence_statistics.csv", metric_rows)
    reason_counts = Counter(
        reason for row in records for reason in json.loads(row["routing_reasons"])
    )
    _write_csv(
        output_dir / "routing_reason_statistics.csv",
        [
            {"reason": reason, "targets": count}
            for reason, count in sorted(reason_counts.items())
        ],
    )
    output_keys = [_key(row) for row in records]
    validation = {
        "target_count": len(records),
        "identity_sets_equal": set(output_keys)
        == target_keys
        == set(mapping_by_key)
        == set(assignment_by_key),
        "mapping_verified": sum(r["mapping_status"] == "verified" for r in records),
        "assignment_sha256": hashes["frozen/partition_assignments.parquet"],
        "duplicate_output_targets": len(output_keys) - len(set(output_keys)),
        "missing_partition_assignments": len(target_keys - set(assignment_by_key)),
        "unexpected_targets": len(set(output_keys) - target_keys),
        "semantic_labels_assigned": sum(
            r["semantic_label"] is not None for r in records
        ),
        "weak_labels_assigned": sum(
            r["weak_legitimate_label"] is not None for r in records
        ),
        "human_verified_records": sum(bool(r["human_verified"]) for r in records),
        "assessments_run": sum(
            r[name] != "not_run"
            for r in records
            for name in ("gpt_assessment_status", "claude_assessment_status")
        ),
        "non_unlabeled_records": sum(r["label_status"] != "unlabeled" for r in records),
        "materially_exposed_targets": sum(
            bool(r["material_exposure_ids"]) for r in records
        ),
        "materially_exposed_outside_train": sum(
            bool(r["material_exposure_ids"]) and r["partition"] != "train"
            for r in records
        ),
    }
    (output_dir / "validation.json").write_text(
        json.dumps(validation, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    output_hashes = {
        name: sha256_file(output_dir / name)
        for name in (
            "labeling_evidence.parquet",
            "evidence_statistics.csv",
            "routing_reason_statistics.csv",
            "validation.json",
        )
    }
    manifest = {
        "activity": (
            "Phase 03 / Activity 03.04 — WARDEN and HISTOR Classifier Evidence "
            "Preparation"
        ),
        "status": "executed_pending_independent_review",
        "input_sha256": hashes,
        "output_sha256": output_hashes,
        "routing_codebook": "Activity 03.02 §6.2",
        "assignment_sha256": expected_assignment_sha256,
        "input_paths": {
            "r8_evidence_dir": str(evidence_dir),
            "frozen_partition_dir": str(partition_dir),
        },
        # Execution metadata below legitimately differs between runs; the
        # deterministic data artifacts are exactly those in output_sha256.
        "execution": {
            "command": command,
            "git_revision": _git("rev-parse", "HEAD"),
            "working_tree_status": _git("status", "--porcelain").splitlines(),
            "code_sha256": {path.name: sha256_file(path) for path in CODE_FILES},
            "python_version": platform.python_version(),
            "dependency_versions": {
                name: version(name) for name in ("pyarrow", "PyYAML")
            },
        },
        "deterministic_data_artifacts": sorted(output_hashes),
        "annotation_detail_retrieval": (
            "Carried fields are copied verbatim; all other r8, mapping and "
            "assignment fields are retrieved by joining (server_id, tool_name, "
            "target_change_id) to the hash-pinned files in input_sha256."
        ),
        "records": len(records),
        "deterministic_order": "server_id, tool_name, target_change_id",
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return {
        "records": len(records),
        "output_dir": str(output_dir),
        "validation": validation,
    }
