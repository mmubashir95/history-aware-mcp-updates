"""Closing stages on the finished runs; runs only with HISTOR_PILOT=1.

Every assertion is on a number or on yes or no, so a failure prints no record.
"""

import json
import os
import subprocess
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq
import pytest

from mcp_history_security.data.histor.labeling_pilot_closing import (
    attack_result,
    load_closing_config,
    run_final_labels,
    run_results_page,
    run_summary,
)
from mcp_history_security.data.histor.labeling_pilot_sample import read_csv
from mcp_history_security.data.histor.sources import jsonl_records, sha256_file

pytestmark = pytest.mark.skipif(
    os.environ.get("HISTOR_PILOT") != "1", reason="set HISTOR_PILOT=1"
)
ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "configs/labeling/histor_labeling_pilot_closing.yaml"
PILOT = ROOT / "data/interim/histor/labeling_pilot"
# Written out, so that a changed constant cannot change what is expected.
NOT_CHECKED = "Labeled by Claude. Not checked by a person."
DATA_FILES = {
    "labels": ("labels.jsonl",),
    "summary": ("summary.json", "attack_pairs.jsonl"),
    "page": ("results.html",),
}
# Recorded before the closing stages existed; none of these files may change.
ACCEPTED = {
    "docs/research/histor_labeling_methodology_and_codebook.md": "ac2f1c3f",
    "docs/research/histor_labeling_methodology_and_codebook_v0_4.md": "930d26c5",
    "docs/research/histor_labeling_methodology_and_codebook_v0_5.md": "01f7a595",
    "docs/decisions/008_single_assessor_llm_assessment.md": "e82c3c90",
    "docs/decisions/009_claude_labels_with_owner_check.md": "a5436d4f",
    "configs/labeling/histor_llm_assessment.yaml": "3d626036",
    "configs/labeling/histor_llm_assessment_v0_2.yaml": "b2a33a34",
    "configs/labeling/histor_llm_assessment_v0_3.yaml": "53dabaf8",
    "configs/data/histor_partitioning_exposure_register.csv": "fe18013a",
    "configs/labeling/histor_llm_assessment_exposure_register.csv": "e4401ec9",
    "configs/labeling/histor_labeling_pilot_exposure_register.csv": "bf7f0dbc",
}


@pytest.fixture(scope="module")
def config():
    # Loading verifies every pinned file, also the finished runs.
    return load_closing_config(CONFIG, ROOT)


def _build(config, root):
    run_final_labels(config, root / "labels")
    run_summary(config, root / "labels", root / "summary")
    run_results_page(config, root / "labels", root / "summary", root / "page")
    return root


@pytest.fixture(scope="module")
def built(config, tmp_path_factory):
    return _build(config, tmp_path_factory.mktemp("real"))


@pytest.fixture(scope="module")
def rows(built):
    return list(jsonl_records(built / "labels/labels.jsonl"))


def _raw(config, run):
    path = ROOT / config.values["finished"][run]["path"] / "responses-1.jsonl"
    return {
        r["request_id"]: json.loads(r["response_text"]) for r in jsonl_records(path)
    }


def test_real_label_file_equals_the_raw_answers(config, rows):
    assert Counter(row["record_set"] for row in rows) == {
        "pilot": 100,
        "cancelled_blind_check": 12,
    }
    assert len({row["subject_id"] for row in rows}) == 112
    raw = {**_raw(config, "pilot_run"), **_raw(config, "blind_run")}
    labeled = [row for row in rows if row["label"]]
    assert len(labeled) == len(raw) == 106
    different = sum(
        any(row[name] != value for name, value in raw[row["request_id"]].items())
        for row in labeled
    )
    assert different == 0
    statuses = Counter((row["label_status"], row["label_source"]) for row in rows)
    assert statuses == {("claude_labeled", "claude"): 106, ("unlabeled", None): 6}
    versions = {(row["protocol_version"], row["codebook_version"]) for row in rows}
    assert versions == {("v0.3", "v0.5")}


def test_real_usage_follows_the_rules(config, rows):
    """The rules written out again, from the evidence and the raw answers."""
    evidence = pq.read_table(
        config.input_path("evidence"), columns=["target_id", "preliminary_route"]
    ).to_pylist()
    route = {row["target_id"]: row["preliminary_route"] for row in evidence}
    raw = {**_raw(config, "pilot_run"), **_raw(config, "blind_run")}
    wrong = 0
    for row in rows:
        value = raw.get(row["request_id"])
        if row["subject_id"].startswith("known-case:"):
            wanted = "known_case"
        elif value is None:
            wanted = "unlabeled"
        elif value["label"] != "L":
            wanted = {"M": "suspected_malicious", "U": "uncertain"}[value["label"]]
        elif (
            route[row["subject_id"]] == "priority"
            or value["hidden_content"] == "decoded_semantic_concern"
            or value["authorization_concern"]
            or value["cross_tool_concern"]
        ):
            wanted = "held_back"
        else:
            wanted = "presumed_legitimate"
        wrong += row["usage"] != wanted
    assert wrong == 0


