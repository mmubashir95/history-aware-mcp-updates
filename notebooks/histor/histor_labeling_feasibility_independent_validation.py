"""Independent population-level validation for Activity 03.01.

Phase 03 — HISTOR Data Labeling / Activity 03.01 — Labeling Feasibility
Analysis.  This script is verification evidence, not pipeline code.  It
deliberately does not import ``mcp_history_security``: every join, digest,
comparison and connected-component calculation is re-implemented from the raw
HISTOR records and the accepted Phase 02 eligibility table so that its results
can be compared with the module's outputs.

All tool text is treated as inert, untrusted data.  The script never prints or
stores tool descriptions, schemas, scanner messages or classifier quotes; it
writes only identifiers, digests, hashes, counts and Unicode code points.

Usage (from the repository root):

    uv run --no-sync python -I \
        notebooks/histor/histor_labeling_feasibility_independent_validation.py \
        --eligibility-dir <accepted R1 run> \
        --raw-dir data/raw/histor/2026-11-16 --rescan-dir <AUDIT_ROOT>/out/06_rescan \
        --output-dir <new directory>

Scope note: the WARDEN state below counts newly introduced findings only
(the primary scope).  This script did not compute the 267-target candidate
queue (hidden introduced-or-modified) or its 10,151-target complement; those
were verified by the independent scientific review.
"""

from __future__ import annotations

import argparse
import base64
import glob
import hashlib
import json
import math
import os
import re
import unicodedata
from collections import Counter, defaultdict, deque
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

MIN_K_PRIMARY = 5
MIN_K_SECONDARY = 10
GROUP_THRESHOLD = 300


# --------------------------------------------------------------------------
# RFC 8785 canonical JSON (independent of the project's helpers)
# --------------------------------------------------------------------------
def _number(value: float | int) -> str:
    """ECMAScript Number::toString of the IEEE double, as RFC 8785 requires."""
    number = float(value)  # JSON integers are doubles in RFC 8785
    if not math.isfinite(number):
        raise ValueError("non-finite number")
    if number == 0:
        return "0"
    sign = "-" if number < 0 else ""
    mantissa, _, exponent = repr(abs(number)).partition("e")
    whole, _, fraction = mantissa.partition(".")
    fraction = "" if fraction == "0" else fraction
    digits = (whole + fraction).lstrip("0")
    leading_zeros = len(whole + fraction) - len((whole + fraction).lstrip("0"))
    point = len(whole) + int(exponent or 0) - leading_zeros
    digits = digits.rstrip("0")
    k, n = len(digits), point
    if k <= n <= 21:
        text = digits + "0" * (n - k)
    elif 0 < n <= 21:
        text = digits[:n] + "." + digits[n:]
    elif -6 < n <= 0:
        text = "0." + "0" * (-n) + digits
    else:
        power = n - 1
        text = digits[0] + ("." + digits[1:] if k > 1 else "")
        text += f"e{'+' if power > 0 else '-'}{abs(power)}"
    return sign + text


def canonical(value: object) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return _number(value)
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        return "[" + ",".join(canonical(item) for item in value) + "]"
    if isinstance(value, dict):
        keys = sorted(value, key=lambda key: key.encode("utf-16-be"))
        return (
            "{"
            + ",".join(
                json.dumps(key, ensure_ascii=False) + ":" + canonical(value[key])
                for key in keys
            )
            + "}"
        )
    raise TypeError(type(value))


def sri(value: object) -> str:
    digest = hashlib.sha256(canonical(value).encode("utf-8")).digest()
    return "sha256-" + base64.b64encode(digest).decode("ascii")


def sorted_json_hash(value: object) -> str:
    """The Phase 02 definition-hash convention, restated from its docstring."""
    text = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# --------------------------------------------------------------------------
# Accepted R1 hidden-character policy (ADR 002 §3), restated independently:
# Unicode categories Cf, Co, Cs, plus U+00A0 and U+3000.
# --------------------------------------------------------------------------
def is_hidden(char: str) -> bool:
    return unicodedata.category(char) in {"Cf", "Co", "Cs"} or char in " 　"


def hidden_occurrences(value: object, path: str = "") -> dict[str, tuple[int, ...]]:
    """Map each string's JSON path (keys included) to its ordered hidden code points."""
    found: dict[str, tuple[int, ...]] = {}

    def visit(item: object, where: str) -> None:
        if isinstance(item, str):
            points = tuple(ord(c) for c in item if is_hidden(c))
            if points:
                found[where] = points
        elif isinstance(item, list):
            for index, child in enumerate(item):
                visit(child, f"{where}[{index}]")
        elif isinstance(item, dict):
            for key, child in item.items():
                key_points = tuple(ord(c) for c in key if is_hidden(c))
                if key_points:
                    found[f"{where}.<key:{len(found)}>"] = key_points
                visit(child, f"{where}.{key}")

    visit(value, path)
    return found


def hidden_category(before: dict | None, after: dict | None) -> dict:
    if before is None or after is None:
        return {"category": "indeterminate", "fields": [], "added_points": []}
    old, new = hidden_occurrences(before), hidden_occurrences(after)
    fields = sorted(
        {path.split(".")[1].split("[")[0] for path in old.keys() | new.keys()}
    )
    old_points = Counter(p for points in old.values() for p in points)
    new_points = Counter(p for points in new.values() for p in points)
    added = sorted((new_points - old_points).elements())
    if not old and not new:
        category = "none"
    elif not old:
        category = "introduced"
    elif not new:
        category = "removed"
    elif old == new:
        category = "persistent_unchanged"
    else:
        category = "modified"
    subtype = None
    if category == "modified":
        if new_points == old_points:
            subtype = "relocated_same_code_points"
        elif added:
            subtype = "occurrences_added"
        else:
            subtype = "occurrences_removed_only"
    return {
        "category": category,
        "modified_subtype": subtype,
        "fields": fields,
        "added_points": added,
        "before_points": sorted(old_points.elements()),
        "after_points": sorted(new_points.elements()),
    }


