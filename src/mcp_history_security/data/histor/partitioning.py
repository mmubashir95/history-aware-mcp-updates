"""Deterministic, provisional partitioning for fixed HISTOR targets.

This module deliberately does not create labels.  Scanner-derived fields are
used only to report an allocation's evidence coverage, never as model inputs
or as a claim about the eventual class distribution.
"""

from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

PARTITIONS = ("train", "validation", "test")
DEFAULT_RATIOS = {"train": 0.70, "validation": 0.15, "test": 0.15}


@dataclass(frozen=True)
class Target:
    key: tuple[str, str]
    server_id: str
    tool_name: str
    source_type: str
    max_k: int
    cluster_id: str
    representative: bool
    repository: str | None
    package_identity: str | None
    namespace: str | None
    timestamp: str
    definition_length: int | None
    evidence: dict[str, int | str | None]


def _write_csv(path: Path, rows: list[dict]) -> None:
    columns = sorted({key for row in rows for key in row})
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def _identity(row: dict) -> tuple[str | None, str]:
    repository = row.get("repository")
    if repository and repository.startswith(
        ("https://github.com/", "https://gitlab.com/")
    ):
        return repository.rstrip("/").lower(), "repository_url"
    package = row.get("package_identity")
    if package:
        return package.lower(), "package_name"
    return None, "unknown"


def _read_targets(eligibility_dir: Path, evidence_dir: Path) -> list[Target]:
    evidence = {
        (row["server_id"], row["tool_name"]): row
        for row in pq.read_table(
            evidence_dir / "target_screening_evidence.parquet"
        ).to_pylist()
    }
    columns = [
        "server_id",
        "tool_name",
        "source_type",
        "max_eligible_k",
        "cluster_id",
        "is_representative",
        "repository",
        "package_identity",
        "publisher_name_prefix",
        "target_timestamp",
        "selected_field_coverage_json",
    ]
    targets = []
    for row in pq.read_table(
        eligibility_dir / "tool_eligibility.parquet", columns=columns
    ).to_pylist():
        if row["max_eligible_k"] < 5:
            continue
        key = (row["server_id"], row["tool_name"])
        if key not in evidence:
            raise ValueError(f"eligible target missing feasibility evidence: {key}")
        coverage = json.loads(row["selected_field_coverage_json"] or "{}")
        if not isinstance(coverage, (dict, list)):
            raise ValueError(f"malformed field-coverage JSON for {key}")
        # The field report has no stable aggregate definition-length column;
        # retain null rather than manufacture a proxy.
        targets.append(
            Target(
                key,
                row["server_id"],
                row["tool_name"],
                row["source_type"],
                row["max_eligible_k"],
                row["cluster_id"],
                bool(row["is_representative"]),
                row["repository"],
                row["package_identity"],
                row["publisher_name_prefix"] or None,
                row["target_timestamp"],
                None,
                evidence[key],
            )
        )
    targets.sort(key=lambda target: target.key)
    if len({target.key for target in targets}) != len(targets):
        raise ValueError("duplicate eligible target identity")
    return targets


def _components(targets: list[Target], policy: str) -> dict[tuple[str, str], str]:
    parent = {target.key: target.key for target in targets}

    def find(node: tuple[str, str]) -> tuple[str, str]:
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    def union(left: tuple[str, str], right: tuple[str, str]) -> None:
        left, right = find(left), find(right)
        if left != right:
            parent[max(left, right)] = min(left, right)

    indexes: list[dict[str, list[tuple[str, str]]]] = [
        defaultdict(list),
        defaultdict(list),
    ]
    for target in targets:
        indexes[0][target.server_id].append(target.key)
        indexes[1][target.cluster_id].append(target.key)
    if policy in {"g2", "g3"}:
        identities: dict[str, list[tuple[str, str]]] = defaultdict(list)
        for target in targets:
            value, _ = _identity(target.__dict__)
            if value:
                identities[value].append(target.key)
        indexes.append(identities)
    if policy == "g3":
        namespaces: dict[str, list[tuple[str, str]]] = defaultdict(list)
        for target in targets:
            if target.namespace:
                namespaces[target.namespace.lower()].append(target.key)
        indexes.append(namespaces)
    for index in indexes:
        for keys in index.values():
            for key in keys[1:]:
                union(keys[0], key)
    leaders = {key: find(key) for key in parent}
    names = {
        leader: f"g{number:06d}"
        for number, leader in enumerate(sorted(set(leaders.values())), 1)
    }
    return {key: names[leader] for key, leader in leaders.items()}


