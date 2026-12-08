"""Deterministic, provisional, group-aware partitioning for fixed HISTOR targets.

Activity 03.03.  This module never creates labels.  WARDEN, classifier and
hidden-character fields are candidate-discovery evidence used only to balance
and report where suspicious *evidence* lands; they are not classes, never
model inputs, and the evidence allocation objective is a planning objective.

Pipeline outline (see ``run_partitioning``):

1. load and validate the single authoritative YAML configuration;
2. read and reconcile the accepted eligibility, evidence and mapping inputs;
3. resolve the prior-exposure register;
4. build protected groups (G1, G2, G2+, G3, G3+, normalized-identity G2);
5. allocate whole groups with a deterministic multi-objective local search;
6. validate with the independent validator in ``partition_validation``;
7. write versioned artifacts and a manifest with an external checksum.
"""

from __future__ import annotations

import csv
import json
import re
import sqlite3
import statistics
import subprocess
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

import pyarrow as pa
import pyarrow.parquet as pq
import yaml

from .labeling_feasibility import FINDING, NO_FINDING
from .partition_validation import validate_partition
from .sources import sha256_file

PARTITIONS = ("train", "validation", "test")
HELDOUT = ("validation", "test")
POLICIES = ("g1", "g2", "g2_plus", "g3", "g3_plus", "g2_normalized")
REGISTER_COLUMNS = (
    "exposure_id",
    "server_id",
    "tool_name",
    "exposure_type",
    "materiality",
    "required_treatment",
    "source_documents",
    "evidence_and_rationale",
    "approval_status",
    "remaining_uncertainty",
)
EXPOSURE_TYPES = {
    "aggregate_analysis",
    "structural_eligibility",
    "individual_security",
    "individual_security_methodology",
}
# The accepted Activity 03.01 identity rule (exact owner/repository URL).
_REPOSITORY = re.compile(r"^https?://(?:www\.)?(?:github|gitlab)\.com/[^/]+/[^/#]+/?$")

Key = tuple[str, str]


# --------------------------------------------------------------------------
# Configuration


@dataclass(frozen=True)
class Objective:
    name: str
    unit: str
    ratio: str
    weight: float
    tolerance: float | None
    priority: str


@dataclass(frozen=True)
class AllocationSettings:
    tolerance_penalty: float
    minimum_objective_population: int
    concentration_cap: float
    concentration_weight: float
    max_passes: int
    swap_min_group_size: int


@dataclass(frozen=True)
class PartitionConfig:
    version: str
    status: str
    minimum_k: int
    secondary_source_type: str
    secondary_minimum_k: int
    expected_primary_targets: int
    inputs: dict[str, Path]
    candidate_policy: str
    max_window_k: int
    generic_max_description_chars: int
    comparison_policies: tuple[str, ...]
    preferred_ratio: str
    candidates: dict[str, dict[str, float]]
    evidence_ratio: dict[str, float]
    objectives: tuple[Objective, ...]
    settings: AllocationSettings
    material_partition: str
    identity_pins: tuple[tuple[str, str, str], ...]
    selection: dict
    output_root: Path
    raw: dict = field(repr=False)


def _ratio(value: object, context: str) -> dict[str, float]:
    if not isinstance(value, Mapping) or set(value) != set(PARTITIONS):
        raise ValueError(f"{context}: ratios must name exactly {PARTITIONS}")
    ratio = {part: float(value[part]) for part in PARTITIONS}
    if any(not 0 < share < 1 for share in ratio.values()):
        raise ValueError(f"{context}: every share must lie strictly in (0, 1)")
    if abs(sum(ratio.values()) - 1) > 1e-9:
        raise ValueError(f"{context}: shares must sum to 1")
    return ratio


def load_config(path: Path, root: Path | None = None) -> PartitionConfig:
    """Load and validate the partitioning configuration; paths resolve
    against ``root`` (default: the configuration's repository root)."""
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"configuration is not a mapping: {path}")
    root = root or path.resolve().parents[2]
    try:
        section = raw["partitioning"]
        if section.get("random_seed") is not None:
            raise ValueError(
                "the allocator is deterministic and seed-free; random_seed must "
                "be null so no unused seed is recorded"
            )
        secondary = section["secondary_cohort"]
        expected = section["expected_primary_targets"]
        if type(expected) is not int or expected <= 0:
            raise ValueError("expected_primary_targets must be a positive integer")
        inputs = {name: root / value for name, value in raw["inputs"].items()}
        required_inputs = {
            "eligibility_dir",
            "evidence_dir",
            "mapping_file",
            "exposure_register",
            "toolsets",
        }
        if set(inputs) != required_inputs:
            raise ValueError(f"inputs must be exactly {sorted(required_inputs)}")
        grouping = raw["grouping"]
        if grouping["candidate_policy"] not in POLICIES:
            raise ValueError(f"unknown candidate policy {grouping['candidate_policy']}")
        comparison = tuple(grouping["comparison_policies"])
        if not set(comparison) <= set(POLICIES):
            raise ValueError(f"unknown comparison policies: {comparison}")
        ratios = raw["ratios"]
        candidates = {
            name: _ratio(value, f"candidate {name}")
            for name, value in ratios["candidates"].items()
        }
        if ratios["preferred"] not in candidates:
            raise ValueError("preferred ratio is not a candidate")
        objectives = []
        for item in raw["objectives"]:
            objective = Objective(
                item["name"],
                item["unit"],
                item["ratio"],
                float(item["weight"]),
                None if item["tolerance"] is None else float(item["tolerance"]),
                item["priority"],
            )
            known = GROUP_OBJECTIVES if objective.unit == "group" else TARGET_OBJECTIVES
            if objective.unit not in {"group", "target"} or objective.name not in known:
                raise ValueError(f"unknown objective {objective.name}/{objective.unit}")
            if objective.ratio not in {"overall", "evidence"}:
                raise ValueError(f"objective {objective.name}: unknown ratio")
            if objective.weight < 0 or (
                objective.tolerance is not None and not 0 < objective.tolerance < 1
            ):
                raise ValueError(
                    f"objective {objective.name}: invalid weight/tolerance"
                )
            if objective.priority not in {"high", "other"}:
                raise ValueError(f"objective {objective.name}: unknown priority")
            objectives.append(objective)
        if len({objective.name for objective in objectives}) != len(objectives):
            raise ValueError("duplicate objective names")
        allocation = raw["allocation"]
        settings = AllocationSettings(
            float(allocation["tolerance_penalty"]),
            int(allocation["minimum_objective_population"]),
            float(allocation["concentration"]["max_heldout_group_share"]),
            float(allocation["concentration"]["weight"]),
            int(allocation["max_improvement_passes"]),
            int(allocation["swap_min_group_size"]),
        )
        if settings.max_passes < 1 or settings.minimum_objective_population < 1:
            raise ValueError("allocation passes and minimum population must be >= 1")
        pins = raw["pins"]
        material = pins["material_exposure_partition"]
        identity_pins = tuple(
            (item["identity"].rstrip("/").lower(), item["partition"], item["reason"])
            for item in pins.get("identities") or []
        )
        if material not in PARTITIONS or any(
            part not in PARTITIONS for _, part, _ in identity_pins
        ):
            raise ValueError("pins must name a valid partition")
        return PartitionConfig(
            version=section["version"],
            status=section["status"],
            minimum_k=int(section["minimum_k"]),
            secondary_source_type=secondary["source_type"],
            secondary_minimum_k=int(secondary["minimum_k"]),
            expected_primary_targets=expected,
            inputs=inputs,
            candidate_policy=grouping["candidate_policy"],
            max_window_k=int(grouping["history_overlap"]["max_window_k"]),
            generic_max_description_chars=int(
                grouping["history_overlap"]["generic_max_description_chars"]
            ),
            comparison_policies=comparison,
            preferred_ratio=ratios["preferred"],
            candidates=candidates,
            evidence_ratio=_ratio(ratios["evidence"], "evidence ratio"),
            objectives=tuple(objectives),
            settings=settings,
            material_partition=material,
            identity_pins=identity_pins,
            selection=dict(raw["selection"]),
            output_root=root / raw["outputs"]["root"],
            raw=raw,
        )
    except KeyError as exc:
        raise ValueError(f"configuration lacks required key {exc}") from exc


# --------------------------------------------------------------------------
# Targets and evidence