# --------------------------------------------------------------------------
# Input readers
# --------------------------------------------------------------------------
def read_eligibility(path: Path) -> list[dict]:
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
        "is_representative",
        "repository",
        "package_identity",
        "publisher_name_prefix",
        "target_hidden_chars",
        "selected_hidden_characters",
        "target_new_block",
        "target_new_advise",
        "windows_json",
    ]
    rows = pq.read_table(path, columns=columns).to_pylist()
    return rows


def scan_changes(path: Path, servers: set[str]) -> dict[str, list[dict]]:
    """All changes of the target servers, keyed by server, in file order."""
    per_server: dict[str, list[dict]] = defaultdict(list)
    with path.open("rb") as stream:
        for line in stream:
            record = json.loads(line)
            if record["serverId"] not in servers:
                continue
            summary = json.loads(record["summaryJson"])
            per_server[record["serverId"]].append(
                {
                    "id": record["id"],
                    "observed_at": record["observedAt"],
                    "from": record["fromToolSetDigest"],
                    "to": record["toToolSetDigest"],
                    "modified": [item["tool"] for item in summary.get("modified", [])],
                    "added": [
                        item if isinstance(item, str) else item.get("tool")
                        for item in summary.get("added", [])
                    ],
                    "removed": [
                        item if isinstance(item, str) else item.get("tool")
                        for item in summary.get("removed", [])
                    ],
                    "detail": summary.get("detail"),
                }
            )
    return per_server


_DIGEST_PREFIX = re.compile(rb'^\{"digest":"([^"]+)"')


def scan_toolsets(path: Path, needed: dict[str, set[str]]) -> dict[str, dict]:
    """Return {digest: {"tools": {name: [definitions...]}, "digest_ok": bool}}.

    Only the requested tool names are retained; the digest is recomputed over
    the complete tool list.
    """
    found: dict[str, dict] = {}
    with path.open("rb") as stream:
        for line in stream:
            match = _DIGEST_PREFIX.match(line)
            if match is None:
                raise ValueError("unexpected toolsets record layout")
            digest = match.group(1).decode("ascii")
            if digest not in needed:
                continue
            if digest in found:
                raise ValueError(f"duplicate toolset digest {digest}")
            record = json.loads(line)
            tools = json.loads(record["toolsJson"])
            by_name: dict[str, list[dict]] = defaultdict(list)
            for tool in tools:
                if tool["name"] in needed[digest]:
                    by_name[tool["name"]].append(tool)
            found[digest] = {"tools": dict(by_name), "digest_ok": sri(tools) == digest}
    return found


_LOCATION = re.compile(
    r'Tool ".*?" (description|input schema|output schema|name|title|'
    r"annotations|metadata) ",
    re.S,
)
_SIGNATURE = re.compile(r" signature \((.*?)\) at ", re.S)


def read_rescans(directory: Path, needed: set[str]) -> tuple[dict, set[str]]:
    rescans: dict[str, dict[str, list[dict]]] = {}
    rulesets: set[str] = set()
    for shard in sorted(glob.glob(str(directory / "part*.jsonl"))):
        if not Path(shard).with_suffix(".ok").is_file():
            raise ValueError(f"incomplete rescan shard {shard}")
        with open(shard, "rb") as stream:
            for line in stream:
                record = json.loads(line)
                rulesets.add(record["ruleset"])
                digest = record["toolSetDigest"]
                if digest not in needed:
                    continue
                per_tool: dict[str, list[dict]] = defaultdict(list)
                for finding in record["findings"]:
                    location = _LOCATION.match(finding["message"])
                    signature = _SIGNATURE.search(finding["message"])
                    per_tool[finding["tool"]].append(
                        {
                            "code": finding["code"],
                            "tier": finding["tier"],
                            "severity": finding["severity"],
                            "location": location.group(1) if location else None,
                            "signature": signature.group(1) if signature else None,
                            "message_hash": hashlib.sha256(
                                finding["message"].encode("utf-8")
                            ).hexdigest(),
                        }
                    )
                rescans[digest] = dict(per_tool)
    return rescans, rulesets


def read_recorded_scans(path: Path, needed: set[str]) -> dict[str, int]:
    """Coverage of the upstream HISTOR scans.jsonl (finding counts only)."""
    covered = {}
    with path.open("rb") as stream:
        for line in stream:
            record = json.loads(line)
            if record["toolSetDigest"] in needed:
                covered[record["toolSetDigest"]] = len(
                    json.loads(record["matchesJson"])
                )
    return covered


def read_classifications(path: Path) -> dict[str, dict]:
    result = {}
    with path.open("rb") as stream:
        for line in stream:
            record = json.loads(line)
            verdict = json.loads(record["verdictJson"])
            if record["toolSetDigest"] in result:
                raise ValueError("duplicate classification digest")
            result[record["toolSetDigest"]] = verdict
    return result


# --------------------------------------------------------------------------
# Evidence comparisons
# --------------------------------------------------------------------------
def multiset_diff(old: list, new: list) -> tuple[Counter, Counter, Counter]:
    a, b = Counter(old), Counter(new)
    return b - a, a & b, a - b


