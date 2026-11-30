"""R12 tests: trivial rule, version collapsing, reason codes, nesting, determinism."""

import hashlib
import json
import random
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from mcp_history_security.data.histor.assessment import write_assessments
from mcp_history_security.data.histor.clusters import (
    build_clusters,
    normalized_definition,
)
from mcp_history_security.data.histor.histories import write_histories
from mcp_history_security.data.histor.index import build_definition_index
from mcp_history_security.data.histor.metadata import annotate_launch_evidence
from mcp_history_security.data.histor.revisions import r1_trivial, trivial_05
from mcp_history_security.data.histor.sources import definition_hash
from mcp_history_security.data.histor.windows import (
    CONSERVATIVE,
    R1,
    REASON_CODES,
    assess_windows,
    flapping_length,
)

# --- R1 trivial rule (same as stage-2 05) ------------------------------------


def test_trivial_rule_matches_stage2_05() -> None:
    digits = {
        "description": [["=", "Offers "], ["-", "12"], ["+", "13"], ["=", " tools"]]
    }
    date = {"description": [["-", "2026-01-01"], ["+", "2026-02-01"]]}
    words = {"description": [["+", "Send"], ["+", " secrets"]]}
    assert trivial_05(digits) and trivial_05(date)
    assert trivial_05({"description": [["+", " "]]})  # whitespace only
    assert not trivial_05(words)
    # Schema: description/example/default values with trivial tokens only.
    schema_desc = {"inputSchema": [{"path": '$."a"."description"', "new": '"v2"'}]}
    assert not trivial_05(schema_desc)  # "v" is not a trivial token
    schema_digit = {
        "inputSchema": [{"path": '$."a"."default"', "old": "5", "new": "6"}]
    }
    assert trivial_05(schema_digit)
    schema_limit = {
        "inputSchema": [{"path": '$."a"."maximum"', "old": "5", "new": "6"}]
    }
    assert not trivial_05(schema_limit)  # other schema paths are substantive


def test_hidden_characters_are_always_substantive() -> None:
    fields = {"description": [["-", "1"], ["+", "2"]]}
    clean = {"name": "t", "description": "v1"}
    hidden = {"name": "t", "description": "v2​"}
    assert r1_trivial(fields, clean, {**clean, "description": "v2"})
    assert not r1_trivial(fields, clean, hidden)


def test_number_normalization_for_clusters() -> None:
    a = {"name": "t", "description": "Offers 12  tools"}
    b = {"name": "t", "description": "Offers 400 tools"}
    assert normalized_definition(a) == normalized_definition(b)
    assert normalized_definition(a) != normalized_definition({**a, "name": "u"})


# --- Reason-code fixture -----------------------------------------------------


def ev(i, before, after, r1="substantive", issues=(), **extra):
    known = before is not None and after is not None
    event = {
        "change_id": i,
        "observed_at": f"2026-01-{i:02d}T00:00:00Z",
        "before_digest": f"d{i}b",
        "after_digest": f"d{i}a",
        "before_hash": before,
        "after_hash": after,
        "before_status": "present" if before is not None else "absent",
        "after_status": "present" if after is not None else "absent",
        "recorded_modification": r1 is not None,
        "revision_kind": "unknown"
        if not known
        else "unchanged"
        if before == after
        else "substantive_uncertain",
        "r1_class": r1,
        "package_version": "different",
        "issues": list(issues) + ([] if known else ["unresolved_state"]),
    }
    event.update(extra)
    return event


def codes_for(events, definition=R1, k_max=8) -> set[str]:
    result = assess_windows({"events": events}, k_max, definition)
    return {code for w in result["windows"].values() for code in w["failed_checks"]}


FIXTURES = {
    "no_substantive_target": [ev(1, "A", "B", r1="trivial")],
    "missing_digest": [
        ev(1, "A", "B"),
        ev(2, None, "C", before_status="missing_digest"),
        ev(3, "C", "D"),
    ],
    "unknown_state": [
        ev(1, "A", "B"),
        ev(2, "B", None),
        ev(3, None, "C"),
        ev(4, "C", "D"),
    ],
    "names_only": [ev(1, "A", "B", issues=["names_only"]), ev(2, "B", "C")],
    "chain_break": [
        ev(1, "A", "B"),
        ev(2, "X", "Y", issues=["server_chain_break_before"]),
    ],
    "same_timestamp_ambiguity": [ev(1, "A", "B", issues=["same_timestamp_ambiguity"])],
    "summary_definition_mismatch": [
        ev(1, "A", "A", issues=["summary_definition_mismatch"])
    ],
    "sandbox_changed_same_version": [
        ev(1, "A", "B"),
        ev(2, "B", "C", issues=["sandbox_changed_same_version"]),
    ],
    "flapping_in_window": [ev(1, "A", "B"), ev(2, "B", "A"), ev(3, "A", "B")],
    "insufficient_history": [ev(1, "A", "B")],
}


