"""Negative and boundary tests for the production partition validator.

Every test injects one defect into a small in-memory fixture and asserts that
the corresponding check fails, without exceptions hiding the rest.
"""

import copy

import pytest

from mcp_history_security.data.histor.partition_validation import (
    FAIL,
    NOT_YET_CHECKABLE,
    PASS,
    validate_partition,
)


def _source(server, tool, **extra):
    row = {
        "server_id": server,
        "tool_name": tool,
        "target_change_id": 1,
        "source_type": "remote",
        "max_eligible_k": 5,
        "cluster_id": f"c-{server}-{tool}",
        "exact_cluster": f"e-{server}-{tool}",
        "normalized_cluster": f"n-{server}-{tool}",
        "repository": None,
        "package_identity": None,
        "is_representative": True,
    }
    row.update(extra)
    return row


def _fixture():
    sources = [
        _source("s1", "a"),
        _source("s1", "b"),
        _source("s2", "a", cluster_id="shared", is_representative=True),
        _source("s3", "a", cluster_id="shared", is_representative=False),
        _source("s4", "a", repository="https://github.com/o/r"),
        _source("s5", "a", repository="https://github.com/O/r/"),
        _source("s6", "a", package_identity="pkg"),
        _source("s7", "a", package_identity="PKG", repository="https://github.com/x/y"),
        _source("s8", "a", source_type="remote", max_eligible_k=12),
        _source("s9", "a"),
    ]
    parts = {
        "s1": "train",
        "s2": "validation",
        "s3": "validation",
        "s4": "test",
        "s5": "test",
        "s6": "train",
        "s7": "train",
        "s8": "test",
        "s9": "validation",
    }
    group = {
        "s1": "g1",
        "s2": "g2",
        "s3": "g2",
        "s4": "g3",
        "s5": "g3",
        "s6": "g4",
        "s7": "g4",
        "s8": "g5",
        "s9": "g6",
    }
    rows = [
        {
            "server_id": s["server_id"],
            "tool_name": s["tool_name"],
            "partition": parts[s["server_id"]],
            "protected_group_id": group[s["server_id"]],
            "target_change_id": s["target_change_id"],
            "eligible_history_length": s["max_eligible_k"],
            "secondary_cohort": s["max_eligible_k"] >= 10,
            "duplicate_representative": s["is_representative"],
            "existing_duplicate_cluster_id": s["cluster_id"],
        }
        for s in sources
    ]
    pairs = {
        (s["server_id"], s["tool_name"]): (
            f"b-{s['server_id']}{s['tool_name']}",
            f"a-{s['server_id']}{s['tool_name']}",
        )
        for s in sources
    }
    history = {
        (s["server_id"], s["tool_name"]): (f"h-{s['server_id']}{s['tool_name']}",)
        for s in sources
    }
    return sources, rows, pairs, history


def _run(rows, sources, pairs, history, *, protected=True, pins=None):
    return validate_partition(
        rows,
        sources,
        secondary_source_type="remote",
        secondary_minimum_k=10,
        history_hashes=history,
        history_is_protected=protected,
        pair_hashes=pairs,
        exposure_pins=pins or {},
    )


def _row(rows, server, tool="a"):
    return next(r for r in rows if r["server_id"] == server and r["tool_name"] == tool)


def test_valid_fixture_passes_every_hard_check() -> None:
    sources, rows, pairs, history = _fixture()
    result = _run(rows, sources, pairs, history)
    assert result["hard_checks_passed"], result["blocking_failures"]
    assert result["validated_targets"] == len(sources)
    assert result["checks"]["server_overlap"]["status"] == PASS


def test_future_checks_are_not_reported_as_zero() -> None:
    sources, rows, pairs, history = _fixture()
    checks = _run(rows, sources, pairs, history)["checks"]
    for name in ("pilot_pool_overlap", "attack_template_overlap", "loader_enforcement"):
        assert checks[name]["status"] == NOT_YET_CHECKABLE
        assert checks[name]["value"] is None


@pytest.mark.parametrize(
    ("server", "tool", "expected"),
    [
        ("s1", "b", "server_overlap"),
        ("s3", "a", "duplicate_cluster_overlap"),
        ("s5", "a", "exact_repository_overlap"),
        ("s7", "a", "exact_package_overlap"),
    ],
)
def test_moving_one_linked_member_is_detected(server, tool, expected) -> None:
    sources, rows, pairs, history = _fixture()
    row = _row(rows, server, tool)
    row["partition"] = "test" if row["partition"] != "test" else "train"
    result = _run(rows, sources, pairs, history)
    assert result["checks"][expected]["status"] == FAIL
    assert result["checks"]["transitive_component_overlap"]["status"] == FAIL
    assert not result["hard_checks_passed"]


def test_package_overlap_is_detected_even_with_a_repository_present() -> None:
    sources, rows, pairs, history = _fixture()
    # s7 has both a repository and the package shared with s6.
    _row(rows, "s7")["partition"] = "test"
    _row(rows, "s7")["protected_group_id"] = "g-other"
    checks = _run(rows, sources, pairs, history)["checks"]
    assert checks["exact_package_overlap"]["value"] == 1
    assert checks["protected_component_overlap"]["status"] == PASS


