"""Activity 03.03 partitioning: grouping, allocation, configuration,
exposure, reporting and end-to-end provenance on small synthetic fixtures."""

import csv
import hashlib
import json
import random
from collections import Counter
from dataclasses import replace
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
import yaml

from mcp_history_security.data.histor.index import build_definition_index
from mcp_history_security.data.histor.partition_validation import validate_partition
from mcp_history_security.data.histor.partitioning import (
    PARTITIONS,
    REGISTER_COLUMNS,
    AllocationSettings,
    Objective,
    Target,
    allocate,
    assignment_rows,
    components,
    definition_index,
    definition_profiles,
    group_profiles,
    history_overlap,
    load_config,
    objective_rows,
    read_exposure_register,
    resolve_pins,
    run_partitioning,
    source_identity,
    target_partitions,
)
from mcp_history_security.data.histor.sources import definition_hash

REPO = Path(__file__).resolve().parents[2]
CONFIG = REPO / "configs" / "data" / "histor_partitioning.yaml"
NO_EVIDENCE = {
    "warden_coverage": "both_scanned",
    "warden_new": 0,
    "warden_new_block": 0,
    "warden_modified": 0,
    "warden_persistent": 0,
    "warden_removed": 0,
    "warden_before_findings": 0,
    "warden_after_findings": 0,
    "warden_after_block": 0,
    "warden_state": "no_finding",
    "classifier_state": "insufficient_coverage",
    "classifier_comparison": "indeterminate",
    "classifier_after_findings": 0,
    "hidden_change": "none",
}
INTRODUCED = {**NO_EVIDENCE, "warden_new": 1, "warden_state": "finding"}
SETTINGS = AllocationSettings(100.0, 10, 0.10, 3.0, 500, 21)
RATIOS = {"train": 0.70, "validation": 0.15, "test": 0.15}
EVIDENCE = {"train": 0.60, "validation": 0.15, "test": 0.25}


def _target(
    name: str = "t",
    server: str = "s",
    cluster: str | None = None,
    repository: str | None = None,
    package: str | None = None,
    source: str = "remote",
    k: int = 5,
    namespace: str | None = None,
    evidence: dict | None = None,
    hashes: tuple[str, ...] = (),
    representative: bool = True,
) -> Target:
    return Target(
        key=(server, name),
        server_id=server,
        tool_name=name,
        target_change_id=1,
        source_type=source,
        max_k=k,
        cluster_id=cluster or f"c-{server}-{name}",
        exact_cluster=f"e-{server}-{name}",
        normalized_cluster=f"n-{server}-{name}",
        representative=representative,
        repository=repository,
        package_identity=package,
        namespace=namespace,
        timestamp="2026-10-01T00:00:00Z",
        secondary=source == "remote" and k >= 10,
        window_hashes=hashes or (f"h-{server}-{name}",),
        evidence=evidence or NO_EVIDENCE,
    )


def _objectives() -> tuple[Objective, ...]:
    return load_config(CONFIG).objectives


def _allocate(targets, policy="g1", pins=None, ratios=RATIOS, settings=SETTINGS):
    groups = components(targets, policy, {})
    profiles = group_profiles(targets, groups, _objectives(), pins or {})
    result = allocate(profiles, _objectives(), ratios, EVIDENCE, settings)
    return (
        groups,
        profiles,
        result,
        target_partitions(targets, groups, result.assignment),
    )


# --------------------------------------------------------------------------
# Grouping and identity


def test_same_server_and_duplicate_cluster_link_transitively() -> None:
    targets = [
        _target("a", server="x", cluster="one"),
        _target("b", server="x", cluster="two"),
        _target("c", server="z", cluster="two"),
        _target("d", server="q", cluster="four"),
    ]
    groups = components(targets, "g1")
    assert len({groups[t.key] for t in targets[:3]}) == 1
    assert groups[targets[3].key] != groups[targets[0].key]