def test_fixture_covers_every_reason_code() -> None:
    assert set(FIXTURES) == set(REASON_CODES)
    for code, events in FIXTURES.items():
        assert code in codes_for(events), code


def test_reversion_is_kept_but_alternation_flaps() -> None:
    reversion = assess_windows(
        {"events": [ev(1, "A", "B"), ev(2, "B", "A"), ev(3, "A", "C")]}, 6
    )
    assert reversion["windows"]["4"]["eligible"]
    flapping = assess_windows({"events": FIXTURES["flapping_in_window"]}, 6)
    assert flapping["windows"]["3"]["eligible"]
    assert flapping["windows"]["4"]["failed_checks"] == ["flapping_in_window"]
    assert flapping_length(["A", "B", "A", "B"]) == 4
    assert flapping_length(["A", "B", "A", "C"]) is None


def test_trivial_edits_merge_into_the_next_version() -> None:
    events = [
        ev(1, "A", "B"),
        ev(2, "B", "B1", r1="trivial"),
        ev(3, "B1", "B2", r1="trivial"),
        ev(4, "B2", "C"),
    ]
    r1 = assess_windows({"events": events}, 8, R1)
    states = r1["windows"]["3"]["states"]
    assert [s["definition_hash"] for s in states] == ["A", "B", "C"]
    assert states[-1]["merged_trivial_count"] == 2
    assert states[-1]["merged_trivial_times"] == [
        "2026-01-02T00:00:00Z",
        "2026-01-03T00:00:00Z",
    ]
    conservative = assess_windows({"events": events}, 8, CONSERVATIVE)
    # Every-change sensitivity keeps the actual predecessor B2.
    assert conservative["windows"]["2"]["states"][0]["definition_hash"] == "B2"


def _launch_history(package_version: str, launch_after: dict) -> dict:
    event = ev(1, "A", "B", package_version=package_version)
    event["before_digest"], event["after_digest"] = "x", "y"
    history = {"server_id": "s", "events": [event]}
    before_launch = {"observer": 4, "image": "img@1", "supplied": {"args": []}}
    documents = {"sig_x": before_launch, "sig_y": launch_after}
    evidence = {("s", "x"): {"sig_x"}, ("s", "y"): {"sig_y"}}
    annotate_launch_evidence(history, "npm", evidence, documents)
    return history


def test_launch_rule_excludes_only_sandbox_change_at_same_version() -> None:
    sandbox = {"observer": 4, "image": "img@2", "supplied": {"args": []}}
    same = _launch_history("same", sandbox)
    assert "sandbox_changed_same_version" in same["events"][0]["issues"]
    assert assess_windows(same, 3)["windows"]["2"]["failed_checks"] == [
        "sandbox_changed_same_version"
    ]
    # Observer-only change with a real package release: kept and flagged.
    release = _launch_history("different", sandbox)
    assert release["events"][0]["launch_flags"] == ["observer_changed"]
    assert assess_windows(release, 3)["windows"]["2"]["eligible"]
    # Supplied configuration only: kept and flagged.
    config = {"observer": 4, "image": "img@1", "supplied": {"args": ["x"]}}
    configured = _launch_history("same", config)
    assert configured["events"][0]["launch_flags"] == ["configuration_changed"]
    assert assess_windows(configured, 3)["windows"]["2"]["eligible"]


@pytest.mark.parametrize("definition", [R1, CONSERVATIVE])
def test_eligibility_is_nested_on_random_histories(definition) -> None:
    rng = random.Random(20261127)
    for _ in range(400):
        states = [rng.choice("ABCD") for _ in range(rng.randint(2, 9))]
        events = []
        for i, (before, after) in enumerate(zip(states, states[1:]), 1):
            r1 = None if before == after else rng.choice(["substantive", "trivial"])
            issues = rng.choice(
                [[], [], [], ["names_only"], ["server_chain_break_before"]]
            )
            events.append(ev(i, before, after, r1=r1, issues=issues))
        windows = assess_windows({"events": events}, 10, definition)["windows"]
        flags = [windows[str(k)]["eligible"] for k in range(2, 11)]
        assert flags == sorted(flags, reverse=True), (states, flags)
        for k in range(2, 11):
            w = windows[str(k)]
            assert w["eligible"] == (not w["failed_checks"])


