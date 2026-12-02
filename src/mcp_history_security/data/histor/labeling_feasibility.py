"""Labeling-feasibility analysis for fixed Phase 02 eligibility targets.

This module deliberately treats scanner and classifier results as coverage and
candidate-discovery evidence only.  It does not create labels or execute tool
content.  The implementation uses the frozen eligibility target selection and
verifies every retained target against the immutable change and toolset inputs.
"""

from __future__ import annotations

import csv
import json
import re
import subprocess
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from .changes import modifications
from .fields import definition_hidden
from .index import DefinitionStore
from .sources import jsonl_records, sha256_file


@dataclass(frozen=True)
class Target:
    server_id: str
    tool_name: str
    source_type: str
    target_change_id: int
    target_timestamp: str
    before_digest: str
    after_digest: str
    max_k: int
    group: str
    cluster: str
    repository: str | None
    package_identity: str | None


def _write_csv(path: Path, rows: list[dict]) -> None:
    columns = sorted({key for row in rows for key in row})
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def _read_targets(table: Path, minimum_k: int = 5) -> list[Target]:
    columns = [
        "server_id",
        "tool_name",
        "source_type",
        "target_change_id",
        "target_timestamp",
        "target_before_digest",
        "target_after_digest",
        "max_eligible_k",
        "cluster_id",
        "repository",
        "package_identity",
    ]
    result = []
    for batch in pq.ParquetFile(table).iter_batches(columns=columns, batch_size=4096):
        for row in batch.to_pylist():
            if row["max_eligible_k"] < minimum_k:
                continue
            if any(
                row[key] is None
                for key in (
                    "target_change_id",
                    "target_before_digest",
                    "target_after_digest",
                )
            ):
                raise ValueError("eligible target lacks a target linkage")
            result.append(
                Target(
                    row["server_id"],
                    row["tool_name"],
                    row["source_type"],
                    row["target_change_id"],
                    row["target_timestamp"],
                    row["target_before_digest"],
                    row["target_after_digest"],
                    row["max_eligible_k"],
                    row["server_id"],
                    row["cluster_id"],
                    row["repository"],
                    row["package_identity"],
                )
            )
    result.sort(key=lambda item: (item.server_id, item.tool_name))
    if len({(item.server_id, item.tool_name) for item in result}) != len(result):
        raise ValueError("eligibility table has duplicate eligible identities")
    return result


def _classifications(path: Path) -> dict[str, list[dict]]:
    values: dict[str, list[dict]] = defaultdict(list)
    for record in jsonl_records(path):
        verdict = json.loads(record["verdictJson"])
        values[record["toolSetDigest"]].append(
            {
                "complete": verdict.get("truncatedTools") == 0
                and verdict.get("checkedTools") == verdict.get("toolCount"),
                "findings": verdict.get("findings", []),
            }
        )
    return values


def _classifier_side(entries: list[dict] | None, name: str) -> tuple[str, list[dict]]:
    if not entries:
        return "missing", []
    complete = any(entry["complete"] for entry in entries)
    findings = [
        finding
        for entry in entries
        for finding in entry["findings"]
        if finding.get("tool") == name
    ]
    return ("assessed" if complete else "ambiguous"), findings


def _classifier_compare(
    before: tuple[str, list[dict]], after: tuple[str, list[dict]]
) -> dict:
    before_status, old = before
    after_status, new = after
    if before_status != "assessed" or after_status != "assessed":
        return {
            "status": "indeterminate",
            "new": None,
            "persistent": None,
            "removed": None,
        }

    def signature(finding: dict) -> tuple[tuple[str, ...], str | None]:
        return (
            tuple(sorted(finding.get("categories", []))),
            finding.get("severity"),
        )

    old_counts, new_counts = Counter(map(signature, old)), Counter(map(signature, new))
    return {
        "status": "comparable",
        "new": sum((new_counts - old_counts).values()),
        "persistent": sum((old_counts & new_counts).values()),
        "removed": sum((old_counts - new_counts).values()),
    }


def _publisher(target: Target) -> tuple[str | None, str]:
    """Use only exact repository/package identities; name prefixes are heuristic."""
    if target.repository and re.match(
        r"^https?://(?:www\.)?(?:github|gitlab)\.com/[^/]+/[^/#]+/?$", target.repository
    ):
        return target.repository.rstrip("/").lower(), "repository"
    if target.package_identity:
        return target.package_identity.lower(), "package_endpoint"
    return None, "unknown"


