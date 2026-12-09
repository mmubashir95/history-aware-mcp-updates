import json

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from mcp_history_security.data.histor.labeling_evidence import (
    HIDDEN_REASON,
    PARTITIONS,
    _read,
    _route,
    run_labeling_evidence_preparation,
)
from mcp_history_security.data.histor.sources import sha256_file


def _evidence(**changes):
    row = {
        "warden_new_block": 0,
        "warden_after_block": 0,
        "warden_new_advise": 0,
        "warden_modified": 0,
        "warden_after_advise": 0,
        "warden_removed": 0,
        "hidden_change": "none",
        "classifier_state": "insufficient_coverage",
        "warden_coverage": "both_scanned",
    }
    row.update(changes)
    return row


def test_introduced_block_is_priority_and_keeps_other_reasons() -> None:
    route, reasons, standard = _route(_evidence(warden_new_block=1, warden_modified=1))
    assert route == "priority"
    assert reasons == ["introduced_block", "modified"]
    assert standard == ["modified"]


def test_after_state_block_is_priority_even_when_persistent() -> None:
    assert _route(_evidence(warden_after_block=1))[0] == "priority"


def test_advisory_hidden_and_missing_coverage_are_standard() -> None:
    route, reasons, _ = _route(
        _evidence(
            warden_new_advise=1,
            hidden_change="modified",
            warden_coverage="missing",
        )
    )
    assert route == "standard"
    assert reasons == [
        "introduced_advisory",
        "hidden_character_evidence_pending_semantic_assessment",
        "coverage_complete_false",
    ]


def test_absent_classifier_evidence_is_not_a_negative_or_a_route() -> None:
    assert _route(_evidence()) == ("none", [], [])


def test_classifier_finding_routes_standard() -> None:
    assert _route(_evidence(classifier_state="finding"))[0] == "standard"


def test_reader_rejects_duplicate_target_identity(tmp_path) -> None:
    path = tmp_path / "evidence.parquet"
    pq.write_table(
        pa.Table.from_pylist(
            [
                {"server_id": "s", "tool_name": "t", "target_change_id": 1},
                {"server_id": "s", "tool_name": "t", "target_change_id": 1},
            ]
        ),
        path,
    )
    with pytest.raises(ValueError, match="duplicate target identities"):
        _read(path, {"server_id", "tool_name", "target_change_id"})


def test_reader_rejects_missing_required_column(tmp_path) -> None:
    path = tmp_path / "evidence.parquet"
    pq.write_table(pa.Table.from_pylist([{"server_id": "s", "tool_name": "t"}]), path)
    with pytest.raises(ValueError, match="lacks required columns"):
        _read(path, {"server_id", "tool_name", "target_change_id"})


# --- REV-001: hidden-character routing ------------------------------------


@pytest.mark.parametrize(
    "state",
    ["introduced", "modified", "persistent_unchanged", "removed", "indeterminate"],
)
def test_every_unresolved_hidden_state_routes_standard(state) -> None:
    route, reasons, _ = _route(_evidence(hidden_change=state))
    assert route == "standard"
    assert reasons == [HIDDEN_REASON]


def test_unknown_hidden_state_fails_closed_to_standard() -> None:
    assert _route(_evidence(hidden_change="future_value"))[0] == "standard"


def test_hidden_evidence_never_downgrades_priority_and_is_kept() -> None:
    route, reasons, standard = _route(
        _evidence(warden_after_block=1, hidden_change="persistent_unchanged")
    )
    assert route == "priority"
    assert reasons == ["after_block", HIDDEN_REASON]
    assert standard == [HIDDEN_REASON]


# --- REV-005: classifier after-state findings ------------------------------


def test_positive_classifier_after_findings_routes_standard() -> None:
    route, reasons, _ = _route(
        _evidence(classifier_state="no_finding", classifier_after_findings=2)
    )
    assert (route, reasons) == ("standard", ["classifier_finding"])


# --- REV-002: end-to-end pipeline on small fixtures -----------------------


def _write(path, rows) -> None:
    pq.write_table(pa.Table.from_pylist(rows), path)


