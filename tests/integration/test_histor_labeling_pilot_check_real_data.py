"""Checks of the real rebuilt packages; runs only with HISTOR_PILOT=1.

Nothing here prints a record or definition text: a failure reports a count.
"""

import json
import os
import subprocess
from pathlib import Path

import pytest

from mcp_history_security.data.histor.labeling_pilot_sample import (
    read_manifest,
    read_sample,
)
from mcp_history_security.data.histor.labeling_pilot_subagent import (
    fixture_package,
    load_check_config,
    rebuild_requests,
)
from mcp_history_security.data.histor.sources import jsonl_records, sha256_file

pytestmark = pytest.mark.skipif(
    os.environ.get("HISTOR_PILOT") != "1", reason="set HISTOR_PILOT=1"
)
ROOT = Path(__file__).resolve().parents[2]
PILOT = ROOT / "data/interim/histor/labeling_pilot"
SAMPLE = PILOT / "SEALED-DO-NOT-OPEN-sample-r4-20261230"
SOURCE = PILOT / "SEALED-DO-NOT-OPEN-requests-r4-20261230"
REQUESTS = PILOT / "SEALED-DO-NOT-OPEN-claude-requests-r1-20261231"
FIXTURES = PILOT / "SEALED-DO-NOT-OPEN-fixture-requests-r1-20261231"
DATA_FILES = ("requests.jsonl", "assessor_messages.jsonl")
# The folders of the later stages, as the plan names them.
LATER = (
    "SEALED-DO-NOT-OPEN-fixture-run-r1-20261231",
    "SEALED-DO-NOT-OPEN-claude-run-r1-20261231",
    "SEALED-DO-NOT-OPEN-claude-labels-r1-20261231",
    "SEALED-DO-NOT-OPEN-check-selection-r1-20261231",
    "check-page-r1-20261231",
    "check-locks-r1-20261231",
    "check-labels-r1-20261231",
    "check-results-r1-20261231",
)


@pytest.fixture(scope="module")
def config():
    return load_check_config(
        ROOT / "configs/labeling/histor_labeling_pilot_check.yaml", ROOT
    )


def _hashes(directory):
    return {name: sha256_file(directory / name) for name in DATA_FILES}


def test_messages_equal_the_accepted_ones_byte_for_byte():
    name = "assessor_messages.jsonl"
    assert sha256_file(REQUESTS / name) == sha256_file(SOURCE / name)
    changed = {"protocol_version": "v0.3", "codebook_version": "v0.5"}
    pairs = zip(
        jsonl_records(SOURCE / DATA_FILES[0]),
        jsonl_records(REQUESTS / DATA_FILES[0]),
        strict=True,
    )
    assert sum({**old, **changed} != new for old, new in pairs) == 0


def test_every_record_is_a_training_record():
    sample, _ = read_sample(SAMPLE)
    requests = list(jsonl_records(REQUESTS / "requests.jsonl"))
    assert (len(sample), len(requests)) == (100, 100)
    assert sum(row["partition"] != "train" for row in (*sample, *requests)) == 0
    targets = {row["target_id"] for row in sample}
    assert len(targets ^ {row["subject_id"] for row in requests}) == 0
    assert sum(row["oversize"] for row in requests) == 6


def test_packages_belong_to_the_current_configuration(config):
    packages = (
        (REQUESTS, "pilot_requests", 100),
        (FIXTURES, "fixture_requests", 6),
    )
    for directory, stage, count in packages:
        manifest = read_manifest(directory, stage)
        assert manifest["counts"]["requests"] == count
        assert manifest["protocol"]["protocol_version"] == "v0.3"
        assert manifest["config_sha256"] == config.sha256


def test_repeated_runs_are_identical(config, tmp_path):
    rebuild_requests(config, SAMPLE, SOURCE, tmp_path / "requests")
    fixture_package(config, tmp_path / "fixtures")
    for first, name in ((REQUESTS, "requests"), (FIXTURES, "fixtures")):
        repeat = first.with_name(f"{first.name}-repeat")
        assert _hashes(first) == _hashes(repeat) == _hashes(tmp_path / name)


def test_outputs_stay_out_of_git():
    def git(*arguments):
        return subprocess.run(
            ["git", *arguments], cwd=ROOT, capture_output=True, text=True, check=False
        )

    folders = [REQUESTS, FIXTURES, *(PILOT / name for name in LATER)]
    for folder in folders:
        ignored = git("check-ignore", "-q", str(folder / "file"))
        assert ignored.returncode == 0, folder.name
    listed = git("ls-files", "--cached", "--", str(PILOT))
    assert listed.returncode == 0 and listed.stdout == ""
    staged = git("diff", "--cached", "--name-only", "--", "data")
    assert staged.returncode == 0 and staged.stdout == ""


def test_accepted_r4_manifests_are_unchanged(config):
    pins = json.loads(json.dumps(config.values["pilot"]))
    assert pins == {
        "sample_manifest_sha256": sha256_file(SAMPLE / "manifest.json"),
        "requests_manifest_sha256": sha256_file(SOURCE / "manifest.json"),
    }
    read_manifest(SOURCE, "pilot_requests")
