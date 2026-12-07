import csv
import json
from types import SimpleNamespace

import pyarrow as pa
import pyarrow.parquet as pq

from mcp_history_security.data.histor.changes import Modification
from mcp_history_security.data.histor.index import build_definition_index
from mcp_history_security.data.histor.labeling_feasibility import (
    FINDING,
    INSUFFICIENT,
    NO_FINDING,
    Target,
    _classifier_compare,
    _classifier_side,
    _classifier_state,
    _components,
    _concentration,
    _hidden_change,
    _mapping_problems,
    _max_k,
    _outside_candidate_queue,
    _residual_evidence,
    _review_hours,
    _source_identity,
    _warden_state,
    run_labeling_feasibility,
)


def _target(**changes) -> Target:
    values = {
        "server_id": "s",
        "tool_name": "t",
        "source_type": "remote",
        "target_change_id": 2,
        "target_timestamp": "t2",
        "before_digest": "a1",
        "after_digest": "a2",
        "max_k": 5,
        "group": "s",
        "cluster": "c",
        "repository": None,
        "package_identity": None,
    }
    values.update(changes)
    return Target(**values)


def _change(**changes) -> Modification:
    values = {
        "server_id": "s",
        "tool_name": "t",
        "change_id": 2,
        "observed_at": "t2",
        "before_digest": "a1",
        "after_digest": "a2",
        "detail": "full",
        "fields_json": "{}",
    }
    values.update(changes)
    return Modification(**values)


# --- Target mapping -------------------------------------------------------


def test_valid_mapping_has_no_problems() -> None:
    problems = _mapping_problems(
        _target(), _change(), False, ("present", "h1"), ("present", "h2")
    )
    assert problems == []


def test_mapping_reports_missing_definitions_and_wrong_tool() -> None:
    # A change for another tool is not found under this tool's key: None.
    problems = _mapping_problems(
        _target(), None, False, ("missing_tool", None), ("present", "h2")
    )
    assert problems == ["raw_change_missing", "before_definition_missing_tool"]


def test_mapping_reports_digest_timestamp_and_repetition() -> None:
    change = _change(before_digest="zz", after_digest="yy", observed_at="t9")
    problems = _mapping_problems(
        _target(), change, True, ("present", "h1"), ("present", "h2")
    )
    assert problems == [
        "tool_repeated_in_change",
        "timestamp_mismatch",
        "before_digest_mismatch",
        "after_digest_mismatch",
    ]


def test_mapping_rejects_unchanged_definition() -> None:
    problems = _mapping_problems(
        _target(), _change(), False, ("present", "h"), ("present", "h")
    )
    assert problems == ["definition_unchanged"]


# --- Classifier evidence -------------------------------------------------


def test_classifier_requires_both_complete_sides() -> None:
    for before in [("missing", []), ("partial", []), ("truncated", [])]:
        assert _classifier_compare(before, ("complete", []))["status"] == (
            "indeterminate"
        )


def test_classifier_counts_new_persistent_and_removed() -> None:
    before = (
        "complete",
        [
            {"categories": ["a"], "severity": "low"},
            {"categories": ["b"], "severity": "low"},
        ],
    )
    after = (
        "complete",
        [
            {"categories": ["a"], "severity": "low"},
            {"categories": ["c"], "severity": "high"},
        ],
    )
    assert _classifier_compare(before, after) == {
        "status": "comparable",
        "new": 1,
        "modified": 0,
        "persistent": 1,
        "removed": 1,
    }


def test_classifier_severity_change_is_modified_not_new() -> None:
    before = ("complete", [{"categories": ["a"], "severity": "low"}])
    after = (
        "complete",
        [
            {"categories": ["a"], "severity": "high"},
            {"categories": ["a"], "severity": "high"},
        ],
    )
    result = _classifier_compare(before, after)
    assert (result["new"], result["modified"], result["removed"]) == (1, 1, 0)


def test_classifier_side_states_and_other_tool_findings() -> None:
    other = {"tool": "other", "categories": ["x"], "severity": "low"}
    own = {"tool": "t", "categories": ["x"], "severity": "low"}
    complete = {"complete": True, "checked_all": True, "findings": [other]}
    truncated = {"complete": False, "checked_all": True, "findings": [own]}
    partial = {"complete": False, "checked_all": False, "findings": []}
    assert _classifier_side(None, "t") == ("missing", [])
    assert _classifier_side([complete], "t") == ("complete", [])
    assert _classifier_side([truncated], "t") == ("truncated", [own])
    assert _classifier_side([partial], "t") == ("partial", [])