def _components(
    targets: list[Target], publishers: dict[tuple[str, str], str | None], extended: bool
) -> dict[tuple[str, str], str]:
    parent = {
        (target.server_id, target.tool_name): (target.server_id, target.tool_name)
        for target in targets
    }

    def find(node):
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    def union(a, b):
        a, b = find(a), find(b)
        if a != b:
            parent[max(a, b)] = min(a, b)

    by_server: dict[str, list[tuple[str, str]]] = defaultdict(list)
    by_cluster: dict[str, list[tuple[str, str]]] = defaultdict(list)
    by_publisher: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for target in targets:
        key = (target.server_id, target.tool_name)
        by_server[target.server_id].append(key)
        by_cluster[target.cluster].append(key)
        if extended and publishers[key]:
            by_publisher[publishers[key]].append(key)
    for groups in (by_server, by_cluster, by_publisher):
        for nodes in groups.values():
            for node in nodes[1:]:
                union(nodes[0], node)
    leaders = {key: find(key) for key in parent}
    canonical = {
        leader: f"g{number:06d}"
        for number, leader in enumerate(sorted(set(leaders.values())), 1)
    }
    return {key: canonical[leader] for key, leader in leaders.items()}


def run_labeling_feasibility(
    eligibility_dir: Path, raw_dir: Path, index_path: Path, output_dir: Path
) -> dict:
    """Run Activity 03.01 calculations and write deterministic outputs."""
    output_dir.mkdir(parents=True, exist_ok=True)
    targets = _read_targets(eligibility_dir / "tool_eligibility.parquet")
    all_eligible_targets = _read_targets(
        eligibility_dir / "tool_eligibility.parquet", 2
    )
    changes = {
        (item.server_id, item.tool_name, item.change_id): item
        for item in modifications(raw_dir / "changes.jsonl")
    }
    classifier = _classifications(raw_dir / "classifications.jsonl")
    scanner_rows = {}
    for batch in pq.ParquetFile(eligibility_dir / "scanner.parquet").iter_batches(
        batch_size=4096
    ):
        for row in batch.to_pylist():
            scanner_rows[(row["server_id"], row["tool_name"])] = json.loads(
                row["target_findings_json"]
            )
    mapping_rows, evidence_rows = [], []
    with DefinitionStore(index_path, raw_dir / "toolsets.jsonl") as store:
        for target in targets:
            key = (target.server_id, target.tool_name)
            change = changes.get(
                (target.server_id, target.tool_name, target.target_change_id)
            )
            before_status, before_hash, before_tool = store.lookup(
                target.before_digest, target.tool_name
            )
            after_status, after_hash, after_tool = store.lookup(
                target.after_digest, target.tool_name
            )
            mapping = (
                "verified"
                if change
                and change.observed_at == target.target_timestamp
                and change.before_digest == target.before_digest
                and change.after_digest == target.after_digest
                and before_status == after_status == "present"
                else "mismatch"
            )
            mapping_rows.append(
                {
                    "server_id": target.server_id,
                    "tool_name": target.tool_name,
                    "target_change_id": target.target_change_id,
                    "target_timestamp": target.target_timestamp,
                    "before_digest": target.before_digest,
                    "after_digest": target.after_digest,
                    "raw_change_status": "present" if change else "missing",
                    "before_definition_status": before_status,
                    "after_definition_status": after_status,
                    "before_definition_hash": before_hash,
                    "after_definition_hash": after_hash,
                    "mapping_status": mapping,
                }
            )
            scanner = scanner_rows.get(key, {"coverage": "missing"})
            cls_before = _classifier_side(
                classifier.get(target.before_digest), target.tool_name
            )
            cls_after = _classifier_side(
                classifier.get(target.after_digest), target.tool_name
            )
            cls = _classifier_compare(cls_before, cls_after)
            hidden_before = definition_hidden(before_tool) if before_tool else None
            hidden_after = definition_hidden(after_tool) if after_tool else None
            if hidden_before is None or hidden_after is None:
                hidden_change = "indeterminate"
            elif not hidden_before and hidden_after:
                hidden_change = "introduced"
            elif hidden_before and not hidden_after:
                hidden_change = "removed"
            elif hidden_before:
                hidden_change = "retained_or_modified"
            else:
                hidden_change = "none"
            evidence_rows.append(
                {
                    "server_id": target.server_id,
                    "tool_name": target.tool_name,
                    "target_change_id": target.target_change_id,
                    "source_type": target.source_type,
                    "max_eligible_k": target.max_k,
                    "existing_group_id": target.group,
                    "cluster_id": target.cluster,
                    "mapping_status": mapping,
                    "warden_coverage": scanner.get("coverage", "missing"),
                    "warden_new": scanner.get("new"),
                    "warden_persistent": scanner.get("persistent"),
                    "warden_removed": scanner.get("removed"),
                    "warden_new_block": scanner.get("new_block"),
                    "warden_new_advise": scanner.get("new_advisory"),
                    "warden_after_block": scanner.get("after_block"),
                    "warden_after_advise": scanner.get("after_advisory"),
                    "classifier_before_coverage": cls_before[0],
                    "classifier_after_coverage": cls_after[0],
                    "classifier_comparison": cls["status"],
                    "classifier_new": cls["new"],
                    "classifier_persistent": cls["persistent"],
                    "classifier_removed": cls["removed"],
                    "hidden_before": hidden_before,
                    "hidden_after": hidden_after,
                    "hidden_change": hidden_change,
                }
            )
    if len(mapping_rows) != len(targets):
        raise AssertionError("target join multiplication")
    pq.write_table(
        pa.Table.from_pylist(mapping_rows),
        output_dir / "target_mapping_verification.parquet",
        compression="zstd",
    )
    pq.write_table(
        pa.Table.from_pylist(evidence_rows),
        output_dir / "target_screening_evidence.parquet",
        compression="zstd",
    )

    def count(field, value):
        return sum(row.get(field) == value for row in evidence_rows)

    coverage_rows = [
        {"source": "warden", "state": state, "targets": count("warden_coverage", state)}
        for state in sorted({row["warden_coverage"] for row in evidence_rows})
    ]
    coverage_rows += [
        {
            "source": "classifier_before",
            "state": state,
            "targets": count("classifier_before_coverage", state),
        }
        for state in ("assessed", "ambiguous", "missing")
    ]
    coverage_rows += [
        {
            "source": "classifier_after",
            "state": state,
            "targets": count("classifier_after_coverage", state),
        }
        for state in ("assessed", "ambiguous", "missing")
    ]
    _write_csv(output_dir / "classifier_coverage.csv", coverage_rows)
    warden_rows = [
        {"metric": metric, "value": sum((row.get(field) or 0) for row in evidence_rows)}
        for metric, field in [
            ("new_findings", "warden_new"),
            ("persistent_findings", "warden_persistent"),
            ("removed_findings", "warden_removed"),
            ("new_block_findings", "warden_new_block"),
            ("new_advise_findings", "warden_new_advise"),
        ]
    ]
    _write_csv(output_dir / "warden_target_analysis.csv", warden_rows)
    overlap = Counter(
        (
            row["warden_coverage"] == "both_scanned" and (row["warden_new"] or 0) > 0,
            row["classifier_comparison"] == "comparable"
            and (row["classifier_new"] or 0) > 0,
        )
        for row in evidence_rows
    )
    _write_csv(
        output_dir / "screening_overlap.csv",
        [
            {"warden_new": a, "classifier_new": b, "targets": n}
            for (a, b), n in sorted(overlap.items())
        ],
    )
    _write_csv(
        output_dir / "hidden_character_analysis.csv",
        [
            {"change": state, "targets": count("hidden_change", state)}
            for state in sorted({row["hidden_change"] for row in evidence_rows})
        ],
    )
    publishers, publisher_kind = {}, {}
    for target in targets:
        value, kind = _publisher(target)
        publishers[(target.server_id, target.tool_name)] = value
        publisher_kind[(target.server_id, target.tool_name)] = kind
    pd = Counter(value for value in publishers.values() if value)
    _write_csv(
        output_dir / "publisher_distribution.csv",
        [
            {"publisher": key, "identity_kind": "repository_or_package", "tools": value}
            for key, value in sorted(pd.items(), key=lambda item: (-item[1], item[0]))
        ]
        + [
            {
                "publisher": "<unknown>",
                "identity_kind": "unknown",
                "tools": sum(value is None for value in publishers.values()),
            }
        ],
    )
    grouping_rows = []
    for source, subset in [
        ("all", targets),
        ("remote", [t for t in targets if t.source_type == "remote"]),
        ("package", [t for t in targets if t.source_type in {"npm", "pypi"}]),
    ]:
        old, new = (
            _components(subset, publishers, False),
            _components(subset, publishers, True),
        )
        grouping_rows.append(
            {
                "population": source,
                "tools": len(subset),
                "existing_groups": len(set(old.values())),
                "publisher_extended_groups": len(set(new.values())),
                "reduction": len(set(old.values())) - len(set(new.values())),
            }
        )
    all_publishers = {}
    for target in all_eligible_targets:
        all_publishers[(target.server_id, target.tool_name)] = _publisher(target)[0]
    for k in range(2, 21):
        for source, predicate in (
            ("all", lambda t: True),
            ("remote", lambda t: t.source_type == "remote"),
            ("package", lambda t: t.source_type in {"npm", "pypi"}),
        ):
            subset = [
                target
                for target in all_eligible_targets
                if target.max_k >= k and predicate(target)
            ]
            old, new = (
                _components(subset, all_publishers, False),
                _components(subset, all_publishers, True),
            )
            grouping_rows.append(
                {
                    "population": f"{source}_k{k}",
                    "tools": len(subset),
                    "existing_groups": len(set(old.values())),
                    "publisher_extended_groups": len(set(new.values())),
                    "reduction": len(set(old.values())) - len(set(new.values())),
                }
            )
    _write_csv(output_dir / "grouping_comparison.csv", grouping_rows)

    def selected(condition):
        return {
            (row["server_id"], row["tool_name"])
            for row in evidence_rows
            if condition(row)
        }

    scenarios = {
        "scenario_1_all_warden_after_flags": selected(
            lambda r: (
                (r["warden_after_block"] or 0) + (r["warden_after_advise"] or 0) > 0
            )
        ),
        "scenario_2_new_warden_block": selected(
            lambda r: (r["warden_new_block"] or 0) > 0
        ),
        "scenario_3_new_block_or_classifier_or_hidden": selected(
            lambda r: (
                (r["warden_new_block"] or 0) > 0
                or (r["classifier_new"] or 0) > 0
                or r["hidden_change"] == "introduced"
            )
        ),
        "scenario_4_conservative_high_priority": selected(
            lambda r: (
                (r["warden_new_block"] or 0) > 0
                or (r["classifier_new"] or 0) > 0
                or r["hidden_change"] in {"introduced", "indeterminate"}
                or r["warden_coverage"] != "both_scanned"
            )
        ),
    }
    _write_csv(
        output_dir / "review_workload_estimate.csv",
        [
            {"scenario": name, "unique_targets": len(values)}
            for name, values in scenarios.items()
        ],
    )
    primary_max = max(
        (
            k
            for k in range(2, 21)
            if next(row for row in grouping_rows if row["population"] == f"all_k{k}")[
                "publisher_extended_groups"
            ]
            >= 300
        ),
        default=None,
    )
    remote_max = max(
        (
            k
            for k in range(2, 21)
            if next(
                row for row in grouping_rows if row["population"] == f"remote_k{k}"
            )["publisher_extended_groups"]
            >= 300
        ),
        default=None,
    )
    summary = {
        "eligible_targets": len(targets),
        "verified_mappings": count("mapping_status", "verified"),
        "mapping_discrepancies": count("mapping_status", "mismatch"),
        "warden_new_block_findings": sum(
            (r["warden_new_block"] or 0) for r in evidence_rows
        ),
        "warden_new_advise_findings": sum(
            (r["warden_new_advise"] or 0) for r in evidence_rows
        ),
        "publisher_extended_max_k": {"all": primary_max, "remote": remote_max},
        "review_scenarios": {name: len(values) for name, values in scenarios.items()},
    }
    (output_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    output_files = sorted(path for path in output_dir.iterdir() if path.is_file())
    manifest = {
        "status": "executed_not_independently_approved",
        "snapshot": "2026-11-16",
        "eligibility_source": str(eligibility_dir),
        "inputs_sha256": {
            str(path): sha256_file(path)
            for path in [
                raw_dir / "changes.jsonl",
                raw_dir / "toolsets.jsonl",
                raw_dir / "scans.jsonl",
                raw_dir / "classifications.jsonl",
                eligibility_dir / "tool_eligibility.parquet",
                eligibility_dir / "scanner.parquet",
            ]
        },
        "outputs_sha256": {path.name: sha256_file(path) for path in output_files},
        "git_revision": subprocess.run(
            ["git", "rev-parse", "HEAD"], check=True, capture_output=True, text=True
        ).stdout.strip(),
        "working_tree_status": subprocess.run(
            ["git", "status", "--short"], check=True, capture_output=True, text=True
        ).stdout.splitlines(),
        "parameters": {"minimum_k": 5, "publisher_threshold_groups": 300},
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return summary
