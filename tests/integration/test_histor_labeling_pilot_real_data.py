"""Checks of the real pilot sample and pages; runs only with HISTOR_PILOT=1.

Nothing here prints a record, a stratum of a record or definition text: a
failure reports a count.
"""

import csv
import html
import json
import os
import re
from collections import Counter
from fractions import Fraction
from pathlib import Path

import pyarrow.parquet as pq
import pytest

from mcp_history_security.data.histor.labeling_pilot_page import count_forbidden
from mcp_history_security.data.histor.labeling_pilot_review import read_server_events
from mcp_history_security.data.histor.labeling_pilot_sample import (
    EXPOSURE_COLUMNS,
    STRATA,
    load_pilot_config,
    read_csv,
    read_manifest,
    read_sample,
)
from mcp_history_security.data.histor.sources import jsonl_records, sha256_file

pytestmark = pytest.mark.skipif(
    os.environ.get("HISTOR_PILOT") != "1", reason="set HISTOR_PILOT=1"
)
ROOT = Path(__file__).resolve().parents[2]
PILOT = ROOT / "data/interim/histor/labeling_pilot"
RUN = "r4-20261230"
SAMPLE = PILOT / f"SEALED-DO-NOT-OPEN-sample-{RUN}"
REPEAT = PILOT / f"SEALED-DO-NOT-OPEN-sample-{RUN}-repeat"
REQUESTS = PILOT / f"SEALED-DO-NOT-OPEN-requests-{RUN}"
PAGES = PILOT / f"pages-{RUN}"
CHECK = PILOT / f"eligibility-exposure-check-{RUN}"
REGISTER = ROOT / "configs/labeling/histor_labeling_pilot_exposure_register.csv"
SIZES = dict(zip(STRATA, (15, 15, 10, 15, 10, 35), strict=True))
# Specification section 3.3.
POPULATIONS = dict(zip(STRATA, (37, 141, 95, 1437, 286, 4168), strict=True))
GROUPS = dict(zip(STRATA, (28, 62, 62, 526, 37, 970), strict=True))
# Specification section 3.2.
BY_CHANGE = {
    "c59addb64903ff40",
    "ee3a3f38c761dae8",
    "7eb96a34361a1ff0",
    "2a02ac1d4ab6e974",
    "8d24a43c276192bd",
    "76003061ef70c6ee",
    "c6f5f8cdcfe0fef1",
    "1f43e229da9e2a4f",
    "b73c50ef44bb30bc",
}
BY_CLUSTER = {"840e49e555eb0aec", "86cd294d47b5f0a0"}


@pytest.fixture(scope="module")
def config():
    return load_pilot_config(ROOT / "configs/labeling/histor_labeling_pilot.yaml", ROOT)


class Sealed(list):
    """Records that a failing test cannot print."""

    def __repr__(self) -> str:
        return f"<{len(self)} sealed records>"


@pytest.fixture(scope="module")
def sample():
    return Sealed(read_sample(SAMPLE)[0])


@pytest.fixture(scope="module")
def assignments(config):
    return pq.read_table(config.input_path("assignments")).to_pylist()


def test_eligibility_check_equals_the_specification():
    read_manifest(CHECK, "eligibility_exposure_check")
    summary = json.loads((CHECK / "summary.json").read_text())
    found = summary["unregistered_by_match_type"]
    assert set(found["change_id"]) == BY_CHANGE
    assert set(found["cluster_id"]) == BY_CLUSTER
    assert set(found) == {"change_id", "cluster_id", "tool_name"}
    # A tool name alone is weak evidence.  Four of these servers are also found
    # by change ID; the fifth shares its tool name with an ordinary word.
    assert set(found["tool_name"]) <= BY_CHANGE
    assert summary["unregistered_tool_name_only"] == ["19e971410e6564ea"]


def test_two_selections_are_identical():
    names = {path.name for path in SAMPLE.iterdir()}
    assert names == {path.name for path in REPEAT.iterdir()} and len(names) == 4
    differing = sum(
        (SAMPLE / name).read_bytes() != (REPEAT / name).read_bytes() for name in names
    )
    assert differing == 0


def test_frame_strata_and_sizes(sample):
    manifest = read_manifest(SAMPLE, "pilot_sample")
    assert manifest["made_up"] is False
    counts = manifest["counts"]
    assert (counts["frame_targets"], counts["frame_groups"]) == (6164, 1193)
    assert counts["training_targets"] == 7292
    assert counts["excluded_training_targets"] == 1128
    assert counts["excluded_training_groups"] == 20
    for name, stratum in manifest["strata"].items():
        assert stratum["population_targets"] == POPULATIONS[name]
        assert stratum["population_groups"] == GROUPS[name]
    assert Counter(row["stratum"] for row in sample) == SIZES


