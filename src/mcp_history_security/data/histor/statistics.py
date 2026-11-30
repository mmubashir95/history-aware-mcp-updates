"""Summarize candidate-level decisions with explicit counting units."""

from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow.parquet as pq

from .metadata import source_group
from .windows import REASON_CODES


def feasibility_status(cluster_count: int, minimum: int | None) -> str:
    """Apply an explicitly configured threshold without inventing one."""
    if cluster_count < 0:
        raise ValueError("cluster count cannot be negative")
    if minimum is None:
        return "threshold_not_set"
    if type(minimum) is not int or minimum <= 0:
        raise ValueError("minimum must be positive")
    return "meets_threshold" if cluster_count >= minimum else "below_threshold"


class _UnionFind:
    """Union-find over hashable nodes, counting successful merges."""

    def __init__(self) -> None:
        self.parent: dict = {}

    def find(self, node: object) -> object:
        self.parent.setdefault(node, node)
        while self.parent[node] != node:
            self.parent[node] = self.parent[self.parent[node]]
            node = self.parent[node]
        return node

    def union(self, left: object, right: object) -> bool:
        left, right = self.find(left), self.find(right)
        if left == right:
            return False
        self.parent[right] = left
        return True


def server_cluster_components(
    members: list[tuple[str, str, int]], max_length: int
) -> dict[int, int]:
    """Count connected groups of tools sharing a server or a leakage cluster.

    ``members`` holds (server_id, cluster_id, max_eligible_k). Same-server
    tools usually change in the same server event, so cluster membership alone
    can place siblings on both sides of a split. Populations are nested by k,
    so tools are added from the longest window downward and each count is
    (nodes added - successful merges).
    """
    by_length: dict[int, list[tuple[str, str]]] = defaultdict(list)
    for server, cluster, length in members:
        if length >= 2:
            by_length[min(length, max_length)].append((server, cluster))
    forest = _UnionFind()
    nodes = 0
    merges = 0
    result = {}
    for k in range(max_length, 1, -1):
        for server, cluster in by_length.get(k, []):
            for node in (("server", server), ("cluster", cluster)):
                if node not in forest.parent:
                    forest.find(node)
                    nodes += 1
            merges += forest.union(("server", server), ("cluster", cluster))
        result[k] = nodes - merges
    return result


def _reason_order(code: str) -> int:
    return REASON_CODES.index(code) if code in REASON_CODES else len(REASON_CODES)