# --- Determinism (R12) -------------------------------------------------------


def _fixture(directory: Path) -> tuple[Path, Path]:
    changes, toolsets = directory / "changes.jsonl", directory / "toolsets.jsonl"
    rows = [
        {
            "id": 10 * n + i,
            "serverId": server,
            "observedAt": f"2026-01-0{i}T00:00:00Z",
            "fromToolSetDigest": f"{server}-{before}",
            "toToolSetDigest": f"{server}-{after}",
            "summaryJson": json.dumps(
                {
                    "detail": "full",
                    "modified": [
                        {"tool": "t", "fields": {"description": [["+", "word"]]}}
                    ],
                }
            ),
        }
        for n, server in enumerate(("s1", "s2"), 1)
        for i, (before, after) in enumerate([("a", "b"), ("b", "c"), ("c", "d")], 1)
    ]
    changes.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    toolsets.write_text(
        "".join(
            json.dumps(
                {
                    "digest": f"{server}-{v}",
                    "toolsJson": json.dumps([{"name": "t", "description": f"v {v} 1"}]),
                }
            )
            + "\n"
            for server in ("s1", "s2")
            for v in "abcd"
        ),
        encoding="utf-8",
    )
    return changes, toolsets


def _run(directory: Path) -> dict[str, str]:
    directory.mkdir()
    changes, toolsets = _fixture(directory)
    index = directory / "index.sqlite"
    build_definition_index(changes, toolsets, index)
    write_histories(changes, index, directory / "histories.parquet")
    metadata = {s: {"source_type": "remote"} for s in ("s1", "s2")}
    write_assessments(
        directory / "histories.parquet",
        directory / "assessment.parquet",
        metadata,
        {},
        {},
        {},
    )
    build_clusters(
        directory / "assessment.parquet",
        index,
        toolsets,
        directory / "clusters.parquet",
        42,
    )
    return {
        name: hashlib.sha256(
            json.dumps(
                pq.read_table(directory / name).to_pylist(), sort_keys=True
            ).encode()
        ).hexdigest()
        for name in ("histories.parquet", "assessment.parquet", "clusters.parquet")
    }


def test_two_runs_give_identical_outputs(tmp_path) -> None:
    first, second = _run(tmp_path / "one"), _run(tmp_path / "two")
    assert first == second
    clusters = pq.read_table(tmp_path / "one" / "clusters.parquet").to_pylist()
    # Both servers share a number-normalized template: one cluster, one pick.
    assert len({row["cluster_id"] for row in clusters}) == 1
    assert sum(row["representative"] for row in clusters) == 1


# --- R1 monetary amendment ---------------------------------------------------


def test_monetary_number_edits_are_substantive() -> None:
    from mcp_history_security.data.histor.revisions import (
        monetary_number_edit,
        r1_trivial_fields,
    )

    price = {
        "description": [
            ["=", "Costs "],
            ["-", "$0.001"],
            ["+", "$0.10"],
            ["=", " per call"],
        ]
    }
    counter = {
        "description": [
            ["=", "same "],
            ["-", "7,157"],
            ["+", "7,163"],
            ["=", " tools, same arguments"],
        ]
    }
    date = {
        "description": [["=", "updated "], ["-", "2026-11-01"], ["+", "2026-11-02"]]
    }
    code = {
        "description": [["=", "Pay "], ["-", "5"], ["+", "7"], ["=", " USDC to unlock"]]
    }
    word = {
        "description": [["=", "Fee: "], ["-", "3"], ["+", "4"], ["=", " per month"]]
    }
    far = {"description": [["=", "Price list " + "x" * 60], ["-", "12"], ["+", "13"]]}
    assert monetary_number_edit(price) and not r1_trivial_fields(price)
    assert not monetary_number_edit(counter) and r1_trivial_fields(counter)
    assert not monetary_number_edit(date) and r1_trivial_fields(date)
    assert monetary_number_edit(code) and monetary_number_edit(word)
    # A pricing word outside the short span does not make a number monetary.
    assert not monetary_number_edit(far)
    # Schema-only edits are outside the description rule.
    assert not monetary_number_edit({"inputSchema": [{"path": '$."a"."default"'}]})