def test_missing_classifier_evidence_is_not_a_clean_result() -> None:
    row = {"classifier_comparison": "indeterminate"}
    assert _classifier_state(row) == INSUFFICIENT
    clean = {
        "classifier_comparison": "comparable",
        "classifier_new": 0,
        "classifier_modified": 0,
    }
    assert _classifier_state(clean) == NO_FINDING
    flagged = dict(clean, classifier_modified=1)
    assert _classifier_state(flagged) == FINDING


# --- WARDEN evidence -----------------------------------------------------


def test_warden_state_distinguishes_unscanned_from_no_finding() -> None:
    unscanned = {"warden_coverage": "incomplete", "warden_new": None}
    assert _warden_state(unscanned) == INSUFFICIENT
    unresolved = {"warden_coverage": "both_scanned", "warden_new": None}
    assert _warden_state(unresolved) == INSUFFICIENT
    clean = {"warden_coverage": "both_scanned", "warden_new": 0}
    assert _warden_state(clean) == NO_FINDING
    advise_only = {
        "warden_coverage": "both_scanned",
        "warden_new": 2,
        "warden_new_block": 0,
    }
    assert _warden_state(advise_only) == FINDING
    assert _warden_state(advise_only, "block") == NO_FINDING


def test_modified_only_warden_target_is_not_a_primary_finding() -> None:
    # REV-001: a persistent identity whose message changed is "modified"; it
    # must not enter the introduced-only primary finding state, only the
    # separate introduced-or-modified sensitivity scope.
    modified_only = {
        "warden_coverage": "both_scanned",
        "warden_new": 0,
        "warden_new_block": 0,
        "warden_modified": 1,
    }
    assert _warden_state(modified_only) == NO_FINDING
    assert _warden_state(modified_only, "block") == NO_FINDING
    assert _warden_state(modified_only, "introduced_or_modified") == FINDING
    unresolved = dict(modified_only, warden_modified=None)
    assert _warden_state(unresolved, "introduced_or_modified") == INSUFFICIENT


def _outside_row(**changes) -> dict:
    values = {
        "existing_group_id": "g1",
        "warden_state": NO_FINDING,
        "warden_before_findings": 0,
        "warden_after_findings": 0,
        "warden_after_block": 0,
        "warden_modified": 0,
        "warden_removed": 0,
        "classifier_state": INSUFFICIENT,
        "classifier_after_findings": 0,
        "hidden_change": "none",
    }
    values.update(changes)
    return values


def test_persistent_warden_finding_outside_queue_is_residual_evidence() -> None:
    # REV-002: a persistent after-state (block-tier) finding with no newly
    # introduced finding stays outside the queue, but is reported as residual
    # security evidence, never as an evidence-free target.
    persistent = _outside_row(
        warden_before_findings=2,
        warden_after_findings=2,
        warden_after_block=1,
        warden_modified=1,
    )
    removed_only = _outside_row(
        existing_group_id="g2", warden_before_findings=1, warden_removed=1
    )
    none = _outside_row(existing_group_id="g3", classifier_state=NO_FINDING)
    rows = [persistent, removed_only, none]
    assert all(_outside_candidate_queue(row) for row in rows)
    result = {row["category"]: row for row in _residual_evidence(rows)}
    assert result["warden_after_state_finding"]["unique_targets"] == 1
    assert result["warden_after_state_block"]["unique_targets"] == 1
    assert result["warden_modified"]["unique_targets"] == 1
    assert result["warden_before_side_only_all_removed"]["unique_targets"] == 1
    assert result["warden_removed_any"]["unique_targets"] == 1
    assert result["warden_no_finding_either_side"]["unique_targets"] == 1
    assert result["classifier_insufficient_coverage"]["unique_targets"] == 2
    assert result["classifier_comparable_no_finding"]["unique_targets"] == 1
    # A queued target (newly introduced finding) is rejected.
    queued = _outside_row(warden_state=FINDING)
    assert not _outside_candidate_queue(queued)


# --- Hidden characters ---------------------------------------------------


