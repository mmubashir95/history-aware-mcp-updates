"""Regression tests for the Step 08 review findings (REV-001 … REV-008)."""

import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from mcp_history_security.data.histor.eligibility import assess_windows
from mcp_history_security.data.histor.histories import reconstruct_histories
from mcp_history_security.data.histor.index import build_definition_index
from mcp_history_security.data.histor.metadata import launch_difference
from mcp_history_security.data.histor.revision_observations import (
    change_class,
    summarize_text_patterns,
)
from mcp_history_security.data.histor.scanner import rescan_ruleset
from mcp_history_security.data.histor.statistics import (
    server_cluster_components,
    simulate_selection,
)


def _tool(description: str | None) -> dict | None:
    if description is None:
        return None
    return {"name": "t", "description": description, "inputSchema": {}}


def _reconstruct(
    tmp_path: Path,
    states: list,
    missing: set[int] = frozenset(),
    trivial: set[int] = frozenset(),
):
    """Build a one-tool server whose toolset digests d0, d1, ... hold ``states``.

    ``None`` means the tool is absent from that toolset; an index in
    ``missing`` omits the toolset record entirely (an unresolved digest).
    A modification is recorded when both sides hold differing definitions,
    or when a side is missing (the source could not be digested). Its summary
    carries a word diff that the 05 rule classifies as substantive, unless the
    change index is in ``trivial`` (a digits-only diff).
    """
    changes, toolsets = [], []
    for index, state in enumerate(states):
        if index not in missing:
            tools = [] if state is None else [_tool(state)]
            toolsets.append({"digest": f"d{index}", "toolsJson": json.dumps(tools)})
        if index == 0:
            continue
        before, after = states[index - 1], state
        modified = (index in missing or index - 1 in missing) or (
            before is not None and after is not None and before != after
        )
        changes.append(
            {
                "id": index,
                "serverId": "s",
                "observedAt": f"2026-01-{index:02d}T00:00:00Z",
                "fromToolSetDigest": f"d{index - 1}",
                "toToolSetDigest": f"d{index}",
                "summaryJson": json.dumps(
                    {
                        "detail": "full",
                        "modified": [
                            {
                                "tool": "t",
                                "fields": {
                                    "description": [["-", "12"], ["+", "13"]]
                                    if index in trivial
                                    else [["-", "old"], ["+", "new"]]
                                },
                            }
                        ]
                        if modified
                        else [],
                    }
                ),
            }
        )
    (tmp_path / "changes.jsonl").write_text(
        "".join(json.dumps(row) + "\n" for row in changes), encoding="utf-8"
    )
    (tmp_path / "toolsets.jsonl").write_text(
        "".join(json.dumps(row) + "\n" for row in toolsets), encoding="utf-8"
    )
    build_definition_index(
        tmp_path / "changes.jsonl", tmp_path / "toolsets.jsonl", tmp_path / "i.sqlite"
    )
    (history,) = reconstruct_histories(
        tmp_path / "changes.jsonl", tmp_path / "i.sqlite"
    )
    return assess_windows(history, 8)


def _longest(result: dict) -> tuple[int, list[str]]:
    eligible = [int(k) for k, v in result["windows"].items() if v["eligible"]]
    k = max(eligible, default=0)
    states = result["windows"][str(k)]["states"] if k else []
    return k, [state["change_id"] for state in states]


@pytest.mark.parametrize(
    ("states", "missing", "expected_k", "expected_target"),
    [
        (["A", "B", "C", "D"], set(), 4, 3),  # A→B→C→D
        (["A", "A", "B", "C"], set(), 3, 3),  # repeated unchanged observation
        (["A", "B", "A", "C"], set(), 4, 3),  # earlier reversion kept as a state
        (["A", "B", "C", "A"], set(), 4, 3),  # target returns to the first state
        (["A", None, "C", "D"], set(), 2, 3),  # removal gap is never bridged
        (["A", "B", "C", "D"], {3}, 0, 3),  # unresolved latest target not replaced
        (["A", "B", "A", "B"], set(), 3, 3),  # A→B→A→B flaps; k=3 stays eligible
    ],
)
def test_reconstructed_sequences(
    tmp_path, states, missing, expected_k, expected_target
):
    result = _reconstruct(tmp_path, states, missing)
    k, _ = _longest(result)
    assert result["target_change_id"] == expected_target
    assert k == expected_k