def test_repository_and_package_link_but_unknown_identity_does_not() -> None:
    targets = [
        _target(server="a", repository="https://github.com/x/y"),
        _target(server="b", repository="https://github.com/X/y/"),
        _target(server="c", package="Pkg"),
        _target(server="d", package="pkg"),
        _target(server="e"),
        _target(server="f"),
    ]
    groups = components(targets, "g2")
    assert groups[targets[0].key] == groups[targets[1].key]
    assert groups[targets[2].key] == groups[targets[3].key]
    assert groups[targets[4].key] != groups[targets[5].key]
    assert source_identity(targets[4]) == (None, "unknown")


def test_repository_normalization_edge_cases() -> None:
    plain = _target(server="a", repository="https://github.com/o/r")
    dot_git = _target(server="b", repository="https://github.com/o/r.git")
    subpath = _target(server="c", repository="https://github.com/o/r/tree/main")
    groups = components([plain, dot_git, subpath], "g2")
    # Accepted 03.01 semantics keep ".git" distinct and ignore non-root URLs.
    assert groups[plain.key] != groups[dot_git.key]
    assert source_identity(subpath) == (None, "unknown")
    normalized = components([plain, dot_git, subpath], "g2_normalized")
    assert normalized[plain.key] == normalized[dot_git.key]


def test_package_ecosystem_collision_and_repository_with_package() -> None:
    npm = _target(server="a", source="npm", package="tool")
    pypi = _target(server="b", source="pypi", package="tool")
    both = _target(
        server="c", source="npm", package="lib", repository="https://github.com/o/r"
    )
    package_only = _target(server="d", source="npm", package="lib")
    targets = [npm, pypi, both, package_only]
    accepted = components(targets, "g2")
    normalized = components(targets, "g2_normalized")
    # Accepted rule: lowercased package name links across ecosystems, and a
    # repository suppresses the package edge (REV-0303-010 latent gap).
    assert accepted[npm.key] == accepted[pypi.key]
    assert accepted[both.key] != accepted[package_only.key]
    # Sensitivity rule: ecosystem-qualified and both edges.
    assert normalized[npm.key] != normalized[pypi.key]
    assert normalized[both.key] == normalized[package_only.key]


def test_namespace_links_only_in_g3_and_history_only_in_plus_policies() -> None:
    a = _target(server="a", namespace="io.x", hashes=("shared",))
    b = _target(server="b", namespace="IO.X")
    c = _target(server="c", hashes=("shared",))
    targets = [a, b, c]
    edges = {"shared": [a.key, c.key]}
    assert components(targets, "g2", edges)[a.key] != components(targets, "g2")[b.key]
    assert components(targets, "g3", edges)[a.key] == components(targets, "g3")[b.key]
    assert components(targets, "g2", edges)[a.key] != components(targets, "g2")[c.key]
    plus = components(targets, "g2_plus", edges)
    assert plus[a.key] == plus[c.key]
    with pytest.raises(ValueError, match="requires historical-overlap"):
        components(targets, "g2_plus")


class _Store:
    def __init__(self, tools: dict[tuple[str, str], dict]) -> None:
        self.tools = tools

    def lookup(self, digest, name):
        tool = self.tools.get((digest, name))
        if tool is None:
            return "absent", None, None
        return "present", definition_hash(tool), dict(tool)


def test_history_overlap_keeps_meaningful_and_skips_generic_definitions() -> None:
    meaningful = {"name": "t", "description": "Returns the full account record."}
    generic = {"name": "u", "description": "", "inputSchema": {"type": "object"}}
    hm, hg = definition_hash(meaningful), definition_hash(generic)
    targets = [
        _target("t", server="a", hashes=(hm,)),
        _target("t", server="b", hashes=(hm,)),
        _target("u", server="c", hashes=(hg,)),
        _target("u", server="d", hashes=(hg,)),
        _target("v", server="e", hashes=("solo",)),
    ]
    store = _Store({("da", "t"): meaningful, ("dc", "u"): generic})
    digests = {
        ("a", "t"): {hm: "da"},
        ("b", "t"): {hm: "da"},
        ("c", "u"): {hg: "dc"},
        ("d", "u"): {hg: "dc"},
        ("e", "v"): {"solo": "de"},
    }
    edges, rows = history_overlap(targets, store, digests, 20)
    assert set(edges) == {hm}
    assert {row["treatment"] for row in rows} == {"g2_plus_edge", "generic_no_edge"}