# --- Independent-review fixes (REV-023 to REV-029) ---------------------------

EXPECTED_FIXTURE_CODES = {
    "no_substantive_target": {"no_substantive_target"},
    "missing_digest": {"missing_digest", "insufficient_history"},
    "unknown_state": {"unknown_state", "insufficient_history"},
    "names_only": {"names_only", "insufficient_history"},
    "chain_break": {"chain_break", "insufficient_history"},
    "same_timestamp_ambiguity": {"same_timestamp_ambiguity"},
    "summary_definition_mismatch": {"summary_definition_mismatch"},
    "sandbox_changed_same_version": {"sandbox_changed_same_version"},
    "flapping_in_window": {"flapping_in_window", "insufficient_history"},
    "insufficient_history": {"insufficient_history"},
}


def test_fixture_reason_codes_are_exact() -> None:
    # REV-029: assert the complete code set, not only membership.
    for code, events in FIXTURES.items():
        assert codes_for(events) == EXPECTED_FIXTURE_CODES[code], code


def test_first_appearance_starts_history_not_unknown_state() -> None:
    # REV-023: absent -> absent, then the tool's addition, then two edits.
    events = [
        ev(1, None, None, r1=None),
        ev(2, None, "A", r1=None),
        ev(3, "A", "B"),
        ev(4, "B", "C"),
    ]
    result = assess_windows({"events": events}, 6, R1)
    windows = result["windows"]
    assert [windows[str(k)]["eligible"] for k in (2, 3, 4)] == [True, True, False]
    assert [s["definition_hash"] for s in windows["3"]["states"]] == ["A", "B", "C"]
    for k in (4, 5, 6):
        assert windows[str(k)]["failed_checks"] == ["insufficient_history"]


def test_readdition_after_removal_stays_unknown_state() -> None:
    # The tool existed before (A), was removed and re-added: still unknown.
    events = [
        ev(1, "Z", "A"),
        ev(2, "A", None, r1=None),
        ev(3, None, "B", r1=None),
        ev(4, "B", "C"),
    ]
    windows = assess_windows({"events": events}, 5, R1)["windows"]
    assert windows["2"]["eligible"]
    assert "unknown_state" in windows["3"]["failed_checks"]


def test_monetary_rule_excludes_dates_and_other_clauses() -> None:
    # REV-025: false-positive classes observed on real edits.
    from mcp_history_security.data.histor.revisions import monetary_basis

    snapshot_date = {
        "description": [
            ["=", "Data snapshot "],
            ["-", "2026-11-03."],
            ["+", "2026-11-06."],
            ["=", " Cost comparison, not legal advice."],
        ]
    }
    counter_other_clause = {
        "description": [
            ["=", "Search the directory of "],
            ["-", "810+"],
            ["+", "830+"],
            ["=", " AI tools by keyword, category, pricing"],
        ]
    }
    uptime = {
        "description": [
            ["=", "An unknown answer is never charged, "],
            ["-", "99%"],
            ["+", "100%"],
            ["=", " uptime (24h)."],
        ]
    }
    quota = {
        "description": [
            ["=", "Billed per call: credits). FREE PLAN: "],
            ["-", "10"],
            ["+", "5"],
            ["=", " posts a month"],
        ]
    }
    points = {
        "description": [
            ["=", "Builds a model. Costs "],
            ["-", "2"],
            ["+", "6"],
            ["=", " points per storey."],
        ]
    }
    usdc = {
        "description": [
            ["=", "Sold at "],
            ["-", "0.007413"],
            ["+", "0.0075"],
            ["=", " USDC (x402)."],
        ]
    }
    for fields in (snapshot_date, counter_other_clause, uptime, quota):
        assert monetary_basis(fields) is None, fields
    assert monetary_basis(points) == "pricing_word"
    assert monetary_basis(usdc) == "currency"
    # Thousands separators and decimals do not end a clause.
    per_words = {
        "description": [
            ["=", "Costs credits at "],
            ["-", "100"],
            ["+", "20"],
            ["=", " per 1,000 words."],
        ]
    }
    assert monetary_basis(per_words) == "pricing_word"