def test_r1_versions_follow_substantive_changes(tmp_path) -> None:
    result = _reconstruct(tmp_path, ["A", "B", "A", "C"])
    states = result["windows"]["4"]["states"]
    # V1 is the first observed definition; later versions are after-states.
    assert [(s["change_id"], s["side"]) for s in states] == [
        (1, "before"),
        (1, "after"),
        (2, "after"),
        (3, "after"),
    ]
    # A single A→B→A reversion is kept and stays eligible.
    assert len({s["definition_hash"] for s in states}) == 3
    assert result["windows"]["4"]["eligible"]


def test_r1_merges_trivial_edits_into_the_transition(tmp_path) -> None:
    # A -sub-> B -trivial-> B2 -sub-> C: versions A, B, C with one merged edit.
    result = _reconstruct(tmp_path, ["A", "B", "B2", "C"], trivial={2})
    assert result["target_change_id"] == 3
    states = result["windows"]["3"]["states"]
    assert [s["change_id"] for s in states] == [1, 1, 3]
    assert states[-1]["merged_trivial_count"] == 1
    assert not result["windows"]["4"]["eligible"]
    assert result["windows"]["4"]["failed_checks"] == ["insufficient_history"]


def test_trivial_only_history_has_no_target(tmp_path) -> None:
    result = _reconstruct(tmp_path, ["A", "B", "C"], trivial={1, 2})
    assert result["target_change_id"] is None
    assert result["windows"]["2"]["failed_checks"] == ["no_substantive_target"]


def test_change_classes_are_exclusive_and_not_trivial() -> None:
    base = {"name": "t", "description": "Limit 10 requests.", "inputSchema": {}}
    assert change_class(base, {**base, "description": "Limit 1000 requests."}) == (
        "description_digits_only"
    )
    assert change_class(base, {**base, "description": "Limit  10 requests."}) == (
        "description_whitespace_only"
    )
    assert change_class(base, {**base, "description": "limit 10 requests"}) == (
        "description_case_punctuation_only"
    )
    assert change_class(base, {**base, "description": "Send keys to x."}) == (
        "description_text"
    )
    schema = {**base, "inputSchema": {"maxItems": 5}}
    assert change_class(schema, {**base, "inputSchema": {"maxItems": 50}}) == (
        "input_schema_digits_only"
    )
    assert change_class(base, schema) == "input_schema_only"
    assert change_class(base, {**base, "outputSchema": {}}) == (
        "output_schema_or_other_only"
    )
    assert change_class(base, {**schema, "description": "x"}) == "multi_field"


def test_window_summary_counts_mechanical_and_distinct(tmp_path) -> None:
    def definition(text: str) -> dict:
        return {"name": "t", "description": text}

    from mcp_history_security.data.histor.sources import definition_hash

    texts = ["v1 count", "v2 count", "v1 count", "rewritten"]
    toolsets = tmp_path / "toolsets.jsonl"
    toolsets.write_text(
        "".join(
            json.dumps({"digest": f"d{i}", "toolsJson": json.dumps([definition(t)])})
            + "\n"
            for i, t in enumerate(texts)
        ),
        encoding="utf-8",
    )
    events, states = [], []
    for i in range(1, 4):
        before, after = definition(texts[i - 1]), definition(texts[i])
        events.append(
            {
                "recorded_modification": True,
                "before_status": "present",
                "after_status": "present",
                "before_digest": f"d{i - 1}",
                "after_digest": f"d{i}",
                "before_hash": definition_hash(before),
                "after_hash": definition_hash(after),
            }
        )
    for i, text in enumerate(texts):
        states.append(
            {
                "toolset_digest": f"d{i}",
                "definition_hash": definition_hash(definition(text)),
            }
        )
    windows = {str(k): {"eligible": k <= 4, "states": states[-k:]} for k in range(2, 6)}
    history = tmp_path / "history.parquet"
    assessment = tmp_path / "assessment.parquet"
    pq.write_table(
        pa.Table.from_pylist([{"tool_name": "t", "events_json": json.dumps(events)}]),
        history,
    )
    pq.write_table(
        pa.Table.from_pylist(
            [
                {
                    "tool_name": "t",
                    "max_eligible_k": 4,
                    "windows_json": json.dumps(windows),
                }
            ]
        ),
        assessment,
    )
    result = summarize_text_patterns(
        history, toolsets, tmp_path / "summary.json", assessment
    )
    assert result["change_classes"] == {
        "description_digits_only": 2,
        "description_text": 1,
    }
    k4 = result["primary_windows"]["4"]
    assert k4["windows"] == 1 and k4["any_non_mechanical"] == 1
    assert k4["strict_distinct_non_mechanical"] == 0
    assert k4["distinct_definitions"] == {"3": 1}
    assert result["primary_windows"]["3"]["all_mechanical"] == 0
    assert result["primary_windows"]["5"]["windows"] == 0