def test_history_overlap_rejects_unresolvable_shared_definition() -> None:
    targets = [_target(server="a", hashes=("x",)), _target(server="b", hashes=("x",))]
    digests = {t.key: {"x": "missing"} for t in targets}
    with pytest.raises(ValueError, match="unresolvable"):
        history_overlap(targets, _Store({}), digests, 20)


def test_definition_profiles_record_length_and_modification_type() -> None:
    target = replace(_target("t", server="a"), before_digest="b", after_digest="a")
    missing = replace(_target("t", server="z"), before_digest="b", after_digest="x")
    before = {"name": "t", "description": "old"}
    after = {"name": "t", "description": "new", "inputSchema": {"type": "object"}}
    store = _Store({("b", "t"): before, ("a", "t"): after})
    profiles = definition_profiles([target, missing], store)
    assert profiles[target.key]["modification"] == "description+input_schema"
    assert profiles[target.key]["definition_chars"] > 0
    assert profiles[missing.key] == {"definition_chars": None, "modification": None}


# --------------------------------------------------------------------------
# Allocation


def test_many_small_groups_follow_group_ratio() -> None:
    targets = [_target(server=f"s{n:03d}") for n in range(200)]
    _, _, result, _ = _allocate(targets)
    counts = Counter(result.assignment.values())
    assert abs(counts["train"] - 140) <= 10
    assert abs(counts["validation"] - 30) <= 10
    assert abs(counts["test"] - 30) <= 10
    assert result.converged


def test_large_indivisible_group_is_never_split() -> None:
    big = [_target(f"t{n}", server="big") for n in range(60)]
    small = [_target(server=f"s{n}") for n in range(60)]
    _, _, result, partition = _allocate(big + small)
    assert len({partition[t.key] for t in big}) == 1
    assert set(partition) == {t.key for t in big + small}


def test_conflicting_objectives_are_reported_not_hidden() -> None:
    # One 80-target group: target and group ratios cannot both be met.
    big = [_target(f"t{n}", server="big") for n in range(80)]
    small = [_target(server=f"s{n}") for n in range(20)]
    targets = big + small
    _, profiles, result, _ = _allocate(targets)
    rows = objective_rows(
        "x", profiles, result.assignment, _objectives(), RATIOS, EVIDENCE, SETTINGS
    )
    breached = {r["objective"] for r in rows if r["within_tolerance"] is False}
    assert breached  # infeasibility surfaces in the deviation table
    assert result.loss > 0


def test_empty_and_single_group_strata_are_rare_not_optimized() -> None:
    targets = [_target(server=f"s{n}") for n in range(50)]
    targets.append(_target(server="ev", evidence=INTRODUCED))
    _, _, result, _ = _allocate(targets)
    assert result.rare_objectives["introduced_warden_groups"] == 1
    assert result.rare_objectives["secondary_groups"] == 0
    assert "introduced_warden_groups" not in result.active_objectives


def test_rare_evidence_groups_follow_the_evidence_ratio() -> None:
    plain = [_target(server=f"p{n:03d}") for n in range(160)]
    evidence = [_target(server=f"e{n:03d}", evidence=INTRODUCED) for n in range(40)]
    _, _, _, partition = _allocate(plain + evidence)
    counts = Counter(partition[t.key] for t in evidence)
    assert abs(counts["test"] / 40 - 0.25) <= 0.05 + 1e-9
    assert abs(counts["validation"] / 40 - 0.15) <= 0.05 + 1e-9


def test_overlapping_evidence_groups_count_once_per_population() -> None:
    both = {**INTRODUCED, "warden_modified": 1}
    targets = [_target(server=f"s{n}", evidence=both) for n in range(12)]
    groups = components(targets, "g1")
    profiles = group_profiles(targets, groups, _objectives(), {})
    for profile in profiles:
        assert profile.contributions["introduced_warden_groups"] == 1
        assert profile.contributions["introduced_or_modified_groups"] == 1
        assert profile.contributions["candidate_queue_groups"] == 1
        assert profile.contributions["suspicious_targets"] == 1
    family = [
        o.weight
        for o in _objectives()
        if o.name
        in {
            "introduced_warden_groups",
            "introduced_or_modified_groups",
            "candidate_queue_groups",
        }
    ]
    assert sum(family) == pytest.approx(4.0, abs=1e-3)