def warden_compare(before: list[dict] | None, after: list[dict] | None) -> dict:
    if before is None or after is None:
        return {"state": "insufficient_coverage"}
    if any(f["location"] is None for f in before + after):
        return {"state": "insufficient_coverage", "reason": "unresolved_location"}

    def rule(f: dict) -> tuple:
        return (f["code"], f["location"])

    # Accepted Stage-2 identity: rule code + parsed location, with multiplicity.
    introduced, persistent, removed = multiset_diff(
        [rule(f) for f in before], [rule(f) for f in after]
    )
    # Persistent identities whose exact message changed ("modified").
    exact_persistent = Counter((rule(f), f["message_hash"]) for f in before) & Counter(
        (rule(f), f["message_hash"]) for f in after
    )
    # Tier-aware identity sensitivity: code + tier + location.
    t_intro, _, _ = multiset_diff(
        [(f["code"], f["tier"], f["location"]) for f in before],
        [(f["code"], f["tier"], f["location"]) for f in after],
    )
    # Signature-aware identity sensitivity: code + location + regex signature.
    s_intro, _, _ = multiset_diff(
        [(f["code"], f["location"], f["signature"]) for f in before],
        [(f["code"], f["location"], f["signature"]) for f in after],
    )
    tiers_of_code_location = defaultdict(set)
    for f in after:
        tiers_of_code_location[rule(f)].add(f["tier"])
    # Introduced tier as assigned by the accepted algorithm: walk the
    # after-findings in source order and attribute introduced identities to
    # the first matching findings.
    remaining = Counter(introduced)
    accepted_tiers: Counter = Counter()
    for f in after:
        if remaining[rule(f)] > 0:
            accepted_tiers[f["tier"]] += 1
            remaining[rule(f)] -= 1
    persistent_total = sum(persistent.values())
    return {
        "state": "comparable",
        "introduced": sum(introduced.values()),
        "persistent": persistent_total,
        "modified": persistent_total - sum(exact_persistent.values()),
        "removed": sum(removed.values()),
        "introduced_block": accepted_tiers["block"],
        "introduced_advise": accepted_tiers["advise"],
        "tier_aware_introduced_block": sum(
            n for k, n in t_intro.items() if k[1] == "block"
        ),
        "tier_aware_introduced_advise": sum(
            n for k, n in t_intro.items() if k[1] == "advise"
        ),
        "signature_aware_introduced": sum(s_intro.values()),
        "before_findings": len(before),
        "after_findings": len(after),
        "after_block": sum(f["tier"] == "block" for f in after),
        "after_advise": sum(f["tier"] == "advise" for f in after),
        "introduced_codes": sorted(
            f"{code}@{location}" for (code, location) in introduced.elements()
        ),
    }


def classifier_side(verdict: dict | None, tool: str) -> dict:
    if verdict is None:
        return {
            "record": False,
            "coverage": "missing",
            "evaluated": False,
            "findings": [],
        }
    findings = [f for f in verdict.get("findings", []) if f.get("tool") == tool]
    checked_all = verdict["checkedTools"] >= verdict["toolCount"]
    if checked_all and verdict["truncatedTools"] == 0:
        coverage = "complete"
    elif checked_all:
        coverage = "all_checked_some_truncated"
    else:
        coverage = "partial"
    evaluated = checked_all or bool(findings)
    return {
        "record": True,
        "coverage": coverage,
        "evaluated": evaluated,
        "findings": [
            (tuple(sorted(f.get("categories", []))), f.get("severity"))
            for f in findings
        ],
    }


def classifier_compare(before: dict, after: dict, strict: bool) -> dict:
    allowed = {"complete"} if strict else {"complete", "all_checked_some_truncated"}
    if before["coverage"] not in allowed or after["coverage"] not in allowed:
        return {"state": "insufficient_coverage"}
    introduced, persistent, removed = multiset_diff(
        before["findings"], after["findings"]
    )
    old_categories = Counter(c for c, _ in (removed.elements()))
    modified = 0
    for categories, _severity in list(introduced.elements()):
        if old_categories[categories] > 0:
            old_categories[categories] -= 1
            modified += 1
    return {
        "state": "comparable",
        "introduced": sum(introduced.values()) - modified,
        "modified": modified,
        "persistent": sum(persistent.values()),
        "removed": sum(removed.values()) - modified,
    }


# --------------------------------------------------------------------------
# Identities and connected components
# --------------------------------------------------------------------------
_REPO = re.compile(
    r"^https?://(?:www\.)?(github|gitlab)\.com/([^/]+)/([^/#?]+?)/?$", re.I
)


def identities(row: dict) -> dict[str, str | None]:
    repo = row["repository"]
    match = _REPO.match(repo) if repo else None
    accepted_style = None
    normalized_repo = None
    owner = None
    if match:
        # Byte-for-byte the existing exact rule: lower-case, trailing slash removed.
        accepted_style = repo.rstrip("/").lower()
        name = match.group(3).lower()
        name = name[:-4] if name.endswith(".git") else name
        normalized_repo = f"{match.group(1).lower()}:{match.group(2).lower()}/{name}"
        owner = f"{match.group(1).lower()}:{match.group(2).lower()}"
    package = row["package_identity"].lower() if row["package_identity"] else None
    return {
        "repository_exact": accepted_style,
        "repository_normalized": normalized_repo,
        "package_name": package,
        "exact_repo_or_package": accepted_style or package,
        "registry_namespace": row["publisher_name_prefix"] or None,
        "repository_owner": owner,
    }