def _fixture(tmp_path, *, evidence=None, mapping=None, assignments=None):
    r8, frozen = tmp_path / "r8", tmp_path / "frozen"
    r8.mkdir()
    frozen.mkdir()
    keys = [("s1", "a", 1), ("s1", "b", 2), ("s2", "a", 3)]
    base_evidence = [
        {
            "server_id": s,
            "tool_name": t,
            "target_change_id": c,
            "mapping_status": "verified",
            "warden_coverage": "both_scanned",
            "warden_state": "no_finding",
            "warden_new": 0,
            "warden_persistent": 0,
            "warden_modified": 0,
            "warden_removed": 0,
            "warden_new_block": 0,
            "warden_new_advise": 0,
            "warden_after_block": 0,
            "warden_after_advise": 0,
            "warden_before_findings": 0,
            "warden_after_findings": 0,
            "classifier_before_coverage": "missing",
            "classifier_after_coverage": "missing",
            "classifier_comparison": "indeterminate",
            "classifier_new": None,
            "classifier_modified": None,
            "classifier_persistent": None,
            "classifier_removed": None,
            "classifier_before_findings": 0,
            "classifier_after_findings": 0,
            "classifier_state": "insufficient_coverage",
            "hidden_change": "none",
            "hidden_fields": None,
            "hidden_added_code_points": None,
            "hidden_modified_subtype": None,
        }
        for s, t, c in keys
    ]
    base_evidence[0].update(warden_new=1, warden_new_block=1, warden_state="finding")
    base_evidence[1].update(hidden_change="persistent_unchanged")
    base_mapping = [
        {
            "server_id": s,
            "tool_name": t,
            "target_change_id": c,
            "before_digest": f"b{c}",
            "after_digest": f"a{c}",
            "before_definition_hash": f"bh{c}",
            "after_definition_hash": f"ah{c}",
            "mapping_status": "verified",
            "target_timestamp": f"2026-01-0{c}T00:00:00Z",
            "before_definition_status": "present",
            "after_definition_status": "present",
        }
        for s, t, c in keys
    ]
    base_assignments = [
        {
            "server_id": s,
            "tool_name": t,
            "target_change_id": c,
            "target_id": f"T{c}",
            "partition": p,
            "protected_group_id": f"G{c}",
            "existing_duplicate_cluster_id": f"C{c}",
            "duplicate_representative": True,
            "secondary_cohort": False,
            "primary_cohort": True,
            "eligible_history_length": c,
            "material_exposure_ids": "EXP-0001" if p == "train" else None,
            "source_identity": f"src{c}",
        }
        for (s, t, c), p in zip(keys, PARTITIONS, strict=True)
    ]
    for rows, changes in (
        (base_evidence, evidence),
        (base_mapping, mapping),
        (base_assignments, assignments),
    ):
        if changes:
            changes(rows)
    names = {
        "target_screening_evidence.parquet": base_evidence,
        "target_mapping_verification.parquet": base_mapping,
    }
    for name, rows in names.items():
        _write(r8 / name, rows)
    for name in (
        "summary.json",
        "warden_target_analysis.csv",
        "classifier_coverage.csv",
        "hidden_character_analysis.csv",
    ):
        (r8 / name).write_text("fixture\n", encoding="utf-8")
    outputs = sorted(p.name for p in r8.iterdir())
    (r8 / "manifest.json").write_text(
        json.dumps({"outputs_sha256": {n: sha256_file(r8 / n) for n in outputs}}),
        encoding="utf-8",
    )
    assignment = frozen / "partition_assignments.parquet"
    _write(assignment, base_assignments)
    return r8, frozen, sha256_file(assignment)


def _run(tmp_path, r8, frozen, sha, name="out"):
    return run_labeling_evidence_preparation(
        r8, frozen, tmp_path / name, expected_assignment_sha256=sha
    )


def test_pipeline_success_invariants_and_determinism(tmp_path) -> None:
    r8, frozen, sha = _fixture(tmp_path)
    result = _run(tmp_path, r8, frozen, sha)
    _run(tmp_path, r8, frozen, sha, name="repeat")
    out, repeat = tmp_path / "out", tmp_path / "repeat"
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    for name, digest in manifest["output_sha256"].items():
        assert sha256_file(out / name) == digest == sha256_file(repeat / name)
    assert set(manifest["execution"]) >= {
        "git_revision",
        "working_tree_status",
        "code_sha256",
        "python_version",
        "dependency_versions",
    }
    rows = pq.read_table(out / "labeling_evidence.parquet").to_pylist()
    assert [r["target_change_id"] for r in rows] == [1, 2, 3]
    assert [r["preliminary_route"] for r in rows] == ["priority", "standard", "none"]
    assert rows[0]["material_exposure_ids"] == "EXP-0001"
    assert rows[0]["target_timestamp"] == "2026-01-01T00:00:00Z"
    for row in rows:
        assert row["semantic_label"] is None
        assert row["weak_legitimate_label"] is None
        assert row["human_verified"] is False
        assert row["label_status"] == "unlabeled"
        assert row["gpt_assessment_status"] == "not_run"
        assert row["claude_assessment_status"] == "not_run"
    validation = result["validation"]
    assert validation["identity_sets_equal"] is True
    assert validation["semantic_labels_assigned"] == 0
    assert validation["assessments_run"] == 0
    assert validation["materially_exposed_outside_train"] == 0


def _drop_first(rows):
    rows.pop(0)


def _duplicate_first(rows):
    rows.append(dict(rows[0]))


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"mapping": _drop_first}, "evidence and mapping target identity sets"),
        ({"assignments": _drop_first}, "assignments and r8 evidence target identity"),
        ({"evidence": _duplicate_first}, "duplicate target identities"),
        (
            {"mapping": lambda rows: rows[0].update(mapping_status="discrepant")},
            "unverified target mapping",
        ),
        (
            {"assignments": lambda rows: rows[0].update(partition="holdout")},
            "invalid partition",
        ),
        (
            {"evidence": lambda rows: rows[0].update(hidden_change="other")},
            "unknown hidden_change",
        ),
        (
            {"evidence": lambda rows: [r.pop("warden_state") for r in rows]},
            "lacks required columns",
        ),
    ],
)
def test_pipeline_rejects_invalid_inputs(tmp_path, changes, message) -> None:
    r8, frozen, sha = _fixture(tmp_path, **changes)
    with pytest.raises(ValueError, match=message):
        _run(tmp_path, r8, frozen, sha)


def test_pipeline_rejects_r8_hash_mismatch(tmp_path) -> None:
    r8, frozen, sha = _fixture(tmp_path)
    (r8 / "summary.json").write_text("tampered\n", encoding="utf-8")
    with pytest.raises(ValueError, match="r8 hash mismatch"):
        _run(tmp_path, r8, frozen, sha)


def test_pipeline_rejects_assignment_hash_mismatch(tmp_path) -> None:
    r8, frozen, _ = _fixture(tmp_path)
    with pytest.raises(ValueError, match="frozen assignment SHA-256"):
        _run(tmp_path, r8, frozen, "0" * 64)


def test_default_gate_is_the_frozen_v1_hash(tmp_path) -> None:
    r8, frozen, _ = _fixture(tmp_path)
    with pytest.raises(ValueError, match="frozen assignment SHA-256"):
        run_labeling_evidence_preparation(r8, frozen, tmp_path / "out")