def test_every_record_is_training_and_outside_exposed_components(
    config, sample, assignments
):
    frozen = {
        (r["server_id"], r["tool_name"], r["target_change_id"]): r for r in assignments
    }
    group_of = {r["server_id"]: r["protected_group_id"] for r in assignments}
    exposed = {
        group_of[row["server_id"]]
        for row in read_csv(config.input_path("exposure_register"))
        if row["materiality"] == "material"
        and not row["tool_name"]
        and row["server_id"] in group_of
    }
    exposed |= {
        frozen_row["protected_group_id"]
        for row in read_csv(config.input_path("exposure_register"))
        if row["materiality"] == "material" and row["tool_name"]
        for frozen_row in assignments
        if (frozen_row["server_id"], frozen_row["tool_name"])
        == (row["server_id"], row["tool_name"])
    }
    exposed |= {
        row["protected_group_id"]
        for row in read_csv(config.input_path("exposure_supplement"))
        if row["materiality"] == "material"
    }
    outside = wrong_group = excluded = 0
    for row in sample:
        found = frozen[row["server_id"], row["tool_name"], row["target_change_id"]]
        outside += found["partition"] != "train"
        wrong_group += found["protected_group_id"] != row["protected_group_id"]
        excluded += found["protected_group_id"] in exposed
    assert (outside, wrong_group, excluded) == (0, 0, 0)


def test_inclusion_probabilities(sample):
    wrong = 0
    for row in sample:
        size = SIZES[row["stratum"]]
        if row["stratum"] == "random_no_finding":
            expected = Fraction(size, POPULATIONS[row["stratum"]])
        else:
            expected = (
                Fraction(size, GROUPS[row["stratum"]]) / row["group_targets_in_stratum"]
            )
        wrong += Fraction(row["inclusion_probability"]) != expected
    assert wrong == 0


def test_exposure_register_matches_the_sample(sample):
    # The owner approved the proposed entries; only their status changed.
    proposed = (SAMPLE / "exposure_register_proposed.csv").read_bytes()
    old, new = b"PROPOSED_PENDING_OWNER", b"APPROVED_BY_OWNER_20261231"
    assert proposed.count(old) == 109
    assert REGISTER.read_bytes() == proposed.replace(old, new)
    with REGISTER.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        rows = list(reader)
        assert tuple(reader.fieldnames) == EXPOSURE_COLUMNS
    pilot = {
        (r["server_id"], r["tool_name"], r["target_change_id"], r["protected_group_id"])
        for r in rows
        if r["exposure_purpose"] == "pilot"
    }
    expected = {
        (
            r["server_id"],
            r["tool_name"],
            str(r["target_change_id"]),
            r["protected_group_id"],
        )
        for r in sample
    }
    assert len(rows) == 109 and len(pilot) == 100
    assert len(pilot ^ expected) == 0


def test_requests_match_the_sample(sample):
    manifest = read_manifest(REQUESTS, "pilot_requests")
    assert manifest["counts"]["requests"] == 100
    assert manifest["sample_manifest_sha256"] == sha256_file(SAMPLE / "manifest.json")
    requests = list(jsonl_records(REQUESTS / "requests.jsonl"))
    assert (
        len({r["subject_id"] for r in requests} ^ {r["target_id"] for r in sample}) == 0
    )
    assert {r["partition"] for r in requests} == {"train"}
    keys = {"request_id", "changed_fields", "before", "after"}
    marker = "## ASSESSMENT INPUT (untrusted data)\n\n"
    wrong = sum(
        set(json.loads(r["message"].rpartition(marker)[2])) != keys for r in requests
    )
    assert wrong == 0


def _page_data(name):
    text = (PAGES / f"labeling_{name}.html").read_text(encoding="utf-8")
    return text, json.loads(re.search(r'id="page-data">(.*?)</script>', text, re.S)[1])


def _keys(value):
    if isinstance(value, dict):
        return set(value).union(*map(_keys, value.values()))
    if isinstance(value, list):
        return set().union(*map(_keys, value))
    return set()


def test_pages_are_blinded_and_ordered_differently(config, sample):
    read_manifest(PAGES, "labeling_pages")
    evidence = set(pq.read_schema(config.input_path("evidence")).names)
    orders = []
    for name in config.reviewers:
        text, data = _page_data(name)
        assert count_forbidden(html.unescape(text), sample) == 0
        assert data["made_up"] is False
        names = _keys(data)
        assert len(names & (evidence | set(STRATA) - {"removed"})) == 0
        assert len(names & set(sample[0]) - {"record"}) == 0
        assert not re.search(
            r"<(?:link|img|iframe|base)\b|\bsrc=", text.split("page-data")[0]
        )
        orders.append([record["record"] for record in data["records"]])
    assert orders[0] != orders[1]
    assert set(orders[0]) == set(orders[1]) == {row["record"] for row in sample}


def test_target_changes_match_the_recorded_pairs(config, sample):
    """What the context rule relies on, checked by identifier only."""
    raw = ROOT / config.values["paths"]["raw_dir"] / "changes.jsonl"
    events = read_server_events(raw, {row["server_id"] for row in sample})
    wrong = 0
    for row in sample:
        event = next(
            e for e in events[row["server_id"]] if e["id"] == row["target_change_id"]
        )
        wrong += (event["before"], event["after"]) != (
            row["before_digest"],
            row["after_digest"],
        )
    assert wrong == 0
