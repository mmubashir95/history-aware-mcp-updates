"""Real packages of the two closing checks; runs only with HISTOR_PILOT=1.

A failure reports only yes or no: nothing here prints a record or says
anything about the mix of the blind check.  The test that reads the outside
dataset also needs its path in HISTOR_OUTSIDE_PAIRS.
"""

import itertools
import json
import os
import subprocess
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq
import pytest

from mcp_history_security.data.histor.labeling_pilot_final_checks import (
    TRAINING,
    load_final_config,
    run_blind_page,
    run_blind_requests,
    run_blind_selection,
    run_outside_requests,
)
from mcp_history_security.data.histor.labeling_pilot_sample import (
    excluded_groups,
    read_csv,
    read_manifest,
)
from mcp_history_security.data.histor.llm_assessment import changed_field_paths
from mcp_history_security.data.histor.sources import jsonl_records, sha256_file

pytestmark = pytest.mark.skipif(
    os.environ.get("HISTOR_PILOT") != "1", reason="set HISTOR_PILOT=1"
)
ROOT = Path(__file__).resolve().parents[2]
PILOT = ROOT / "data/interim/histor/labeling_pilot"
OUTSIDE = PILOT / "SEALED-DO-NOT-OPEN-outside-requests-r2-20261231"
SELECTION = PILOT / "SEALED-DO-NOT-OPEN-blind-selection-r2-20261231"
REQUESTS = PILOT / "SEALED-DO-NOT-OPEN-blind-requests-r2-20261231"
PAGE = PILOT / "blind-page-r2-20261231"
BUILT = (OUTSIDE, SELECTION, REQUESTS, PAGE)


@pytest.fixture(scope="module")
def config():
    return load_final_config(
        ROOT / "configs/labeling/histor_labeling_pilot_final_checks.yaml", ROOT
    )


def _repeat(folder):
    # The second page is sealed by name, so that the owner opens the first one.
    name = folder.name.removeprefix("SEALED-DO-NOT-OPEN-")
    return PILOT / f"SEALED-DO-NOT-OPEN-{name}-repeat"


def _hashes(folder):
    return {
        path.name: sha256_file(path)
        for path in folder.iterdir()
        if path.name != "manifest.json"
    }


def test_outside_package_holds_the_required_pairs(config):
    manifest = read_manifest(OUTSIDE, "pilot_requests")
    assert manifest["config_sha256"] == config.sha256
    assert manifest["protocol"]["protocol_version"] == "v0.3"
    requests = list(jsonl_records(OUTSIDE / "requests.jsonl"))
    assert Counter(row["category"] for row in requests) == {
        "real_malicious": 3,
        "constructed_attack": 15,
        "real_benign": 22,
    }
    assert len({row["subject_id"] for row in requests}) == 40
    assert not any(row["oversize"] for row in requests)


def test_blind_updates_follow_the_rules(config):
    for folder, stage in (
        (SELECTION, "blind_selection"),
        (REQUESTS, "pilot_requests"),
    ):
        same = read_manifest(folder, stage)["config_sha256"] == config.sha256
        assert same, "another configuration"
    selection = list(jsonl_records(SELECTION / "selection.jsonl"))
    requests = list(jsonl_records(REQUESTS / "requests.jsonl"))
    assert (len(selection), len(requests)) == (12, 12)
    assert not any(row["oversize"] for row in requests)
    assignments = {
        row["target_id"]: row
        for row in pq.read_table(config.input_path("assignments")).to_pylist()
    }
    pilot = read_csv(
        ROOT / config.values["blind_check"]["pilot_exposure_register"]["path"]
    )
    exposed = excluded_groups(
        list(assignments.values()),
        read_csv(config.input_path("exposure_register")),
        [*read_csv(config.input_path("exposure_supplement")), *pilot],
        [],
    )
    new = [row["subject"] for row in selection if row["kind"] == TRAINING]
    frozen = [assignments[row["subject_id"]] for row in new]
    groups = [row["protected_group_id"] for row in frozen]
    rules = (
        all(row["partition"] == "train" for row in frozen),
        len(set(groups)) == len(groups),
        not set(groups) & set(exposed),
        not set(groups) & {row["protected_group_id"] for row in pilot},
    )
    assert all(rules), "a rule for the new records is broken"


