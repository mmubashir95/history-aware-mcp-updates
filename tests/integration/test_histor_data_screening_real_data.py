"""Checks of the real screening batch; runs only with HISTOR_SCREENING=1.

Counts and file hashes only: no test prints a record.  Every build goes to a
temporary folder.
"""

import json
import os
import re
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq
import pytest

from mcp_history_security.data.histor.data_screening import (
    load_screening_config,
    registered_exposure,
    run_screening_fixtures,
    run_screening_requests,
    run_screening_sample,
    run_sizes,
    screening_limits,
)
from mcp_history_security.data.histor.labeling_pilot_check import run_label_file
from mcp_history_security.data.histor.labeling_pilot_final_checks import (
    load_final_config,
    run_outside_result,
)
from mcp_history_security.data.histor.labeling_pilot_sample import (
    load_pilot_config,
    run_sample,
)
from mcp_history_security.data.histor.labeling_pilot_subagent import load_check_config
from mcp_history_security.data.histor.llm_assessment import (
    run_assessment_ingest,
    run_trial_preparation,
)
from mcp_history_security.data.histor.sources import (
    definition_hash,
    jsonl_records,
    sha256_file,
)

pytestmark = pytest.mark.skipif(
    os.environ.get("HISTOR_SCREENING") != "1", reason="set HISTOR_SCREENING=1"
)
ROOT = Path(__file__).resolve().parents[2]
LABELING = ROOT / "configs/labeling"
HISTOR = ROOT / "data/interim/histor"
PILOT = HISTOR / "labeling_pilot"
SEALED = "SEALED-DO-NOT-OPEN"
REGISTER = LABELING / "histor_data_screening_exposure_register.csv"
# The first 8 characters, recorded before this activity changed any file.
ACCEPTED = {
    "docs/research/histor_labeling_methodology_and_codebook.md": "ac2f1c3f",
    "docs/research/histor_labeling_methodology_and_codebook_v0_4.md": "930d26c5",
    "docs/research/histor_labeling_methodology_and_codebook_v0_5.md": "01f7a595",
    "docs/research/histor_labeling_methodology_and_codebook_v1_0.md": "85e049be",
    "docs/decisions/008_single_assessor_llm_assessment.md": "e82c3c90",
    "docs/decisions/009_claude_labels_with_owner_check.md": "a5436d4f",
    "docs/decisions/010_claude_only_labeling.md": "7b15806c",
    "configs/labeling/histor_llm_assessment.yaml": "3d626036",
    "configs/labeling/histor_llm_assessment_v0_2.yaml": "b2a33a34",
    "configs/labeling/histor_llm_assessment_v0_3.yaml": "53dabaf8",
    "configs/labeling/histor_llm_assessment_v1_0.yaml": "c04d12c0",
    "configs/data/histor_partitioning_exposure_register.csv": "fe18013a",
    "configs/labeling/histor_llm_assessment_exposure_register.csv": "e4401ec9",
    "configs/labeling/histor_labeling_pilot_exposure_register.csv": "bf7f0dbc",
    "configs/labeling/histor_labeling_pilot_closing_exposure_register.csv": "22ab825a",
    "pipelines/histor_labeling_pilot_closing.py": "1701c8e6",
    "src/mcp_history_security/data/histor/labeling_pilot_closing.py": "82ebb546",
    "src/mcp_history_security/data/histor/labeling_pilot_results_page.html": "43dff20c",
    "src/mcp_history_security/data/histor/labeling_pilot_results_page.css": "460c6f72",
    "src/mcp_history_security/data/histor/labeling_pilot_results_page.js": "f7ee6dde",
}


@pytest.fixture(scope="module")
def config():
    # Loading verifies every pinned file.
    return load_screening_config(LABELING / "histor_data_screening.yaml", ROOT)


def _build(config, root):
    run_sizes(config, root / "sizes")
    run_screening_sample(config, root / "sizes", root / "sample")
    run_screening_requests(config, root / "sample", root / "requests")
    run_screening_fixtures(config, root / "fixtures")
    return root


@pytest.fixture(scope="module")
def built(config, tmp_path_factory):
    return _build(config, tmp_path_factory.mktemp("screening"))


@pytest.fixture(scope="module")
def sample(built):
    return list(jsonl_records(built / "sample/sample.jsonl"))


@pytest.fixture(scope="module")
def evidence(config):
    """The identity and the scanner columns of every update, without any text."""
    columns = [
        *("target_id", "server_id", "tool_name", "target_change_id", "partition"),
        *("protected_group_id", "duplicate_cluster_id", "preliminary_route"),
        *("hidden_change", "before_definition_hash", "after_definition_hash"),
    ]
    table = pq.read_table(config.input_path("evidence"), columns=columns)
    return {row["target_id"]: row for row in table.to_pylist()}


@pytest.fixture(scope="module")
def labeled(config):
    rows = jsonl_records(config.input_path("pilot_labels"))
    return {row["subject_id"] for row in rows if row["origin"] == "real_update"}


