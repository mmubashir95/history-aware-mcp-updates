"""Implementation-side independent validation for Activity 03.03.

Phase 03 — HISTOR Data Labeling / Activity 03.03 — Data Partitioning and
Leakage Prevention.  This script is verification evidence, not pipeline code,
and does not replace the fresh independent reviewer session.  It deliberately
does not import ``mcp_history_security``: identity rules, connected
components, evidence strata, overlap checks and hashes are re-implemented from
the accepted source tables and the assignment rows.

It never reads or prints tool text; only identifiers, hashes and counts.

Usage (from the repository root):

    uv run --no-sync python -I \\
        notebooks/histor/histor_data_partitioning_independent_validation.py \\
        --candidate data/interim/histor/partitioning/provisional-v0.2-20261208-a \\
        --original data/interim/histor/partitioning/provisional-20261208-a
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow.parquet as pq

ELIGIBILITY = Path(
    "data/interim/histor/eligibility/r1-review-fixes-20261127/tool_eligibility.parquet"
)
EVIDENCE = Path(
    "data/interim/histor/labeling_feasibility/r8-20261207/"
    "target_screening_evidence.parquet"
)
MAPPING = Path(
    "data/interim/histor/labeling_feasibility/r8-20261207/"
    "target_mapping_verification.parquet"
)
REGISTER = Path("configs/data/histor_partitioning_exposure_register.csv")
REPO = re.compile(r"^https?://(?:www\.)?(?:github|gitlab)\.com/[^/]+/[^/#]+/?$")
PARTS = ("train", "validation", "test")


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def bfs(keys, attributes):
    """Components over a target/attribute bipartite graph (no union-find)."""
    holders = defaultdict(list)
    for name, values in attributes.items():
        for key in keys:
            for value in values.get(key, ()):
                if value:
                    holders[(name, value)].append(key)
    links = defaultdict(list)
    for node, members in holders.items():
        for key in members:
            links[key].append(node)
    out, seen = {}, set()
    for number, start in enumerate(sorted(keys)):
        if start in out:
            continue
        out[start] = number
        stack = [start]
        while stack:
            for node in links[stack.pop()]:
                if node in seen:
                    continue
                seen.add(node)
                for other in holders[node]:
                    if other not in out:
                        out[other] = number
                        stack.append(other)
    return out


def load():
    rows = [
        r
        for r in pq.read_table(ELIGIBILITY).to_pylist()
        if (r["max_eligible_k"] or 0) >= 5
    ]
    src = {(r["server_id"], r["tool_name"]): r for r in rows}
    ev = {
        (r["server_id"], r["tool_name"]): r for r in pq.read_table(EVIDENCE).to_pylist()
    }
    mp = {
        (r["server_id"], r["tool_name"]): r for r in pq.read_table(MAPPING).to_pylist()
    }
    return src, ev, mp


def attributes(src, history: bool):
    keys = list(src)

    def one(fn):
        return {k: (fn(src[k]),) for k in keys}

    attrs = {
        "server": one(lambda r: r["server_id"]),
        "cluster": one(lambda r: r["cluster_id"]),
        "repo": one(
            lambda r: (
                r["repository"].rstrip("/").lower()
                if r["repository"] and REPO.match(r["repository"])
                else None
            )
        ),
        "package_when_no_repo": one(
            lambda r: (
                r["package_identity"].lower()
                if r["package_identity"]
                and not (r["repository"] and REPO.match(r["repository"]))
                else None
            )
        ),
    }
    if history:
        attrs["history"] = {
            k: tuple(
                s["definition_hash"]
                for s in json.loads(src[k]["windows_json"])[
                    str(min(src[k]["max_eligible_k"], 10))
                ]["states"]
            )
            for k in keys
        }
    return attrs


def strata(e):
    scanned = e["warden_coverage"] == "both_scanned"
    new, mod = e["warden_new"] or 0, e["warden_modified"] or 0
    queue = (
        e["warden_state"] == "finding"
        or e["classifier_state"] == "finding"
        or (e["classifier_after_findings"] or 0) > 0
        or e["hidden_change"] in {"introduced", "modified"}
    )
    return {
        "introduced_warden": scanned and new > 0,
        "introduced_or_modified": scanned and new + mod > 0,
        "candidate_queue": queue,
        "after_state_block": scanned and (e["warden_after_block"] or 0) > 0,
        "removed": scanned and (e["warden_removed"] or 0) > 0,
        "no_finding": scanned
        and (e["warden_before_findings"] or 0) == 0
        and (e["warden_after_findings"] or 0) == 0,
    }


def summarize(assign, group_col, src, ev, material_components, component):
    part = {(r["server_id"], r["tool_name"]): r["partition"] for r in assign}
    group = {(r["server_id"], r["tool_name"]): r[group_col] for r in assign}
    out = {}
    for p in PARTS:
        keys = [k for k in src if part[k] == p]
        secondary = [
            k
            for k in keys
            if src[k]["source_type"] == "remote" and src[k]["max_eligible_k"] >= 10
        ]
        row = {
            "primary_targets": len(keys),
            "protected_groups": len({group[k] for k in keys}),
            "independent_g2_components": len({component[k] for k in keys}),
            "duplicate_representatives": sum(
                bool(src[k]["is_representative"]) for k in keys
            ),
            "secondary_targets": len(secondary),
            "secondary_inherited_groups": len({group[k] for k in secondary}),
            "materially_exposed_groups": len(
                {group[k] for k in keys if component[k] in material_components}
            ),
        }
        for name in (
            "introduced_warden",
            "introduced_or_modified",
            "candidate_queue",
            "after_state_block",
            "removed",
            "no_finding",
        ):
            members = [k for k in keys if strata(ev[k])[name]]
            row[f"{name}_targets"] = len(members)
            row[f"{name}_groups"] = len({group[k] for k in members})
        out[p] = row
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--original", type=Path, required=True)
    args = parser.parse_args()
    src, ev, mp = load()
    keys = sorted(src)
    result = {"population": len(keys)}
    result["identity_sets_equal"] = set(src) == set(ev) == set(mp)

    g2_attrs = attributes(src, history=False)
    plus_attrs = attributes(src, history=True)
    g2 = bfs(keys, g2_attrs)
    plus = bfs(keys, plus_attrs)
    result["independent_g2_components"] = len(set(g2.values()))
    result["independent_g2_plus_components"] = len(set(plus.values()))

    # Inherited (full-population) vs recomputed secondary group counts.
    secondary = [
        k
        for k in keys
        if src[k]["source_type"] == "remote" and src[k]["max_eligible_k"] >= 10
    ]
    namespaces = {
        k: ((src[k]["publisher_name_prefix"] or "").lower() or None,) for k in keys
    }
    for name, extra in (("g1", None), ("g2", "id"), ("g3", "ns")):
        attrs = {"server": g2_attrs["server"], "cluster": g2_attrs["cluster"]}
        if extra:
            attrs["repo"] = g2_attrs["repo"]
            attrs["package"] = g2_attrs["package_when_no_repo"]
        if extra == "ns":
            attrs["namespace"] = namespaces
        full = bfs(keys, attrs)
        sub = bfs(
            secondary, {n: {k: v[k] for k in secondary} for n, v in attrs.items()}
        )
        result[f"{name}_secondary_inherited_groups"] = len({full[k] for k in secondary})
        result[f"{name}_secondary_recomputed_groups"] = len(set(sub.values()))

    register = list(csv.DictReader(REGISTER.open(encoding="utf-8")))
    material = {r["server_id"] for r in register if r["materiality"] == "material"}
    checks = {}
    summaries = {}
    for label, folder, use_history in (
        ("original", args.original, False),
        ("corrected", args.candidate, True),
    ):
        assign = pq.read_table(folder / "partition_assignments.parquet").to_pylist()
        rows = Counter((r["server_id"], r["tool_name"]) for r in assign)
        part = {(r["server_id"], r["tool_name"]): r["partition"] for r in assign}
        comp = plus if use_history else g2
        material_components = {comp[k] for k in keys if k[0] in material}
        mat = {k for k in keys if comp[k] in material_components}

        def spans(values):
            buckets = defaultdict(set)
            for k in keys:
                for v in values(k):
                    if v:
                        buckets[v].add(part[k])
            return sum(len(s) > 1 for s in buckets.values())

        checks[label] = {
            "missing": len(set(keys) - set(rows)),
            "unexpected": len(set(rows) - set(keys)),
            "duplicate_rows": sum(c - 1 for c in rows.values()),
            "invalid_partitions": sum(r["partition"] not in PARTS for r in assign),
            "g2_components_spanning": spans(lambda k: (f"g2-{g2[k]}",)),
            "g2_plus_components_spanning": spans(lambda k: (f"p-{plus[k]}",)),
            "package_any_spanning": spans(
                lambda k: ((src[k]["package_identity"] or "").lower() or None,)
            ),
            "exact_cluster_spanning": spans(lambda k: (src[k]["exact_cluster"],)),
            "normalized_cluster_spanning": spans(
                lambda k: (src[k]["normalized_cluster"],)
            ),
            "before_after_pair_spanning": spans(
                lambda k: (
                    f"{mp[k]['before_definition_hash']}:{mp[k]['after_definition_hash']}"
                    if mp[k]["before_definition_hash"]
                    and mp[k]["after_definition_hash"]
                    else None,
                )
            ),
            "history_hash_spanning": spans(lambda k: plus_attrs["history"][k]),
            "material_targets_outside_train": sum(part[k] != "train" for k in mat),
            "material_component_targets": len(mat),
        }
        if use_history:
            declared = defaultdict(set)
            for r in assign:
                declared[r["protected_group_id"]].add(
                    plus[(r["server_id"], r["tool_name"])]
                )
            reverse = defaultdict(set)
            for r in assign:
                reverse[plus[(r["server_id"], r["tool_name"])]].add(
                    r["protected_group_id"]
                )
            checks[label]["declared_groups_equal_independent_components"] = all(
                len(v) == 1 for v in declared.values()
            ) and all(len(v) == 1 for v in reverse.values())
        summaries[label] = summarize(
            assign, "protected_group_id", src, ev, material_components, comp
        )
        if use_history:
            summaries["corrected_in_g2_groups"] = summarize(
                assign,
                "g2_group_id",
                src,
                ev,
                {g2[k] for k in keys if k[0] in material},
                g2,
            )

    manifest = json.loads((args.candidate / "manifest.json").read_text())
    root = Path.cwd()
    result["manifest"] = {
        "outputs_match": all(
            sha(args.candidate / n) == h for n, h in manifest["outputs_sha256"].items()
        ),
        "inputs_match": all(
            sha(root / p) == h for p, h in manifest["inputs_sha256"].items()
        ),
        "external_checksum_match": (args.candidate / "manifest.json.sha256")
        .read_text()
        .split()[0]
        == sha(args.candidate / "manifest.json"),
    }
    result["checks"] = checks
    result["summaries"] = summaries
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