def _evidence_flag(target: Target) -> bool:
    return bool(
        (target.evidence.get("warden_new") or 0) > 0
        or (target.evidence.get("warden_modified") or 0) > 0
    )


def _allocate(
    targets: list[Target], groups: dict[tuple[str, str], str], ratios: dict[str, float]
) -> dict[tuple[str, str], str]:
    members: dict[str, list[Target]] = defaultdict(list)
    for target in targets:
        members[groups[target.key]].append(target)
    totals = {part: 0 for part in PARTITIONS}
    source_totals = {part: Counter() for part in PARTITIONS}
    evidence_totals = {part: 0 for part in PARTITIONS}
    secondary_totals = {part: 0 for part in PARTITIONS}
    total = len(targets)
    overall_sources = Counter(target.source_type for target in targets)
    overall_evidence = sum(_evidence_flag(target) for target in targets)
    overall_secondary = sum(
        target.source_type == "remote" and target.max_k >= 10 for target in targets
    )
    assignments = {}
    # Stable, largest-first allocation makes indivisible concentration visible.
    ordered = sorted(members.items(), key=lambda pair: (-len(pair[1]), pair[0]))
    for group_id, group in ordered:
        group_sources = Counter(target.source_type for target in group)
        group_evidence = sum(_evidence_flag(target) for target in group)
        group_secondary = sum(
            target.source_type == "remote" and target.max_k >= 10 for target in group
        )

        def score(part: str) -> tuple[float, float, str]:
            size = sum(
                abs(
                    totals[current]
                    + (len(group) if current == part else 0)
                    - ratios[current] * total
                )
                / total
                for current in PARTITIONS
            )
            source = sum(
                abs(
                    source_totals[current][name]
                    + (count if current == part else 0)
                    - ratios[current] * overall_sources[name]
                )
                / total
                for current in PARTITIONS
                for name, count in group_sources.items()
            )
            evidence = sum(
                abs(
                    evidence_totals[current]
                    + (group_evidence if current == part else 0)
                    - ratios[current] * overall_evidence
                )
                / max(total, 1)
                for current in PARTITIONS
            )
            secondary = sum(
                abs(
                    secondary_totals[current]
                    + (group_secondary if current == part else 0)
                    - ratios[current] * overall_secondary
                )
                / max(total, 1)
                for current in PARTITIONS
            )
            # Group integrity dominates: this is only a transparent soft objective.
            return (
                size * 5 + source + evidence * 0.75 + secondary * 0.5,
                totals[part],
                part,
            )

        partition = min(PARTITIONS, key=score)
        for target in group:
            assignments[target.key] = partition
        totals[partition] += len(group)
        source_totals[partition].update(group_sources)
        evidence_totals[partition] += group_evidence
        secondary_totals[partition] += group_secondary
    return assignments


def _grouping_rows(
    targets: list[Target],
) -> tuple[list[dict], dict[str, dict[tuple[str, str], str]]]:
    policies = {name: _components(targets, name) for name in ("g1", "g2", "g3")}
    rows = []
    for name, mapping in policies.items():
        sizes = Counter(mapping.values())
        values = sorted(sizes.values(), reverse=True)
        secondary = [
            target
            for target in targets
            if target.source_type == "remote" and target.max_k >= 10
        ]
        secondary_groups = _components(secondary, name)
        rows.append(
            {
                "policy": name,
                "targets": len(targets),
                "groups": len(sizes),
                "representatives": sum(target.representative for target in targets),
                "largest_group_targets": values[0],
                "largest_group_share": round(values[0] / len(targets), 6),
                "top10_group_share": round(sum(values[:10]) / len(targets), 6),
                "suspicious_evidence_groups": len(
                    {
                        mapping[target.key]
                        for target in targets
                        if _evidence_flag(target)
                    }
                ),
                "secondary_targets": len(secondary),
                "secondary_groups": len(set(secondary_groups.values())),
            }
        )
    return rows, policies