@dataclass(frozen=True)
class Target:
    key: Key
    server_id: str
    tool_name: str
    target_change_id: int
    source_type: str
    max_k: int
    cluster_id: str
    exact_cluster: str | None
    normalized_cluster: str | None
    representative: bool
    repository: str | None
    package_identity: str | None
    namespace: str | None
    timestamp: str
    secondary: bool
    window_hashes: tuple[str, ...]
    evidence: Mapping[str, object]
    before_digest: str | None = None
    after_digest: str | None = None


def _count(row: Mapping[str, object], name: str) -> int:
    value = row.get(name)
    return value if isinstance(value, int) else 0


def _scanned(row: Mapping[str, object]) -> bool:
    return row.get("warden_coverage") == "both_scanned"


def _in_queue(row: Mapping[str, object]) -> bool:
    """Activity 03.01 combined candidate queue (Q267 at r8)."""
    return (
        row.get("warden_state") == FINDING
        or row.get("classifier_state") == FINDING
        or _count(row, "classifier_after_findings") > 0
        or row.get("hidden_change") in {"introduced", "modified"}
    )


def _outside_queue(row: Mapping[str, object]) -> bool:
    """Activity 03.01 complement; not clean, evidence-free or legitimate."""
    return (
        row.get("warden_state") == NO_FINDING
        and row.get("hidden_change") in {"none", "persistent_unchanged", "removed"}
        and row.get("classifier_state") != FINDING
        and _count(row, "classifier_after_findings") == 0
    )


# Reported evidence strata.  They overlap and must never be summed.
STRATA: dict[str, Callable[[Mapping[str, object]], bool]] = {
    "introduced_warden": lambda r: _scanned(r) and _count(r, "warden_new") > 0,
    "introduced_block": lambda r: _scanned(r) and _count(r, "warden_new_block") > 0,
    "introduced_advisory_only": lambda r: (
        _scanned(r)
        and _count(r, "warden_new") > 0
        and _count(r, "warden_new_block") == 0
    ),
    "modified_only": lambda r: (
        _scanned(r)
        and _count(r, "warden_new") == 0
        and _count(r, "warden_modified") > 0
    ),
    "introduced_or_modified": lambda r: (
        _scanned(r) and _count(r, "warden_new") + _count(r, "warden_modified") > 0
    ),
    "persistent": lambda r: _scanned(r) and _count(r, "warden_persistent") > 0,
    "removed": lambda r: _scanned(r) and _count(r, "warden_removed") > 0,
    "after_state_block": lambda r: _scanned(r) and _count(r, "warden_after_block") > 0,
    "after_state_block_outside_queue": lambda r: (
        _scanned(r) and _count(r, "warden_after_block") > 0 and not _in_queue(r)
    ),
    "hidden_character_change": lambda r: (
        r.get("hidden_change") in {"introduced", "modified"}
    ),
    "hidden_character_any": lambda r: r.get("hidden_change") not in {None, "none"},
    "candidate_queue": _in_queue,
    "outside_candidate_queue": _outside_queue,
    "complete_classifier_pair": lambda r: (
        r.get("classifier_comparison") == "comparable"
    ),
    "no_finding_either_side": lambda r: (
        _scanned(r)
        and _count(r, "warden_before_findings") == 0
        and _count(r, "warden_after_findings") == 0
    ),
    "warden_not_comparable": lambda r: not _scanned(r),
}


def _suspicious(target: Target) -> bool:
    return STRATA["introduced_or_modified"](target.evidence) or _in_queue(
        target.evidence
    )


def _history_band(max_k: int) -> str:
    return "k5_9" if max_k < 10 else "k10_19" if max_k < 20 else "k20_plus"


def _size_band(size: int) -> str:
    if size == 1:
        return "1"
    if size <= 5:
        return "2_5"
    if size <= 20:
        return "6_20"
    return "21_plus"


TARGET_OBJECTIVES: dict[str, Callable[[Target], int]] = {
    "primary_targets": lambda t: 1,
    "suspicious_targets": lambda t: int(_suspicious(t)),
    "secondary_targets": lambda t: int(t.secondary),
    "npm_targets": lambda t: int(t.source_type == "npm"),
    "pypi_targets": lambda t: int(t.source_type == "pypi"),
    "representative_targets": lambda t: int(t.representative),
    "history_k5_9_targets": lambda t: int(_history_band(t.max_k) == "k5_9"),
    "history_k10_19_targets": lambda t: int(_history_band(t.max_k) == "k10_19"),
    "history_k20_plus_targets": lambda t: int(_history_band(t.max_k) == "k20_plus"),
}
GROUP_OBJECTIVES: dict[str, Callable[[list[Target]], bool]] = {
    "protected_groups": lambda m: True,
    "introduced_warden_groups": lambda m: any(
        STRATA["introduced_warden"](t.evidence) for t in m
    ),
    "introduced_or_modified_groups": lambda m: any(
        STRATA["introduced_or_modified"](t.evidence) for t in m
    ),
    "candidate_queue_groups": lambda m: any(_in_queue(t.evidence) for t in m),
    "secondary_groups": lambda m: any(t.secondary for t in m),
    "size_band_1_groups": lambda m: _size_band(len(m)) == "1",
    "size_band_2_5_groups": lambda m: _size_band(len(m)) == "2_5",
    "size_band_6_20_groups": lambda m: _size_band(len(m)) == "6_20",
    "size_band_21_plus_groups": lambda m: _size_band(len(m)) == "21_plus",
}


def read_targets(config: PartitionConfig) -> list[Target]:
    """Read and reconcile the accepted eligibility, evidence and mapping
    inputs.  Any identity, change-ID or window disagreement aborts."""
    eligibility = config.inputs["eligibility_dir"] / "tool_eligibility.parquet"
    evidence_rows = pq.read_table(
        config.inputs["evidence_dir"] / "target_screening_evidence.parquet"
    ).to_pylist()
    evidence = {(row["server_id"], row["tool_name"]): row for row in evidence_rows}
    if len(evidence) != len(evidence_rows):
        raise ValueError("duplicate target identity in evidence input")
    mapping_rows = pq.read_table(config.inputs["mapping_file"]).to_pylist()
    mapping = {(row["server_id"], row["tool_name"]): row for row in mapping_rows}
    if len(mapping) != len(mapping_rows):
        raise ValueError("duplicate target identity in mapping input")
    columns = [
        "server_id",
        "tool_name",
        "target_change_id",
        "source_type",
        "max_eligible_k",
        "cluster_id",
        "exact_cluster",
        "normalized_cluster",
        "is_representative",
        "repository",
        "package_identity",
        "publisher_name_prefix",
        "target_timestamp",
        "windows_json",
        "target_before_digest",
        "target_after_digest",
    ]
    targets: list[Target] = []
    for row in pq.read_table(eligibility, columns=columns).to_pylist():
        if row["max_eligible_k"] is None or row["max_eligible_k"] < config.minimum_k:
            continue
        key = (row["server_id"], row["tool_name"])
        if key not in evidence or key not in mapping:
            raise ValueError(f"eligible target lacks evidence or mapping: {key}")
        if not (
            evidence[key]["target_change_id"]
            == int(mapping[key]["target_change_id"])
            == int(row["target_change_id"])
        ):
            raise ValueError(f"target change disagreement across inputs: {key}")
        windows = json.loads(row["windows_json"])
        if not isinstance(windows, dict):
            raise ValueError(f"malformed windows JSON for {key}")
        window = windows.get(str(min(row["max_eligible_k"], config.max_window_k)))
        if not window or not window.get("eligible"):
            raise ValueError(f"model-visible window not eligible for {key}")
        hashes = tuple(state["definition_hash"] for state in window["states"])
        if any(not value for value in hashes):
            raise ValueError(f"window state lacks a definition hash: {key}")
        targets.append(
            Target(
                key=key,
                server_id=row["server_id"],
                tool_name=row["tool_name"],
                target_change_id=int(row["target_change_id"]),
                source_type=row["source_type"],
                max_k=row["max_eligible_k"],
                cluster_id=row["cluster_id"],
                exact_cluster=row["exact_cluster"],
                normalized_cluster=row["normalized_cluster"],
                representative=bool(row["is_representative"]),
                repository=row["repository"],
                package_identity=row["package_identity"],
                namespace=row["publisher_name_prefix"] or None,
                timestamp=row["target_timestamp"],
                secondary=(
                    row["source_type"] == config.secondary_source_type
                    and row["max_eligible_k"] >= config.secondary_minimum_k
                ),
                window_hashes=hashes,
                evidence=evidence[key],
                before_digest=row["target_before_digest"],
                after_digest=row["target_after_digest"],
            )
        )
    keys = {target.key for target in targets}
    if len(keys) != len(targets):
        raise ValueError("duplicate eligible target identity")
    if keys != set(evidence) or keys != set(mapping):
        raise ValueError(
            "identity sets differ: eligibility "
            f"{len(keys)}, evidence {len(evidence)}, mapping {len(mapping)}"
        )
    if len(targets) != config.expected_primary_targets:
        raise ValueError(
            f"primary population {len(targets)} differs from the configured "
            f"snapshot verification value {config.expected_primary_targets}"
        )
    targets.sort(key=lambda target: target.key)
    return targets