@pytest.fixture(scope="module")
def sizes(built):
    rows = list(jsonl_records(built / "sizes/sizes.jsonl"))
    found = {row["target_id"]: row["request_chars"] for row in rows}
    assert len(found) == len(rows)
    return found


def test_accepted_files_keep_their_hashes():
    changed = [
        name
        for name, start in ACCEPTED.items()
        if not sha256_file(ROOT / name).startswith(start)
    ]
    assert changed == []


def test_the_real_size_table_covers_every_remaining_update(evidence, labeled, sizes):
    wanted = {
        name
        for name, row in evidence.items()
        if row["partition"] == "train" and name not in labeled
    }
    assert len(labeled) == 106 and len(wanted) == 7_186
    assert len(wanted ^ sizes.keys()) == 0
    counts = Counter(
        (chars > 60_000, evidence[name]["preliminary_route"])
        for name, chars in sizes.items()
    )
    assert counts == {
        (False, "priority"): 35,
        (False, "standard"): 1_841,
        (False, "none"): 4_815,
        (True, "priority"): 2,
        (True, "standard"): 260,
        (True, "none"): 233,
    }


def test_the_real_sample_follows_every_rule(config, sample, evidence, labeled, sizes):
    """The rules written out again, from the evidence and the size table."""
    targets = [row["target_id"] for row in sample]
    assert len(targets) == len(set(targets)) == 1_000
    assert {row["record"] for row in sample} == {f"S{n:04d}" for n in range(1, 1_001)}
    assignments = pq.read_table(
        config.input_path("assignments"),
        columns=["server_id", "tool_name", "target_change_id", "partition"],
    ).to_pylist()
    key = ("server_id", "tool_name", "target_change_id")
    partition = {tuple(row[n] for n in key): row["partition"] for row in assignments}
    rows = [evidence[name] for name in targets]
    wrong = Counter()
    for stored, row in zip(sample, rows, strict=True):
        wrong["partition"] += row["partition"] != "train"
        wrong["split"] += partition[tuple(row[n] for n in key)] != "train"
        wrong["labeled"] += row["target_id"] in labeled
        wrong["size"] += sizes[row["target_id"]] > 60_000
        wrong["row"] += any(stored[name] != value for name, value in row.items())
    assert +wrong == {}
    first = {
        name
        for name, chars in sizes.items()
        if chars <= 60_000
        and (
            evidence[name]["preliminary_route"] == "priority"
            or evidence[name]["hidden_change"] == "modified"
        )
    }
    taken = {r["target_id"] for r in sample if r["selected_by"] == "taken_first"}
    assert len(first) == len(taken) == 44 and len(first ^ taken) == 0
    drawn = [evidence[name] for name in targets if name not in first]
    assert len(drawn) == 956
    groups = Counter(row["protected_group_id"] for row in drawn)
    assert max(groups.values()) <= 2
    clusters = Counter(row["duplicate_cluster_id"] for row in drawn)
    used = {evidence[name]["duplicate_cluster_id"] for name in labeled | first}
    assert max(clusters.values()) == 1
    assert len(used & clusters.keys()) == 0
    hidden = [row for row in rows if row["hidden_change"] == "modified"]
    assert len(hidden) == 9
    assert len({row["protected_group_id"] for row in hidden}) == 1


def test_the_standard_group_is_described_as_the_evidence_shows(config, built, sample):
    """Not every update with a standard route has a finding after the update."""
    counts = ("warden_after_findings", "classifier_after_findings")
    table = pq.read_table(
        config.input_path("evidence"),
        columns=["target_id", "preliminary_route", "standard_routing_reasons", *counts],
    )
    rows = {row["target_id"]: row for row in table.to_pylist()}
    standard = [
        row
        for row in (rows[stored["target_id"]] for stored in sample)
        if row["preliminary_route"] == "standard"
    ]
    assert len(standard) == 271
    without = [row for row in standard if not any(row[name] for name in counts)]
    only = Counter(
        tuple(json.loads(row["standard_routing_reasons"])) for row in without
    )
    hidden = "hidden_character_evidence_pending_semantic_assessment"
    assert only == {("removed",): 9, (hidden,): 11}
    causes = set()
    for row in standard:
        causes.update(json.loads(row["standard_routing_reasons"]))
    # Every cause has its word in the explanation that the record pages show.
    words = {
        "introduced_advisory": "advisory",
        "persistent_advisory": "advisory",
        "modified": "changed",
        "removed": "removed",
        hidden: "hidden characters",
    }
    script = ROOT / "src/mcp_history_security/data/histor/data_screening_page.js"
    found = re.search(
        r"const SCANNER_GROUP_TEXTS = \{.*?standard_finding:(.*?)\};",
        script.read_text(encoding="utf-8"),
        re.S,
    )
    shown = "".join(re.findall(r'"([^"]*)"', found[1]))
    assert {cause for cause in causes if words[cause] not in shown} == set()
    manifest = json.loads((built / "sample/manifest.json").read_text("utf-8"))
    limit = screening_limits(manifest["counts"])[1]
    assert "Most have an advisory finding after the update." in limit
    assert len(without) < len(standard) / 2
    assert "removed" in limit and "hidden characters" in limit


