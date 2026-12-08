"""Leakage validation for HISTOR partition assignments.

This validator is deliberately independent of the producer in
``partitioning.py``: it never calls the producer's grouping or allocation
code.  It reads the raw assignment rows first (so duplicate or conflicting
rows cannot be hidden by a mapping), re-derives every relationship from source
attributes, and computes every reported value from data.  A check that cannot
be executed is reported as ``NOT_YET_CHECKABLE`` or ``NOT_APPLICABLE``, never
as a literal zero.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping

PASS = "PASS"
FAIL = "FAIL"
NOT_APPLICABLE = "NOT_APPLICABLE"
NOT_YET_CHECKABLE = "NOT_YET_CHECKABLE"
VALID_PARTITIONS = frozenset({"train", "validation", "test"})
REQUIRED_ROW_FIELDS = (
    "server_id",
    "tool_name",
    "partition",
    "protected_group_id",
    "target_change_id",
    "eligible_history_length",
    "secondary_cohort",
    "duplicate_representative",
    "existing_duplicate_cluster_id",
)
# The accepted Activity 03.01 identity rule, restated here on purpose so the
# validator does not share code with the producer.
_REPOSITORY = re.compile(r"^https?://(?:www\.)?(?:github|gitlab)\.com/[^/]+/[^/#]+/?$")

Key = tuple[str, str]


def _check(
    value: int | None, blocking: bool, detail: str, status: str | None = None
) -> dict[str, object]:
    """A check result; ``value`` is None exactly when nothing was computed."""
    return {
        "value": value,
        "status": status or (PASS if value == 0 else FAIL),
        "blocking": blocking,
        "detail": detail,
    }


def _repository_identity(repository: str | None) -> str | None:
    if repository and _REPOSITORY.match(repository):
        return repository.rstrip("/").lower()
    return None


def _spanning(
    values: Mapping[Key, Iterable[str]], partition: Mapping[Key, str]
) -> tuple[int, int]:
    """Count attribute values whose targets fall in more than one partition,
    and the targets carrying such values.  Absent values never link."""
    buckets: dict[str, set[Key]] = defaultdict(set)
    for key, items in values.items():
        if key not in partition:
            continue
        for item in items:
            if item is not None and item != "":
                buckets[item].add(key)
    spanning = [
        keys for keys in buckets.values() if len({partition[k] for k in keys}) > 1
    ]
    return len(spanning), len(set().union(*spanning)) if spanning else 0


def _independent_components(
    keys: list[Key], attributes: Mapping[str, Mapping[Key, Iterable[str]]]
) -> dict[Key, int]:
    """Breadth-first components over a bipartite target/attribute graph."""
    by_value: dict[tuple[str, str], list[Key]] = defaultdict(list)
    for name, values in attributes.items():
        for key in keys:
            for item in values.get(key, ()):
                if item is not None and item != "":
                    by_value[(name, item)].append(key)
    neighbours: dict[Key, list[tuple[str, str]]] = defaultdict(list)
    for node, members in by_value.items():
        for key in members:
            neighbours[key].append(node)
    component: dict[Key, int] = {}
    for number, start in enumerate(sorted(keys)):
        if start in component:
            continue
        component[start] = number
        queue = [start]
        seen_values: set[tuple[str, str]] = set()
        while queue:
            current = queue.pop()
            for node in neighbours[current]:
                if node in seen_values:
                    continue
                seen_values.add(node)
                for other in by_value[node]:
                    if other not in component:
                        component[other] = number
                        queue.append(other)
    return component


def validate_partition(
    assignment_rows: list[dict],
    sources: list[dict],
    *,
    secondary_source_type: str,
    secondary_minimum_k: int,
    history_hashes: Mapping[Key, Iterable[str]] | None,
    history_is_protected: bool,
    pair_hashes: Mapping[Key, tuple[str | None, str | None]],
    exposure_pins: Mapping[str, str],
) -> dict:
    """Validate assignments against source attributes.

    ``sources`` are eligible-target rows (server_id, tool_name,
    target_change_id, source_type, max_eligible_k, cluster_id, exact_cluster,
    normalized_cluster, repository, package_identity, is_representative).
    ``exposure_pins`` maps a materially exposed server ID to its required
    partition; the requirement extends to the server's whole independently
    derived component.  ``history_hashes`` are the definition hashes of each
    target's model-visible window; overlap is a hard failure only when the
    approved grouping policy protects shared history.
    """
    checks: dict[str, dict[str, object]] = {}
    source_by_key: dict[Key, dict] = {}
    duplicate_sources = 0
    for row in sources:
        key = (row["server_id"], row["tool_name"])
        duplicate_sources += key in source_by_key
        source_by_key[key] = row
    checks["duplicate_source_targets"] = _check(
        duplicate_sources, True, "eligible population rows sharing an identity"
    )

    # 1. Inspect raw rows before building any mapping.
    malformed = 0
    rows_by_key: dict[Key, list[dict]] = defaultdict(list)
    for row in assignment_rows:
        if not isinstance(row, Mapping) or any(
            field not in row for field in REQUIRED_ROW_FIELDS
        ):
            malformed += 1
            continue
        if not isinstance(row["server_id"], str) or not isinstance(
            row["tool_name"], str
        ):
            malformed += 1
            continue
        rows_by_key[(row["server_id"], row["tool_name"])].append(row)
    missing_partition = sum(
        row["partition"] is None or row["partition"] == ""
        for rows in rows_by_key.values()
        for row in rows
    )
    invalid_partition = sum(
        row["partition"] not in VALID_PARTITIONS and row["partition"] not in (None, "")
        for rows in rows_by_key.values()
        for row in rows
    )
    duplicate_rows = sum(len(rows) - 1 for rows in rows_by_key.values())
    conflicting = {
        key
        for key, rows in rows_by_key.items()
        if len({row["partition"] for row in rows}) > 1
    }
    missing = set(source_by_key) - set(rows_by_key)
    unexpected = set(rows_by_key) - set(source_by_key)
    checks["malformed_assignment_rows"] = _check(
        malformed, True, "rows lacking required fields or with non-text identity"
    )
    checks["missing_eligible_targets"] = _check(
        len(missing), True, "eligible targets without any assignment row"
    )
    checks["unexpected_targets"] = _check(
        len(unexpected), True, "assigned targets outside the eligible population"
    )
    checks["duplicate_assignment_rows"] = _check(
        duplicate_rows, True, "extra rows beyond one per target"
    )
    checks["multiple_partition_assignments"] = _check(
        len(conflicting), True, "targets whose rows name different partitions"
    )
    checks["missing_partition_values"] = _check(
        missing_partition, True, "rows with null or empty partition"
    )
    checks["invalid_partition_values"] = _check(
        invalid_partition, True, f"rows outside {sorted(VALID_PARTITIONS)}"
    )

    # Overlap checks use only targets with exactly one valid assignment; every
    # excluded target is already counted as a failure above.
    partition = {
        key: rows[0]["partition"]
        for key, rows in rows_by_key.items()
        if key in source_by_key
        and len(rows) == 1
        and rows[0]["partition"] in VALID_PARTITIONS
    }
    keys = sorted(partition)
    sub = {key: source_by_key[key] for key in keys}

    def single(field: str, transform=None) -> dict[Key, tuple[str, ...]]:
        out = {}
        for key, row in sub.items():
            value = row.get(field)
            if transform:
                value = transform(value)
            out[key] = (value,) if value not in (None, "") else ()
        return out

    def overlap(name: str, values: Mapping[Key, Iterable[str]], blocking: bool):
        count, targets = _spanning(values, partition)
        checks[name] = _check(
            count,
            blocking,
            f"attribute values spanning partitions; {targets} affected targets",
        )

    overlap(
        "individual_tool_overlap",
        {key: (f"{key[0]}\x1f{key[1]}",) for key in keys},
        True,
    )
    overlap("server_overlap", single("server_id"), True)
    overlap("duplicate_cluster_overlap", single("cluster_id"), True)
    overlap("exact_duplicate_cluster_overlap", single("exact_cluster"), True)
    overlap("normalized_duplicate_cluster_overlap", single("normalized_cluster"), True)
    repositories = single("repository", _repository_identity)
    packages = single(
        "package_identity", lambda value: value.lower() if value else None
    )
    overlap("exact_repository_overlap", repositories, True)
    # Package overlap is checked whether or not a repository is present.
    overlap("exact_package_overlap", packages, True)
    groups = {key: (str(rows_by_key[key][0]["protected_group_id"]),) for key in keys}
    overlap("protected_component_overlap", groups, True)

    before_after: dict[Key, tuple[str, ...]] = {}
    after_only: dict[Key, tuple[str, ...]] = {}
    missing_hashes = 0
    for key in keys:
        before, after = pair_hashes.get(key, (None, None))
        if before and after:
            before_after[key] = (f"{before}:{after}",)
        else:
            missing_hashes += 1
            before_after[key] = ()
        after_only[key] = (after,) if after else ()
    checks["missing_required_definition_hashes"] = _check(
        missing_hashes,
        True,
        "targets lacking a before or after definition hash (never paired)",
    )
    overlap("before_after_pair_overlap", before_after, True)
    overlap("target_definition_overlap", after_only, True)
    if history_hashes is None:
        checks["historical_definition_overlap"] = _check(
            None, False, "window hashes not supplied", NOT_YET_CHECKABLE
        )
    else:
        overlap(
            "historical_definition_overlap",
            {key: tuple(history_hashes.get(key, ())) for key in keys},
            history_is_protected,
        )

    # Transitive consistency on an independently derived graph.
    attributes = {
        "server": single("server_id"),
        "cluster": single("cluster_id"),
        "exact": single("exact_cluster"),
        "normalized": single("normalized_cluster"),
        "repository": repositories,
        "package": packages,
    }
    if history_is_protected and history_hashes is not None:
        attributes["history"] = {
            key: tuple(history_hashes.get(key, ())) for key in keys
        }
    component = _independent_components(keys, attributes)
    members: dict[int, list[Key]] = defaultdict(list)
    for key, number in component.items():
        members[number].append(key)
    checks["transitive_component_overlap"] = _check(
        sum(len({partition[k] for k in group}) > 1 for group in members.values()),
        True,
        "independently derived components spanning partitions",
    )
    declared: dict[str, set[int]] = defaultdict(set)
    for key in keys:
        declared[groups[key][0]].add(component[key])
    checks["declared_group_not_within_independent_component"] = _check(
        sum(len(parts) > 1 for parts in declared.values()),
        False,
        "declared protected groups joining independently unconnected targets "
        "(coarser declared grouping, e.g. G3, is not leakage)",
    )

    # Fixed-target, cohort and representative consistency.
    def field_mismatch(field: str, expected) -> int:
        return sum(rows_by_key[key][0][field] != expected(sub[key]) for key in keys)

    checks["fixed_target_change_mismatch"] = _check(
        field_mismatch("target_change_id", lambda s: s["target_change_id"]),
        True,
        "assignment target change differs from the accepted fixed target",
    )
    checks["history_length_mismatch"] = _check(
        field_mismatch("eligible_history_length", lambda s: s["max_eligible_k"]),
        True,
        "assignment history length differs from accepted eligibility",
    )
    checks["primary_secondary_assignment_conflicts"] = _check(
        field_mismatch(
            "secondary_cohort",
            lambda s: (
                s["source_type"] == secondary_source_type
                and s["max_eligible_k"] >= secondary_minimum_k
            ),
        ),
        True,
        "secondary flag inconsistent with the cohort rule (one shared row per "
        "target means secondary inherits the primary partition)",
    )
    checks["representative_flag_mismatch"] = _check(
        field_mismatch("duplicate_representative", lambda s: s["is_representative"]),
        True,
        "representative flag differs from accepted duplicate selection",
    )
    checks["duplicate_cluster_id_mismatch"] = _check(
        field_mismatch("existing_duplicate_cluster_id", lambda s: s["cluster_id"]),
        True,
        "recorded duplicate cluster differs from accepted cluster",
    )
    representatives = Counter(
        row["cluster_id"] for row in source_by_key.values() if row["is_representative"]
    )
    clusters = {row["cluster_id"] for row in source_by_key.values()}
    checks["clusters_without_exactly_one_representative"] = _check(
        sum(representatives[cluster] != 1 for cluster in clusters),
        True,
        "accepted duplicate clusters lacking exactly one representative",
    )

    # Material exposure: whole independent components must honour the pin.
    violations = 0
    unresolved = 0
    for server, required in sorted(exposure_pins.items()):
        exposed = [key for key in keys if key[0] == server]
        if not exposed:
            unresolved += 1
            continue
        numbers = {component[key] for key in exposed}
        violations += sum(
            partition[key] != required for number in numbers for key in members[number]
        )
    checks["material_exposure_violations"] = _check(
        violations,
        True,
        "targets in materially exposed components outside the required partition",
    )
    checks["material_exposure_unresolved_servers"] = _check(
        unresolved, False, "pinned servers with no eligible assigned target"
    )

    for name, detail in (
        ("pilot_pool_overlap", "no pilot pool exists yet"),
        ("attack_template_overlap", "constructed samples are later-phase work"),
        ("loader_enforcement", "downstream loaders do not exist yet"),
        ("model_feature_exclusion", "model inputs are not implemented yet"),
    ):
        checks[name] = _check(None, False, detail, NOT_YET_CHECKABLE)

    blocking_failures = sorted(
        name
        for name, check in checks.items()
        if check["blocking"] and check["status"] == FAIL
    )
    return {
        "checks": checks,
        "validated_targets": len(keys),
        "blocking_failures": blocking_failures,
        "hard_checks_passed": not blocking_failures,
    }