def pair_hashes(config: PartitionConfig) -> dict[Key, tuple[str | None, str | None]]:
    rows = pq.read_table(
        config.inputs["mapping_file"],
        columns=[
            "server_id",
            "tool_name",
            "before_definition_hash",
            "after_definition_hash",
        ],
    ).to_pylist()
    return {
        (row["server_id"], row["tool_name"]): (
            row["before_definition_hash"],
            row["after_definition_hash"],
        )
        for row in rows
    }


def definition_index(config: PartitionConfig, root: Path) -> Path:
    """The definition index recorded, with its SHA-256, by the Activity 03.01
    evidence manifest.  Resolving it from that provenance (rather than a
    second configured path) guarantees the same index and verifies it."""
    manifest = json.loads(
        (config.inputs["evidence_dir"] / "manifest.json").read_text("utf-8")
    )
    recorded = {
        path: digest
        for path, digest in manifest.get("inputs_sha256", {}).items()
        if path.endswith(".sqlite")
    }
    if len(recorded) != 1:
        raise ValueError(f"evidence manifest must record one index: {recorded}")
    ((path, digest),) = recorded.items()
    index = root / path
    if sha256_file(index) != digest:
        raise ValueError(f"definition index differs from recorded hash: {index}")
    return index


# --------------------------------------------------------------------------
# Identity and grouping


def source_identity(target: Target) -> tuple[str | None, str]:
    """Accepted 03.01 rule: exact owner/repository URL, else the lowercased
    package name; never a claim of ownership.  Unknown never links."""
    if target.repository and _REPOSITORY.match(target.repository):
        return target.repository.rstrip("/").lower(), "repository_url"
    if target.package_identity:
        return target.package_identity.lower(), "package_name"
    return None, "unknown"


def normalized_identities(target: Target) -> tuple[str, ...]:
    """Sensitivity-only (``g2_normalized``): both the repository and an
    ecosystem-qualified package edge, with scheme, ``www.``, trailing slash
    and ``.git`` normalized.  Not the accepted G2 semantics."""
    values = []
    if target.repository and _REPOSITORY.match(target.repository):
        value = target.repository.rstrip("/").lower()
        value = re.sub(r"^http://", "https://", value).replace("://www.", "://")
        values.append(value.removesuffix(".git"))
    if target.package_identity:
        values.append(f"{target.source_type}:{target.package_identity.lower()}")
    return tuple(values)


def components(
    targets: list[Target],
    policy: str,
    history_edges: Mapping[str, Iterable[Key]] | None = None,
) -> dict[Key, str]:
    """Transitive protected components under one named grouping policy."""
    if policy not in POLICIES:
        raise ValueError(f"unknown grouping policy {policy}")
    if policy.endswith("_plus") and history_edges is None:
        raise ValueError(f"{policy} requires historical-overlap edges")
    parent = {target.key: target.key for target in targets}

    def find(node: Key) -> Key:
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    def union(left: Key, right: Key) -> None:
        left, right = find(left), find(right)
        if left != right:
            parent[max(left, right)] = min(left, right)

    index: dict[tuple[str, str], list[Key]] = defaultdict(list)
    for target in targets:
        index[("server", target.server_id)].append(target.key)
        index[("cluster", target.cluster_id)].append(target.key)
        if policy == "g2_normalized":
            for value in normalized_identities(target):
                index[("identity", value)].append(target.key)
        elif policy != "g1":
            value, _ = source_identity(target)
            if value:
                index[("identity", value)].append(target.key)
        if policy in {"g3", "g3_plus"} and target.namespace:
            index[("namespace", target.namespace.lower())].append(target.key)
    if policy.endswith("_plus") and history_edges is not None:
        known = set(parent)
        for value, keys in history_edges.items():
            index[("history", value)].extend(key for key in keys if key in known)
    for keys in index.values():
        for key in keys[1:]:
            union(keys[0], key)
    leaders = {key: find(key) for key in parent}
    names = {
        leader: f"g{number:06d}"
        for number, leader in enumerate(sorted(set(leaders.values())), 1)
    }
    return {key: names[leader] for key, leader in leaders.items()}


class DefinitionLookup(Protocol):
    def lookup(
        self, digest: str | None, name: str
    ) -> tuple[str, str | None, dict | None]: ...