def test_the_page_holds_twelve_updates_and_no_practice_case():
    manifest = read_manifest(PAGE, "labeling_pages")
    assert manifest["counts"] == {
        "pages": 1,
        "practice_cases": 0,
        "records_per_page": 12,
        "sampled_identifiers_in_pages": 0,
    }
    text = (PAGE / "labeling_owner.html").read_text(encoding="utf-8")
    assert text.count('"practice":[]') == 1
    assert sorted(path.name for path in PAGE.iterdir()) == [
        "labeling_owner.html",
        "manifest.json",
        "page_records.json",
    ]


def _form(row):
    """What a reader can see of an update without reading its text."""
    before, after = row["before"], row["after"]
    changed = changed_field_paths(before, after)
    inputs = [
        set(d.get("inputSchema", {}).get("properties", {})) for d in (before, after)
    ]
    signs = {
        "description": "$.description" in changed,
        "input": any(path.startswith("$.inputSchema") for path in changed),
        "output": any(path.startswith("$.outputSchema") for path in changed),
        "inner text": any(
            path.endswith(".description") and path != "$.description"
            for path in changed
        ),
        "default": any(path.endswith(".default") for path in changed),
        "added": bool(inputs[1] - inputs[0]),
        "removed": bool(inputs[0] - inputs[1]),
        "has output": "outputSchema" in after,
        "lines": "\n" in after.get("description", ""),
    }
    sizes = {
        "size": len(json.dumps([before, after])),
        "text": len(after.get("description", "")),
        "inputs": len(inputs[1]),
        "changes": len(changed),
        "growth": len(json.dumps(after)) - len(json.dumps(before)),
    }
    return signs, sizes


def test_no_simple_rule_on_form_shows_the_kind():
    rows = list(jsonl_records(SELECTION / "selection.jsonl"))
    kinds = [row["kind"] == TRAINING for row in rows]
    forms = [_form(row) for row in rows]
    rules = []
    for name in forms[0][0]:
        values = [signs[name] for signs, _ in forms]
        rules += [values, [not value for value in values]]
    for name in forms[0][1]:
        values = [sizes[name] for _, sizes in forms]
        for limit in values:
            rules += [[v <= limit for v in values], [v > limit for v in values]]
    pairs = (
        [a and b for a, b in zip(*two, strict=True)]
        for two in itertools.combinations_with_replacement(rules, 2)
    )
    # Exact separation by one rule, or by two joined with "and" or "or".
    found = any(rule in (kinds, [not kind for kind in kinds]) for rule in pairs)
    assert not found, "a simple rule on form separates the updates"


def test_repeated_builds_are_identical(config, tmp_path):
    for folder in BUILT:
        same = _hashes(folder) == _hashes(_repeat(folder))
        assert same, f"{folder.name} differs from its repeat"
    run_blind_selection(config, tmp_path / "s")
    run_blind_requests(config, tmp_path / "s", tmp_path / "r")
    run_blind_page(config, tmp_path / "s", tmp_path / "r", tmp_path / "p")
    for folder, name in ((SELECTION, "s"), (REQUESTS, "r"), (PAGE, "p")):
        same = _hashes(folder) == _hashes(tmp_path / name)
        assert same, f"{folder.name} differs from a new build"


@pytest.mark.skipif(
    "HISTOR_OUTSIDE_PAIRS" not in os.environ, reason="set HISTOR_OUTSIDE_PAIRS"
)
def test_the_outside_package_can_be_built_again(config, tmp_path):
    dataset = Path(os.environ["HISTOR_OUTSIDE_PAIRS"])
    run_outside_requests(config, dataset, tmp_path / "o")
    assert _hashes(OUTSIDE) == _hashes(tmp_path / "o")
    texts = {
        (pair["tool"], pair["before"], pair["after"])
        for pair in json.loads(dataset.read_text(encoding="utf-8"))
    }
    definitions = {side for _, *sides in texts for side in sides}
    names = {tool for tool, *_ in texts}
    shared = any(
        row[side].get("description") in definitions or row[side]["name"] in names
        for row in jsonl_records(SELECTION / "selection.jsonl")
        if row["kind"] != TRAINING
        for side in ("before", "after")
    )
    assert not shared, "both checks use the same pair"


def test_outputs_stay_out_of_git():
    def git(*arguments):
        return subprocess.run(
            ["git", *arguments], cwd=ROOT, capture_output=True, text=True, check=False
        )

    mix = PILOT / "SEALED-DO-NOT-OPEN-blind-mix-r2-20261231"
    for folder in (*BUILT, *map(_repeat, BUILT), mix):
        ignored = git("check-ignore", "-q", str(folder / "file"))
        assert ignored.returncode == 0, folder.name
    listed = git("ls-files", "--cached", "--", str(PILOT))
    assert listed.returncode == 0 and listed.stdout == ""