def summarize(assessments_path: Path, clusters_path: Path, output_dir: Path) -> dict:
    """Write distributions, funnels, per-check failures and the overlap table.

    Counting unit: one candidate tool identity with one primary (R1) target.
    Every count is reported for ``all`` and per R4 source group.
    """
    paths = {
        name: output_dir / name
        for name in (
            "history_length_distribution.csv",
            "eligibility_funnel.csv",
            "exclusion_reasons.csv",
            "check_overlap.csv",
        )
    }
    for path in paths.values():
        if path.exists():
            raise FileExistsError(f"refusing to overwrite output: {path}")
    clusters = {}
    for row in pq.read_table(clusters_path).to_pylist():
        key = (row["server_id"], row["tool_name"])
        if key in clusters:
            raise ValueError("duplicate cluster identity")
        clusters[key] = row
    populations = Counter()
    exact = Counter()
    counts = Counter()
    exact_rep = Counter()
    counts_rep = Counter()
    conservative = Counter()
    servers = defaultdict(set)
    publishers = defaultdict(set)
    groups = defaultdict(set)
    reasons = Counter()
    first_failure = Counter()
    overlap = Counter()
    evaluated = Counter()
    observed_ids = set()
    members: dict[str, list[tuple[str, str, int]]] = defaultdict(list)
    max_observed = 0
    columns = [
        "server_id",
        "tool_name",
        "source_type",
        "publisher_name_prefix",
        "max_eligible_k",
        "max_eligible_k_conservative",
        "windows_json",
    ]
    for batch in pq.ParquetFile(assessments_path).iter_batches(columns=columns):
        for row in batch.to_pylist():
            identity = (row["server_id"], row["tool_name"])
            if identity in observed_ids or identity not in clusters:
                raise ValueError("duplicate or missing candidate identity")
            observed_ids.add(identity)
            cluster = clusters[identity]
            max_k = row["max_eligible_k"]
            max_observed = max(max_observed, max_k, row["max_eligible_k_conservative"])
            windows = json.loads(row["windows_json"])
            for source in ("all", source_group(row["source_type"])):
                populations[source] += 1
                members[source].append((row["server_id"], cluster["cluster_id"], max_k))
                # Exact counts group by maximum eligible k; cumulative counts
                # include the tool once for every eligible shorter window.
                exact[(source, max_k)] += 1
                exact_rep[(source, max_k)] += cluster["representative"]
                for k in range(2, row["max_eligible_k_conservative"] + 1):
                    conservative[(source, k)] += 1
                for k in range(2, max_k + 1):
                    key = (source, k)
                    counts[key] += 1
                    counts_rep[key] += cluster["representative"]
                    servers[key].add(row["server_id"])
                    if row["publisher_name_prefix"] is not None:
                        publishers[key].add(row["publisher_name_prefix"])
                    groups[key].add(cluster["cluster_id"])
                for k, decision in windows.items():
                    k = int(k)
                    evaluated[(source, k)] += 1
                    if decision["eligible"]:
                        continue
                    failed = decision["failed_checks"]
                    for code in failed:
                        reasons[(source, k, code)] += 1
                    first_failure[(source, k, min(failed, key=_reason_order))] += 1
                    overlap[(source, k, "+".join(failed))] += 1
    if len(observed_ids) != len(clusters):
        raise ValueError("cluster and assessment populations differ")
    # A length beyond a candidate's evaluation bound is recorded separately
    # from an observed broken or unresolved transition.
    max_reported = max(20, max_observed)
    components = {
        source: server_cluster_components(values, max_reported)
        for source, values in members.items()
    }
    for source, population in populations.items():
        for k in range(2, max_reported + 1):
            not_evaluated = population - evaluated[(source, k)]
            if not_evaluated:
                reasons[(source, k, "beyond_history_bound")] += not_evaluated
    sources = sorted(populations)
    with paths["history_length_distribution.csv"].open(
        "x", encoding="utf-8", newline=""
    ) as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "source_type",
                "history_length",
                "exact_max_eligible_count",
                "cumulative_eligible_count",
                "exact_representatives",
                "cumulative_representatives",
                "unique_leakage_clusters",
                "unique_servers",
                "unique_publisher_name_prefixes",
                "server_cluster_components",
                "cumulative_eligible_conservative",
            ]
        )
        for source in sources:
            for k in range(2, max_reported + 1):
                key = (source, k)
                writer.writerow(
                    [
                        source,
                        k,
                        exact[key],
                        counts[key],
                        exact_rep[key],
                        counts_rep[key],
                        len(groups[key]),
                        len(servers[key]),
                        len(publishers[key]),
                        components[source][k],
                        conservative[key],
                    ]
                )
    with paths["eligibility_funnel.csv"].open(
        "x", encoding="utf-8", newline=""
    ) as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "stage_id",
                "stage_description",
                "source_type",
                "history_length",
                "input_population",
                "remaining_population",
                "excluded_population",
                "excluded_percent",
                "counting_unit",
                "counting_methodology",
            ]
        )
        for source in sources:
            population = populations[source]
            previous = population
            for k in range(2, max_reported + 1):
                remaining = counts[(source, k)]
                if remaining > previous:
                    raise ValueError("nested eligible populations increased")
                # R9 fixed-order funnel: each ineligible tool is removed at the
                # first failed check in REASON_CODES order.
                current = population
                for code in REASON_CODES:
                    removed = first_failure[(source, k, code)]
                    writer.writerow(
                        [
                            f"fixed_order:{code}",
                            f"remove windows whose first failed check is {code}",
                            source,
                            k,
                            current,
                            current - removed,
                            removed,
                            100 * removed / population if population else 0,
                            "candidate tool identity",
                            "fixed check order; percent of the starting population",
                        ]
                    )
                    current -= removed
                # Lengths beyond a candidate's evaluation bound were never
                # assessed; remove them as an explicit final step.
                beyond = population - evaluated[(source, k)]
                writer.writerow(
                    [
                        "fixed_order:beyond_history_bound",
                        "remove candidates whose evaluation bound is below k",
                        source,
                        k,
                        current,
                        current - beyond,
                        beyond,
                        100 * beyond / population if population else 0,
                        "candidate tool identity",
                        "fixed check order; percent of the starting population",
                    ]
                )
                current -= beyond
                if current != remaining:
                    raise ValueError("fixed-order funnel does not reconcile")
                writer.writerow(
                    [
                        "nested_history",
                        "additional context structural gate",
                        source,
                        k,
                        previous,
                        remaining,
                        previous - remaining,
                        100 * (previous - remaining) / previous if previous else 0,
                        "candidate tool identity",
                        "sequential nested windows; identical target",
                    ]
                )
                representatives = counts_rep[(source, k)]
                writer.writerow(
                    [
                        "representatives",
                        "one seeded representative per duplicate cluster",
                        source,
                        k,
                        remaining,
                        representatives,
                        remaining - representatives,
                        100 * (remaining - representatives) / remaining
                        if remaining
                        else 0,
                        "candidate tool identity",
                        "marking, not deletion; representative has the longest window",
                    ]
                )
                previous = remaining
    with paths["exclusion_reasons.csv"].open(
        "x", encoding="utf-8", newline=""
    ) as stream:
        writer = csv.writer(stream)
        writer.writerow(["source_type", "history_length", "reason", "candidate_tools"])
        for (source, k, reason), count in sorted(reasons.items()):
            writer.writerow([source, k, reason, count])
    with paths["check_overlap.csv"].open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(
            [
                "source_type",
                "history_length",
                "failed_checks",
                "check_count",
                "candidate_tools",
            ]
        )
        for (source, k, combination), count in sorted(overlap.items()):
            writer.writerow([source, k, combination, combination.count("+") + 1, count])
    return {
        "candidate_tools": len(observed_ids),
        "max_eligible_k": max_observed,
        "exclusion_reasons": [
            {"source_type": source, "k": k, "reason": reason, "count": count}
            for (source, k, reason), count in sorted(reasons.items())
        ],
    }


