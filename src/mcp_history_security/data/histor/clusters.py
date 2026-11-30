"""Group histories by exact and number-normalized version-sequence signatures.

R5 (see docs/decisions/004_duplicates_and_caps.md):

- ``exact_cluster``: signature of the ordered version definitions in the
  primary (maximum eligible) window.
- ``normalized_cluster``: the same sequence after replacing every number in
  each definition with ``<N>`` and collapsing whitespace; this catches
  counter templates replicated across servers.
- ``cluster_id``: transitive union over every eligible window length. Two
  tools are linked when any trailing window of the same length k (k = 2 up
  to the shorter tool's maximum) is identical, exactly or after number
  normalization, so tools that share their last k versions are grouped even
  when their longest windows differ (review finding REV-026).

Members are marked, never removed. One representative per cluster is drawn
with a seeded random generator from configuration, among the members with the
cluster's longest eligible window, so the representative is valid at every k
any member supports. Cap ranks use the same generator. Clusters are a
duplicate grouping, not proof of statistical independence.
"""

from __future__ import annotations

import hashlib
import json
import random
import re
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from .index import DefinitionStore

_NUMBER = re.compile(r"\d+(?:\.\d+)?")
_WHITESPACE = re.compile(r"\s+")


def _hash(value: object) -> str:
    encoded = json.dumps(
        value, sort_keys=True, ensure_ascii=False, separators=(",", ":")
    )
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def normalized_definition(tool: dict) -> str:
    """Canonical definition text with numbers as <N> and whitespace collapsed."""
    text = json.dumps(tool, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return _WHITESPACE.sub(" ", _NUMBER.sub("<N>", text))


def build_clusters(
    assessments_path: Path,
    index_path: Path,
    toolsets_path: Path,
    output_path: Path,
    seed: int,
    cache_bytes: int = 67108864,
) -> dict:
    """Write cluster membership, seeded representatives and cap ranks."""
    if output_path.exists():
        raise FileExistsError(f"refusing to overwrite clusters: {output_path}")
    if type(seed) is not int:
        raise ValueError("cluster seed must be an integer from configuration")
    records = pq.read_table(
        assessments_path,
        columns=[
            "server_id",
            "tool_name",
            "publisher_name_prefix",
            "windows_json",
            "max_eligible_k",
            "cluster_id",
        ],
    ).to_pylist()
    records.sort(key=lambda row: (row["server_id"], row["tool_name"]))
    parent = list(range(len(records)))

    def root(value: int) -> int:
        while parent[value] != value:
            parent[value] = parent[parent[value]]
            value = parent[value]
        return value

    def union(left: int, right: int) -> None:
        left, right = root(left), root(right)
        if left != right:
            parent[max(left, right)] = min(left, right)

    exact: list[str | None] = [None] * len(records)
    normalized: list[str | None] = [None] * len(records)
    owners: dict[str, int] = {}
    with DefinitionStore(index_path, toolsets_path, cache_bytes) as store:

        @lru_cache(maxsize=50000)
        def normalized_text(digest: str, name: str, expected: str) -> str:
            status, actual, tool = store.lookup(digest, name)
            if status != "present" or actual != expected or tool is None:
                raise ValueError(f"unresolvable definition reference {digest!r}")
            return normalized_definition(tool)

        for index, record in enumerate(records):
            k = record["max_eligible_k"]
            if k < 2:
                continue
            states = json.loads(record["windows_json"])[str(k)]["states"]
            hashes = [s["definition_hash"] for s in states]
            texts = [
                normalized_text(
                    s["toolset_digest"], record["tool_name"], s["definition_hash"]
                )
                for s in states
            ]
            exact[index] = _hash(hashes)
            normalized[index] = _hash(texts)
            # Shorter windows are suffixes of the longest one (same target),
            # so every eligible window length is linked here.
            for length in range(2, k + 1):
                for kind, signature in (
                    ("exact", _hash(hashes[-length:])),
                    ("normalized", _hash(texts[-length:])),
                ):
                    token = f"{kind}:{signature}"
                    if token in owners:
                        union(index, owners[token])
                    else:
                        owners[token] = index

    groups: dict[int, list[int]] = defaultdict(list)
    for index in range(len(records)):
        groups[root(index)].append(index)
    cluster_of: dict[int, str] = {}
    for members in groups.values():
        # Hash the sorted member identities so cluster IDs do not depend on
        # traversal order or on the union-find root chosen above.
        identities = sorted(
            (records[i]["server_id"], records[i]["tool_name"]) for i in members
        )
        cluster_id = _hash(identities)
        for index in members:
            cluster_of[index] = cluster_id
    # Seeded representative: clusters in stable ID order, one random draw
    # among the members with the cluster's longest eligible window (stable
    # identity order), so the pick is valid at every k the cluster supports.
    rng = random.Random(seed)
    representative = set()
    for cluster_id, members in sorted(
        ((cluster_of[m[0]], m) for m in groups.values()), key=lambda item: item[0]
    ):
        longest = max(records[i]["max_eligible_k"] for i in members)
        ordered = sorted(
            (i for i in members if records[i]["max_eligible_k"] == longest),
            key=lambda i: (records[i]["server_id"], records[i]["tool_name"]),
        )
        representative.add(ordered[rng.randrange(len(ordered))])
    # Seeded cap order among representatives with an eligible window; ranks
    # count position within the server and within the publisher-name prefix.
    eligible_reps = sorted(
        (i for i in representative if records[i]["max_eligible_k"] >= 2),
        key=lambda i: (records[i]["server_id"], records[i]["tool_name"]),
    )
    rng.shuffle(eligible_reps)
    order = {index: position for position, index in enumerate(eligible_reps)}
    server_rank: dict[int, int] = {}
    publisher_rank: dict[int, int] = {}
    per_server: dict[str, int] = defaultdict(int)
    per_publisher: dict[str, int] = defaultdict(int)
    for index in eligible_reps:
        server = records[index]["server_id"]
        per_server[server] += 1
        server_rank[index] = per_server[server]
        publisher = records[index]["publisher_name_prefix"]
        if publisher is not None:
            per_publisher[publisher] += 1
            publisher_rank[index] = per_publisher[publisher]
    result = []
    for index, record in enumerate(records):
        members = groups[root(index)]
        methods = []
        if exact[index] is not None and any(
            exact[m] == exact[index] for m in members if m != index
        ):
            methods.append("exact")
        if normalized[index] is not None and any(
            normalized[m] == normalized[index] and exact[m] != exact[index]
            for m in members
            if m != index
        ):
            methods.append("normalized")
        if not methods and len(members) > 1:
            # Linked only through a shorter shared trailing window.
            methods.append("shorter_window")
        result.append(
            {
                "server_id": record["server_id"],
                "tool_name": record["tool_name"],
                "cluster_id": cluster_of[index],
                "exact_cluster": exact[index],
                "normalized_cluster": normalized[index],
                "exact_history_signature": record["cluster_id"],
                "cluster_size": len(members),
                "matching_methods": methods,
                "representative": index in representative,
                "selection_order": order.get(index),
                "cap_rank_server": server_rank.get(index),
                "cap_rank_publisher": publisher_rank.get(index),
                "evidence_status": "selected_states"
                if record["max_eligible_k"] >= 2
                else "unresolved",
            }
        )
    schema = pa.schema(
        [
            ("server_id", pa.string()),
            ("tool_name", pa.string()),
            ("cluster_id", pa.string()),
            ("exact_cluster", pa.string()),
            ("normalized_cluster", pa.string()),
            ("exact_history_signature", pa.string()),
            ("cluster_size", pa.int64()),
            ("matching_methods", pa.list_(pa.string())),
            ("representative", pa.bool_()),
            ("selection_order", pa.int64()),
            ("cap_rank_server", pa.int64()),
            ("cap_rank_publisher", pa.int64()),
            ("evidence_status", pa.string()),
        ]
    )
    pq.write_table(
        pa.Table.from_pylist(result, schema=schema), output_path, compression="zstd"
    )
    return {
        "histories": len(records),
        "clusters": len(groups),
        "multi_member_clusters": sum(len(m) > 1 for m in groups.values()),
        "seed": seed,
    }
