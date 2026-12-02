from types import SimpleNamespace

from mcp_history_security.data.histor.labeling_feasibility import (
    _classifier_compare,
    _components,
)


def test_classifier_requires_both_assessed_sides() -> None:
    assert (
        _classifier_compare(("missing", []), ("assessed", []))["status"]
        == "indeterminate"
    )


def test_classifier_counts_new_persistent_and_removed() -> None:
    before = (
        "assessed",
        [
            {"categories": ["a"], "severity": "low"},
            {"categories": ["b"], "severity": "low"},
        ],
    )
    after = (
        "assessed",
        [
            {"categories": ["a"], "severity": "low"},
            {"categories": ["c"], "severity": "high"},
        ],
    )
    assert _classifier_compare(before, after) == {
        "status": "comparable",
        "new": 1,
        "persistent": 1,
        "removed": 1,
    }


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
