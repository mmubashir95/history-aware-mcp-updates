import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from mcp_history_security.data.histor.labeling_evidence import _read, _route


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
