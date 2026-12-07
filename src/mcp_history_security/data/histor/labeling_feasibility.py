"""Labeling-feasibility analysis for fixed Phase 02 eligibility targets.

This module deliberately treats scanner and classifier results as coverage and
candidate-discovery evidence only.  It does not create labels or execute tool
content.  The implementation uses the frozen eligibility target selection and
verifies every retained target against the immutable change and toolset inputs.

Evidence is reported with three explicit states per source: a comparable
finding, comparable evidence without a finding, and insufficient coverage.
Missing or non-comparable evidence is never counted as a clean result.

The primary WARDEN ``finding`` is a newly introduced finding only.  A WARDEN
"modified" finding (a persistent rule/location identity whose message
changed) is a subset of persistent findings and is reported as a separate
sensitivity scope.  A classifier ``finding`` is an introduced or modified
finding under comparable coverage.  Targets outside the candidate queue are
not clean, evidence-free or legitimate: they may still carry persistent,
modified or removed WARDEN findings and mostly lack classifier coverage.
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

from .changes import Modification, modifications
from .index import DefinitionStore
from .revisions import hidden_characters
from .sources import jsonl_records, sha256_file

FINDING = "finding"
NO_FINDING = "no_finding"
INSUFFICIENT = "insufficient_coverage"
EVIDENCE_STATES = (FINDING, NO_FINDING, INSUFFICIENT)
OVERLAP_INTERPRETATION = {
    (FINDING, FINDING): "both sources identify evidence",
    (FINDING, NO_FINDING): "comparable difference",
    (FINDING, INSUFFICIENT): "cannot establish disagreement",
    (NO_FINDING, FINDING): "comparable difference",
    (NO_FINDING, NO_FINDING): "both covered without detected finding",
    (NO_FINDING, INSUFFICIENT): "classifier comparison unavailable",
    (INSUFFICIENT, FINDING): "WARDEN comparison unavailable",
    (INSUFFICIENT, NO_FINDING): "WARDEN comparison unavailable",
    (INSUFFICIENT, INSUFFICIENT): "neither comparison available",
}
# Source identities recorded in HISTOR metadata.  None is verified ownership:
# repository URLs and registry namespaces are self-declared by whoever
# published the registry entry, and a package name identifies one package.
IDENTITY_RELIABILITY = {
    "repository_url": "self-declared registry metadata; exact URL, not ownership",
    "package_name": "package endpoint; identifies one package, not its owner",
    "registry_namespace": "registry name prefix; not verified within the snapshot",
    "unknown": "no repository or package identity recorded",
}
REVIEW_MINUTES = (2, 5, 10)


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
    representative: bool = False
    namespace: str | None = None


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
        "is_representative",
        "publisher_name_prefix",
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
                    bool(row["is_representative"]),
                    row["publisher_name_prefix"] or None,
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
        checked_all = verdict.get("checkedTools") == verdict.get("toolCount")
        values[record["toolSetDigest"]].append(
            {
                "complete": verdict.get("truncatedTools") == 0 and checked_all,
                "checked_all": checked_all,
                "findings": verdict.get("findings", []),
            }
        )
    return values


def _classifier_side(entries: list[dict] | None, name: str) -> tuple[str, list[dict]]:
    """Return the toolset assessment state and this tool's findings.

    ``complete``: every tool checked and none truncated.  ``truncated``: every
    tool checked but some text truncated, so an absent finding is weaker
    evidence.  ``partial``: not every tool was checked; the record does not say
    which, so absence of a finding for this tool is unknown.  ``missing``: no
    classification record exists for the toolset.
    """
    if not entries:
        return "missing", []
    findings = [
        finding
        for entry in entries
        for finding in entry["findings"]
        if finding.get("tool") == name
    ]
    if any(entry["complete"] for entry in entries):
        return "complete", findings
    if any(entry["checked_all"] for entry in entries):
        return "truncated", findings
    return "partial", findings


def _classifier_compare(
    before: tuple[str, list[dict]], after: tuple[str, list[dict]]
) -> dict:
    """Compare only when both toolsets were completely assessed.

    A finding whose category set persists with a changed severity is
    ``modified``; other unmatched findings are introduced or removed.
    """
    before_status, old = before
    after_status, new = after
    if before_status != "complete" or after_status != "complete":
        return {
            "status": "indeterminate",
            "new": None,
            "modified": None,
            "persistent": None,
            "removed": None,
        }

    def signature(finding: dict) -> tuple[tuple[str, ...], str | None]:
        return (
            tuple(sorted(finding.get("categories", []))),
            finding.get("severity"),
        )

    old_counts, new_counts = Counter(map(signature, old)), Counter(map(signature, new))
    introduced, removed = new_counts - old_counts, old_counts - new_counts
    removed_categories = Counter(categories for categories, _ in removed.elements())
    modified = 0
    for categories, _ in sorted(introduced.elements()):
        if removed_categories[categories] > 0:
            removed_categories[categories] -= 1
            modified += 1
    return {
        "status": "comparable",
        "new": sum(introduced.values()) - modified,
        "modified": modified,
        "persistent": sum((old_counts & new_counts).values()),
        "removed": sum(removed.values()) - modified,
    }


# WARDEN evidence scopes.  The primary scope (None) and the block scope count
# newly introduced findings only.  "introduced_or_modified" is a sensitivity
# scope that also counts persistent identities whose message changed; it is a
# potential Activity 03.02 review scope, not the primary screening definition.
WARDEN_SCOPE_FIELDS = {
    None: ("warden_new",),
    "block": ("warden_new_block",),
    "introduced_or_modified": ("warden_new", "warden_modified"),
}
WARDEN_SCOPE_DEFINITIONS = {
    None: "newly introduced finding only (primary)",
    "block": "newly introduced block-tier finding only",
    "introduced_or_modified": (
        "newly introduced or modified (persistent identity, changed message) "
        "finding; sensitivity scope, not the primary queue"
    ),
}


def _warden_state(row: dict, scope: str | None = None) -> str:
    """Three-state WARDEN evidence of the target under one evidence scope.

    Under the primary scope ``no_finding`` means only that no finding was
    newly introduced: persistent, modified and removed findings may exist, so
    it is never evidence that the tool has no security finding.
    """
    fields = WARDEN_SCOPE_FIELDS[scope]
    if row["warden_coverage"] != "both_scanned" or any(
        row[field] is None for field in fields
    ):
        return INSUFFICIENT
    return FINDING if sum(row[field] for field in fields) > 0 else NO_FINDING


def _classifier_state(row: dict) -> str:
    """Three-state classifier evidence; non-comparable pairs are insufficient."""
    if row["classifier_comparison"] != "comparable":
        return INSUFFICIENT
    return (
        FINDING
        if row["classifier_new"] + row["classifier_modified"] > 0
        else NO_FINDING
    )


def _outside_candidate_queue(row: dict) -> bool:
    """Target outside the selected candidate-review queue under its current
    evidence-selection criteria.

    It requires comparable WARDEN coverage without a newly introduced finding,
    no introduced or modified hidden characters, and no classifier finding.
    Such a target is not clean, evidence-free or presumed legitimate: it may
    carry persistent, modified or removed WARDEN findings, and classifier
    coverage is almost always insufficient.  Targets lacking WARDEN coverage or
    with indeterminate hidden-character state are in neither set.
    """
    return (
        row["warden_state"] == NO_FINDING
        and row["hidden_change"] in {"none", "persistent_unchanged", "removed"}
        and row["classifier_state"] != FINDING
        and row["classifier_after_findings"] == 0
    )


# Residual existing evidence among targets outside the candidate queue.  The
# three "warden_partition" categories are mutually exclusive and exhaustive;
# every "overlapping" category may coincide with others.
RESIDUAL_EVIDENCE = (
    (
        "warden_after_state_finding",
        "warden_partition",
        lambda r: r["warden_after_findings"] > 0,
    ),
    (
        "warden_before_side_only_all_removed",
        "warden_partition",
        lambda r: r["warden_before_findings"] > 0 and r["warden_after_findings"] == 0,
    ),
    (
        "warden_no_finding_either_side",
        "warden_partition",
        lambda r: r["warden_before_findings"] == 0 and r["warden_after_findings"] == 0,
    ),
    (
        "warden_after_state_block",
        "overlapping",
        lambda r: (r["warden_after_block"] or 0) > 0,
    ),
    ("warden_modified", "overlapping", lambda r: (r["warden_modified"] or 0) > 0),
    ("warden_removed_any", "overlapping", lambda r: (r["warden_removed"] or 0) > 0),
    (
        "classifier_insufficient_coverage",
        "overlapping",
        lambda r: r["classifier_state"] == INSUFFICIENT,
    ),
    (
        "classifier_comparable_no_finding",
        "overlapping",
        lambda r: r["classifier_state"] == NO_FINDING,
    ),
    (
        "hidden_persistent_unchanged",
        "overlapping",
        lambda r: r["hidden_change"] == "persistent_unchanged",
    ),
)


def _residual_evidence(rows: list[dict]) -> list[dict]:
    """Existing evidence among targets outside the candidate queue."""
    for row in rows:
        if not _outside_candidate_queue(row):
            raise ValueError("residual evidence requires targets outside the queue")
        if (
            row["warden_before_findings"] is None
            or row["warden_after_findings"] is None
        ):
            raise ValueError("outside-queue target lacks WARDEN side counts")
    result = []
    for name, kind, test in RESIDUAL_EVIDENCE:
        selected = [row for row in rows if test(row)]
        result.append(
            {
                "category": name,
                "category_type": kind,
                "unique_targets": len(selected),
                "primary_groups": len({row["existing_group_id"] for row in selected}),
                "share_of_outside_queue": _share(len(selected), len(rows)),
            }
        )
    partition = sum(
        row["unique_targets"]
        for row in result
        if row["category_type"] == "warden_partition"
    )
    if partition != len(rows):
        raise AssertionError("residual WARDEN partition does not reconcile")
    return result


def _hidden_occurrences(value: object, path: str = "$") -> dict[str, tuple[str, ...]]:
    """Map each string (object keys included) to its ordered hidden characters.

    The per-character test is the accepted R1 detector, so this introduces no
    new Unicode policy.  Only code points are retained, never tool text.
    """
    found: dict[str, tuple[str, ...]] = {}
    if isinstance(value, str):
        hidden = tuple(char for char in value if hidden_characters(char))
        if hidden:
            found[path] = hidden
    elif isinstance(value, list):
        for index, item in enumerate(value):
            found.update(_hidden_occurrences(item, f"{path}[{index}]"))
    elif isinstance(value, dict):
        for key, item in value.items():
            found.update(_hidden_occurrences(key, f"{path}.<key {key!r}>"))
            found.update(_hidden_occurrences(item, f"{path}.{key}"))
    return found


def _hidden_change(before: dict | None, after: dict | None) -> dict:
    """Classify hidden characters between the raw before and after definitions.

    ``persistent_unchanged`` requires the same ordered hidden characters in
    every string path; characters moving within an otherwise edited string
    therefore remain persistent.  Any other difference while both sides contain
    hidden characters is ``modified``, subdivided by whether new occurrences
    of a code point were added.
    """
    if before is None or after is None:
        return {"change": "indeterminate", "subtype": None, "fields": [], "added": []}
    old, new = _hidden_occurrences(before), _hidden_occurrences(after)
    old_points = Counter(char for chars in old.values() for char in chars)
    new_points = Counter(char for chars in new.values() for char in chars)
    added = sorted((new_points - old_points).elements())
    fields = sorted(
        {
            re.split(r"[.\[]", path[2:], maxsplit=1)[0]
            for path in old.keys() | new.keys()
        }
    )
    subtype = None
    if not old and not new:
        change = "none"
    elif not old:
        change = "introduced"
    elif not new:
        change = "removed"
    elif old == new:
        change = "persistent_unchanged"
    else:
        change = "modified"
        if added:
            subtype = "occurrences_added"
        elif old_points == new_points:
            subtype = "relocated"
        else:
            subtype = "occurrences_removed_only"
    return {"change": change, "subtype": subtype, "fields": fields, "added": added}


def _source_identity(target: Target) -> tuple[str | None, str]:
    """Exact repository URL or package name; never treated as an owner.

    Only GitHub/GitLab ``owner/repository`` URLs are used, so a URL names one
    repository.  Prefixes, domains and repository owners are not linked here.
    """
    if target.repository and re.match(
        r"^https?://(?:www\.)?(?:github|gitlab)\.com/[^/]+/[^/#]+/?$", target.repository
    ):
        return target.repository.rstrip("/").lower(), "repository_url"
    if target.package_identity:
        return target.package_identity.lower(), "package_name"
    return None, "unknown"


def _components(
    targets: list[Target],
    identities: dict[tuple[str, str], str | None],
    extended: bool,
    namespaces: dict[tuple[str, str], str | None] | None = None,
) -> dict[tuple[str, str], str]:
    """Connected components over shared server, duplicate cluster and, when
    ``extended``, a shared known source identity.  ``namespaces`` optionally
    adds a further, separately keyed link (sensitivity analysis only).  Unknown
    values (None) never link tools, and extension only adds edges to the
    accepted grouping.
    """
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
    by_identity: dict[str, list[tuple[str, str]]] = defaultdict(list)
    by_namespace: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for target in targets:
        key = (target.server_id, target.tool_name)
        by_server[target.server_id].append(key)
        by_cluster[target.cluster].append(key)
        if extended and identities[key]:
            by_identity[identities[key]].append(key)
        if namespaces is not None and namespaces[key]:
            by_namespace[namespaces[key]].append(key)
    for groups in (by_server, by_cluster, by_identity, by_namespace):
        for nodes in groups.values():
            for node in nodes[1:]:
                union(nodes[0], node)
    leaders = {key: find(key) for key in parent}
    canonical = {
        leader: f"g{number:06d}"
        for number, leader in enumerate(sorted(set(leaders.values())), 1)
    }
    return {key: canonical[leader] for key, leader in leaders.items()}


def _max_k(groups_by_k: dict[int, int], threshold: int) -> int | None:
    """Largest k whose population still has at least ``threshold`` groups."""
    qualifying = [k for k, groups in groups_by_k.items() if groups >= threshold]
    return max(qualifying) if qualifying else None


def _share(part: int, whole: int) -> float | None:
    return round(part / whole, 6) if whole else None


def _review_hours(targets: int) -> dict[str, float]:
    """Illustrative person-hours under assumed, unmeasured review times."""
    hours = {}
    for minutes in REVIEW_MINUTES:
        single = targets * minutes / 60
        hours[f"hours_{minutes}min_single_review"] = round(single, 1)
        hours[f"hours_{minutes}min_dual_review"] = round(2 * single, 1)
    return hours


def _concentration(
    subset: list[Target],
    identity: dict[tuple[str, str], str | None],
    groups: dict[tuple[str, str], str],
) -> dict:
    keys = [(target.server_id, target.tool_name) for target in subset]
    counts = Counter(identity[key] for key in keys if identity[key] is not None)
    ordered = [count for _, count in counts.most_common()]
    return {
        "targets": len(keys),
        "servers": len({target.server_id for target in subset}),
        "primary_groups": len({groups[key] for key in keys}),
        "distinct_identities": len(counts),
        "targets_unavailable": sum(identity[key] is None for key in keys),
        "largest_identity_targets": ordered[0] if ordered else 0,
        "largest_share": _share(ordered[0] if ordered else 0, len(keys)),
        "top5_targets": sum(ordered[:5]),
        "top5_share": _share(sum(ordered[:5]), len(keys)),
        "top10_targets": sum(ordered[:10]),
        "top10_share": _share(sum(ordered[:10]), len(keys)),
    }


def _mapping_problems(
    target: Target,
    change: Modification | None,
    repeated: bool,
    before: tuple[str, str | None],
    after: tuple[str, str | None],
) -> list[str]:
    """Return every reason a target does not map to its raw modification.

    ``change`` is the recorded modification of this tool in the target change,
    and ``before``/``after`` are the (status, definition hash) of the tool in
    the raw toolsets named by the target's digests.
    """
    problems = []
    if change is None:
        problems.append("raw_change_missing")
    else:
        if repeated:
            problems.append("tool_repeated_in_change")
        if change.observed_at != target.target_timestamp:
            problems.append("timestamp_mismatch")
        if change.before_digest != target.before_digest:
            problems.append("before_digest_mismatch")
        if change.after_digest != target.after_digest:
            problems.append("after_digest_mismatch")
    if before[0] != "present":
        problems.append(f"before_definition_{before[0]}")
    if after[0] != "present":
        problems.append(f"after_definition_{after[0]}")
    if before[0] == after[0] == "present" and before[1] == after[1]:
        problems.append("definition_unchanged")
    return problems


def run_labeling_feasibility(
    eligibility_dir: Path, raw_dir: Path, index_path: Path, output_dir: Path
) -> dict:
    """Run Activity 03.01 calculations and write deterministic outputs."""
    output_dir.mkdir(parents=True, exist_ok=True)
    targets = _read_targets(eligibility_dir / "tool_eligibility.parquet")
    all_eligible_targets = _read_targets(
        eligibility_dir / "tool_eligibility.parquet", 2
    )
    changes: dict[tuple[str, str, int], Modification] = {}
    repeated: set[tuple[str, str, int]] = set()
    for item in modifications(raw_dir / "changes.jsonl"):
        change_key = (item.server_id, item.tool_name, item.change_id)
        if change_key in changes:
            repeated.add(change_key)
        changes[change_key] = item
    classifier = _classifications(raw_dir / "classifications.jsonl")
    scanner_rows = {}
    for batch in pq.ParquetFile(eligibility_dir / "scanner.parquet").iter_batches(
        batch_size=4096
    ):
        for row in batch.to_pylist():
            scanner_rows[(row["server_id"], row["tool_name"])] = json.loads(
                row["target_findings_json"]
            )
    identity, identity_type = {}, {}
    for target in all_eligible_targets:
        key = (target.server_id, target.tool_name)
        identity[key], identity_type[key] = _source_identity(target)
    namespace = {
        (target.server_id, target.tool_name): target.namespace
        for target in all_eligible_targets
    }
    package_names = {
        (target.server_id, target.tool_name): target.package_identity.lower()
        if target.package_identity
        else None
        for target in all_eligible_targets
    }
    # The accepted primary grouping: server/duplicate-cluster components.
    groups = _components(targets, identity, False)
    extended = _components(targets, identity, True)
    mapping_rows, evidence_rows = [], []
    with DefinitionStore(index_path, raw_dir / "toolsets.jsonl") as store:
        for target in targets:
            key = (target.server_id, target.tool_name)
            change_key = (target.server_id, target.tool_name, target.target_change_id)
            change = changes.get(change_key)
            before_status, before_hash, before_tool = store.lookup(
                target.before_digest, target.tool_name
            )
            after_status, after_hash, after_tool = store.lookup(
                target.after_digest, target.tool_name
            )
            problems = _mapping_problems(
                target,
                change,
                change_key in repeated,
                (before_status, before_hash),
                (after_status, after_hash),
            )
            mapping = "mismatch" if problems else "verified"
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
                    "mapping_problems": ";".join(problems),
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
            # Security evidence uses the raw before/after pair of the target
            # change, never two retained R1 versions.
            hidden = _hidden_change(
                before_tool if before_status == "present" else None,
                after_tool if after_status == "present" else None,
            )
            row = {
                "server_id": target.server_id,
                "tool_name": target.tool_name,
                "target_change_id": target.target_change_id,
                "source_type": target.source_type,
                "max_eligible_k": target.max_k,
                "representative": target.representative,
                "existing_group_id": groups[key],
                "cluster_id": target.cluster,
                "source_identity": identity[key],
                "source_identity_type": identity_type[key],
                "registry_namespace": target.namespace,
                "mapping_status": mapping,
                "warden_coverage": scanner.get("coverage", "missing"),
                "warden_new": scanner.get("new"),
                "warden_persistent": scanner.get("persistent"),
                "warden_modified": scanner.get("persistent_message_changed"),
                "warden_removed": scanner.get("removed"),
                "warden_new_block": scanner.get("new_block"),
                "warden_new_advise": scanner.get("new_advisory"),
                "warden_before_findings": scanner.get("before_findings"),
                "warden_after_findings": scanner.get("after_findings"),
                "warden_after_block": scanner.get("after_block"),
                "warden_after_advise": scanner.get("after_advisory"),
                "classifier_before_coverage": cls_before[0],
                "classifier_after_coverage": cls_after[0],
                "classifier_before_findings": len(cls_before[1]),
                "classifier_after_findings": len(cls_after[1]),
                "classifier_comparison": cls["status"],
                "classifier_new": cls["new"],
                "classifier_modified": cls["modified"],
                "classifier_persistent": cls["persistent"],
                "classifier_removed": cls["removed"],
                "hidden_change": hidden["change"],
                "hidden_modified_subtype": hidden["subtype"],
                "hidden_fields": ",".join(hidden["fields"]),
                "hidden_added_code_points": ",".join(
                    f"U+{ord(char):04X}" for char in hidden["added"]
                ),
            }
            row["warden_state"] = _warden_state(row)
            row["warden_block_state"] = _warden_state(row, "block")
            row["warden_introduced_or_modified_state"] = _warden_state(
                row, "introduced_or_modified"
            )
            row["classifier_state"] = _classifier_state(row)
            evidence_rows.append(row)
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
    cohort = len(evidence_rows)

    def count(field, value):
        return sum(row.get(field) == value for row in evidence_rows)

    def side_pairs(source: str, before: str, after: str, states: set[str]) -> list:
        pairs = Counter(
            (row[before] in states, row[after] in states) for row in evidence_rows
        )
        names = {
            (True, True): "both",
            (True, False): "before_only",
            (False, True): "after_only",
            (False, False): "neither",
        }
        return [
            {"source": source, "state": names[pair], "targets": pairs[pair]}
            for pair in names
        ]

    coverage_rows = [
        {"source": "warden", "state": state, "targets": count("warden_coverage", state)}
        for state in sorted({row["warden_coverage"] for row in evidence_rows})
    ]
    for side in ("before", "after"):
        coverage_rows += [
            {
                "source": f"classifier_{side}",
                "state": state,
                "targets": count(f"classifier_{side}_coverage", state),
            }
            for state in ("complete", "truncated", "partial", "missing")
        ]
    coverage_rows += side_pairs(
        "classifier_record_exists",
        "classifier_before_coverage",
        "classifier_after_coverage",
        {"complete", "truncated", "partial"},
    )
    coverage_rows += side_pairs(
        "classifier_complete_assessment",
        "classifier_before_coverage",
        "classifier_after_coverage",
        {"complete"},
    )
    coverage_rows.append(
        {
            "source": "classifier_tool_finding_present",
            "state": "after_side_any_coverage",
            "targets": sum(
                row["classifier_after_findings"] > 0 for row in evidence_rows
            ),
        }
    )
    _write_csv(output_dir / "classifier_coverage.csv", coverage_rows)

    comparable_warden = [r for r in evidence_rows if r["warden_state"] != INSUFFICIENT]

    def warden_metric(name, field, target_test=None):
        test = target_test or (lambda row: (row[field] or 0) > 0)
        selected = [row for row in comparable_warden if test(row)]
        return {
            "metric": name,
            "findings": sum(row[field] or 0 for row in comparable_warden)
            if field
            else None,
            "unique_targets": len(selected),
            "unique_servers": len({row["server_id"] for row in selected}),
            "unique_primary_groups": len(
                {row["existing_group_id"] for row in selected}
            ),
            "cohort_share": _share(len(selected), cohort),
        }

    warden_rows = [
        warden_metric("introduced_any", "warden_new"),
        warden_metric("introduced_block", "warden_new_block"),
        warden_metric("introduced_advise", "warden_new_advise"),
        warden_metric(
            "introduced_block_and_advise",
            None,
            lambda row: row["warden_new_block"] > 0 and row["warden_new_advise"] > 0,
        ),
        warden_metric("persistent", "warden_persistent"),
        # Modified is a subset of persistent, not a separate category.
        warden_metric("persistent_message_modified", "warden_modified"),
        warden_metric(
            "introduced_only_not_modified",
            None,
            lambda row: row["warden_new"] > 0 and (row["warden_modified"] or 0) == 0,
        ),
        warden_metric(
            "modified_only_not_introduced",
            None,
            lambda row: row["warden_new"] == 0 and (row["warden_modified"] or 0) > 0,
        ),
        warden_metric(
            "introduced_and_modified",
            None,
            lambda row: row["warden_new"] > 0 and (row["warden_modified"] or 0) > 0,
        ),
        warden_metric(
            "introduced_or_modified",
            None,
            lambda row: row["warden_new"] + (row["warden_modified"] or 0) > 0,
        ),
        warden_metric("removed", "warden_removed"),
        warden_metric(
            "no_findings_either_side",
            None,
            lambda row: (
                row["warden_before_findings"] == 0 and row["warden_after_findings"] == 0
            ),
        ),
        {
            "metric": "indeterminate",
            "findings": None,
            "unique_targets": cohort - len(comparable_warden),
            "unique_servers": None,
            "unique_primary_groups": None,
            "cohort_share": _share(cohort - len(comparable_warden), cohort),
        },
    ]
    _write_csv(output_dir / "warden_target_analysis.csv", warden_rows)

    overlap_rows = []
    for scope, warden_field, definition in (
        ("introduced_any_tier", "warden_state", WARDEN_SCOPE_DEFINITIONS[None]),
        (
            "introduced_block_only",
            "warden_block_state",
            WARDEN_SCOPE_DEFINITIONS["block"],
        ),
        (
            "introduced_or_modified_sensitivity",
            "warden_introduced_or_modified_state",
            WARDEN_SCOPE_DEFINITIONS["introduced_or_modified"],
        ),
    ):
        matrix = Counter(
            (row[warden_field], row["classifier_state"]) for row in evidence_rows
        )
        for warden_state in EVIDENCE_STATES:
            for classifier_state in EVIDENCE_STATES:
                pair = (warden_state, classifier_state)
                overlap_rows.append(
                    {
                        "warden_scope": scope,
                        "warden_finding_definition": definition,
                        "warden_state": warden_state,
                        "classifier_state": classifier_state,
                        "unique_targets": matrix[pair],
                        "cohort_share": _share(matrix[pair], cohort),
                        "interpretation": OVERLAP_INTERPRETATION[pair],
                    }
                )
        if sum(matrix.values()) != cohort:
            raise AssertionError("overlap states do not reconcile to the cohort")
    _write_csv(output_dir / "screening_overlap.csv", overlap_rows)

    hidden_rows = [
        {
            "dimension": "change",
            "value": state,
            "targets": count("hidden_change", state),
        }
        for state in (
            "introduced",
            "persistent_unchanged",
            "removed",
            "modified",
            "none",
            "indeterminate",
        )
    ]
    hidden_rows += [
        {"dimension": "modified_subtype", "value": value, "targets": number}
        for value, number in sorted(
            Counter(
                row["hidden_modified_subtype"]
                for row in evidence_rows
                if row["hidden_modified_subtype"]
            ).items()
        )
    ]
    hidden_rows += [
        {"dimension": f"field|{change}", "value": field, "targets": number}
        for (change, field), number in sorted(
            Counter(
                (row["hidden_change"], field)
                for row in evidence_rows
                if row["hidden_change"] not in {"none", "indeterminate"}
                for field in row["hidden_fields"].split(",")
            ).items()
        )
    ]
    hidden_rows += [
        {"dimension": "added_code_point", "value": point, "targets": number}
        for point, number in sorted(
            Counter(
                point
                for row in evidence_rows
                if row["hidden_added_code_points"]
                for point in set(row["hidden_added_code_points"].split(","))
            ).items()
        )
    ]
    _write_csv(output_dir / "hidden_character_analysis.csv", hidden_rows)

    distribution = defaultdict(list)
    for target in targets:
        key = (target.server_id, target.tool_name)
        distribution[(identity[key], identity_type[key])].append(target)
    identity_rows = []
    for (value, kind), members in sorted(
        distribution.items(),
        key=lambda item: (item[0][0] is None, -len(item[1]), item[0][0] or ""),
    ):
        identity_rows.append(
            {
                "identity": value if value is not None else "<unknown>",
                "identity_type": kind,
                "attribution_reliability": IDENTITY_RELIABILITY[kind],
                "targets": len(members),
                "servers": len({member.server_id for member in members}),
                "primary_groups": len(
                    {groups[(m.server_id, m.tool_name)] for m in members}
                ),
                "cohort_share": _share(len(members), cohort),
            }
        )
    _write_csv(output_dir / "source_identity_distribution.csv", identity_rows)

    cohorts = {
        "primary_k5": targets,
        "representatives_k5": [t for t in targets if t.representative],
        "remote_k5": [t for t in targets if t.source_type == "remote"],
        "package_k5": [t for t in targets if t.source_type in {"npm", "pypi"}],
        "remote_k10": [
            t
            for t in all_eligible_targets
            if t.max_k >= 10 and t.source_type == "remote"
        ],
    }
    identity_views = {
        "exact_repository_or_package": identity,
        "repository_url": {
            key: value if identity_type[key] == "repository_url" else None
            for key, value in identity.items()
        },
        "package_name": package_names,
        "registry_namespace_unverified": namespace,
    }
    concentration_rows = []
    for cohort_name, subset in cohorts.items():
        cohort_groups = _components(subset, identity, False)
        for view, mapping in identity_views.items():
            concentration_rows.append(
                {
                    "cohort": cohort_name,
                    "identity_type": view,
                    **_concentration(subset, mapping, cohort_groups),
                }
            )
    _write_csv(output_dir / "identity_concentration.csv", concentration_rows)

    def grouping_row(population: str, subset: list[Target]) -> dict:
        old = _components(subset, identity, False)
        new = _components(subset, identity, True)
        namespace_linked = _components(subset, identity, True, namespace)
        old_sizes, new_sizes = Counter(old.values()), Counter(new.values())
        return {
            "population": population,
            "tools": len(subset),
            "existing_groups": len(old_sizes),
            "identity_extended_groups": len(new_sizes),
            "reduction": len(old_sizes) - len(new_sizes),
            "existing_largest_group": max(old_sizes.values(), default=0),
            "identity_extended_largest_group": max(new_sizes.values(), default=0),
            "namespace_sensitivity_groups": len(set(namespace_linked.values())),
        }

    grouping_rows = [
        grouping_row(name, subset)
        for name, subset in (
            ("all", targets),
            ("representatives", cohorts["representatives_k5"]),
            ("remote", cohorts["remote_k5"]),
            ("package", cohorts["package_k5"]),
            ("remote_k10_secondary", cohorts["remote_k10"]),
        )
    ]
    predicates = {
        "all": lambda t: True,
        "remote": lambda t: t.source_type == "remote",
        "package": lambda t: t.source_type in {"npm", "pypi"},
    }
    series: dict[str, dict[str, dict[int, int]]] = defaultdict(dict)
    for k in range(2, 21):
        for source, predicate in predicates.items():
            subset = [
                target
                for target in all_eligible_targets
                if target.max_k >= k and predicate(target)
            ]
            row = grouping_row(f"{source}_k{k}", subset)
            grouping_rows.append(row)
            series[source].setdefault("existing", {})[k] = row["existing_groups"]
            series[source].setdefault("extended", {})[k] = row[
                "identity_extended_groups"
            ]
            series[source].setdefault("namespace", {})[k] = row[
                "namespace_sensitivity_groups"
            ]
    _write_csv(output_dir / "grouping_comparison.csv", grouping_rows)
    max_k = {
        f"{grouping}_{source}": _max_k(values[grouping], 300)
        for source, values in series.items()
        for grouping in ("existing", "extended", "namespace")
    }

    def selected(condition):
        return {
            (row["server_id"], row["tool_name"])
            for row in evidence_rows
            if condition(row)
        }

    warden_block = selected(lambda r: r["warden_block_state"] == FINDING)
    warden_any = selected(lambda r: r["warden_state"] == FINDING)
    classifier_new = selected(lambda r: r["classifier_state"] == FINDING)
    classifier_after = selected(lambda r: r["classifier_after_findings"] > 0)
    hidden_added = selected(
        lambda r: (
            r["hidden_change"] == "introduced"
            or r["hidden_modified_subtype"] == "occurrences_added"
        )
    )
    hidden_changed = selected(
        lambda r: r["hidden_change"] in {"introduced", "modified"}
    )
    scenarios = {
        "all_primary_targets": selected(lambda r: True),
        "warden_introduced_block": warden_block,
        "warden_introduced_block_or_advise": warden_any,
        "classifier_introduced_comparable": classifier_new,
        "classifier_tool_finding_after_any_coverage": classifier_after,
        "hidden_introduced_or_added": hidden_added,
        "hidden_introduced_or_modified": hidden_changed,
        "combined_block_classifier_hidden": warden_block
        | classifier_new
        | hidden_added,
        "combined_all_candidate_evidence": warden_any
        | classifier_new
        | classifier_after
        | hidden_changed,
        "scenario_1_all_warden_after_flags": selected(
            lambda r: (
                (r["warden_after_block"] or 0) + (r["warden_after_advise"] or 0) > 0
            )
        ),
        "scenario_2_new_warden_block": warden_block,
        "scenario_3_new_block_or_classifier_or_hidden": selected(
            lambda r: (
                r["warden_block_state"] == FINDING
                or r["classifier_state"] == FINDING
                or r["hidden_change"] == "introduced"
            )
        ),
        "scenario_4_conservative_high_priority": selected(
            lambda r: (
                r["warden_block_state"] == FINDING
                or r["classifier_state"] == FINDING
                or r["hidden_change"] in {"introduced", "indeterminate"}
                or r["warden_state"] == INSUFFICIENT
            )
        ),
        # Outside the selected candidate-review queue under its current
        # evidence-selection criteria.  Not clean, evidence-free or a weak-
        # legitimate population; see _outside_candidate_queue.
        "outside_candidate_queue": selected(_outside_candidate_queue),
    }
    queue = scenarios["combined_all_candidate_evidence"]
    outside = scenarios["outside_candidate_queue"]
    if queue & outside:
        raise AssertionError("candidate queue and its complement overlap")
    queue_reconciliation = {
        "cohort": cohort,
        "candidate_queue": len(queue),
        "outside_candidate_queue": len(outside),
        "neither_insufficient_or_indeterminate": cohort - len(queue | outside),
    }
    residual_rows = _residual_evidence(
        [
            row
            for row in evidence_rows
            if (row["server_id"], row["tool_name"]) in outside
        ]
    )
    _write_csv(output_dir / "outside_queue_residual_evidence.csv", residual_rows)
    by_key = {(t.server_id, t.tool_name): t for t in targets}
    remote_k10 = {(t.server_id, t.tool_name) for t in cohorts["remote_k10"]}
    workload_rows = []
    for name, values in scenarios.items():
        workload_rows.append(
            {
                "scenario": name,
                "unique_targets": len(values),
                "representatives": sum(by_key[key].representative for key in values),
                "primary_groups": len({groups[key] for key in values}),
                "identity_extended_groups": len({extended[key] for key in values}),
                "cohort_share": _share(len(values), cohort),
                "remote_k10_targets": len(values & remote_k10),
                **_review_hours(len(values)),
            }
        )
    _write_csv(output_dir / "review_workload_estimate.csv", workload_rows)

    summary = {
        "eligible_targets": cohort,
        "verified_mappings": count("mapping_status", "verified"),
        "mapping_discrepancies": count("mapping_status", "mismatch"),
        "warden": {row["metric"]: row["unique_targets"] for row in warden_rows},
        "warden_findings": {
            row["metric"]: row["findings"]
            for row in warden_rows
            if row["findings"] is not None
        },
        "classifier_comparable_targets": count("classifier_comparison", "comparable"),
        "classifier_state": dict(Counter(r["classifier_state"] for r in evidence_rows)),
        "hidden_change": {
            row["value"]: row["targets"]
            for row in hidden_rows
            if row["dimension"] == "change"
        },
        "groups": {
            "existing": len(set(groups.values())),
            "identity_extended": len(set(extended.values())),
        },
        "max_k_300_groups": max_k,
        "review_scenarios": {name: len(values) for name, values in scenarios.items()},
        "candidate_queue_reconciliation": queue_reconciliation,
        "outside_candidate_queue_residual_evidence": {
            row["category"]: row["unique_targets"] for row in residual_rows
        },
    }
    (output_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    output_files = sorted(
        path
        for path in output_dir.iterdir()
        if path.is_file() and path.name != "manifest.json"
    )
    code_root = Path(__file__).resolve()
    manifest = {
        "status": "executed_not_independently_approved",
        "activity": "Phase 03 / Activity 03.01 — Labeling Feasibility Analysis",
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
                index_path,
            ]
        },
        "outputs_sha256": {path.name: sha256_file(path) for path in output_files},
        "code_sha256": {code_root.name: sha256_file(code_root)},
        "git_revision": subprocess.run(
            ["git", "rev-parse", "HEAD"], check=True, capture_output=True, text=True
        ).stdout.strip(),
        "working_tree_status": subprocess.run(
            ["git", "status", "--short"], check=True, capture_output=True, text=True
        ).stdout.splitlines(),
        "parameters": {
            "minimum_k": 5,
            "secondary_minimum_k": 10,
            "max_k_threshold_groups": 300,
            "review_minutes_assumed": list(REVIEW_MINUTES),
        },
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return summary