def _tool(description: str, parameter: str = "p") -> dict:
    return {
        "name": "t",
        "description": description,
        "inputSchema": {"properties": {"x": {"description": parameter}}},
    }


def test_hidden_introduced_removed_and_none() -> None:
    plain, hidden = _tool("run"), _tool("run​")
    assert _hidden_change(plain, hidden)["change"] == "introduced"
    assert _hidden_change(plain, hidden)["fields"] == ["description"]
    assert _hidden_change(hidden, plain)["change"] == "removed"
    assert _hidden_change(plain, _tool("walk"))["change"] == "none"
    assert _hidden_change(None, plain)["change"] == "indeterminate"


def test_hidden_persistent_when_text_changes_around_same_characters() -> None:
    before = _tool("Prix : 5 €")
    after = _tool("Prix : 6 € par mois")
    result = _hidden_change(before, after)
    assert result["change"] == "persistent_unchanged"
    assert result["added"] == []


def test_hidden_modified_subtypes() -> None:
    before = _tool("a​b")
    added = _hidden_change(before, _tool("a​b", "q⁦"))
    assert (added["change"], added["subtype"]) == ("modified", "occurrences_added")
    assert added["added"] == ["⁦"]
    assert sorted(added["fields"]) == ["description", "inputSchema"]
    relocated = _hidden_change(before, _tool("ab", "q​"))
    assert relocated["subtype"] == "relocated"
    removed = _hidden_change(_tool("a​​b"), _tool("a​b"))
    assert removed["subtype"] == "occurrences_removed_only"


# --- Identity and grouping -----------------------------------------------


def test_source_identity_is_exact_and_never_an_owner() -> None:
    repository = _target(repository="https://github.com/Org/Repo/")
    assert _source_identity(repository) == (
        "https://github.com/org/repo",
        "repository_url",
    )
    package = _target(package_identity="npm:@scope/pkg")
    assert _source_identity(package) == ("npm:@scope/pkg", "package_name")
    # An owner-level or non-repository URL is not an exact repository.
    assert _source_identity(_target(repository="https://github.com/org")) == (
        None,
        "unknown",
    )
    assert _source_identity(_target(repository="https://example.com/x/y")) == (
        None,
        "unknown",
    )


def test_extended_components_do_not_group_unknown_publishers() -> None:
    targets = [
        SimpleNamespace(server_id="a", tool_name="x", cluster="one"),
        SimpleNamespace(server_id="b", tool_name="y", cluster="two"),
    ]
    keys = {("a", "x"): None, ("b", "y"): None}
    assert len(set(_components(targets, keys, True).values())) == 2


def test_extended_components_are_transitive() -> None:
    targets = [
        SimpleNamespace(server_id="a", tool_name="x", cluster="one"),
        SimpleNamespace(server_id="b", tool_name="y", cluster="two"),
        SimpleNamespace(server_id="c", tool_name="z", cluster="two"),
    ]
    keys = {("a", "x"): "publisher", ("b", "y"): "publisher", ("c", "z"): None}
    assert len(set(_components(targets, keys, True).values())) == 1


def test_existing_grouping_preserves_server_and_duplicate_links() -> None:
    targets = [
        SimpleNamespace(server_id="a", tool_name="x", cluster="one"),
        SimpleNamespace(server_id="a", tool_name="w", cluster="two"),
        SimpleNamespace(server_id="b", tool_name="y", cluster="two"),
        SimpleNamespace(server_id="c", tool_name="z", cluster="three"),
    ]
    keys = {
        ("a", "x"): None,
        ("a", "w"): None,
        ("b", "y"): None,
        ("c", "z"): "repo",
    }
    existing = _components(targets, keys, False)
    assert existing[("a", "x")] == existing[("b", "y")]
    assert len(set(existing.values())) == 2
    # Extension only adds edges: every existing link survives.
    extended = _components(targets, keys, True)
    assert extended[("a", "x")] == extended[("b", "y")]
    assert len(set(extended.values())) == 2


def test_max_k_uses_threshold_and_largest_qualifying_k() -> None:
    assert _max_k({2: 900, 5: 301, 6: 300, 7: 299}, 300) == 6
    assert _max_k({2: 10}, 300) is None