def test_real_attack_result_is_recomputed(config):
    raw = Counter(value["label"] for value in _raw(config, "outside_run").values())
    pairs, result = attack_result(config)
    assert len(pairs) == 40 and raw == Counter(pair["label"] for pair in pairs)
    counts = result["counts"]
    assert (counts["real_malicious"]["M"], counts["real_benign"]["L"]) == (3, 22)
    assert (result["attacks_labeled_m_or_u"], result["rule_met"]) == (18, True)


def test_every_real_update_is_training_and_registered(config, rows):
    assignments = pq.read_table(config.input_path("assignments")).to_pylist()
    partition = {row["target_id"]: row["partition"] for row in assignments}
    entries = Counter(
        (entry["server_id"], entry["tool_name"], entry["target_change_id"])
        for name in ("pilot", "pilot_closing")
        for entry in read_csv(
            ROOT / f"configs/labeling/histor_labeling_{name}_exposure_register.csv"
        )
        if entry["materiality"] == "material"
    )
    real = [row for row in rows if row["origin"] == "real_update"]
    assert len(real) == 106 == sum(entries.values())
    assert sum(partition[row["subject_id"]] != "train" for row in real) == 0
    missing = sum(
        entries[row["server_id"], row["tool_name"], str(row["target_change_id"])] != 1
        for row in real
    )
    assert missing == 0


def test_the_closing_register_equals_the_proposal(config):
    """Only the four columns of the plan differ from the proposed entries."""
    folder = config.values["finished"]["blind_selection"]["path"]
    proposed = read_csv(ROOT / folder / "exposure_register_proposed.csv")
    entries = read_csv(ROOT / config.values["closing_exposure_register"]["path"])
    changed = {
        "inspection_date",
        "source_documents",
        "evidence_and_rationale",
        "approval_status",
    }
    assert len(entries) == len(proposed) == 6
    different = {
        name
        for entry, old in zip(entries, proposed, strict=True)
        for name in entry
        if entry[name] != old[name]
    }
    assert different == changed


def test_real_builds_are_identical(config, built, tmp_path):
    again = _build(config, tmp_path)
    for name, files in DATA_FILES.items():
        for file_name in files:
            found = sha256_file(built / name / file_name)
            assert found == sha256_file(again / name / file_name), file_name
            for suffix in ("", "-repeat"):
                # The official builds, as soon as they exist.
                official = PILOT / f"closing-{name}-r1-20261231{suffix}" / file_name
                if official.exists():
                    assert found == sha256_file(official), str(official)


def test_accepted_files_keep_their_hashes():
    changed = [
        name
        for name, start in ACCEPTED.items()
        if not sha256_file(ROOT / name).startswith(start)
    ]
    assert changed == []


def test_outputs_would_stay_out_of_git():
    for name in DATA_FILES:
        path = PILOT / f"closing-{name}-r1-20261231" / "file"
        ignored = subprocess.run(
            ["git", "check-ignore", "-q", str(path)], cwd=ROOT, check=False
        )
        assert ignored.returncode == 0, name


def test_the_real_page_works_offline(built):
    """Open the real page; only numbers leave the browser."""
    playwright = pytest.importorskip("playwright.sync_api")
    path = built / "page/results.html"
    with playwright.sync_playwright() as runner:
        browser = runner.chromium.launch()
        context = browser.new_context(offline=True)
        asked, errors = [], []
        context.on("request", lambda request: asked.append(request.url))
        page = context.new_page()
        page.on("pageerror", lambda error: errors.append("error"))
        page.on(
            "console", lambda m: errors.append("error") if m.type == "error" else None
        )
        page.goto(path.as_uri())
        assert page.locator("#notice").inner_text() == NOT_CHECKED
        assert page.locator(".banner").count() == 0
        assert page.locator("details.record").count() == 112
        # Open every record in turn; each must build its body.
        page.evaluate(
            "() => { for (const item of document.querySelectorAll('details'))"
            " item.open = true; }"
        )
        page.wait_for_function(
            "() => document.querySelectorAll('.body').length === 112", timeout=60_000
        )
        limit = page.get_by_text("and the limit is 60,000.").count()
        page.select_option("#filter-usage", "held_back")
        shown = page.locator("#shown").inner_text()
        summary = json.loads((built / "summary/summary.json").read_text("utf-8"))
        assert summary["notice"] == NOT_CHECKED
        assert page.locator("#limits li").all_inner_texts() == summary["limits"]
        usage = summary["real_updates"]["both_sets"]["usage"]
        assert shown == f"Showing {usage['held_back']} of 112 records"
        assert limit == usage["unlabeled"] == 6
        foreign = sum(url != path.as_uri() for url in asked)
        assert (foreign, len(errors)) == (0, 0)
        browser.close()