def test_split_normalized_and_exact_duplicate_clusters_are_detected() -> None:
    sources, rows, pairs, history = _fixture()
    sources[8]["normalized_cluster"] = sources[9]["normalized_cluster"]
    sources[8]["exact_cluster"] = sources[9]["exact_cluster"]
    checks = _run(rows, sources, pairs, history)["checks"]
    assert checks["normalized_duplicate_cluster_overlap"]["value"] == 1
    assert checks["exact_duplicate_cluster_overlap"]["value"] == 1


def test_missing_target_is_counted_without_crashing() -> None:
    sources, rows, pairs, history = _fixture()
    rows = [r for r in rows if r["server_id"] != "s9"]
    result = _run(rows, sources, pairs, history)
    assert result["checks"]["missing_eligible_targets"]["value"] == 1
    assert result["checks"]["server_overlap"]["status"] == PASS
    assert not result["hard_checks_passed"]


def test_unexpected_duplicate_and_conflicting_rows_are_detected() -> None:
    sources, rows, pairs, history = _fixture()
    extra = copy.deepcopy(_row(rows, "s9"))
    extra["server_id"] = "ghost"
    duplicate = copy.deepcopy(_row(rows, "s1", "a"))
    conflict = copy.deepcopy(_row(rows, "s4"))
    conflict["partition"] = "train"
    checks = _run(rows + [extra, duplicate, conflict], sources, pairs, history)[
        "checks"
    ]
    assert checks["unexpected_targets"]["value"] == 1
    assert checks["duplicate_assignment_rows"]["value"] == 2
    assert checks["multiple_partition_assignments"]["value"] == 1


def test_invalid_missing_and_malformed_partition_values_are_detected() -> None:
    sources, rows, pairs, history = _fixture()
    _row(rows, "s9")["partition"] = "holdout"
    _row(rows, "s8")["partition"] = None
    malformed = {"server_id": "s1"}
    checks = _run(rows + [malformed], sources, pairs, history)["checks"]
    assert checks["invalid_partition_values"]["value"] == 1
    assert checks["missing_partition_values"]["value"] == 1
    assert checks["malformed_assignment_rows"]["value"] == 1


def test_missing_hashes_never_create_artificial_pair_links() -> None:
    sources, rows, pairs, history = _fixture()
    pairs[("s1", "a")] = (None, None)
    pairs[("s9", "a")] = (None, None)
    checks = _run(rows, sources, pairs, history)["checks"]
    assert checks["missing_required_definition_hashes"]["value"] == 2
    assert checks["before_after_pair_overlap"]["value"] == 0


def test_identical_pair_and_target_definition_across_partitions_fail() -> None:
    sources, rows, pairs, history = _fixture()
    pairs[("s9", "a")] = pairs[("s1", "a")]
    checks = _run(rows, sources, pairs, history)["checks"]
    assert checks["before_after_pair_overlap"]["status"] == FAIL
    assert checks["target_definition_overlap"]["status"] == FAIL


def test_historical_overlap_blocks_only_when_policy_protects_it() -> None:
    sources, rows, pairs, history = _fixture()
    history[("s9", "a")] = history[("s1", "a")]
    protected = _run(rows, sources, pairs, history, protected=True)
    unprotected = _run(rows, sources, pairs, history, protected=False)
    assert protected["checks"]["historical_definition_overlap"]["blocking"]
    assert "historical_definition_overlap" in protected["blocking_failures"]
    assert unprotected["checks"]["historical_definition_overlap"]["status"] == FAIL
    assert not unprotected["checks"]["historical_definition_overlap"]["blocking"]


def test_material_exposure_in_test_is_a_violation_for_the_whole_component() -> None:
    sources, rows, pairs, history = _fixture()
    # s2 is exposed; s3 is linked to s2 only through the duplicate cluster.
    pinned = _run(rows, sources, pairs, history, pins={"s2": "train"})
    assert pinned["checks"]["material_exposure_violations"]["value"] == 2
    for server in ("s2", "s3"):
        _row(rows, server)["partition"] = "train"
    fixed = _run(rows, sources, pairs, history, pins={"s2": "train"})
    assert fixed["checks"]["material_exposure_violations"]["value"] == 0


def test_secondary_fixed_target_and_representative_conflicts_are_detected() -> None:
    sources, rows, pairs, history = _fixture()
    _row(rows, "s8")["secondary_cohort"] = False
    _row(rows, "s9")["target_change_id"] = 99
    _row(rows, "s3")["duplicate_representative"] = True
    _row(rows, "s4")["eligible_history_length"] = 7
    checks = _run(rows, sources, pairs, history)["checks"]
    assert checks["primary_secondary_assignment_conflicts"]["value"] == 1
    assert checks["fixed_target_change_mismatch"]["value"] == 1
    assert checks["representative_flag_mismatch"]["value"] == 1
    assert checks["history_length_mismatch"]["value"] == 1


def test_cluster_without_a_representative_is_detected() -> None:
    sources, rows, pairs, history = _fixture()
    sources[2]["is_representative"] = False
    _row(rows, "s2")["duplicate_representative"] = False
    checks = _run(rows, sources, pairs, history)["checks"]
    assert checks["clusters_without_exactly_one_representative"]["value"] == 1