def _ordered_representatives(assessments_path: Path, clusters_path: Path) -> list[dict]:
    """Eligible representatives in their seeded cap order."""
    clusters = {
        (row["server_id"], row["tool_name"]): row
        for row in pq.read_table(clusters_path).to_pylist()
    }
    records = pq.read_table(
        assessments_path,
        columns=[
            "server_id",
            "tool_name",
            "source_type",
            "publisher_name_prefix",
            "repository",
            "max_eligible_k",
        ],
    ).to_pylist()
    rows = []
    for row in records:
        cluster = clusters[(row["server_id"], row["tool_name"])]
        if cluster["representative"] and row["max_eligible_k"] >= 2:
            rows.append({**row, **cluster})
    rows.sort(key=lambda row: row["selection_order"])
    return rows


def simulate_selection(
    assessments_path: Path,
    clusters_path: Path,
    scenarios: list[dict],
    lengths: list[int],
) -> list[dict]:
    """Apply proposed caps to seeded representatives (analysis, not removal)."""
    ordered = _ordered_representatives(assessments_path, clusters_path)
    output = []
    for k in lengths:
        if type(k) is not int or k < 2:
            raise ValueError("scenario history lengths must be integers >= 2")
        representatives = [row for row in ordered if row["max_eligible_k"] >= k]
        # Server-grouped units keep same-server siblings together: one
        # representative per connected server/cluster component.
        forest = _UnionFind()
        for row in representatives:
            forest.union(("server", row["server_id"]), ("cluster", row["cluster_id"]))
        by_component = []
        seen_components = set()
        for row in representatives:
            component = forest.find(("server", row["server_id"]))
            if component not in seen_components:
                by_component.append(row)
                seen_components.add(component)
        for scenario in scenarios:
            unit = scenario.get("representative_unit", "cluster")
            if unit not in {"cluster", "server_cluster_component"}:
                raise ValueError(f"unsupported representative unit {unit!r}")
            pool = representatives if unit == "cluster" else by_component
            server_cap = scenario["server_cap"]
            publisher_cap = scenario["publisher_cap"]
            if any(
                value is not None and (type(value) is not int or value <= 0)
                for value in (server_cap, publisher_cap)
            ):
                raise ValueError("scenario caps must be positive integers or null")
            server_counts: Counter = Counter()
            publisher_counts: Counter = Counter()
            sources: Counter = Counter()
            repositories = set()
            unknown_publishers = 0
            unknown_repositories = 0
            pipeworx = 0
            for row in pool:
                server = row["server_id"]
                publisher = row["publisher_name_prefix"]
                if server_cap is not None and server_counts[server] >= server_cap:
                    continue
                # Missing publisher metadata is not a single shared publisher;
                # leave it uncapped and report the missing count separately.
                if (
                    publisher is not None
                    and publisher_cap is not None
                    and publisher_counts[publisher] >= publisher_cap
                ):
                    continue
                server_counts[server] += 1
                if publisher is None:
                    unknown_publishers += 1
                else:
                    publisher_counts[publisher] += 1
                pipeworx += publisher == "io.github.pipeworx-io"
                sources[source_group(row["source_type"])] += 1
                if row["repository"]:
                    repositories.add(row["repository"])
                else:
                    unknown_repositories += 1
            output.append(
                {
                    "scenario": scenario["name"],
                    "representative_unit": unit,
                    "history_length": k,
                    "eligible_cluster_representatives": len(representatives),
                    "selected": sum(sources.values()),
                    "pipeworx_selected": pipeworx,
                    "missing_publisher_selected": unknown_publishers,
                    "distinct_servers": len(server_counts),
                    "distinct_publisher_name_prefixes": len(publisher_counts),
                    "distinct_repository_references": len(repositories),
                    "missing_repository_selected": unknown_repositories,
                    "source_counts": dict(sources),
                    "server_cap": server_cap,
                    "publisher_cap": publisher_cap,
                }
            )
    return output