def test_secondary_groups_are_spread_across_partitions() -> None:
    plain = [_target(server=f"p{n:03d}") for n in range(100)]
    secondary = [_target(server=f"r{n:03d}", k=12) for n in range(60)]
    _, _, _, partition = _allocate(plain + secondary)
    counts = Counter(partition[t.key] for t in secondary)
    assert all(abs(counts[p] / 60 - RATIOS[p]) <= 0.05 + 1e-9 for p in PARTITIONS)


def test_material_exposure_pins_the_whole_component(tmp_path) -> None:
    exposed = _target("a", server="exposed", cluster="dup")
    linked = _target("a", server="linked", cluster="dup")
    others = [_target(server=f"s{n}") for n in range(30)]
    targets = [exposed, linked, *others]
    groups = components(targets, "g1")
    register = [{"server_id": "exposed", "materiality": "material", "exposure_id": "E"}]
    config = load_config(CONFIG)
    pins = resolve_pins(targets, groups, register, config, identity_pins=[])
    assert pins == {groups[exposed.key]: ("train", ("E",))}
    _, _, _, partition = _allocate(targets, pins=pins)
    assert partition[exposed.key] == partition[linked.key] == "train"


def test_conflicting_pins_abort() -> None:
    target = _target(server="x", repository="https://github.com/o/r")
    groups = components([target], "g2")
    register = [{"server_id": "x", "materiality": "material", "exposure_id": "E"}]
    with pytest.raises(ValueError, match="conflicting pins"):
        resolve_pins(
            [target],
            groups,
            register,
            load_config(CONFIG),
            identity_pins=[("https://github.com/o/r", "test", "r")],
        )
    with pytest.raises(ValueError, match="no eligible target"):
        resolve_pins(
            [target], groups, [], load_config(CONFIG), [("https://x/y", "train", "r")]
        )


def test_allocation_is_deterministic_and_independent_of_input_order() -> None:
    targets = [_target(server=f"s{n % 37}", name=f"t{n}") for n in range(150)]
    targets += [_target(server=f"e{n}", evidence=INTRODUCED) for n in range(15)]
    _, _, first, partition = _allocate(targets)
    shuffled = list(targets)
    random.Random(7).shuffle(shuffled)
    _, _, second, shuffled_partition = _allocate(shuffled)
    assert first.assignment == second.assignment
    assert partition == shuffled_partition


# --------------------------------------------------------------------------
# Scientific consistency of assignment rows