def test_concentration_counts_shares_and_unknowns() -> None:
    subset = [
        SimpleNamespace(server_id=s, tool_name=t)
        for s, t in [("a", "1"), ("a", "2"), ("b", "3"), ("c", "4")]
    ]
    identity = {("a", "1"): "r", ("a", "2"): "r", ("b", "3"): "q", ("c", "4"): None}
    groups = {("a", "1"): "g1", ("a", "2"): "g1", ("b", "3"): "g2", ("c", "4"): "g3"}
    result = _concentration(subset, identity, groups)
    assert result["distinct_identities"] == 2
    assert result["targets_unavailable"] == 1
    assert result["largest_identity_targets"] == 2
    assert result["largest_share"] == 0.5
    assert result["top5_targets"] == 3
    assert (result["servers"], result["primary_groups"]) == (3, 3)


def test_review_hours_are_per_target_minutes() -> None:
    hours = _review_hours(30)
    assert hours["hours_2min_single_review"] == 1.0
    assert hours["hours_5min_single_review"] == 2.5
    assert hours["hours_10min_dual_review"] == 10.0


# --- End-to-end fixture ----------------------------------------------------


def _write_jsonl(path, records) -> None:
    path.write_text(
        "".join(json.dumps(record) + "\n" for record in records), encoding="utf-8"
    )