def max_k_rule(
    assessments_path: Path,
    clusters_path: Path,
    minimum: int,
    server_cap: int,
    output_path: Path,
) -> dict:
    """R8: largest K with at least N independent groups, overall and per source.

    Primary unit (owner decision): server-level groups, the connected
    components of tools sharing a server or a duplicate cluster, among all
    eligible tools. Secondary unit: seeded duplicate-cluster representatives
    after the configured server cap. N and the cap come from configuration set
    before the run.
    """
    if output_path.exists():
        raise FileExistsError(f"refusing to overwrite max-K result: {output_path}")
    for name, value in (("minimum", minimum), ("server_cap", server_cap)):
        if type(value) is not int or value <= 0:
            raise ValueError(f"{name} must be a positive integer from configuration")
    clusters = {
        (row["server_id"], row["tool_name"]): row["cluster_id"]
        for row in pq.read_table(clusters_path).to_pylist()
    }
    records = pq.read_table(
        assessments_path,
        columns=["server_id", "tool_name", "source_type", "max_eligible_k"],
    ).to_pylist()
    longest = max((row["max_eligible_k"] for row in records), default=2)
    longest = max(longest, 2)
    ordered = _ordered_representatives(assessments_path, clusters_path)
    result = {
        "rule": "largest K with at least N groups",
        "minimum_independent_clusters": minimum,
        "primary": {"unit": "server_cluster_component", "counts": {}, "max_k": {}},
        "secondary": {
            "unit": "seeded_cluster_representative_after_server_cap",
            "server_cap": server_cap,
            "counts": {},
            "max_k": {},
        },
    }
    for source in ("all", "package", "remote"):
        members = [
            (
                r["server_id"],
                clusters[(r["server_id"], r["tool_name"])],
                r["max_eligible_k"],
            )
            for r in records
            if source == "all" or source_group(r["source_type"]) == source
        ]
        components = server_cluster_components(members, longest)
        primary = {str(k): components[k] for k in range(2, longest + 1)}
        secondary = {}
        for k in range(2, longest + 1):
            per_server: Counter = Counter()
            selected = 0
            for row in ordered:
                if row["max_eligible_k"] < k or (
                    source != "all" and source_group(row["source_type"]) != source
                ):
                    continue
                if per_server[row["server_id"]] < server_cap:
                    per_server[row["server_id"]] += 1
                    selected += 1
            secondary[str(k)] = selected
        for arm, counts in (("primary", primary), ("secondary", secondary)):
            result[arm]["counts"][source] = counts
            passing = [int(k) for k, n in counts.items() if n >= minimum]
            result[arm]["max_k"][source] = max(passing, default=None)
    with output_path.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")
    return result