def _canonical(tool: Mapping) -> str:
    return json.dumps(tool, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _is_generic(tool: Mapping, max_description_chars: int) -> bool:
    description = tool.get("description")
    description = description.strip() if isinstance(description, str) else ""
    schema = tool.get("inputSchema")
    properties = schema.get("properties") if isinstance(schema, Mapping) else None
    return len(description) < max_description_chars and not properties


def history_overlap(
    targets: list[Target],
    store: DefinitionLookup,
    window_digests: Mapping[Key, Mapping[str, str]],
    max_description_chars: int,
) -> tuple[dict[str, list[Key]], list[dict]]:
    """Exact complete historical definitions shared across G2 groups.

    Returns meaningful-overlap edges (hash -> targets) and an audit row per
    shared hash.  A hash is generic, and adds no edge, only when its
    definition has an almost empty description and no input properties.
    """
    g2 = components(targets, "g2")
    holders: dict[str, list[Key]] = defaultdict(list)
    for target in targets:
        for value in dict.fromkeys(target.window_hashes):
            holders[value].append(target.key)
    by_key = {target.key: target for target in targets}
    edges: dict[str, list[Key]] = {}
    rows = []
    for value, keys in sorted(holders.items()):
        if len({g2[key] for key in keys}) < 2:
            continue
        holder = keys[0]
        status, found, tool = store.lookup(
            window_digests[holder][value], by_key[holder].tool_name
        )
        if status != "present" or found != value or tool is None:
            raise ValueError(f"shared historical definition unresolvable: {value}")
        generic = _is_generic(tool, max_description_chars)
        if not generic:
            edges[value] = sorted(keys)
        description = tool.get("description")
        rows.append(
            {
                "definition_hash": value,
                "tool_names": ";".join(sorted({key[1] for key in keys})),
                "servers": len({key[0] for key in keys}),
                "targets": len(keys),
                "g2_groups": len({g2[key] for key in keys}),
                "target_ids": ";".join(f"{s}:{t}" for s, t in sorted(keys)),
                "definition_chars": len(_canonical(tool)),
                "description_chars": len(description)
                if isinstance(description, str)
                else 0,
                "is_target_definition_of_any": any(
                    by_key[key].window_hashes[-1] == value for key in keys
                ),
                "meaningful": not generic,
                "treatment": "g2_plus_edge" if not generic else "generic_no_edge",
            }
        )
    return edges, rows


def definition_profiles(
    targets: list[Target], store: DefinitionLookup
) -> dict[Key, dict[str, object]]:
    """After-definition length and top-level modification type, resolved from
    the checksum-verified definition store; unresolvable values stay null."""
    names = {
        "description": "description",
        "inputSchema": "input_schema",
        "outputSchema": "output_schema",
        "annotations": "annotations",
        "title": "title",
        "name": "name",
    }
    profiles = {}
    for target in targets:
        _, _, before = store.lookup(target.before_digest, target.tool_name)
        _, _, after = store.lookup(target.after_digest, target.tool_name)
        if after is None:
            profiles[target.key] = {"definition_chars": None, "modification": None}
            continue
        if before is None:
            modification = "unavailable_before"
        else:
            changed = {
                names.get(name, "other")
                for name in set(before) | set(after)
                if before.get(name) != after.get(name)
            }
            modification = "+".join(sorted(changed)) or "no_top_level_change"
        profiles[target.key] = {
            "definition_chars": len(_canonical(after)),
            "modification": modification,
        }
    return profiles


# --------------------------------------------------------------------------
# Exposure register


def read_exposure_register(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != REGISTER_COLUMNS:
            raise ValueError(f"exposure register columns must be {REGISTER_COLUMNS}")
        rows = list(reader)
    seen = set()
    for row in rows:
        if row["exposure_id"] in seen or not row["exposure_id"]:
            raise ValueError(f"missing or duplicate exposure ID {row['exposure_id']}")
        seen.add(row["exposure_id"])
        if row["exposure_type"] not in EXPOSURE_TYPES:
            raise ValueError(f"{row['exposure_id']}: unknown exposure type")
        if row["materiality"] not in {"material", "non_material"}:
            raise ValueError(f"{row['exposure_id']}: unknown materiality")
        if row["required_treatment"] not in {"pin_train", "none"}:
            raise ValueError(f"{row['exposure_id']}: unknown treatment")
        if (row["materiality"] == "material") != (
            row["required_treatment"] == "pin_train"
        ):
            raise ValueError(f"{row['exposure_id']}: material exposures are pinned")
        if (row["exposure_type"] == "aggregate_analysis") == bool(row["server_id"]):
            raise ValueError(
                f"{row['exposure_id']}: only aggregate entries lack a server"
            )
    return rows


def material_servers(register: list[dict]) -> list[str]:
    return sorted(
        {row["server_id"] for row in register if row["materiality"] == "material"}
    )


# --------------------------------------------------------------------------
# Allocation


@dataclass(frozen=True)
class GroupProfile:
    group_id: str
    size: int
    contributions: Mapping[str, int]
    pinned: str | None
    pin_reasons: tuple[str, ...]


def group_profiles(
    targets: list[Target],
    groups: Mapping[Key, str],
    objectives: Iterable[Objective],
    pins: Mapping[str, tuple[str, tuple[str, ...]]],
) -> list[GroupProfile]:
    members: dict[str, list[Target]] = defaultdict(list)
    for target in targets:
        members[groups[target.key]].append(target)
    profiles = []
    for group_id in sorted(members):
        group = members[group_id]
        contributions = {}
        for objective in objectives:
            if objective.unit == "group":
                value = int(GROUP_OBJECTIVES[objective.name](group))
            else:
                value = sum(TARGET_OBJECTIVES[objective.name](t) for t in group)
            if value:
                contributions[objective.name] = value
        pinned, reasons = pins.get(group_id, (None, ()))
        profiles.append(
            GroupProfile(group_id, len(group), contributions, pinned, reasons)
        )
    return profiles


@dataclass
class AllocationResult:
    assignment: dict[str, str]
    loss: float
    passes: int
    converged: bool
    active_objectives: list[str]
    rare_objectives: dict[str, int]


class _State:
    """Incremental objective state for whole-group placements."""

    def __init__(
        self,
        profiles: list[GroupProfile],
        objectives: list[Objective],
        ratios: Mapping[str, float],
        evidence_ratio: Mapping[str, float],
        settings: AllocationSettings,
    ) -> None:
        self.settings = settings
        populations = Counter()
        for profile in profiles:
            populations.update(profile.contributions)
        self.rare = {
            o.name: populations[o.name]
            for o in objectives
            if populations[o.name] < settings.minimum_objective_population
        }
        self.objectives = {
            o.name: o for o in objectives if o.name not in self.rare and o.weight > 0
        }
        self.population = {name: populations[name] for name in self.objectives}
        self.target = {
            name: ratios if o.ratio == "overall" else evidence_ratio
            for name, o in self.objectives.items()
        }
        self.counts = {name: dict.fromkeys(PARTITIONS, 0) for name in self.objectives}
        self.ratios = ratios
        self.total_targets = sum(profile.size for profile in profiles)
        self.sizes = {part: Counter() for part in PARTITIONS}
        self.targets = dict.fromkeys(PARTITIONS, 0)

    def objective_loss(self, name: str, counts: Mapping[str, int]) -> float:
        objective = self.objectives[name]
        total = self.population[name]
        loss = 0.0
        for part in PARTITIONS:
            deviation = abs(counts[part] / total - self.target[name][part])
            loss += objective.weight * deviation
            if objective.tolerance is not None and deviation > objective.tolerance:
                loss += self.settings.tolerance_penalty * (
                    deviation - objective.tolerance
                )
        return loss

    def concentration(self, part: str, sizes: Counter, targets: int) -> float:
        # Measured against the partition's planned size (ratio x population),
        # not its current size: otherwise the first group placed into an empty
        # held-out partition is maximally penalized and none is ever seeded.
        if part not in HELDOUT or targets == 0:
            return 0.0
        top = max(size for size, count in sizes.items() if count > 0)
        planned = self.ratios[part] * self.total_targets
        excess = top / planned - self.settings.concentration_cap
        return self.settings.concentration_weight * max(0.0, excess)

    def delta(self, profile: GroupProfile, source: str | None, dest: str) -> float:
        change = 0.0
        for name, value in profile.contributions.items():
            if name not in self.objectives:
                continue
            before = self.counts[name]
            after = dict(before)
            if source is not None:
                after[source] -= value
            after[dest] += value
            change += self.objective_loss(name, after) - self.objective_loss(
                name, before
            )
        for part, sign in ((source, -1), (dest, 1)):
            if part is None:
                continue
            sizes = Counter(self.sizes[part])
            sizes[profile.size] += sign
            change += self.concentration(
                part, sizes, self.targets[part] + sign * profile.size
            ) - self.concentration(part, self.sizes[part], self.targets[part])
        return change

    def apply(self, profile: GroupProfile, source: str | None, dest: str) -> None:
        for name, value in profile.contributions.items():
            if name in self.objectives:
                if source is not None:
                    self.counts[name][source] -= value
                self.counts[name][dest] += value
        if source is not None:
            self.sizes[source][profile.size] -= 1
            self.targets[source] -= profile.size
        self.sizes[dest][profile.size] += 1
        self.targets[dest] += profile.size

    def loss(self) -> float:
        total = sum(self.objective_loss(n, c) for n, c in self.counts.items())
        return total + sum(
            self.concentration(part, self.sizes[part], self.targets[part])
            for part in PARTITIONS
        )


def allocate(
    profiles: list[GroupProfile],
    objectives: Iterable[Objective],
    ratios: Mapping[str, float],
    evidence_ratio: Mapping[str, float],
    settings: AllocationSettings,
) -> AllocationResult:
    """Deterministic whole-group allocation.

    Pinned groups are placed first.  Remaining groups are placed greedily,
    largest first (ties by group ID), into the partition that most reduces the
    loss.  Improvement then alternates: single-group moves in group-ID order
    while any strictly reduces the loss; once none does, the single best
    loss-reducing swap between two large groups (size >= swap_min_group_size)
    in different partitions; stop when neither improves.

    The loss sums, per active objective, its weight times the absolute share
    deviation from its own population's target ratio, a heavy penalty for any
    deviation beyond the objective's tolerance, and a penalty when a held-out
    partition's largest group exceeds the configured share of that partition's
    planned size (ratio x population).  No randomness is used.
    """
    state = _State(profiles, list(objectives), ratios, evidence_ratio, settings)
    assignment: dict[str, str] = {}
    for profile in profiles:
        if profile.pinned:
            state.apply(profile, None, profile.pinned)
            assignment[profile.group_id] = profile.pinned
    free = [profile for profile in profiles if not profile.pinned]
    for profile in sorted(free, key=lambda p: (-p.size, p.group_id)):
        best = min(PARTITIONS, key=lambda part: state.delta(profile, None, part))
        state.apply(profile, None, best)
        assignment[profile.group_id] = best
    # Single moves cannot rebalance large groups without overshooting, so
    # pairwise swaps between large groups follow each converged move phase.
    large = [p for p in free if p.size >= settings.swap_min_group_size]
    converged = False
    passes = 0
    for passes in range(1, settings.max_passes + 1):
        moved = 0
        for profile in free:
            current = assignment[profile.group_id]
            best_part, best_delta = current, -1e-12
            for part in PARTITIONS:
                if part == current:
                    continue
                change = state.delta(profile, current, part)
                if change < best_delta:
                    best_part, best_delta = part, change
            if best_part != current:
                state.apply(profile, current, best_part)
                assignment[profile.group_id] = best_part
                moved += 1
        if moved:
            continue
        best_swap, best_delta = None, -1e-12
        for index, left in enumerate(large):
            for right in large[index + 1 :]:
                a, b = assignment[left.group_id], assignment[right.group_id]
                if a == b:
                    continue
                first = state.delta(left, a, b)
                state.apply(left, a, b)
                change = first + state.delta(right, b, a)
                state.apply(left, b, a)
                if change < best_delta:
                    best_swap, best_delta = (left, right), change
        if best_swap is None:
            converged = True
            break
        left, right = best_swap
        a, b = assignment[left.group_id], assignment[right.group_id]
        state.apply(left, a, b)
        state.apply(right, b, a)
        assignment[left.group_id], assignment[right.group_id] = b, a
    return AllocationResult(
        assignment,
        state.loss(),
        passes,
        converged,
        sorted(state.objectives),
        state.rare,
    )


def resolve_pins(
    targets: list[Target],
    groups: Mapping[Key, str],
    register: list[dict],
    config: PartitionConfig,
    identity_pins: Iterable[tuple[str, str, str]] | None = None,
) -> dict[str, tuple[str, tuple[str, ...]]]:
    """Pin whole components: materially exposed servers, then configured
    identities.  Conflicting pins abort rather than silently choosing."""
    pins: dict[str, tuple[str, tuple[str, ...]]] = {}

    def pin(group: str, part: str, reason: str) -> None:
        if group in pins and pins[group][0] != part:
            raise ValueError(
                f"conflicting pins for {group}: {pins[group][0]} vs {part} ({reason})"
            )
        current = pins.get(group, (part, ()))[1]
        pins[group] = (part, tuple(sorted(set(current) | {reason})))

    material = {
        row["server_id"]: row["exposure_id"]
        for row in register
        if row["materiality"] == "material"
    }
    for target in targets:
        if target.server_id in material:
            pin(
                groups[target.key],
                config.material_partition,
                material[target.server_id],
            )
    for identity, part, _ in (
        config.identity_pins if identity_pins is None else identity_pins
    ):
        matched = [t for t in targets if source_identity(t)[0] == identity]
        if not matched:
            raise ValueError(f"pinned identity has no eligible target: {identity}")
        for target in matched:
            pin(groups[target.key], part, f"identity:{identity}")
    return pins


# --------------------------------------------------------------------------
# Reporting


def _share(part: int, whole: int) -> float | None:
    return round(part / whole, 6) if whole else None


def _quantile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    values = sorted(values)
    return values[min(len(values) - 1, int(q * (len(values) - 1) + 0.5))]


def target_partitions(
    targets: list[Target], groups: Mapping[Key, str], assignment: Mapping[str, str]
) -> dict[Key, str]:
    return {target.key: assignment[groups[target.key]] for target in targets}


def objective_rows(
    label: str,
    profiles: list[GroupProfile],
    assignment: Mapping[str, str],
    objectives: Iterable[Objective],
    ratios: Mapping[str, float],
    evidence_ratio: Mapping[str, float],
    settings: AllocationSettings,
) -> list[dict]:
    rows = []
    for objective in objectives:
        counts = Counter()
        for profile in profiles:
            counts[assignment[profile.group_id]] += profile.contributions.get(
                objective.name, 0
            )
        total = sum(counts.values())
        target = ratios if objective.ratio == "overall" else evidence_ratio
        rare = total < settings.minimum_objective_population
        for part in PARTITIONS:
            share = counts[part] / total if total else None
            deviation = None if share is None else share - target[part]
            rows.append(
                {
                    "candidate": label,
                    "objective": objective.name,
                    "unit": objective.unit,
                    "priority": objective.priority,
                    "population": total,
                    "status": "rare_not_optimized" if rare else "optimized",
                    "partition": part,
                    "count": counts[part],
                    "target_share": target[part],
                    "actual_share": None if share is None else round(share, 6),
                    "deviation": None if deviation is None else round(deviation, 6),
                    "tolerance": objective.tolerance,
                    "within_tolerance": None
                    if objective.tolerance is None or deviation is None
                    else abs(deviation) <= objective.tolerance + 1e-12,
                }
            )
    return rows


def partition_summary(
    targets: list[Target],
    groups: Mapping[Key, str],
    partition: Mapping[Key, str],
    definitions: Mapping[Key, Mapping[str, object]],
    exposed_groups: set[str],
) -> list[dict]:
    """Per-partition descriptive statistics; overlapping strata never summed."""
    rows = []
    group_sizes = Counter(groups.values())
    for part in PARTITIONS:
        subset = [t for t in targets if partition[t.key] == part]
        part_groups = Counter(groups[t.key] for t in subset)
        sizes = sorted(part_groups.values(), reverse=True)
        identities = Counter(source_identity(t)[1] for t in subset)
        lengths = [
            definitions[t.key]["definition_chars"]
            for t in subset
            if definitions.get(t.key, {}).get("definition_chars") is not None
        ]
        timestamps = sorted(t.timestamp for t in subset)
        history = [t.max_k for t in subset]
        secondary = [t for t in subset if t.secondary]
        row = {
            "partition": part,
            "primary_targets": len(subset),
            "primary_target_share": _share(len(subset), len(targets)),
            "protected_groups": len(part_groups),
            "protected_group_share": _share(len(part_groups), len(group_sizes)),
            "secondary_targets": len(secondary),
            "secondary_inherited_groups": len({groups[t.key] for t in secondary}),
            "duplicate_representatives": sum(t.representative for t in subset),
            "unique_servers": len({t.server_id for t in subset}),
            "repository_identities": len(
                {
                    source_identity(t)[0]
                    for t in subset
                    if source_identity(t)[1] == "repository_url"
                }
            ),
            "package_identities": len(
                {
                    source_identity(t)[0]
                    for t in subset
                    if source_identity(t)[1] == "package_name"
                }
            ),
            "unknown_identity_targets": identities["unknown"],
            "remote_targets": sum(t.source_type == "remote" for t in subset),
            "npm_targets": sum(t.source_type == "npm" for t in subset),
            "pypi_targets": sum(t.source_type == "pypi" for t in subset),
            "history_k_median": statistics.median(history) if history else None,
            "history_k_p90": _quantile(history, 0.9),
            "history_k_max": max(history, default=None),
            "definition_chars_available": len(lengths),
            "definition_chars_median": statistics.median(lengths) if lengths else None,
            "definition_chars_p90": _quantile(lengths, 0.9),
            "observation_first": timestamps[0] if timestamps else None,
            "observation_median": timestamps[len(timestamps) // 2]
            if timestamps
            else None,
            "observation_last": timestamps[-1] if timestamps else None,
            "largest_group_targets": sizes[0] if sizes else 0,
            "largest_group_share": _share(sizes[0], len(subset)) if sizes else None,
            "top3_group_share": _share(sum(sizes[:3]), len(subset)) if sizes else None,
            "top10_group_share": _share(sum(sizes[:10]), len(subset))
            if sizes
            else None,
            "materially_exposed_groups": len(set(part_groups) & exposed_groups),
        }
        for band in ("1", "2_5", "6_20", "21_plus"):
            row[f"groups_size_{band}"] = sum(
                _size_band(size) == band for size in part_groups.values()
            )
        for name, predicate in STRATA.items():
            members = [t for t in subset if predicate(t.evidence)]
            row[f"{name}_targets"] = len(members)
            row[f"{name}_groups"] = len({groups[t.key] for t in members})
        rows.append(row)
    return rows


def evidence_distribution(
    targets: list[Target], groups: Mapping[Key, str], partition: Mapping[Key, str]
) -> list[dict]:
    rows = []
    for name, predicate in STRATA.items():
        members = [t for t in targets if predicate(t.evidence)]
        total_groups = Counter(groups[t.key] for t in members)
        top_group, top_size = (
            min(total_groups.items(), key=lambda item: (-item[1], item[0]))
            if total_groups
            else (None, 0)
        )
        for part in PARTITIONS:
            subset = [t for t in members if partition[t.key] == part]
            part_groups = Counter(groups[t.key] for t in subset)
            largest = (
                min(part_groups.items(), key=lambda item: (-item[1], item[0]))
                if part_groups
                else (None, 0)
            )
            rows.append(
                {
                    "stratum": name,
                    "partition": part,
                    "stratum_targets": len(members),
                    "stratum_groups": len(total_groups),
                    "targets": len(subset),
                    "target_share_of_stratum": _share(len(subset), len(members)),
                    "groups": len(part_groups),
                    "group_share_of_stratum": _share(
                        len(part_groups), len(total_groups)
                    ),
                    "largest_contributing_group": largest[0],
                    "largest_group_targets": largest[1],
                    "largest_group_share_of_stratum": _share(largest[1], len(members)),
                    "stratum_largest_group": top_group,
                    "stratum_largest_group_share": _share(top_size, len(members)),
                    "stratum_largest_group_partition": partition[
                        next(t.key for t in members if groups[t.key] == top_group)
                    ]
                    if top_group
                    else None,
                }
            )
    return rows


def distribution_rows(
    targets: list[Target],
    groups: Mapping[Key, str],
    partition: Mapping[Key, str],
    definitions: Mapping[Key, Mapping[str, object]],
) -> list[dict]:
    sizes = Counter(groups.values())

    def length_band(target: Target) -> str:
        value = definitions.get(target.key, {}).get("definition_chars")
        if value is None:
            return "unavailable"
        for bound, name in ((500, "lt500"), (2000, "500_1999"), (5000, "2000_4999")):
            if value < bound:
                return name
        return "ge5000"

    dimensions: dict[str, Callable[[Target], str]] = {
        "source_type": lambda t: t.source_type,
        "history_length_band": lambda t: _history_band(t.max_k),
        "observation_month": lambda t: t.timestamp[:7],
        "definition_length_band": length_band,
        "modification_type": lambda t: str(
            definitions.get(t.key, {}).get("modification") or "unavailable"
        ),
        "group_size_band": lambda t: _size_band(sizes[groups[t.key]]),
        "identity_status": lambda t: source_identity(t)[1],
    }
    rows = []
    for dimension, bucket in dimensions.items():
        cells: dict[tuple[str, str], list[Target]] = defaultdict(list)
        for target in targets:
            cells[(bucket(target), partition[target.key])].append(target)
        for value in sorted({key[0] for key in cells}):
            for part in PARTITIONS:
                members = cells.get((value, part), [])
                rows.append(
                    {
                        "dimension": dimension,
                        "value": value,
                        "partition": part,
                        "targets": len(members),
                        "groups": len({groups[t.key] for t in members}),
                    }
                )
    return rows


def grouping_rows(
    targets: list[Target],
    policies: Mapping[str, Mapping[Key, str]],
    history_edges: Mapping[str, list[Key]],
) -> list[dict]:
    """Group structure per policy.  Inherited secondary groups are full-
    population components touching the secondary cohort (relevant to shared
    assignments); recomputed groups re-run the policy on the subset only."""
    secondary = [t for t in targets if t.secondary]
    rows = []
    for name, mapping in policies.items():
        sizes = sorted(Counter(mapping.values()).values(), reverse=True)
        recomputed = components(secondary, name, history_edges)
        rows.append(
            {
                "policy": name,
                "targets": len(targets),
                "groups": len(sizes),
                "singleton_groups": sum(size == 1 for size in sizes),
                "largest_group_targets": sizes[0],
                "largest_group_share": _share(sizes[0], len(targets)),
                "top10_group_share": _share(sum(sizes[:10]), len(targets)),
                "introduced_warden_groups": len(
                    {
                        mapping[t.key]
                        for t in targets
                        if STRATA["introduced_warden"](t.evidence)
                    }
                ),
                "introduced_or_modified_groups": len(
                    {
                        mapping[t.key]
                        for t in targets
                        if STRATA["introduced_or_modified"](t.evidence)
                    }
                ),
                "secondary_targets": len(secondary),
                "secondary_inherited_groups": len({mapping[t.key] for t in secondary}),
                "secondary_recomputed_subset_groups": len(set(recomputed.values())),
            }
        )
    return rows


def _write_csv(path: Path, rows: list[dict]) -> None:
    columns = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", "utf-8")


# --------------------------------------------------------------------------
# Orchestration


def _validator_sources(targets: list[Target]) -> list[dict]:
    return [
        {
            "server_id": t.server_id,
            "tool_name": t.tool_name,
            "target_change_id": t.target_change_id,
            "source_type": t.source_type,
            "max_eligible_k": t.max_k,
            "cluster_id": t.cluster_id,
            "exact_cluster": t.exact_cluster,
            "normalized_cluster": t.normalized_cluster,
            "repository": t.repository,
            "package_identity": t.package_identity,
            "is_representative": t.representative,
        }
        for t in targets
    ]


def assignment_rows(
    targets: list[Target],
    groups: Mapping[Key, str],
    g2: Mapping[Key, str],
    partition: Mapping[Key, str],
    register: list[dict],
    version: str,
) -> list[dict]:
    exposure = defaultdict(list)
    for row in register:
        if row["materiality"] == "material":
            exposure[row["server_id"]].append(row["exposure_id"])
    exposed_groups = {
        groups[t.key]: ";".join(exposure[t.server_id])
        for t in targets
        if t.server_id in exposure
    }
    rows = []
    for t in targets:
        identity, status = source_identity(t)
        rows.append(
            {
                "target_id": f"{t.server_id}:{t.tool_name}",
                "server_id": t.server_id,
                "tool_name": t.tool_name,
                "target_change_id": t.target_change_id,
                "protected_group_id": groups[t.key],
                "g2_group_id": g2[t.key],
                "existing_duplicate_cluster_id": t.cluster_id,
                "duplicate_representative": t.representative,
                "source_identity": identity,
                "source_identity_status": status,
                "deployment_type": t.source_type,
                "eligible_history_length": t.max_k,
                "primary_cohort": True,
                "secondary_cohort": t.secondary,
                "material_exposure_ids": exposed_groups.get(groups[t.key]),
                "partition": partition[t.key],
                "partition_version": version,
            }
        )
    return rows


def _validate(
    rows: list[dict],
    targets: list[Target],
    config: PartitionConfig,
    pairs: Mapping[Key, tuple[str | None, str | None]],
    register: list[dict],
    history_protected: bool,
) -> dict:
    return validate_partition(
        rows,
        _validator_sources(targets),
        secondary_source_type=config.secondary_source_type,
        secondary_minimum_k=config.secondary_minimum_k,
        history_hashes={t.key: t.window_hashes for t in targets},
        history_is_protected=history_protected,
        pair_hashes=pairs,
        exposure_pins={
            server: config.material_partition for server in material_servers(register)
        },
    )


def adequacy(
    summary: list[dict], objectives: list[dict], selection: Mapping
) -> tuple[bool, list[str], int]:
    """Predefined label-free adequacy; returns (adequate, reasons, breaches)."""
    by_part = {row["partition"]: row for row in summary}
    reasons = []
    for part in HELDOUT:
        if by_part[part]["protected_groups"] < selection["min_heldout_groups"]:
            reasons.append(f"{part}: fewer than min_heldout_groups")
        if (
            by_part[part]["introduced_warden_groups"]
            < selection["min_heldout_evidence_groups"][part]
        ):
            reasons.append(f"{part}: too few introduced-evidence groups")
        if (
            by_part[part]["secondary_inherited_groups"]
            < selection["min_heldout_secondary_groups"]
        ):
            reasons.append(f"{part}: too few secondary groups")
    breaches = sum(
        row["within_tolerance"] is False
        and row["priority"] == "high"
        and row["status"] == "optimized"
        for row in objectives
    )
    return not reasons, reasons, breaches


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], check=True, capture_output=True, text=True
    ).stdout.strip()


def run_partitioning(config_path: Path, output_dir: Path) -> dict:
    """Generate one provisional candidate and its full evidence set."""
    from .index import DefinitionStore  # deferred: opening verifies 13 GB

    config = load_config(config_path)
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(f"refusing to overwrite non-empty {output_dir}")
    for name, path in config.inputs.items():
        if not path.exists():
            raise FileNotFoundError(f"input {name} missing: {path}")
    root = config_path.resolve().parents[2]

    def rel(path: Path) -> str:
        return str(path.resolve().relative_to(root))

    targets = read_targets(config)
    pairs = pair_hashes(config)
    register = read_exposure_register(config.inputs["exposure_register"])
    summary_path = config.inputs["evidence_dir"] / "summary.json"
    expected_queue = json.loads(summary_path.read_text("utf-8"))[
        "candidate_queue_reconciliation"
    ]["candidate_queue"]
    queue = sum(_in_queue(t.evidence) for t in targets)
    if queue != expected_queue:
        raise ValueError(f"candidate queue {queue} != Activity 03.01 {expected_queue}")

    digests: dict[Key, dict[str, str]] = {}
    eligibility = pq.read_table(
        config.inputs["eligibility_dir"] / "tool_eligibility.parquet",
        columns=["server_id", "tool_name", "max_eligible_k", "windows_json"],
    ).to_pylist()
    by_key = {t.key: t for t in targets}
    for row in eligibility:
        key = (row["server_id"], row["tool_name"])
        if key in by_key:
            window = json.loads(row["windows_json"])[
                str(min(row["max_eligible_k"], config.max_window_k))
            ]
            digests[key] = {
                state["definition_hash"]: state["toolset_digest"]
                for state in window["states"]
            }
    index_path = definition_index(config, root)
    with DefinitionStore(index_path, config.inputs["toolsets"]) as store:
        edges, overlap_rows = history_overlap(
            targets, store, digests, config.generic_max_description_chars
        )
        definitions = definition_profiles(targets, store)

    policies = {
        name: components(targets, name, edges) for name in config.comparison_policies
    }
    for name in ("g2", config.candidate_policy, "g3_plus"):
        policies.setdefault(name, components(targets, name, edges))
    groups = policies[config.candidate_policy]
    g2 = policies["g2"]
    history_protected = config.candidate_policy.endswith("_plus")
    pins = resolve_pins(targets, groups, register, config)
    exposed_groups = {
        groups[t.key] for t in targets if t.server_id in material_servers(register)
    }
    profiles = group_profiles(targets, groups, config.objectives, pins)

    candidates = {}
    for label, ratios in config.candidates.items():
        result = allocate(
            profiles, config.objectives, ratios, config.evidence_ratio, config.settings
        )
        partition = target_partitions(targets, groups, result.assignment)
        rows = assignment_rows(targets, groups, g2, partition, register, config.version)
        validation = _validate(
            rows, targets, config, pairs, register, history_protected
        )
        summary = partition_summary(
            targets, groups, partition, definitions, exposed_groups
        )
        objectives = objective_rows(
            label,
            profiles,
            result.assignment,
            config.objectives,
            ratios,
            config.evidence_ratio,
            config.settings,
        )
        adequate, reasons, breaches = adequacy(summary, objectives, config.selection)
        candidates[label] = {
            "result": result,
            "partition": partition,
            "rows": rows,
            "validation": validation,
            "summary": summary,
            "objectives": objectives,
            "adequate": adequate and validation["hard_checks_passed"],
            "reasons": reasons
            + ([] if validation["hard_checks_passed"] else ["hard validation failed"]),
            "breaches": breaches,
        }
    adequate = [label for label, c in candidates.items() if c["adequate"]]
    if config.preferred_ratio in adequate:
        selected = config.preferred_ratio
    elif adequate:
        selected = min(
            adequate,
            key=lambda label: (
                candidates[label]["breaches"],
                candidates[label]["result"].loss,
                label,
            ),
        )
    else:
        selected = None
    chosen = candidates[selected or config.preferred_ratio]

    ratio_rows = []
    for label, candidate in candidates.items():
        by_part = {row["partition"]: row for row in candidate["summary"]}
        row = {
            "ratio": label,
            "selected": label == selected,
            "adequate": candidate["adequate"],
            "inadequacy_reasons": "; ".join(candidate["reasons"]),
            "high_priority_tolerance_breaches": candidate["breaches"],
            "objective_loss": round(candidate["result"].loss, 6),
            "passes": candidate["result"].passes,
            "converged": candidate["result"].converged,
            "hard_checks_passed": candidate["validation"]["hard_checks_passed"],
        }
        for part in PARTITIONS:
            for metric in (
                "primary_targets",
                "protected_groups",
                "duplicate_representatives",
                "introduced_warden_targets",
                "introduced_warden_groups",
                "introduced_or_modified_targets",
                "introduced_or_modified_groups",
                "candidate_queue_targets",
                "candidate_queue_groups",
                "secondary_targets",
                "secondary_inherited_groups",
                "remote_targets",
                "npm_targets",
                "pypi_targets",
                "groups_size_1",
                "groups_size_2_5",
                "groups_size_6_20",
                "groups_size_21_plus",
                "largest_group_share",
                "materially_exposed_groups",
            ):
                row[f"{part}_{metric}"] = by_part[part][metric]
        ratio_rows.append(row)

    # Dominant-group placement sensitivity (not written as assignments).
    dominant_rows = []
    for identity, _, _ in config.identity_pins:
        for placement in PARTITIONS:
            alt_pins = resolve_pins(
                targets,
                groups,
                register,
                config,
                [(identity, placement, "sensitivity")],
            )
            alt_profiles = group_profiles(targets, groups, config.objectives, alt_pins)
            alt = allocate(
                alt_profiles,
                config.objectives,
                config.candidates[selected or config.preferred_ratio],
                config.evidence_ratio,
                config.settings,
            )
            alt_partition = target_partitions(targets, groups, alt.assignment)
            alt_summary = {
                row["partition"]: row
                for row in partition_summary(
                    targets, groups, alt_partition, definitions, exposed_groups
                )
            }
            members = [t for t in targets if source_identity(t)[0] == identity]
            dominant_rows.append(
                {
                    "identity": identity,
                    "placement": placement,
                    "component_targets": len(
                        [t for t in targets if groups[t.key] == groups[members[0].key]]
                    ),
                    "share_of_placement_partition": _share(
                        sum(
                            alt_partition[t.key] == placement
                            for t in targets
                            if groups[t.key] == groups[members[0].key]
                        ),
                        alt_summary[placement]["primary_targets"],
                    ),
                    "share_of_placement_secondary": _share(
                        sum(t.secondary for t in members),
                        alt_summary[placement]["secondary_targets"],
                    ),
                    "objective_loss": round(alt.loss, 6),
                    **{
                        f"{part}_{metric}": alt_summary[part][metric]
                        for part in PARTITIONS
                        for metric in (
                            "primary_targets",
                            "protected_groups",
                            "secondary_targets",
                            "secondary_inherited_groups",
                            "largest_group_share",
                        )
                    },
                }
            )

    # G3 sensitivity: a separately allocated namespace-disjoint candidate, and
    # the namespace-consistent subset of the selected candidate.
    g3 = policies["g3_plus" if history_protected else "g3"]
    g3_pins = resolve_pins(targets, g3, register, config)
    g3_profiles = group_profiles(targets, g3, config.objectives, g3_pins)
    g3_result = allocate(
        g3_profiles,
        config.objectives,
        config.candidates[selected or config.preferred_ratio],
        config.evidence_ratio,
        config.settings,
    )
    g3_partition = target_partitions(targets, g3, g3_result.assignment)
    g3_rows = assignment_rows(
        targets, g3, g2, g3_partition, register, f"{config.version}-g3-sensitivity"
    )
    g3_validation = _validate(
        g3_rows, targets, config, pairs, register, history_protected
    )
    spanning = defaultdict(set)
    for t in targets:
        spanning[g3[t.key]].add(chosen["partition"][t.key])
    conflicted = {group for group, parts in spanning.items() if len(parts) > 1}
    g3_summary_rows = [
        {
            "view": "selected_candidate_namespace_conflicts",
            "g3_components_spanning_partitions": len(conflicted),
            "targets_in_spanning_components": sum(
                g3[t.key] in conflicted for t in targets
            ),
            "namespace_consistent_subset_targets": sum(
                g3[t.key] not in conflicted for t in targets
            ),
        }
    ] + [
        {"view": f"g3_separate_candidate_{row['partition']}", **row}
        for row in partition_summary(
            targets,
            g3,
            g3_partition,
            definitions,
            {g3[t.key] for t in targets if t.server_id in material_servers(register)},
        )
    ]

    # Resolved exposure register.
    eligible_by_server = defaultdict(list)
    for t in targets:
        eligible_by_server[t.server_id].append(t)
    resolved = []
    for row in register:
        members = [
            t
            for t in eligible_by_server.get(row["server_id"], [])
            if not row["tool_name"] or t.tool_name == row["tool_name"]
        ]
        component = {groups[t.key] for t in members}
        component_targets = [t for t in targets if groups[t.key] in component]
        resolved.append(
            {
                **row,
                "eligible_targets_matched": len(members),
                "protected_group_ids": ";".join(sorted(component)),
                "component_targets": len(component_targets),
                "required_partition": config.material_partition
                if row["required_treatment"] == "pin_train"
                else "any",
                "actual_partitions": ";".join(
                    sorted({chosen["partition"][t.key] for t in component_targets})
                ),
                "population_status": "in_population"
                if members
                else ("aggregate" if not row["server_id"] else "not_in_k5_population"),
            }
        )

    output_dir.mkdir(parents=True, exist_ok=True)
    table = pa.Table.from_pylist(chosen["rows"])
    pq.write_table(
        table, output_dir / "partition_assignments.parquet", compression="zstd"
    )
    pq.write_table(
        pa.Table.from_pylist(g3_rows),
        output_dir / "g3_sensitivity_assignments.parquet",
        compression="zstd",
    )
    _write_csv(output_dir / "partition_statistics.csv", chosen["summary"])
    _write_csv(
        output_dir / "evidence_distribution.csv",
        evidence_distribution(targets, groups, chosen["partition"]),
    )
    _write_csv(
        output_dir / "distribution_breakdown.csv",
        distribution_rows(targets, groups, chosen["partition"], definitions),
    )
    _write_csv(
        output_dir / "objective_deviations.csv",
        [row for c in candidates.values() for row in c["objectives"]],
    )
    _write_csv(output_dir / "ratio_comparison.csv", ratio_rows)
    _write_csv(
        output_dir / "grouping_comparison.csv", grouping_rows(targets, policies, edges)
    )
    _write_csv(output_dir / "historical_overlap_audit.csv", overlap_rows)
    _write_csv(output_dir / "exposure_register_resolved.csv", resolved)
    _write_csv(output_dir / "dominant_placement_sensitivity.csv", dominant_rows)
    _write_csv(output_dir / "g3_sensitivity.csv", g3_summary_rows)
    _write_json(
        output_dir / "leakage_audit.json",
        {
            "selected_candidate": chosen["validation"],
            "ratio_candidates": {
                label: {
                    "hard_checks_passed": c["validation"]["hard_checks_passed"],
                    "blocking_failures": c["validation"]["blocking_failures"],
                }
                for label, c in candidates.items()
            },
            "g3_sensitivity_candidate": {
                "hard_checks_passed": g3_validation["hard_checks_passed"],
                "blocking_failures": g3_validation["blocking_failures"],
            },
        },
    )

    code_root = Path(__file__).resolve().parents[4]
    code = [
        Path(__file__).resolve(),
        Path(__file__).resolve().with_name("partition_validation.py"),
        code_root / "pipelines" / "histor_data_partitioning.py",
    ]
    eligibility_manifest = config.inputs["eligibility_dir"] / "manifest.json"
    evidence_manifest = config.inputs["evidence_dir"] / "manifest.json"
    with sqlite3.connect(
        index_path.resolve().as_uri() + "?mode=ro", uri=True
    ) as database:
        index_meta = dict(database.execute("SELECT key, value FROM metadata"))
    evidence_meta = json.loads(evidence_manifest.read_text("utf-8"))
    eligibility_meta = json.loads(eligibility_manifest.read_text("utf-8"))
    outputs = sorted(p for p in output_dir.iterdir() if p.is_file())
    counts = {row["partition"]: row for row in chosen["summary"]}
    manifest = {
        "activity": "Phase 03 / Activity 03.03 — Data Partitioning and Leakage "
        "Prevention",
        "partition_version": config.version,
        "status": config.status
        if chosen["validation"]["hard_checks_passed"]
        else "INVALID_HARD_VALIDATION_FAILURE",
        "freeze_state": "NOT_FROZEN; requires independent re-review, predecessor "
        "acceptance (Activities 03.01, 03.02) and owner acceptance",
        "selected_ratio": selected,
        "selection_rule": config.selection["rule"],
        "git_revision": _git("rev-parse", "HEAD"),
        "working_tree_status": _git("status", "--porcelain").splitlines(),
        "code_sha256": {
            str(path.relative_to(code_root)): sha256_file(path) for path in code
        },
        "configuration": config.raw,
        "configuration_path": rel(config_path),
        "configuration_sha256": sha256_file(config_path),
        "inputs_sha256": {
            rel(path): sha256_file(path)
            for path in (
                config.inputs["eligibility_dir"] / "tool_eligibility.parquet",
                eligibility_manifest,
                config.inputs["evidence_dir"] / "target_screening_evidence.parquet",
                summary_path,
                evidence_manifest,
                config.inputs["mapping_file"],
                config.inputs["exposure_register"],
                index_path,
            )
        },
        "toolsets_sha256_verified_by_definition_index": {
            rel(config.inputs["toolsets"]): index_meta.get("toolsets_sha256")
        },
        "eligibility_version": {
            "path": rel(config.inputs["eligibility_dir"]),
            "processing_version": eligibility_meta.get("processing_version"),
            "git_revision": eligibility_meta.get("git_revision"),
            "status": eligibility_meta.get("status"),
        },
        "activity_03_01_evidence_version": {
            "path": rel(config.inputs["evidence_dir"]),
            "git_revision": evidence_meta.get("git_revision"),
            "status": evidence_meta.get("status"),
        },
        "grouping_policy": {
            "candidate": config.candidate_policy,
            "definition": "G2 (server + accepted duplicate cluster + exact known "
            "repository/package identity) plus exact complete historical "
            "definitions shared within model-visible windows (k <= "
            f"{config.max_window_k}), excluding generic definitions"
            if history_protected
            else config.candidate_policy,
            "historical_overlap_edges": len(edges),
        },
        "algorithm": allocate.__doc__.strip(),
        "random_seed": None,
        "seed_statement": "Seed-free: no randomness is used anywhere.",
        "objectives": config.raw["objectives"],
        "allocation_settings": config.raw["allocation"],
        "counts": {
            "primary_targets": len(targets),
            "secondary_targets": sum(t.secondary for t in targets),
            "duplicate_representatives": sum(t.representative for t in targets),
            "protected_groups": len(set(groups.values())),
            "g2_groups": len(set(g2.values())),
            "by_partition": {
                part: {
                    key: counts[part][key]
                    for key in (
                        "primary_targets",
                        "protected_groups",
                        "secondary_targets",
                        "secondary_inherited_groups",
                        "duplicate_representatives",
                    )
                }
                for part in PARTITIONS
            },
        },
        "exposure_register_sha256": sha256_file(config.inputs["exposure_register"]),
        "materially_exposed": [
            {
                "exposure_id": row["exposure_id"],
                "server_id": row["server_id"],
                "protected_group_ids": row["protected_group_ids"],
                "component_targets": row["component_targets"],
                "treatment": row["required_treatment"],
                "actual_partitions": row["actual_partitions"],
                "approval_status": row["approval_status"],
            }
            for row in resolved
            if row["materiality"] == "material"
        ],
        "pins": {
            group: {"partition": p, "reasons": list(r)}
            for group, (p, r) in sorted(pins.items())
        },
        "validation": {
            "hard_checks_passed": chosen["validation"]["hard_checks_passed"],
            "blocking_failures": chosen["validation"]["blocking_failures"],
        },
        "outputs_sha256": {path.name: sha256_file(path) for path in outputs},
        "volatile_fields": ["working_tree_status (if the tree changes between runs)"],
        "limitations": [
            "Activities 03.01 and 03.02 are not accepted; candidate is provisional.",
            "No labels exist; evidence strata are candidate-discovery evidence only.",
            "Objectives, tolerances, pins and G2+ are proposals pending approval.",
            "Identities are declared metadata, not verified ownership.",
            "Loader, attack-template and model-feature enforcement are future checks.",
        ],
    }
    manifest_path = output_dir / "manifest.json"
    _write_json(manifest_path, manifest)
    (output_dir / "manifest.json.sha256").write_text(
        f"{sha256_file(manifest_path)}  manifest.json\n", encoding="utf-8"
    )
    if not chosen["validation"]["hard_checks_passed"]:
        raise AssertionError(
            f"hard validation failed: {chosen['validation']['blocking_failures']}"
        )
    return manifest