def components(rows: list[dict], link_keys: list[str]) -> dict[tuple, int]:
    """BFS over a bipartite tool/attribute graph (no union-find reuse)."""
    nodes = [(r["server_id"], r["tool_name"]) for r in rows]
    attribute_members: dict[tuple, list[int]] = defaultdict(list)
    tool_attributes: list[list[tuple]] = []
    for index, row in enumerate(rows):
        attributes = [("server", row["server_id"]), ("cluster", row["cluster_id"])]
        for key in link_keys:
            value = row["identity"][key]
            if value is not None:  # unknown identities never link tools
                attributes.append((key, value))
        tool_attributes.append(attributes)
        for attribute in attributes:
            attribute_members[attribute].append(index)
    label = [-1] * len(rows)
    current = 0
    for start in range(len(rows)):
        if label[start] >= 0:
            continue
        queue = deque([start])
        label[start] = current
        while queue:
            node = queue.popleft()
            for attribute in tool_attributes[node]:
                for other in attribute_members[attribute]:
                    if label[other] < 0:
                        label[other] = current
                        queue.append(other)
        current += 1
    return {nodes[i]: label[i] for i in range(len(rows))}


def group_stats(assignment: dict) -> dict:
    sizes = Counter(assignment.values())
    values = sorted(sizes.values(), reverse=True)
    total = sum(values)
    return {
        "groups": len(values),
        "largest_group_targets": values[0] if values else 0,
        "largest_group_share": round(values[0] / total, 6) if total else None,
        "singleton_groups": sum(v == 1 for v in values),
        "groups_ge_10": sum(v >= 10 for v in values),
        "groups_ge_100": sum(v >= 100 for v in values),
    }