def write_scenarios(path: Path, rows: list[dict]) -> None:
    """Persist simulated selection results without overwriting previous runs."""
    with path.open("x", encoding="utf-8") as stream:
        json.dump(rows, stream, indent=2, sort_keys=True)
        stream.write("\n")


def enrich_distribution_coverage(
    distribution_path: Path, table_path: Path, output_path: Path
) -> dict[str, int]:
    """Add nested-window coverage counts without interpreting unknown as absent."""
    if output_path.exists():
        raise FileExistsError(f"refusing to overwrite distribution: {output_path}")
    coverage: Counter = Counter()
    candidate_count = 0
    columns = [
        "source_type",
        "max_eligible_k",
        "selected_scanner_states_json",
        "selected_annotation_states_json",
        "selected_classification_coverage_json",
        "selected_launch_states_json",
    ]
    for batch in pq.ParquetFile(table_path).iter_batches(columns=columns):
        for row in batch.to_pylist():
            candidate_count += 1
            length = row["max_eligible_k"]
            if length < 2:
                continue
            scanner = json.loads(row["selected_scanner_states_json"])
            annotations = json.loads(row["selected_annotation_states_json"])
            classifications = json.loads(row["selected_classification_coverage_json"])
            launches = json.loads(row["selected_launch_states_json"])
            if any(
                len(states) != length
                for states in (scanner, annotations, classifications, launches)
            ):
                raise ValueError("selected state coverage length does not match window")
            scan_complete = annotation_complete = classification_complete = True
            launch_uncertain = False
            for k in range(1, length + 1):
                refs = [
                    states[-k]
                    for states in (scanner, annotations, classifications, launches)
                ]
                if len({(ref["change_id"], ref["side"]) for ref in refs}) != 1:
                    raise ValueError("selected state coverage references do not align")
                scan_complete &= refs[0]["coverage"] == "scanned"
                annotation_complete &= refs[1]["annotation_status"] not in {
                    "unknown",
                    "unresolved_reference",
                    "malformed",
                }
                classification_complete &= (
                    refs[2]["coverage"] == "available_full_toolset"
                )
                launch_uncertain |= refs[3]["compatibility"] == "unknown"
                if k >= 2:
                    for source in ("all", row["source_type"]):
                        coverage[(source, k, "scanner")] += scan_complete
                        coverage[(source, k, "annotation")] += annotation_complete
                        coverage[(source, k, "classification")] += (
                            classification_complete
                        )
                        coverage[(source, k, "launch_uncertain")] += launch_uncertain
    with distribution_path.open(encoding="utf-8", newline="") as source_stream:
        reader = csv.DictReader(source_stream)
        if reader.fieldnames is None:
            raise ValueError("distribution has no header")
        fields = reader.fieldnames + [
            "representative_count",
            "sampling_scenario",
            "scanner_complete_windows",
            "annotation_complete_windows",
            "classification_complete_windows",
            "launch_uncertain_windows",
        ]
        with output_path.open("x", encoding="utf-8", newline="") as output_stream:
            writer = csv.DictWriter(output_stream, fieldnames=fields)
            writer.writeheader()
            for row in reader:
                source, k = row["source_type"], int(row["history_length"])
                row.update(
                    {
                        "representative_count": row["unique_leakage_clusters"],
                        "sampling_scenario": "structural_before_sampling",
                        "scanner_complete_windows": coverage[(source, k, "scanner")],
                        "annotation_complete_windows": coverage[
                            (source, k, "annotation")
                        ],
                        "classification_complete_windows": coverage[
                            (source, k, "classification")
                        ],
                        "launch_uncertain_windows": coverage[
                            (source, k, "launch_uncertain")
                        ],
                    }
                )
                writer.writerow(row)
    return {"candidate_tools": candidate_count}