def test_assignment_rows_inherit_one_partition_per_target() -> None:
    rep = _target("a", server="x", cluster="dup", k=12)
    non_rep = _target("a", server="y", cluster="dup", representative=False)
    others = [_target(server=f"s{n}") for n in range(20)]
    targets = [rep, non_rep, *others]
    groups, _, _, partition = _allocate(targets)
    rows = assignment_rows(targets, groups, groups, partition, [], "v")
    by_key = {(r["server_id"], r["tool_name"]): r for r in rows}
    assert len(rows) == len(targets)
    assert by_key[rep.key]["secondary_cohort"] and by_key[rep.key]["primary_cohort"]
    assert by_key[rep.key]["partition"] == by_key[non_rep.key]["partition"]
    assert not by_key[non_rep.key]["duplicate_representative"]
    sources = [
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
    result = validate_partition(
        rows,
        sources,
        secondary_source_type="remote",
        secondary_minimum_k=10,
        history_hashes={t.key: t.window_hashes for t in targets},
        history_is_protected=True,
        pair_hashes={t.key: (f"b{t.key}", f"a{t.key}") for t in targets},
        exposure_pins={},
    )
    assert result["hard_checks_passed"], result["blocking_failures"]


# --------------------------------------------------------------------------
# Configuration and exposure register


def test_repository_configuration_is_valid_and_consistent() -> None:
    config = load_config(CONFIG)
    assert config.candidate_policy == "g2_plus"
    assert config.preferred_ratio in config.candidates
    assert config.material_partition == "train"
    assert config.inputs["exposure_register"].name.endswith(".csv")
    register = read_exposure_register(config.inputs["exposure_register"])
    material = {r["server_id"] for r in register if r["materiality"] == "material"}
    assert material == {"52048cfe762f0895", "1fc07c5e861527b8"}


@pytest.mark.parametrize(
    ("path", "value", "message"),
    [
        (("partitioning", "random_seed"), 42, "seed-free"),
        (("ratios", "candidates", "70/15/15", "train"), 0.9, "sum to 1"),
        (("grouping", "candidate_policy"), "g9", "unknown candidate policy"),
        (("ratios", "preferred"), "50/25/25", "not a candidate"),
        (("pins", "material_exposure_partition"), "holdout", "valid partition"),
        (("partitioning", "expected_primary_targets"), -1, "positive integer"),
    ],
)
def test_invalid_configuration_is_rejected(tmp_path, path, value, message) -> None:
    raw = yaml.safe_load(CONFIG.read_text())
    node = raw
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    bad = tmp_path / "configs" / "data" / "bad.yaml"
    bad.parent.mkdir(parents=True)
    bad.write_text(yaml.safe_dump(raw))
    with pytest.raises(ValueError, match=message):
        load_config(bad)


def test_unknown_objective_and_missing_key_are_rejected(tmp_path) -> None:
    raw = yaml.safe_load(CONFIG.read_text())
    raw["objectives"][0]["name"] = "made_up"
    bad = tmp_path / "configs" / "data" / "bad.yaml"
    bad.parent.mkdir(parents=True)
    bad.write_text(yaml.safe_dump(raw))
    with pytest.raises(ValueError, match="unknown objective"):
        load_config(bad)
    raw["objectives"][0]["name"] = "protected_groups"
    del raw["allocation"]
    bad.write_text(yaml.safe_dump(raw))
    with pytest.raises(ValueError, match="lacks required key"):
        load_config(bad)


def _register(path: Path, rows: list[dict]) -> Path:
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=REGISTER_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    return path


def _entry(**extra) -> dict:
    row = dict.fromkeys(REGISTER_COLUMNS, "x")
    row.update(
        exposure_id="E1",
        server_id="s",
        exposure_type="individual_security",
        materiality="material",
        required_treatment="pin_train",
    )
    row.update(extra)
    return row


@pytest.mark.parametrize(
    ("rows", "message"),
    [
        ([_entry(), _entry()], "duplicate exposure"),
        ([_entry(materiality="material", required_treatment="none")], "pinned"),
        ([_entry(exposure_type="aggregate_analysis")], "only aggregate"),
        ([_entry(materiality="maybe")], "unknown materiality"),
    ],
)
def test_invalid_exposure_register_is_rejected(tmp_path, rows, message) -> None:
    with pytest.raises(ValueError, match=message):
        read_exposure_register(_register(tmp_path / "r.csv", rows))


# --------------------------------------------------------------------------
# End-to-end synthetic run: manifest integrity and same-code determinism


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _build_fixture(root: Path) -> Path:
    """A miniature repository with eligibility, evidence, mapping, raw
    toolsets, a definition index, an exposure register and configuration."""
    data = root / "data"
    for folder in ("elig", "evid", "raw"):
        (data / folder).mkdir(parents=True)
    servers = []
    for n in range(40):
        tools = ["a", "b"] if n % 5 == 0 else ["a"]
        repo = "https://github.com/dominant/r" if n < 2 else None
        if 10 <= n < 14:
            repo = "https://github.com/shared/r"
        servers.append((f"s{n:02d}", tools, repo))
    toolsets, changes, eligibility, evidence, mapping = [], [], [], [], []
    shared = {"name": "a", "description": "A shared long description of a tool."}
    for index, (server, tools, repo) in enumerate(servers):
        before = [
            shared
            if server in {"s20", "s30"} and tool == "a"
            else {"name": tool, "description": f"{server} {tool} version one"}
            for tool in tools
        ]
        after = [{"name": t, "description": f"{server} {t} version two"} for t in tools]
        toolsets += [
            {"digest": f"b-{server}", "toolsJson": json.dumps(before)},
            {"digest": f"a-{server}", "toolsJson": json.dumps(after)},
        ]
        changes.append(
            {
                "id": index,
                "serverId": server,
                "observedAt": "2026-10-01T00:00:00Z",
                "fromToolSetDigest": f"b-{server}",
                "toToolSetDigest": f"a-{server}",
                "summaryJson": json.dumps(
                    {"detail": "full", "modified": [{"tool": t} for t in tools]}
                ),
            }
        )
        for position, tool in enumerate(tools):
            hb = definition_hash(before[position])
            ha = definition_hash(after[position])
            k = 12 if index % 4 == 0 else 5
            windows = {
                str(size): {
                    "eligible": True,
                    "states": [
                        {"definition_hash": hb, "toolset_digest": f"b-{server}"},
                        {"definition_hash": ha, "toolset_digest": f"a-{server}"},
                    ],
                }
                for size in (5, 10)
            }
            flag = index % 3 == 0
            eligibility.append(
                {
                    "server_id": server,
                    "tool_name": tool,
                    "target_change_id": index * 10 + position,
                    "source_type": "remote",
                    "max_eligible_k": k,
                    "cluster_id": f"c-{server}-{tool}",
                    "exact_cluster": f"e-{server}-{tool}",
                    "normalized_cluster": f"n-{server}-{tool}",
                    "is_representative": True,
                    "repository": repo,
                    "package_identity": None,
                    "publisher_name_prefix": None,
                    "target_timestamp": f"2026-10-{1 + index % 28:02d}T00:00:00Z",
                    "windows_json": json.dumps(windows),
                    "target_before_digest": f"b-{server}",
                    "target_after_digest": f"a-{server}",
                }
            )
            evidence.append(
                {
                    "server_id": server,
                    "tool_name": tool,
                    "target_change_id": index * 10 + position,
                    **(INTRODUCED if flag else NO_EVIDENCE),
                }
            )
            mapping.append(
                {
                    "server_id": server,
                    "tool_name": tool,
                    "target_change_id": str(index * 10 + position),
                    "before_definition_hash": hb,
                    "after_definition_hash": ha,
                }
            )
    # One ineligible row proves the k filter.
    eligibility.append({**eligibility[0], "tool_name": "short", "max_eligible_k": 2})
    raw = data / "raw"
    (raw / "toolsets.jsonl").write_text(
        "\n".join(map(json.dumps, toolsets)) + "\n", encoding="utf-8"
    )
    (raw / "changes.jsonl").write_text(
        "\n".join(map(json.dumps, changes)) + "\n", encoding="utf-8"
    )
    build_definition_index(
        raw / "changes.jsonl", raw / "toolsets.jsonl", data / "index.sqlite"
    )
    pq.write_table(
        pa.Table.from_pylist(eligibility), data / "elig" / "tool_eligibility.parquet"
    )
    pq.write_table(
        pa.Table.from_pylist(evidence),
        data / "evid" / "target_screening_evidence.parquet",
    )
    pq.write_table(pa.Table.from_pylist(mapping), data / "evid" / "mapping.parquet")
    queue = sum(row["warden_state"] == "finding" for row in evidence)
    (data / "evid" / "summary.json").write_text(
        json.dumps({"candidate_queue_reconciliation": {"candidate_queue": queue}})
    )
    (data / "evid" / "manifest.json").write_text(
        json.dumps(
            {"inputs_sha256": {"data/index.sqlite": _sha(data / "index.sqlite")}}
        )
    )
    (data / "elig" / "manifest.json").write_text(json.dumps({"status": "fixture"}))
    configs = root / "configs" / "data"
    configs.mkdir(parents=True)
    _register(
        configs / "register.csv",
        [
            _entry(server_id="s05"),
            _entry(
                exposure_id="E2",
                server_id="s07",
                materiality="non_material",
                exposure_type="structural_eligibility",
                required_treatment="none",
            ),
        ],
    )
    raw_config = yaml.safe_load(CONFIG.read_text())
    raw_config["partitioning"]["expected_primary_targets"] = len(mapping)
    raw_config["inputs"] = {
        "eligibility_dir": "data/elig",
        "evidence_dir": "data/evid",
        "mapping_file": "data/evid/mapping.parquet",
        "exposure_register": "configs/data/register.csv",
        "toolsets": "data/raw/toolsets.jsonl",
    }
    raw_config["pins"]["identities"] = [
        {
            "identity": "https://github.com/dominant/r",
            "partition": "train",
            "reason": "x",
        }
    ]
    raw_config["selection"]["min_heldout_groups"] = 1
    raw_config["selection"]["min_heldout_evidence_groups"] = {
        "validation": 1,
        "test": 1,
    }
    raw_config["selection"]["min_heldout_secondary_groups"] = 1
    config = configs / "partitioning.yaml"
    config.write_text(yaml.safe_dump(raw_config, sort_keys=False))
    return config


@pytest.fixture(scope="module")
def end_to_end(tmp_path_factory):
    root = tmp_path_factory.mktemp("repo")
    config = _build_fixture(root)
    first = root / "out" / "a"
    second = root / "out" / "b"
    manifest = run_partitioning(config, first)
    run_partitioning(config, second)
    return root, config, first, second, manifest


def test_end_to_end_manifest_hashes_recompute(end_to_end) -> None:
    root, config, first, _, manifest = end_to_end
    on_disk = json.loads((first / "manifest.json").read_text())
    assert on_disk == manifest
    for name, digest in manifest["outputs_sha256"].items():
        assert _sha(first / name) == digest
    assert set(manifest["outputs_sha256"]) == {
        p.name for p in first.iterdir() if not p.name.startswith("manifest.json")
    }
    for path, digest in manifest["inputs_sha256"].items():
        assert _sha(root / path) == digest
    assert manifest["configuration_sha256"] == _sha(config)
    checksum, name = (first / "manifest.json.sha256").read_text().split()
    assert name == "manifest.json" and checksum == _sha(first / "manifest.json")
    assert manifest["random_seed"] is None
    assert manifest["status"] == "PROVISIONAL_CANDIDATE_NOT_FROZEN"
    assert manifest["validation"]["hard_checks_passed"]


def test_end_to_end_pins_population_and_history_edges(end_to_end) -> None:
    _, _, first, _, manifest = end_to_end
    rows = pq.read_table(first / "partition_assignments.parquet").to_pylist()
    assert len(rows) == manifest["counts"]["primary_targets"]
    assert "short" not in {row["tool_name"] for row in rows}
    by_server = {row["server_id"]: row for row in rows}
    assert by_server["s05"]["partition"] == "train"
    assert by_server["s00"]["partition"] == by_server["s01"]["partition"] == "train"
    assert (
        by_server["s20"]["protected_group_id"] == by_server["s30"]["protected_group_id"]
    )
    assert by_server["s20"]["g2_group_id"] != by_server["s30"]["g2_group_id"]
    assert manifest["grouping_policy"]["historical_overlap_edges"] == 1


def test_same_code_runs_are_byte_identical(end_to_end) -> None:
    _, _, first, second, _ = end_to_end
    names = sorted(p.name for p in first.iterdir())
    assert names == sorted(p.name for p in second.iterdir())
    for name in names:
        assert _sha(first / name) == _sha(second / name), name


def test_existing_output_is_never_overwritten(end_to_end) -> None:
    _, config, first, _, _ = end_to_end
    with pytest.raises(FileExistsError):
        run_partitioning(config, first)


def test_definition_index_must_match_the_evidence_manifest_hash(end_to_end) -> None:
    root, config_path, _, _, _ = end_to_end
    config = load_config(config_path)
    assert definition_index(config, root) == root / "data" / "index.sqlite"
    manifest = root / "data" / "evid" / "manifest.json"
    original = manifest.read_text()
    try:
        manifest.write_text(json.dumps({"inputs_sha256": {"data/index.sqlite": "0"}}))
        with pytest.raises(ValueError, match="differs from recorded hash"):
            definition_index(config, root)
    finally:
        manifest.write_text(original)