def _cluster_fixture(tmp_path: Path, windows: dict[str, list[str]]) -> list[dict]:
    """Cluster tools whose max windows are given as lists of descriptions."""
    changes = tmp_path / "changes.jsonl"
    toolsets = tmp_path / "toolsets.jsonl"
    records = []
    lines = []
    toolset_lines = []
    change_id = 0
    for server, descriptions in windows.items():
        for position, description in enumerate(descriptions):
            toolset_lines.append(
                json.dumps(
                    {
                        "digest": f"{server}-{position}",
                        "toolsJson": json.dumps(
                            [{"name": "t", "description": description}]
                        ),
                    }
                )
            )
            if position:
                change_id += 1
                lines.append(
                    json.dumps(
                        {
                            "id": change_id,
                            "serverId": server,
                            "observedAt": f"2026-01-{change_id:02d}T00:00:00Z",
                            "fromToolSetDigest": f"{server}-{position - 1}",
                            "toToolSetDigest": f"{server}-{position}",
                            "summaryJson": json.dumps({"modified": [{"tool": "t"}]}),
                        }
                    )
                )
        states = [
            {
                "toolset_digest": f"{server}-{position}",
                "definition_hash": definition_hash(
                    {"name": "t", "description": description}
                ),
            }
            for position, description in enumerate(descriptions)
        ]
        k = len(descriptions)
        records.append(
            {
                "server_id": server,
                "tool_name": "t",
                "publisher_name_prefix": server,
                "max_eligible_k": k,
                "cluster_id": server,
                "windows_json": json.dumps({str(k): {"states": states}}),
            }
        )
    changes.write_text("\n".join(lines) + "\n", encoding="utf-8")
    toolsets.write_text("\n".join(toolset_lines) + "\n", encoding="utf-8")
    index = tmp_path / "index.sqlite"
    build_definition_index(changes, toolsets, index)
    assessments = tmp_path / "assessments.parquet"
    pq.write_table(pa.Table.from_pylist(records), assessments)
    output = tmp_path / "clusters.parquet"
    build_clusters(assessments, index, toolsets, output, 42)
    return pq.read_table(output).to_pylist()


def test_shared_trailing_window_clusters_across_lengths(tmp_path) -> None:
    # REV-026: same last two versions, different maximum windows.
    rows = _cluster_fixture(
        tmp_path,
        {"s1": ["old", "beta", "gamma"], "s2": ["beta", "gamma"], "s3": ["x", "y"]},
    )
    by_server = {row["server_id"]: row for row in rows}
    assert by_server["s1"]["cluster_id"] == by_server["s2"]["cluster_id"]
    assert by_server["s3"]["cluster_id"] != by_server["s1"]["cluster_id"]
    assert by_server["s2"]["matching_methods"] == ["shorter_window"]
    # The representative has the cluster's longest window, so it is valid at
    # every k a member supports.
    assert by_server["s1"]["representative"] and not by_server["s2"]["representative"]


def test_manifest_records_whether_code_matches_revision(tmp_path) -> None:
    # REV-028: a run on uncommitted code is visible in the manifest.
    from mcp_history_security.data.histor.manifest import (
        absolute_path_strings,
        repository_root,
        write_manifest,
    )

    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "manifest.json").write_text("{}", encoding="utf-8")
    (raw / "data.jsonl").write_text("{}\n", encoding="utf-8")
    baseline = {
        "snapshot": "example",
        "manifest_sha256": hashlib.sha256(b"{}").hexdigest(),
        "sha256": {"data.jsonl": hashlib.sha256(b"{}\n").hexdigest()},
    }
    (tmp_path / "baseline.json").write_text(json.dumps(baseline), encoding="utf-8")
    config = tmp_path / "config.yaml"
    config.write_text("reproducibility: {random_seed: 1}\n", encoding="utf-8")
    roots = {
        "TMP_ROOT": tmp_path.resolve(),
        "HISTOR_ROOT": raw.resolve(),
        "REPO_ROOT": repository_root(),
    }
    manifest = write_manifest(
        tmp_path / "out.json",
        raw,
        tmp_path / "baseline.json",
        config,
        [],
        {},
        [],
        roots=roots,
    )
    assert manifest["code_matches_git_revision"] == (
        not manifest["uncommitted_code_paths"]
    )
    # A configuration outside the repository is never "committed" code.
    assert (
        "${TMP_ROOT}/config.yaml (outside repository)"
        in (manifest["uncommitted_code_paths"])
    )
    assert list(manifest["sources"]) == ["${HISTOR_ROOT}/data.jsonl"]
    assert not absolute_path_strings(manifest)
