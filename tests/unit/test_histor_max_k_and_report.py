"""Regression tests for REV-033: the Max-K rule and the R1 method text."""

import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from mcp_history_security.data.histor.report import _spec_sections
from mcp_history_security.data.histor.statistics import max_k_rule


def _write(tmp_path: Path, tools: list[tuple]) -> tuple[Path, Path]:
    """tools: (server, name, source_type, max_k, cluster, selection_order)."""
    assessments = tmp_path / "assessment.parquet"
    clusters = tmp_path / "clusters.parquet"
    pq.write_table(
        pa.Table.from_pylist(
            [
                {
                    "server_id": server,
                    "tool_name": name,
                    "source_type": source,
                    "publisher_name_prefix": None,
                    "repository": None,
                    "max_eligible_k": k,
                }
                for server, name, source, k, _, _ in tools
            ]
        ),
        assessments,
    )
    pq.write_table(
        pa.Table.from_pylist(
            [
                {
                    "server_id": server,
                    "tool_name": name,
                    "cluster_id": cluster,
                    "representative": order is not None,
                    "selection_order": order,
                }
                for server, name, _, _, cluster, order in tools
            ]
        ),
        clusters,
    )
    return assessments, clusters


def test_max_k_counts_groups_and_capped_representatives(tmp_path) -> None:
    assessments, clusters = _write(
        tmp_path,
        [
            ("s1", "a", "remote", 3, "c1", 0),
            ("s2", "b", "remote", 3, "c2", 1),
            ("s3", "c", "npm", 2, "c3", 2),
            ("s3", "d", "npm", 2, "c4", 3),  # same server: one group, capped
            ("s4", "e", "remote", 0, "c5", None),  # ineligible
        ],
    )
    result = max_k_rule(assessments, clusters, 2, 1, tmp_path / "max_k.json")
    primary, secondary = result["primary"], result["secondary"]
    assert primary["counts"]["all"] == {"2": 3, "3": 2}
    assert primary["counts"]["remote"] == {"2": 2, "3": 2}
    assert primary["counts"]["package"] == {"2": 1, "3": 0}
    assert secondary["counts"]["all"] == {"2": 3, "3": 2}
    assert secondary["counts"]["package"] == {"2": 1, "3": 0}
    assert primary["max_k"] == {"all": 3, "remote": 3, "package": None}
    assert secondary["max_k"] == {"all": 3, "remote": 3, "package": None}
    assert json.loads((tmp_path / "max_k.json").read_text()) == result


def test_max_k_is_largest_passing_k_when_counts_are_not_monotone(tmp_path) -> None:
    # At k=3 the two servers are separate groups. At k=2 a third tool on s1
    # shares cluster c2 with s2, merging everything into one group, so the
    # count series is 1 (k=2), 2 (k=3): the rule takes the largest passing k.
    assessments, clusters = _write(
        tmp_path,
        [
            ("s1", "a", "remote", 3, "c1", 0),
            ("s2", "b", "remote", 3, "c2", 1),
            ("s1", "x", "remote", 2, "c2", None),
        ],
    )
    result = max_k_rule(assessments, clusters, 2, 5, tmp_path / "max_k.json")
    assert result["primary"]["counts"]["all"] == {"2": 1, "3": 2}
    assert result["primary"]["max_k"]["all"] == 3


def test_max_k_rule_refuses_overwrite_and_bad_configuration(tmp_path) -> None:
    assessments, clusters = _write(tmp_path, [("s1", "a", "remote", 2, "c1", 0)])
    output = tmp_path / "max_k.json"
    output.write_text("{}", encoding="utf-8")
    with pytest.raises(FileExistsError):
        max_k_rule(assessments, clusters, 2, 5, output)
    for minimum, cap in ((0, 5), (2, 0), (2.0, 5), (True, 5)):
        with pytest.raises(ValueError):
            max_k_rule(assessments, clusters, minimum, cap, tmp_path / "new.json")


def test_r1_method_text_names_the_monetary_amendment(tmp_path) -> None:
    # REV-024: the report's R1 description must state the monetary amendment.
    (tmp_path / "03_scanner_candidates_full.jsonl").write_text("", encoding="utf-8")
    text = "\n".join(_spec_sections([], None, tmp_path, tmp_path / "manifest.json"))
    assert "monetary number edits" in text
    assert "hidden-character changes always substantive" in text