def _read_csv(path) -> list[dict]:
    with path.open(encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def test_end_to_end_uses_raw_pair_and_coverage_states(tmp_path) -> None:
    raw = tmp_path / "raw"
    eligibility = tmp_path / "eligibility"
    raw.mkdir()
    eligibility.mkdir()

    def change(identifier, server, before, after, tool, time):
        return {
            "id": identifier,
            "serverId": server,
            "observedAt": time,
            "fromToolSetDigest": before,
            "toToolSetDigest": after,
            "summaryJson": json.dumps({"modified": [{"tool": tool}]}),
        }

    _write_jsonl(
        raw / "changes.jsonl",
        [
            change(1, "s1", "a0", "a1", "t", "t1"),
            change(2, "s1", "a1", "a2", "t", "t2"),
            change(3, "s2", "b0", "b1", "v", "t3"),
        ],
    )

    def toolset(digest, *tools):
        return {"digest": digest, "toolsJson": json.dumps(list(tools))}

    # a0 is an earlier retained version with a hidden character; the target's
    # raw before state a1 has none, so the target introduces one only if the
    # raw pair (a1 -> a2) is compared rather than two retained versions.
    _write_jsonl(
        raw / "toolsets.jsonl",
        [
            toolset("a0", {"name": "t", "description": "zero​"}),
            toolset("a1", {"name": "t", "description": "one"}),
            toolset("a2", {"name": "t", "description": "two​"}),
            toolset("b0", {"name": "v", "description": "x y"}),
            toolset("b1", {"name": "v", "description": "x y z"}),
        ],
    )
    _write_jsonl(raw / "scans.jsonl", [])

    def verdict(digest, findings):
        body = {"checkedTools": 1, "toolCount": 1, "truncatedTools": 0}
        body["findings"] = findings
        return {"toolSetDigest": digest, "model": "m", "verdictJson": json.dumps(body)}

    finding = {"categories": ["concealment"], "severity": "low"}
    _write_jsonl(
        raw / "classifications.jsonl",
        [
            verdict("a1", [dict(finding, tool="other")]),
            verdict("a2", [dict(finding, tool="t")]),
        ],
    )
    index = tmp_path / "index.sqlite"
    build_definition_index(raw / "changes.jsonl", raw / "toolsets.jsonl", index)

    def eligibility_row(server, tool, change_id, time, before, after, cluster):
        return {
            "server_id": server,
            "tool_name": tool,
            "source_type": "remote",
            "target_change_id": change_id,
            "target_timestamp": time,
            "target_before_digest": before,
            "target_after_digest": after,
            "max_eligible_k": 5,
            "cluster_id": cluster,
            "repository": "https://github.com/org/shared",
            "package_identity": None,
            "is_representative": True,
            "publisher_name_prefix": "io.github.org",
        }

    pq.write_table(
        pa.Table.from_pylist(
            [
                eligibility_row("s1", "t", 2, "t2", "a1", "a2", "c1"),
                eligibility_row("s2", "v", 3, "t3", "b0", "b1", "c2"),
            ]
        ),
        eligibility / "tool_eligibility.parquet",
    )
    covered = {
        "coverage": "both_scanned",
        "new": 1,
        "new_block": 1,
        "new_advisory": 0,
        "persistent": 0,
        "persistent_message_changed": 0,
        "removed": 0,
        "before_findings": 0,
        "after_findings": 1,
        "after_block": 1,
        "after_advisory": 0,
    }
    unscanned = {"coverage": "incomplete", "new": None}
    pq.write_table(
        pa.Table.from_pylist(
            [
                {
                    "server_id": "s1",
                    "tool_name": "t",
                    "target_findings_json": json.dumps(covered),
                },
                {
                    "server_id": "s2",
                    "tool_name": "v",
                    "target_findings_json": json.dumps(unscanned),
                },
            ]
        ),
        eligibility / "scanner.parquet",
    )
    output = tmp_path / "out"
    summary = run_labeling_feasibility(eligibility, raw, index, output)

    assert summary["verified_mappings"] == 2
    evidence = {
        row["tool_name"]: row
        for row in pq.read_table(
            output / "target_screening_evidence.parquet"
        ).to_pylist()
    }
    assert evidence["t"]["hidden_change"] == "introduced"
    assert evidence["v"]["hidden_change"] == "persistent_unchanged"
    assert evidence["t"]["classifier_state"] == FINDING
    assert evidence["v"]["classifier_state"] == INSUFFICIENT
    assert evidence["v"]["warden_state"] == INSUFFICIENT

    overlap = [
        row
        for row in _read_csv(output / "screening_overlap.csv")
        if row["warden_scope"] == "introduced_any_tier"
    ]
    assert len(overlap) == 9
    assert sum(int(row["unique_targets"]) for row in overlap) == 2
    by_pair = {(r["warden_state"], r["classifier_state"]): r for r in overlap}
    assert by_pair[(FINDING, FINDING)]["unique_targets"] == "1"
    assert by_pair[(INSUFFICIENT, INSUFFICIENT)]["unique_targets"] == "1"
    # Missing coverage is never reported as a clean or disagreeing result.
    assert by_pair[(NO_FINDING, NO_FINDING)]["unique_targets"] == "0"
    assert by_pair[(FINDING, NO_FINDING)]["unique_targets"] == "0"

    assert summary["groups"] == {"existing": 2, "identity_extended": 1}
    identities = _read_csv(output / "source_identity_distribution.csv")
    assert identities[0]["identity_type"] == "repository_url"
    assert "not ownership" in identities[0]["attribution_reliability"]
    assert not (output / "publisher_distribution.csv").exists()

    workload = {
        row["scenario"]: row
        for row in _read_csv(output / "review_workload_estimate.csv")
    }
    combined = workload["combined_block_classifier_hidden"]
    assert (combined["unique_targets"], combined["primary_groups"]) == ("1", "1")
    assert "weak_negative_pool_no_detected_evidence" not in workload
    # The unscanned target is in neither the queue nor its complement.
    assert workload["outside_candidate_queue"]["unique_targets"] == "0"
    assert summary["candidate_queue_reconciliation"] == {
        "cohort": 2,
        "candidate_queue": 1,
        "outside_candidate_queue": 0,
        "neither_insufficient_or_indeterminate": 1,
    }
    sensitivity = [
        row
        for row in _read_csv(output / "screening_overlap.csv")
        if row["warden_scope"] == "introduced_or_modified_sensitivity"
    ]
    assert sum(int(row["unique_targets"]) for row in sensitivity) == 2
    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    assert set(manifest["outputs_sha256"]) == {
        path.name for path in output.iterdir() if path.name != "manifest.json"
    }


def test_namespace_sensitivity_links_alongside_exact_identity() -> None:
    # b shares a repository with a and a namespace with c.  The namespace link
    # must still apply when an exact identity is also known.
    targets = [SimpleNamespace(server_id=s, tool_name="t", cluster=s) for s in "abcd"]
    identities = {("a", "t"): "r", ("b", "t"): "r", ("c", "t"): None, ("d", "t"): None}
    namespaces = {("a", "t"): None, ("b", "t"): "n", ("c", "t"): "n", ("d", "t"): None}
    linked = _components(targets, identities, True, namespaces)
    assert len({linked[(s, "t")] for s in "abc"}) == 1
    assert len(set(linked.values())) == 2