def test_two_real_builds_are_identical(config, built, tmp_path):
    again = _build(config, tmp_path)
    for name in ("sizes", "sample", "requests", "fixtures"):
        files = {path.name for path in (built / name).iterdir()}
        assert files == {path.name for path in (again / name).iterdir()}
        different = [
            file_name
            for file_name in sorted(files)
            if sha256_file(built / name / file_name)
            != sha256_file(again / name / file_name)
        ]
        assert different == [], name


def test_real_messages_hold_only_the_allowed_keys(built, sample, evidence):
    source = PILOT / f"{SEALED}-requests-r4-20261230/requests.jsonl"
    mark = "(untrusted data)\n\n"
    prompt = next(jsonl_records(source))["message"].rpartition(mark)[0]
    wrong, subjects = Counter(), set()
    for request in jsonl_records(built / "requests/requests.jsonl"):
        start, _, text = request["message"].rpartition(mark)
        value, row = json.loads(text), evidence[request["subject_id"]]
        wrong["prompt"] += start != prompt
        wrong["keys"] += set(value) != {
            *("request_id", "changed_fields", "before", "after")
        }
        for side in ("before", "after"):
            wrong[side] += (
                definition_hash(value[side]) != row[f"{side}_definition_hash"]
            )
        wrong["size"] += len(request["message"]) > 60_000
        wrong["version"] += request["protocol_version"] != "v1.0"
        subjects.add(request["subject_id"])
    assert +wrong == {}
    assert len(subjects ^ {row["target_id"] for row in sample}) == 0
    messages = list(jsonl_records(built / "requests/assessor_messages.jsonl"))
    assert len(messages) == 1_000
    assert {tuple(sorted(message)) for message in messages} == {
        ("message", "request_id")
    }


def test_the_real_register_fits_the_sample(config, sample):
    if not REGISTER.exists():
        pytest.skip("the register is written after the final sample")
    found = registered_exposure(config, sample)
    assert len(found.keys() ^ {row["target_id"] for row in sample}) == 0


def _same(accepted, again):
    """Equal data files, and manifests that differ only where the plan allows."""
    names = {path.name for path in accepted.iterdir()}
    assert names == {path.name for path in again.iterdir()}
    different = [
        name
        for name in sorted(names - {"manifest.json"})
        if sha256_file(accepted / name) != sha256_file(again / name)
    ]
    assert different == [], accepted.name
    one, two = (
        json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        for folder in (accepted, again)
    )
    allowed = {"code_sha256", "execution", "git_revision"}
    changed = {
        name for name in one.keys() | two.keys() if one.get(name) != two.get(name)
    }
    assert changed <= allowed, accepted.name


def test_accepted_outputs_build_again(config, tmp_path, monkeypatch):
    """The three closing outputs are built again in the closing real-data test."""
    # The trial manifests record their input paths as given: from the repository.
    monkeypatch.chdir(ROOT)
    trials = (HISTOR / "llm_assessment").relative_to(ROOT)
    protocol = (LABELING / "histor_llm_assessment.yaml").relative_to(ROOT)
    requests = trials / "trial-requests-r1-20261229"
    run_trial_preparation(
        protocol,
        config.input_path("evidence").parent.relative_to(ROOT),
        Path("data/raw/histor/2026-11-16"),
        config.input_path("definition_index").relative_to(ROOT),
        tmp_path / "trial",
        repo_root=ROOT,
        profile_training_requests=True,
    )
    _same(requests, tmp_path / "trial")
    run_assessment_ingest(
        protocol,
        requests,
        trials / "trial-execution-r1-20261229/responses.jsonl",
        tmp_path / "assessments",
        repo_root=ROOT,
    )
    _same(trials / "trial-assessments-r1-20261229", tmp_path / "assessments")
    pilot = load_pilot_config(LABELING / "histor_labeling_pilot.yaml", ROOT)
    sample_dir = PILOT / f"{SEALED}-sample-r4-20261230"
    run_sample(pilot, tmp_path / "pilot-sample")
    _same(sample_dir, tmp_path / "pilot-sample")
    check = load_check_config(LABELING / "histor_labeling_pilot_check.yaml", ROOT)
    run_label_file(
        check,
        sample_dir,
        PILOT / f"{SEALED}-claude-requests-r1-20261231",
        PILOT / f"{SEALED}-claude-run-r1-20261231",
        tmp_path / "labels",
    )
    _same(PILOT / f"{SEALED}-claude-labels-r1-20261231", tmp_path / "labels")
    final = load_final_config(
        LABELING / "histor_labeling_pilot_final_checks.yaml", ROOT
    )
    run_outside_result(
        final,
        PILOT / f"{SEALED}-outside-requests-r2-20261231",
        PILOT / f"{SEALED}-outside-run-r2-20261231",
        tmp_path / "outside",
    )
    _same(PILOT / "outside-results-r2-20261231", tmp_path / "outside")