def _share(counter: Counter, total: int, limit: int = 10) -> list[dict]:
    return [
        {"value": value, "tools": count, "share": round(count / total, 4)}
        for value, count in counter.most_common(limit)
    ]


def concentration_summary(
    assessments_path: Path,
    clusters_path: Path,
    lengths: list[int],
    output_path: Path,
    largest_clusters: int = 5,
) -> dict:
    """Report concentration and grouping units for each eligible population.

    Publisher values are server-name prefixes, not verified identities.
    Server/cluster components are a grouping estimate, not proof of
    statistical independence.
    """
    if output_path.exists():
        raise FileExistsError(f"refusing to overwrite concentration: {output_path}")
    clusters = {
        (row["server_id"], row["tool_name"]): row["cluster_id"]
        for row in pq.read_table(clusters_path).to_pylist()
    }
    records = pq.read_table(
        assessments_path,
        columns=["server_id", "tool_name", "publisher_name_prefix", "max_eligible_k"],
    ).to_pylist()
    components = server_cluster_components(
        [
            (
                r["server_id"],
                clusters[(r["server_id"], r["tool_name"])],
                r["max_eligible_k"],
            )
            for r in records
        ],
        max(max(lengths), 2),
    )
    result = {
        "unit": "candidate tool identity with an eligible window of at least k",
        "publisher_note": "server-name prefix proxy, not a verified publisher",
        "lengths": {},
    }
    for k in sorted(lengths):
        population = [r for r in records if r["max_eligible_k"] >= k]
        total = len(population)
        prefixes = Counter(r["publisher_name_prefix"] for r in population)
        servers = Counter(r["server_id"] for r in population)
        members: dict[str, list[dict]] = defaultdict(list)
        for row in population:
            members[clusters[(row["server_id"], row["tool_name"])]].append(row)
        biggest = sorted(members.items(), key=lambda item: (-len(item[1]), item[0]))
        result["lengths"][str(k)] = {
            "tools": total,
            "distinct_servers": len(servers),
            "distinct_publisher_name_prefixes": len(prefixes),
            "missing_publisher_name_prefix": prefixes.get(None, 0),
            "leakage_clusters": len(members),
            "server_cluster_components": components[k] if total else 0,
            "top_publisher_name_prefixes": _share(prefixes, total) if total else [],
            "top10_publisher_prefix_share": round(
                sum(c for _, c in prefixes.most_common(10)) / total, 4
            )
            if total
            else 0,
            "top_servers": _share(servers, total) if total else [],
            "top10_server_share": round(
                sum(c for _, c in servers.most_common(10)) / total, 4
            )
            if total
            else 0,
            "largest_clusters": [
                {
                    "cluster_id": cluster,
                    "members": len(rows),
                    "distinct_servers": len({r["server_id"] for r in rows}),
                    "distinct_tool_names": len({r["tool_name"] for r in rows}),
                    "tool_names": sorted({r["tool_name"] for r in rows})[:5],
                    "top_prefixes": _share(
                        Counter(r["publisher_name_prefix"] for r in rows), len(rows), 3
                    ),
                }
                for cluster, rows in biggest[:largest_clusters]
            ],
        }
    with output_path.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")
    return result