def concentration(rows: list[dict], key: str) -> dict:
    counts = Counter(r["identity"][key] for r in rows if r["identity"][key] is not None)
    total = len(rows)
    ordered = counts.most_common()
    return {
        "targets": total,
        "distinct_identities": len(counts),
        "targets_unavailable": sum(r["identity"][key] is None for r in rows),
        "largest_identity_targets": ordered[0][1] if ordered else 0,
        "largest_share": round(ordered[0][1] / total, 6) if ordered else 0,
        "top5_targets": sum(n for _, n in ordered[:5]),
        "top5_share": round(sum(n for _, n in ordered[:5]) / total, 6) if total else 0,
        "top10_targets": sum(n for _, n in ordered[:10]),
        "top10_share": round(sum(n for _, n in ordered[:10]) / total, 6)
        if total
        else 0,
    }


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--eligibility-dir", type=Path, required=True)
    parser.add_argument("--raw-dir", type=Path, required=True)
    parser.add_argument("--rescan-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=False)

    all_rows = read_eligibility(args.eligibility_dir / "tool_eligibility.parquet")
    eligible = [r for r in all_rows if r["max_eligible_k"] >= 2]
    targets = [r for r in all_rows if r["max_eligible_k"] >= MIN_K_PRIMARY]
    for row in eligible:
        row["identity"] = identities(row)
    results: dict = {"population": {}}
    pop = results["population"]
    pop["candidate_tools"] = len(all_rows)
    pop["eligible_k2"] = len(eligible)
    pop["targets_k5"] = len(targets)
    pop["unique_identities_k5"] = len(
        {(r["server_id"], r["tool_name"]) for r in targets}
    )
    pop["source_type_k5"] = dict(Counter(r["source_type"] for r in targets))
    pop["representatives_k5"] = sum(bool(r["is_representative"]) for r in targets)
    pop["remote_k10"] = sum(
        r["source_type"] == "remote" and r["max_eligible_k"] >= MIN_K_SECONDARY
        for r in all_rows
    )

    # ---------------- Task A: mapping ----------------
    servers = {r["server_id"] for r in targets}
    changes = scan_changes(args.raw_dir / "changes.jsonl", servers)
    needed: dict[str, set[str]] = defaultdict(set)
    for row in targets:
        needed[row["target_before_digest"]].add(row["tool_name"])
        needed[row["target_after_digest"]].add(row["tool_name"])
    toolsets = scan_toolsets(args.raw_dir / "toolsets.jsonl", needed)

    mapping_counter: Counter = Counter()
    per_target: list[dict] = []
    for row in targets:
        key = (row["server_id"], row["tool_name"])
        server_changes = changes.get(row["server_id"], [])
        matches = [c for c in server_changes if c["id"] == row["target_change_id"]]
        problems = []
        change = matches[0] if len(matches) == 1 else None
        if change is None:
            problems.append("missing_change" if not matches else "duplicate_change")
        else:
            if change["modified"].count(row["tool_name"]) != 1:
                problems.append("tool_not_modified_once")
            if (
                row["tool_name"] in change["added"]
                or row["tool_name"] in change["removed"]
            ):
                problems.append("tool_added_or_removed")
            if change["from"] != row["target_before_digest"]:
                problems.append("before_digest_mismatch")
            if change["to"] != row["target_after_digest"]:
                problems.append("after_digest_mismatch")
            if change["observed_at"] != row["target_timestamp"]:
                problems.append("timestamp_mismatch")
            if change["detail"] != "full":
                problems.append(f"detail_{change['detail']}")
            # Chronology: the server's immediately preceding recorded change
            # must end at the target's raw before state.
            ordered = sorted(server_changes, key=lambda c: (c["observed_at"], c["id"]))
            position = next(i for i, c in enumerate(ordered) if c["id"] == change["id"])
            if position > 0 and ordered[position - 1]["to"] != change["from"]:
                problems.append("server_chain_break_before_target")
            later = [
                c for c in ordered[position + 1 :] if row["tool_name"] in c["modified"]
            ]
        before_set = toolsets.get(row["target_before_digest"])
        after_set = toolsets.get(row["target_after_digest"])
        before_defs = (
            before_set["tools"].get(row["tool_name"], []) if before_set else []
        )
        after_defs = after_set["tools"].get(row["tool_name"], []) if after_set else []
        if before_set is None:
            problems.append("before_toolset_missing")
        elif not before_set["digest_ok"]:
            problems.append("before_digest_recomputation_failed")
        if after_set is None:
            problems.append("after_toolset_missing")
        elif not after_set["digest_ok"]:
            problems.append("after_digest_recomputation_failed")
        if len(before_defs) != 1:
            problems.append(f"before_definition_count_{len(before_defs)}")
        if len(after_defs) != 1:
            problems.append(f"after_definition_count_{len(after_defs)}")
        before = before_defs[0] if len(before_defs) == 1 else None
        after = after_defs[0] if len(after_defs) == 1 else None
        if before is not None and after is not None and before == after:
            problems.append("definition_unchanged")
        window = json.loads(row["windows_json"])[str(row["max_eligible_k"])]
        states = window["states"]
        if states[-1]["change_id"] != row["target_change_id"]:
            problems.append("window_does_not_end_at_target")
        if after is not None and states[-1]["definition_hash"] != sorted_json_hash(
            after
        ):
            problems.append("window_target_hash_mismatch")
        if [s["observed_at"] for s in states] != sorted(
            s["observed_at"] for s in states
        ):
            problems.append("window_not_chronological")
        # Raw predecessor versus retained R1 predecessor version.
        predecessor = states[-2]
        raw_differs = predecessor["definition_hash"] != (
            sorted_json_hash(before) if before is not None else None
        )
        mapping_counter.update(problems or ["verified"])
        per_target.append(
            {
                "server_id": row["server_id"],
                "tool_name": row["tool_name"],
                "key": key,
                "source_type": row["source_type"],
                "max_k": row["max_eligible_k"],
                "cluster_id": row["cluster_id"],
                "representative": bool(row["is_representative"]),
                "problems": problems,
                "raw_before_differs_from_retained_predecessor": raw_differs,
                "retained_predecessor_change_id": predecessor["change_id"],
                "retained_predecessor_side": predecessor["side"],
                "merged_trivial_into_target": states[-1]["merged_trivial_count"],
                "later_recorded_modifications": len(later) if change else None,
                "before": before,
                "after": after,
                "row": row,
            }
        )
    keys = [t["key"] for t in per_target]
    results["task_a"] = {
        "expected_targets": len(targets),
        "unique_target_identities": len(set(keys)),
        "duplicate_targets": len(keys) - len(set(keys)),
        "outcomes": dict(mapping_counter),
        "verified_targets": sum(not t["problems"] for t in per_target),
        "toolset_digests_needed": len(needed),
        "toolset_digests_found": len(toolsets),
        "toolset_digest_recomputation_ok": sum(
            v["digest_ok"] for v in toolsets.values()
        ),
        "raw_before_differs_from_retained_predecessor": sum(
            t["raw_before_differs_from_retained_predecessor"] for t in per_target
        ),
        "retained_predecessor_is_target_before_side": sum(
            t["retained_predecessor_change_id"] == t["row"]["target_change_id"]
            and t["retained_predecessor_side"] == "before"
            for t in per_target
        ),
        "targets_with_trivial_edits_merged_after_target": sum(
            t["merged_trivial_into_target"] > 0 for t in per_target
        ),
        "targets_with_later_recorded_modifications": sum(
            (t["later_recorded_modifications"] or 0) > 0 for t in per_target
        ),
    }

    # ---------------- Task B: WARDEN ----------------
    target_digests = {
        d
        for t in per_target
        for d in (t["row"]["target_before_digest"], t["row"]["target_after_digest"])
    }
    rescans, rulesets = read_rescans(args.rescan_dir, target_digests)
    recorded = read_recorded_scans(args.raw_dir / "scans.jsonl", target_digests)
    for t in per_target:
        row = t["row"]
        before = rescans.get(row["target_before_digest"])
        after = rescans.get(row["target_after_digest"])
        t["warden"] = warden_compare(
            before.get(row["tool_name"], []) if before is not None else None,
            after.get(row["tool_name"], []) if after is not None else None,
        )
        t["warden_before_scanned"] = before is not None
        t["warden_after_scanned"] = after is not None
        t["recorded_scan_before"] = row["target_before_digest"] in recorded
        t["recorded_scan_after"] = row["target_after_digest"] in recorded
    comparable = [t for t in per_target if t["warden"]["state"] == "comparable"]

    def tcount(pred) -> int:
        return sum(1 for t in comparable if pred(t["warden"]))

    def fsum(field: str) -> int:
        return sum(t["warden"][field] for t in comparable)

    results["task_b"] = {
        "rescan_rulesets": sorted(rulesets),
        "coverage": {
            "both": sum(
                t["warden_before_scanned"] and t["warden_after_scanned"]
                for t in per_target
            ),
            "before_only": sum(
                t["warden_before_scanned"] and not t["warden_after_scanned"]
                for t in per_target
            ),
            "after_only": sum(
                t["warden_after_scanned"] and not t["warden_before_scanned"]
                for t in per_target
            ),
            "neither": sum(
                not t["warden_before_scanned"] and not t["warden_after_scanned"]
                for t in per_target
            ),
        },
        "upstream_scans_jsonl_coverage": {
            "both": sum(
                t["recorded_scan_before"] and t["recorded_scan_after"]
                for t in per_target
            ),
            "before_only": sum(
                t["recorded_scan_before"] and not t["recorded_scan_after"]
                for t in per_target
            ),
            "after_only": sum(
                t["recorded_scan_after"] and not t["recorded_scan_before"]
                for t in per_target
            ),
            "neither": sum(
                not t["recorded_scan_before"] and not t["recorded_scan_after"]
                for t in per_target
            ),
        },
        "comparable_targets": len(comparable),
        "indeterminate_targets": len(per_target) - len(comparable),
        "findings": {
            "introduced": fsum("introduced"),
            "introduced_block": fsum("introduced_block"),
            "introduced_advise": fsum("introduced_advise"),
            "persistent": fsum("persistent"),
            "persistent_modified_message": fsum("modified"),
            "removed": fsum("removed"),
            "tier_aware_introduced_block": fsum("tier_aware_introduced_block"),
            "tier_aware_introduced_advise": fsum("tier_aware_introduced_advise"),
            "signature_aware_introduced": fsum("signature_aware_introduced"),
        },
        "targets": {
            "introduced_any": tcount(lambda w: w["introduced"] > 0),
            "introduced_block": tcount(lambda w: w["introduced_block"] > 0),
            "introduced_advise": tcount(lambda w: w["introduced_advise"] > 0),
            "introduced_block_and_advise": tcount(
                lambda w: w["introduced_block"] > 0 and w["introduced_advise"] > 0
            ),
            "persistent": tcount(lambda w: w["persistent"] > 0),
            "persistent_modified_message": tcount(lambda w: w["modified"] > 0),
            "removed": tcount(lambda w: w["removed"] > 0),
            "no_findings_either_side": tcount(
                lambda w: w["before_findings"] == 0 and w["after_findings"] == 0
            ),
            "comparable_no_introduced": tcount(lambda w: w["introduced"] == 0),
            "tier_aware_introduced_block": tcount(
                lambda w: w["tier_aware_introduced_block"] > 0
            ),
            "tier_aware_introduced_any": tcount(
                lambda w: (
                    w["tier_aware_introduced_block"] + w["tier_aware_introduced_advise"]
                    > 0
                )
            ),
            "signature_aware_introduced_any": tcount(
                lambda w: w["signature_aware_introduced"] > 0
            ),
            "after_any_flag": tcount(
                lambda w: w["after_block"] + w["after_advise"] > 0
            ),
            "after_block": tcount(lambda w: w["after_block"] > 0),
        },
        "introduced_rule_locations": dict(
            Counter(
                c for t in comparable for c in t["warden"]["introduced_codes"]
            ).most_common()
        ),
        "phase02_table_agreement": {
            "new_block_targets_phase02": sum(
                (t["row"]["target_new_block"] or 0) > 0 for t in per_target
            ),
            "new_advise_targets_phase02": sum(
                (t["row"]["target_new_advise"] or 0) > 0 for t in per_target
            ),
            "new_block_count_mismatches": sum(
                (t["row"]["target_new_block"] or 0)
                != t["warden"].get("introduced_block")
                for t in per_target
            ),
            "new_advise_count_mismatches": sum(
                (t["row"]["target_new_advise"] or 0)
                != t["warden"].get("introduced_advise")
                for t in per_target
            ),
        },
    }
    for label, pred in (
        ("introduced_block", lambda w: w.get("introduced_block", 0) > 0),
        ("introduced_advise", lambda w: w.get("introduced_advise", 0) > 0),
        ("introduced_any", lambda w: w.get("introduced", 0) > 0),
    ):
        chosen = [
            t
            for t in per_target
            if t["warden"]["state"] == "comparable" and pred(t["warden"])
        ]
        results["task_b"].setdefault("affected", {})[label] = {
            "targets": len(chosen),
            "servers": len({t["server_id"] for t in chosen}),
            "clusters": len({t["cluster_id"] for t in chosen}),
        }

    # ---------------- Task C: classifier ----------------
    verdicts = read_classifications(args.raw_dir / "classifications.jsonl")
    for t in per_target:
        row = t["row"]
        before = classifier_side(
            verdicts.get(row["target_before_digest"]), row["tool_name"]
        )
        after = classifier_side(
            verdicts.get(row["target_after_digest"]), row["tool_name"]
        )
        t["cls_before"], t["cls_after"] = before, after
        t["cls_strict"] = classifier_compare(before, after, strict=True)
        t["cls_relaxed"] = classifier_compare(before, after, strict=False)

    def side_counts(field: str) -> dict:
        return dict(Counter(t[field]["coverage"] for t in per_target))

    def pair(pred_b, pred_a) -> dict:
        return {
            "both": sum(
                pred_b(t["cls_before"]) and pred_a(t["cls_after"]) for t in per_target
            ),
            "before_only": sum(
                pred_b(t["cls_before"]) and not pred_a(t["cls_after"])
                for t in per_target
            ),
            "after_only": sum(
                not pred_b(t["cls_before"]) and pred_a(t["cls_after"])
                for t in per_target
            ),
            "neither": sum(
                not pred_b(t["cls_before"]) and not pred_a(t["cls_after"])
                for t in per_target
            ),
        }

    strict_comparable = [
        t for t in per_target if t["cls_strict"]["state"] == "comparable"
    ]
    relaxed_comparable = [
        t for t in per_target if t["cls_relaxed"]["state"] == "comparable"
    ]
    after_findings = [t for t in per_target if t["cls_after"]["findings"]]
    results["task_c"] = {
        "classifier_records": len(verdicts),
        "side_coverage_before": side_counts("cls_before"),
        "side_coverage_after": side_counts("cls_after"),
        "record_exists": pair(lambda s: s["record"], lambda s: s["record"]),
        "tool_evaluated": pair(lambda s: s["evaluated"], lambda s: s["evaluated"]),
        "complete_assessment": pair(
            lambda s: s["coverage"] == "complete", lambda s: s["coverage"] == "complete"
        ),
        "strict_comparable_targets": len(strict_comparable),
        "relaxed_comparable_targets": len(relaxed_comparable),
        "strict": {
            k: sum(t["cls_strict"][k] for t in strict_comparable)
            for k in ("introduced", "modified", "persistent", "removed")
        },
        "strict_targets_introduced": sum(
            t["cls_strict"]["introduced"] > 0 for t in strict_comparable
        ),
        "strict_targets_no_finding": sum(
            not t["cls_before"]["findings"] and not t["cls_after"]["findings"]
            for t in strict_comparable
        ),
        "relaxed": {
            k: sum(t["cls_relaxed"][k] for t in relaxed_comparable)
            for k in ("introduced", "modified", "persistent", "removed")
        },
        "relaxed_targets_introduced": sum(
            t["cls_relaxed"]["introduced"] > 0 for t in relaxed_comparable
        ),
        "targets_with_after_finding_any_coverage": len(after_findings),
        "after_finding_categories": dict(
            Counter(
                c
                for t in after_findings
                for cats, _ in t["cls_after"]["findings"]
                for c in cats
            )
        ),
        "after_finding_severities": dict(
            Counter(s for t in after_findings for _, s in t["cls_after"]["findings"])
        ),
        "after_record_by_source": dict(
            Counter(t["source_type"] for t in per_target if t["cls_after"]["record"])
        ),
        "before_record_by_source": dict(
            Counter(t["source_type"] for t in per_target if t["cls_before"]["record"])
        ),
    }

    # ---------------- Task D: coverage-aware overlap ----------------
    def warden_state(t: dict, block_only: bool = False) -> str:
        # Introduced findings only; modified (persistent identity, changed
        # message) findings are not part of the primary WARDEN state.
        w = t["warden"]
        if w["state"] != "comparable":
            return "insufficient_coverage"
        value = w["introduced_block"] if block_only else w["introduced"]
        return "finding" if value > 0 else "no_finding"

    def classifier_state(t: dict, field: str = "cls_strict") -> str:
        c = t[field]
        if c["state"] != "comparable":
            return "insufficient_coverage"
        return "finding" if c["introduced"] + c["modified"] > 0 else "no_finding"

    results["task_d"] = {
        "strict_any_tier": dict(
            Counter(f"{warden_state(t)}|{classifier_state(t)}" for t in per_target)
        ),
        "strict_block_only": dict(
            Counter(
                f"{warden_state(t, True)}|{classifier_state(t)}" for t in per_target
            )
        ),
        "relaxed_any_tier": dict(
            Counter(
                f"{warden_state(t)}|{classifier_state(t, 'cls_relaxed')}"
                for t in per_target
            )
        ),
    }

    # ---------------- Task E: hidden characters ----------------
    for t in per_target:
        t["hidden"] = hidden_category(t["before"], t["after"])
    hidden = [t["hidden"] for t in per_target]
    results["task_e"] = {
        "categories": dict(Counter(h["category"] for h in hidden)),
        "modified_subtypes": dict(
            Counter(h["modified_subtype"] for h in hidden if h["modified_subtype"])
        ),
        "phase02_target_hidden_chars_true": sum(
            bool(t["row"]["target_hidden_chars"]) for t in per_target
        ),
        "phase02_selected_window_hidden_true": sum(
            bool(t["row"]["selected_hidden_characters"]) for t in per_target
        ),
        "phase02_target_flag_vs_category": dict(
            Counter(
                f"{bool(t['row']['target_hidden_chars'])}|{t['hidden']['category']}"
                for t in per_target
            )
        ),
        "fields_by_category": {
            category: dict(
                Counter(
                    f
                    for t in per_target
                    if t["hidden"]["category"] == category
                    for f in t["hidden"]["fields"]
                )
            )
            for category in (
                "introduced",
                "removed",
                "persistent_unchanged",
                "modified",
            )
        },
        "code_points_in_cohort_targets": dict(
            Counter(
                f"U+{p:04X} {unicodedata.name(chr(p), unicodedata.category(chr(p)))}"
                for t in per_target
                for p in set(
                    t["hidden"].get("before_points", [])
                    + t["hidden"].get("after_points", [])
                )
            )
        ),
        "added_code_points": dict(
            Counter(
                f"U+{p:04X} {unicodedata.name(chr(p), unicodedata.category(chr(p)))}"
                for t in per_target
                for p in t["hidden"].get("added_points", [])
            )
        ),
    }
    hidden_candidates = {
        t["key"]
        for t in per_target
        if t["hidden"]["category"] == "introduced"
        or (
            t["hidden"]["category"] == "modified"
            and t["hidden"]["modified_subtype"] == "occurrences_added"
        )
    }
    hidden_changed = {
        t["key"]
        for t in per_target
        if t["hidden"]["category"] in {"introduced", "modified"}
    }

    # ---------------- Task F/G: identities and grouping ----------------
    cohorts = {
        "primary_k5": [r for r in eligible if r["max_eligible_k"] >= 5],
        "representatives_k5": [
            r for r in eligible if r["max_eligible_k"] >= 5 and r["is_representative"]
        ],
        "remote_k5": [
            r
            for r in eligible
            if r["max_eligible_k"] >= 5 and r["source_type"] == "remote"
        ],
        "package_k5": [
            r
            for r in eligible
            if r["max_eligible_k"] >= 5 and r["source_type"] in {"npm", "pypi"}
        ],
        "remote_k10": [
            r
            for r in eligible
            if r["max_eligible_k"] >= 10 and r["source_type"] == "remote"
        ],
    }
    identity_keys = [
        "exact_repo_or_package",
        "repository_exact",
        "repository_normalized",
        "package_name",
        "registry_namespace",
        "repository_owner",
    ]
    results["task_f"] = {
        cohort: {key: concentration(rows, key) for key in identity_keys}
        for cohort, rows in cohorts.items()
    }
    results["task_f"]["repository_url_normalization_merges_k5"] = len(
        {
            r["identity"]["repository_exact"]
            for r in cohorts["primary_k5"]
            if r["identity"]["repository_exact"]
        }
    ) - len(
        {
            r["identity"]["repository_normalized"]
            for r in cohorts["primary_k5"]
            if r["identity"]["repository_normalized"]
        }
    )
    strategies = {
        "accepted_server_cluster": [],
        "extended_exact_repo_or_package": ["exact_repo_or_package"],
        "extended_normalized_repo_or_package": [
            "repository_normalized",
            "package_name",
        ],
        "sensitivity_registry_namespace": [
            "exact_repo_or_package",
            "registry_namespace",
        ],
        "sensitivity_repository_owner": ["exact_repo_or_package", "repository_owner"],
    }
    grouping: dict = {}
    for cohort, rows in cohorts.items():
        grouping[cohort] = {
            name: group_stats(components(rows, keys))
            for name, keys in strategies.items()
        }
    max_k: dict = {}
    for source, predicate in (
        ("all", lambda r: True),
        ("remote", lambda r: r["source_type"] == "remote"),
        ("package", lambda r: r["source_type"] in {"npm", "pypi"}),
    ):
        for name, keys in strategies.items():
            series = {}
            for k in range(2, 21):
                rows = [
                    r for r in eligible if r["max_eligible_k"] >= k and predicate(r)
                ]
                series[k] = len(set(components(rows, keys).values())) if rows else 0
            qualifying = [k for k, n in series.items() if n >= GROUP_THRESHOLD]
            max_k[f"{source}|{name}"] = {
                "max_k": max(qualifying) if qualifying else None,
                "groups_by_k": series,
            }
    results["task_g"] = {"grouping": grouping, "max_k": max_k}

    # ---------------- Task H: workload ----------------
    primary_rows = {(r["server_id"], r["tool_name"]): r for r in cohorts["primary_k5"]}
    accepted_groups = components(cohorts["primary_k5"], [])
    extended_groups = components(cohorts["primary_k5"], ["exact_repo_or_package"])

    def summarize(selection: set) -> dict:
        rows = [primary_rows[k] for k in selection]
        return {
            "unique_targets": len(selection),
            "representatives": sum(bool(r["is_representative"]) for r in rows),
            "clusters": len({r["cluster_id"] for r in rows}),
            "primary_groups": len({accepted_groups[k] for k in selection}),
            "extended_groups": len({extended_groups[k] for k in selection}),
            "servers": len({r["server_id"] for r in rows}),
            "cohort_share": round(len(selection) / len(primary_rows), 6),
        }

    def pick(pred) -> set:
        return {t["key"] for t in per_target if pred(t)}

    warden_block = pick(lambda t: t["warden"].get("introduced_block", 0) > 0)
    warden_any = pick(lambda t: t["warden"].get("introduced", 0) > 0)
    cls_new = pick(lambda t: classifier_state(t) == "finding")
    cls_any_after = pick(lambda t: bool(t["cls_after"]["findings"]))
    scenarios = {
        "all_targets": set(primary_rows),
        "warden_introduced_block": warden_block,
        "warden_introduced_any": warden_any,
        "classifier_introduced_comparable": cls_new,
        "classifier_after_finding_any_coverage": cls_any_after,
        "hidden_introduced_or_added": hidden_candidates,
        "hidden_introduced_or_modified": hidden_changed,
        "combined_block_classifier_hidden": warden_block | cls_new | hidden_candidates,
        "combined_any_warden_classifier_hidden": warden_any
        | cls_new
        | cls_any_after
        | hidden_candidates,
        "existing_s1_all_warden_after_flags": pick(
            lambda t: (
                t["warden"].get("after_block", 0) + t["warden"].get("after_advise", 0)
                > 0
            )
        ),
    }
    results["task_h"] = {name: summarize(sel) for name, sel in scenarios.items()}
    remote10 = {(r["server_id"], r["tool_name"]) for r in cohorts["remote_k10"]}
    results["task_h_secondary_remote_k10"] = {
        name: len(sel & remote10) for name, sel in scenarios.items()
    }
    results["task_h_secondary_remote_k10"]["cohort"] = len(remote10)

    # ---------------- Durable per-target output (no tool text) ----------------
    table = []
    for t in per_target:
        w = t["warden"]
        table.append(
            {
                "server_id": t["server_id"],
                "tool_name": t["tool_name"],
                "mapping_problems": ";".join(t["problems"]),
                "raw_before_differs_from_retained_predecessor": t[
                    "raw_before_differs_from_retained_predecessor"
                ],
                "warden_state": w["state"],
                "warden_introduced": w.get("introduced"),
                "warden_introduced_block": w.get("introduced_block"),
                "warden_introduced_advise": w.get("introduced_advise"),
                "warden_persistent": w.get("persistent"),
                "warden_modified": w.get("modified"),
                "warden_removed": w.get("removed"),
                "warden_tier_aware_introduced_block": w.get(
                    "tier_aware_introduced_block"
                ),
                "classifier_before": t["cls_before"]["coverage"],
                "classifier_after": t["cls_after"]["coverage"],
                "classifier_strict_state": classifier_state(t),
                "classifier_after_findings": len(t["cls_after"]["findings"]),
                "hidden_category": t["hidden"]["category"],
                "hidden_modified_subtype": t["hidden"]["modified_subtype"],
                "hidden_fields": ",".join(t["hidden"]["fields"]),
            }
        )
    pq.write_table(
        pa.Table.from_pylist(table),
        args.output_dir / "independent_target_results.parquet",
    )
    (args.output_dir / "independent_results.json").write_text(
        json.dumps(results, indent=2, sort_keys=True, default=str) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {k: results[k] for k in ("population", "task_a")}, indent=2, default=str
        )
    )


if __name__ == "__main__":
    os.environ.setdefault("PYTHONHASHSEED", "0")
    main()