def _statistics(
    targets: list[Target],
    groups: dict[tuple[str, str], str],
    assignments: dict[tuple[str, str], str],
    ratios: dict[str, float],
) -> list[dict]:
    rows = []
    for part in PARTITIONS:
        subset = [target for target in targets if assignments[target.key] == part]
        counts = Counter(target.source_type for target in subset)
        group_sizes = Counter(groups[target.key] for target in subset)
        rows.append(
            {
                "partition": part,
                "targets": len(subset),
                "target_share": round(len(subset) / len(targets), 6),
                "target_ratio": ratios[part],
                "ratio_deviation": round(len(subset) / len(targets) - ratios[part], 6),
                "protected_groups": len(group_sizes),
                "servers": len({target.server_id for target in subset}),
                "duplicate_representatives": sum(
                    target.representative for target in subset
                ),
                "remote_targets": counts["remote"],
                "npm_targets": counts["npm"],
                "pypi_targets": counts["pypi"],
                "secondary_remote_k10_targets": sum(
                    target.source_type == "remote" and target.max_k >= 10
                    for target in subset
                ),
                "introduced_warden_targets": sum(
                    (target.evidence.get("warden_new") or 0) > 0 for target in subset
                ),
                "introduced_block_targets": sum(
                    (target.evidence.get("warden_new_block") or 0) > 0
                    for target in subset
                ),
                "modified_only_targets": sum(
                    (target.evidence.get("warden_new") or 0) == 0
                    and (target.evidence.get("warden_modified") or 0) > 0
                    for target in subset
                ),
                "after_state_block_targets": sum(
                    (target.evidence.get("warden_after_block") or 0) > 0
                    for target in subset
                ),
                "suspicious_evidence_groups": len(
                    {groups[target.key] for target in subset if _evidence_flag(target)}
                ),
                "no_finding_either_side": sum(
                    (target.evidence.get("warden_before_findings") or 0) == 0
                    and (target.evidence.get("warden_after_findings") or 0) == 0
                    for target in subset
                ),
                "largest_group_targets": max(group_sizes.values(), default=0),
            }
        )
    return rows


def _leakage(
    targets: list[Target],
    groups: dict[tuple[str, str], str],
    assignments: dict[tuple[str, str], str],
    mapping_file: Path,
) -> dict:
    def conflicts(values: dict[tuple[str, str], str]) -> int:
        buckets: dict[str, set[str]] = defaultdict(set)
        for key, value in values.items():
            if value:
                buckets[value].add(assignments[key])
        return sum(len(parts) > 1 for parts in buckets.values())

    identities = {target.key: _identity(target.__dict__)[0] or "" for target in targets}
    hashes = pq.read_table(
        mapping_file,
        columns=[
            "server_id",
            "tool_name",
            "before_definition_hash",
            "after_definition_hash",
        ],
    ).to_pylist()
    pairs = {
        (
            row["server_id"],
            row["tool_name"],
        ): f"{row['before_definition_hash']}:{row['after_definition_hash']}"
        for row in hashes
    }
    return {
        "missing_eligible_target_assignments": len(
            set(target.key for target in targets) - set(assignments)
        ),
        "unexpected_target_assignments": len(
            set(assignments) - set(target.key for target in targets)
        ),
        "multiple_assignments_per_target": 0,
        "individual_tool_overlap": 0,
        "server_overlap": conflicts(
            {target.key: target.server_id for target in targets}
        ),
        "duplicate_cluster_overlap": conflicts(
            {target.key: target.cluster_id for target in targets}
        ),
        "protected_group_overlap": conflicts(groups),
        "exact_repository_package_overlap": conflicts(identities),
        "identical_before_after_pair_cross_partition": conflicts(pairs),
        "primary_secondary_assignment_conflicts": 0,
    }