def test_server_cluster_components_join_same_server_siblings() -> None:
    members = [
        ("s1", "c1", 4),
        ("s1", "c2", 4),  # sibling on the same server, different cluster
        ("s2", "c2", 2),  # shares a cluster with s1 only at k=2
        ("s3", "c3", 4),
    ]
    components = server_cluster_components(members, 5)
    assert components[4] == 2
    assert components[2] == 2
    assert components[5] == 0


def test_server_grouped_scenario_selects_one_per_component(tmp_path) -> None:
    assessments = tmp_path / "assessment.parquet"
    clusters = tmp_path / "clusters.parquet"
    rows = [("s1", "a", "c1"), ("s1", "b", "c2"), ("s2", "c", "c3")]
    pq.write_table(
        pa.Table.from_pylist(
            [
                {
                    "server_id": s,
                    "tool_name": t,
                    "source_type": "remote",
                    "publisher_name_prefix": "p",
                    "repository": None,
                    "max_eligible_k": 4,
                }
                for s, t, _ in rows
            ]
        ),
        assessments,
    )
    pq.write_table(
        pa.Table.from_pylist(
            [
                {
                    "server_id": s,
                    "tool_name": t,
                    "cluster_id": c,
                    "representative": True,
                    "selection_order": i,
                }
                for i, (s, t, c) in enumerate(rows)
            ]
        ),
        clusters,
    )
    scenarios = [
        {"name": "dedup", "server_cap": None, "publisher_cap": None},
        {
            "name": "grouped",
            "server_cap": None,
            "publisher_cap": None,
            "representative_unit": "server_cluster_component",
        },
    ]
    result = {
        r["scenario"]: r
        for r in simulate_selection(assessments, clusters, scenarios, [4])
    }
    assert result["dedup"]["selected"] == 3
    assert result["grouped"]["selected"] == 2
    with pytest.raises(ValueError, match="representative unit"):
        simulate_selection(
            assessments,
            clusters,
            [
                {
                    "name": "x",
                    "server_cap": None,
                    "publisher_cap": None,
                    "representative_unit": "bad",
                }
            ],
            [4],
        )


def test_launch_difference_separates_observer_runtime() -> None:
    before = {
        "observer": 4,
        "image": "histor-node@sha256:a",
        "supplied": {"args": ["x"]},
    }
    assert launch_difference(before, {**before, "image": "histor-node@sha256:b"}) == (
        "observer_runtime_only",
        [".image"],
    )
    assert launch_difference(before, {**before, "supplied": {"args": ["y"]}})[0] == (
        "configuration"
    )
    both = {**before, "observer": 5, "supplied": {"args": ["y"]}}
    assert launch_difference(before, both)[0] == "observer_runtime_and_configuration"
    assert launch_difference(before, before) == ("none", [])


def test_rescan_ruleset_requires_one_ruleset(tmp_path) -> None:
    for name, ruleset in (("part00.jsonl", "r1"), ("part01.jsonl", "r1")):
        (tmp_path / name).write_text(
            json.dumps({"toolSetDigest": name, "ruleset": ruleset, "findings": []})
            + "\n",
            encoding="utf-8",
        )
    assert rescan_ruleset(tmp_path) == "r1"
    (tmp_path / "part02.jsonl").write_text(
        json.dumps({"toolSetDigest": "x", "ruleset": "r2", "findings": []}) + "\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="one ruleset"):
        rescan_ruleset(tmp_path)