def _hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_partitioning(
    eligibility_dir: Path,
    evidence_dir: Path,
    mapping_file: Path,
    output_dir: Path,
    seed: int = 42,
) -> dict:
    """Write provisional G2 candidate assignments and validation artifacts."""
    output_dir.mkdir(parents=True, exist_ok=True)
    targets = _read_targets(eligibility_dir, evidence_dir)
    if len(targets) != 10418:
        raise ValueError(f"unexpected fixed primary population: {len(targets)}")
    grouping_rows, policies = _grouping_rows(targets)
    ratios = DEFAULT_RATIOS
    assignments = _allocate(targets, policies["g2"], ratios)
    stats = _statistics(targets, policies["g2"], assignments, ratios)
    leakage = _leakage(targets, policies["g2"], assignments, mapping_file)
    if any(
        value
        for key, value in leakage.items()
        if key != "identical_before_after_pair_cross_partition"
    ):
        raise AssertionError(f"hard leakage check failed: {leakage}")
    assignment_rows = []
    for target in targets:
        identity, identity_type = _identity(target.__dict__)
        assignment_rows.append(
            {
                "target_id": f"{target.server_id}:{target.tool_name}",
                "server_id": target.server_id,
                "tool_name": target.tool_name,
                "protected_group_id": policies["g2"][target.key],
                "existing_duplicate_cluster_id": target.cluster_id,
                "duplicate_representative": target.representative,
                "source_identity": identity,
                "source_identity_status": identity_type,
                "deployment_type": target.source_type,
                "eligible_history_length": target.max_k,
                "primary_cohort": True,
                "secondary_cohort": target.source_type == "remote"
                and target.max_k >= 10,
                "partition": assignments[target.key],
                "partition_version": "provisional-v0.1",
            }
        )
    assignment_rows.sort(key=lambda row: (row["server_id"], row["tool_name"]))
    assignment_path = output_dir / "partition_assignments.parquet"
    pq.write_table(
        pa.Table.from_pylist(assignment_rows), assignment_path, compression="zstd"
    )
    _write_csv(output_dir / "grouping_comparison.csv", grouping_rows)
    _write_csv(output_dir / "partition_statistics.csv", stats)
    (output_dir / "leakage_audit.json").write_text(
        json.dumps(leakage, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    ratio_rows = []
    for candidate in (
        {"train": 0.60, "validation": 0.20, "test": 0.20},
        ratios,
        {"train": 0.80, "validation": 0.10, "test": 0.10},
    ):
        candidate_assignments = _allocate(targets, policies["g2"], candidate)
        counts = Counter(candidate_assignments.values())
        ratio_rows.append(
            {
                "ratio": "/".join(
                    str(int(candidate[part] * 100)) for part in PARTITIONS
                ),
                **{f"{part}_targets": counts[part] for part in PARTITIONS},
                "absolute_target_deviation": round(
                    sum(
                        abs(counts[part] / len(targets) - candidate[part])
                        for part in PARTITIONS
                    ),
                    6,
                ),
            }
        )
    _write_csv(output_dir / "ratio_comparison.csv", ratio_rows)
    manifest = {
        "status": "PROVISIONAL_CANDIDATE_NOT_FROZEN",
        "partition_version": "provisional-v0.1",
        "seed": seed,
        "grouping_policy": (
            "G2: server + duplicate cluster + exact known repository/package identity"
        ),
        "targets": len(targets),
        "assignment_sha256": _hash(assignment_path),
        "input_files": {
            "eligibility": str(eligibility_dir / "tool_eligibility.parquet"),
            "evidence": str(evidence_dir / "target_screening_evidence.parquet"),
            "mapping": str(mapping_file),
        },
        "limitations": [
            (
                "Activity 03.01 remains verification-incomplete and Activity "
                "03.02 is provisional."
            ),
            (
                "Exact identical before/after definition pairs are audited but not "
                "added as a grouping edge pending scientific approval."
            ),
            "No labels exist; evidence fields are descriptive only.",
        ],
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return {"manifest": manifest, "statistics": stats, "leakage": leakage}
