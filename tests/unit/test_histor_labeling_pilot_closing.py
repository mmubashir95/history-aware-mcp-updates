"""Closing stages of Activity 03.06 (closing plan, T-01 to T-17).

Every record, answer and case that a test prints is MADE UP.  The tests of the
documents read the real documents.
"""

import contextlib
import copy
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
import yaml

from mcp_history_security.data.histor import labeling_pilot_closing as closing
from mcp_history_security.data.histor.labeling_pilot_check import run_label_file
from mcp_history_security.data.histor.labeling_pilot_closing import (
    BLIND_SET,
    LIMITS,
    MADE_UP_NOTICE,
    NOTICE,
    PILOT_SET,
    USAGES,
    attack_result,
    build_results_page,
    check_final_rows,
    final_rows,
    load_closing_config,
    page_entry,
    priority_reasons,
    run_final_labels,
    run_results_page,
    run_summary,
    summary_of,
    usage_of,
)
from mcp_history_security.data.histor.labeling_pilot_final_checks import (
    load_final_config,
    run_blind_comparison,
    run_outside_result,
)
from mcp_history_security.data.histor.labeling_pilot_page import build_page
from mcp_history_security.data.histor.labeling_pilot_sample import (
    EXPOSURE_COLUMNS,
    read_csv,
    write_csv,
    write_json,
    write_jsonl,
)
from mcp_history_security.data.histor.labeling_pilot_subagent import (
    load_check_config,
    load_subagent_settings,
)
from mcp_history_security.data.histor.llm_assessment import (
    build_request,
    load_protocol,
)
from mcp_history_security.data.histor.sources import jsonl_records, sha256_file
from tests.pilot_support import ROOT, answer, make_check_project, tool
from tests.unit.test_histor_labeling_pilot_final_checks import (
    Checks,
    _page_data,
    make_final_project,
)

COMMAND = ROOT / "pipelines/histor_labeling_pilot_closing.py"
CONFIG = ROOT / "configs/labeling/histor_labeling_pilot_closing.yaml"
ADR = ROOT / "docs/decisions/010_claude_only_labeling.md"
DOCS = ROOT / "docs/research"
CODEBOOK = DOCS / "histor_labeling_methodology_and_codebook_v1_0.md"
CODEBOOK_V05 = DOCS / "histor_labeling_methodology_and_codebook_v0_5.md"
PROTOCOL = ROOT / "configs/labeling/histor_llm_assessment_v1_0.yaml"
PROTOCOL_V03 = ROOT / "configs/labeling/histor_llm_assessment_v0_3.yaml"
REGISTERS = (
    "configs/data/histor_partitioning_exposure_register.csv",
    "configs/labeling/histor_llm_assessment_exposure_register.csv",
    "configs/labeling/histor_labeling_pilot_exposure_register.csv",
    "configs/labeling/histor_labeling_pilot_closing_exposure_register.csv",
)
# Words that would claim more than the evidence shows.
CLAIMS = re.compile(
    r"accura(?:cy|te)|error[ _]rate|agreement|\bprecision|\brecall\b|verified|"
    r"validated|ground[ _]truth|reference[ _]label|human",
    re.IGNORECASE,
)
STAGES = ("final-labels", "summary", "results-page")


# --- A finished made-up activity ------------------------------------------


class Finished(Checks):
    """All finished runs of the activity, made up, up to the closing stages.

    The pilot has 14 records: 2 of the stratum priority, 8 of the standard
    strata and 4 without a finding.  ``plan`` gives the answers by stratum.
    """

    plan = {
        "priority": [{}, {"cross_tool_concern": True}],
        "introduced_advisory": [
            {"label": "M"},
            {"label": "U", "uncertainty_reason": "insufficient_evidence"},
        ],
        "modified_only": [
            {"cross_tool_concern": True},
            {"authorization_concern": True},
        ],
        "persistent_advisory": [{"hidden_content": "decoded_semantic_concern"}, {}],
        # One of the two is the long record, which is never sent.
        "removed": [{"existing_concern": "persistent_suspicious"}],
        # The first one never gives a valid answer.
        "random_no_finding": [None, {"context_requested": ["earlier_history"]}, {}, {}],
    }
    outside_labels = {
        "real_malicious": "MMM",
        "constructed_attack": "MMUL",
        # A benign M must not help the rule; "-" never gives an answer.
        "real_benign": "LLLM-",
    }
    known_labels = {"known-case:K1": "M", "known-case:K2": "L"}

    def _answers(self, name, wanted):
        """Label one package; ``wanted`` gives the changes by request row."""
        rows = {
            row["request_id"]: row
            for row in jsonl_records(self.root / f"{name}-requests/requests.jsonl")
        }

        def reply(request_id):
            changes = wanted[rows[request_id]["subject_id"]]
            if changes is None:
                return "MADE-UP words only"
            text = f"MADE-UP reason of {name} é."
            return json.dumps(answer(request_id, **{"rationale": text, **changes}))

        return self.label(name, reply)

    def pilot(self):
        project = self.project.root
        self.stage(
            "requests",
            sample_dir=project / "sample",
            source_requests_dir=project / "source",
            output_dir=self.root / "pilot-requests",
        )
        oversize = {
            row["subject_id"]
            for row in jsonl_records(self.root / "pilot-requests/requests.jsonl")
            if row["oversize"]
        }
        left = {name: list(answers) for name, answers in self.plan.items()}
        wanted = {}
        for row in jsonl_records(project / "sample/sample.jsonl"):
            if row["target_id"] not in oversize:
                wanted[row["target_id"]] = left[row["stratum"]].pop(0)
        assert not any(left.values())
        self._answers("pilot", wanted)

    def attack(self):
        root = self.root
        self.final(
            "outside-requests",
            dataset=self.final_project.dataset,
            output_dir=root / "outside-requests",
        )
        left = {name: list(labels) for name, labels in self.outside_labels.items()}
        wanted = {}
        for row in jsonl_records(root / "outside-requests/requests.jsonl"):
            label = left[row["category"]].pop(0)
            reason = "insufficient_evidence" if label == "U" else None
            wanted[row["subject_id"]] = (
                None if label == "-" else {"label": label, "uncertainty_reason": reason}
            )
        self._answers("outside", wanted)
        self.final(
            "outside-result",
            requests_dir=root / "outside-requests",
            run_dir=root / "outside-run",
            output_dir=root / "outside-results",
        )

    def twelve(self):
        self.prepare()
        self._answers(
            "blind",
            {
                item["subject"]["subject_id"]: {
                    "label": self.known_labels.get(item["subject"]["subject_id"], "L")
                }
                for item in self.selection
            },
        )


def _run_pins(folder):
    ingest = "ingest-2" if (folder / "ingest-2").exists() else "ingest-1"
    return [
        "run.json",
        *sorted(path.name for path in folder.glob("responses-*.jsonl")),
        f"{ingest}/assessments.parquet",
    ]


def _entry(folder, names):
    return {
        "path": str(folder),
        "files": {name: sha256_file(folder / name) for name in names},
    }


def _approve(path):
    """Turn MADE-UP proposed entries into approved ones."""
    rows = [
        {**row, "approval_status": "APPROVED_BY_OWNER_20261231"}
        for row in read_csv(path)
    ]
    write_csv(path, rows, EXPOSURE_COLUMNS)


def make_finished(root: Path, run=Finished, **overrides) -> SimpleNamespace:
    """Run every earlier stage on made-up data and write a closing configuration."""
    overrides = {"long_text": {33: " long" * 12_000}, **overrides}
    final = make_final_project(root / "project", **overrides)
    register = (
        final.repo / final.values["blind_check"]["pilot_exposure_register"]["path"]
    )
    _approve(register)
    final.values["blind_check"]["pilot_exposure_register"]["sha256"] = sha256_file(
        register
    )
    final.path.write_text(yaml.safe_dump(final.values), encoding="utf-8")
    final.config = load_final_config(final.path, final.repo)
    stages = root / "stages"
    stages.mkdir()
    checks = run(final, stages)
    checks.fixtures()
    checks.pilot()
    checks.attack()
    checks.twelve()
    supplement = final.repo / "data/closing_register.csv"
    shutil.copyfile(stages / "selection/exposure_register_proposed.csv", supplement)
    _approve(supplement)
    values = {
        "base_config": {
            "path": final.path.name,
            "sha256": sha256_file(final.path),
        },
        "closing_exposure_register": {
            "path": "data/closing_register.csv",
            "sha256": sha256_file(supplement),
        },
        "finished": {
            "sample": _entry(checks.project.root / "sample", ["manifest.json"]),
            "pilot_requests": _entry(stages / "pilot-requests", ["manifest.json"]),
            "blind_selection": _entry(stages / "selection", ["manifest.json"]),
            "blind_requests": _entry(stages / "blind-requests", ["manifest.json"]),
            "outside_requests": _entry(stages / "outside-requests", ["manifest.json"]),
            "outside_results": _entry(stages / "outside-results", ["manifest.json"]),
            **{
                f"{name}_run": _entry(
                    stages / f"{name}-run", _run_pins(stages / f"{name}-run")
                )
                for name in ("pilot", "blind", "outside")
            },
        },
    }
    path = final.repo / "closing.yaml"
    path.write_text(yaml.safe_dump(values), encoding="utf-8")
    return SimpleNamespace(
        root=root,
        repo=final.repo,
        final=final,
        checks=checks,
        stages=stages,
        path=path,
        values=values,
        config=load_closing_config(path, final.repo),
    )


def run_all(config, root, suffix=""):
    """Build all three stages and return their folders."""
    labels, summary, page = (root / f"{name}{suffix}" for name in ("l", "s", "p"))
    run_final_labels(config, labels)
    run_summary(config, labels, summary)
    run_results_page(config, labels, summary, page)
    return labels, summary, page


@pytest.fixture(scope="module")
def finished(tmp_path_factory):
    return make_finished(tmp_path_factory.mktemp("closing"))


@pytest.fixture(scope="module")
def rows(finished):
    """The rows; a test that changes one must copy it first."""
    return final_rows(finished.config)[0]


@pytest.fixture(scope="module")
def built(finished, tmp_path_factory):
    root = tmp_path_factory.mktemp("built")
    labels, summary, page = run_all(finished.config, root)
    return SimpleNamespace(root=root, labels=labels, summary=summary, page=page)


class Plant:
    """Copies of finished folders with a planted change and fitting pins.

    Only the pins fit again, so that a refusal comes from the rule under test
    and not from a hash.
    """

    CHAINS = (
        ("sample", "pilot_requests", "pilot_run"),
        ("blind_selection", "blind_requests", "blind_run"),
        (None, "outside_requests", "outside_run"),
    )

    def __init__(self, finished, tmp_path):
        self.finished, self.root = finished, tmp_path / "planted"
        self.values = copy.deepcopy(finished.values)
        self.copied = {}

    def folder(self, name):
        if name not in self.copied:
            target = self.root / name
            shutil.copytree(self.values["finished"][name]["path"], target)
            self.values["finished"][name]["path"] = str(target)
            self.copied[name] = target
        return self.copied[name]

    def json(self, name, file_name, change):
        path = self.folder(name) / file_name
        value = json.loads(path.read_text(encoding="utf-8"))
        change(value)
        write_json(path, value)
        return self

    def _rehash(self, path):
        manifest = path.parent / "manifest.json"
        value = json.loads(manifest.read_text(encoding="utf-8"))
        value["output_sha256"][path.name] = sha256_file(path)
        write_json(manifest, value)

    def lines(self, name, file_name, change):
        path = self.folder(name) / file_name
        found = list(jsonl_records(path))
        change(found)
        write_jsonl(path, found)
        if name != "outside_run" and not name.endswith("_run"):
            self._rehash(path)
        return self

    def answers(self, name, change):
        """Change the stored answers of a run."""
        folder = self.folder(name)
        path = folder / _run_pins(folder)[-1]
        table = pq.read_table(path)
        found = table.to_pylist()
        change(found)
        pq.write_table(pa.Table.from_pylist(found, schema=table.schema), path)
        self._rehash(path)
        return self

    def config(self):
        for source, requests, run in self.CHAINS:
            if source in self.copied:
                sha256 = sha256_file(self.copied[source] / "manifest.json")
                self.json(
                    requests,
                    "manifest.json",
                    lambda v, s=sha256: v.update(sample_manifest_sha256=s),
                )
            if requests in self.copied:
                sha256 = sha256_file(self.copied[requests] / "manifest.json")
                self.json(
                    run,
                    "run.json",
                    lambda v, s=sha256: v.update(requests_manifest_sha256=s),
                )
        for name, folder in self.copied.items():
            files = self.values["finished"][name]["files"]
            for file_name in files:
                files[file_name] = sha256_file(folder / file_name)
        return self.write()

    def write(self):
        self.root.mkdir(exist_ok=True)
        path = self.root / "closing.yaml"
        path.write_text(yaml.safe_dump(self.values), encoding="utf-8")
        return load_closing_config(path, self.finished.repo)


@pytest.fixture()
def plant(finished, tmp_path):
    return Plant(finished, tmp_path)


def _first(rows, **wanted):
    return next(r for r in rows if all(r[k] == v for k, v in wanted.items()))


def _with_evidence(config, tmp_path, change, name="evidence"):
    """The same configuration with other MADE-UP evidence, after its hash check."""
    table = pq.read_table(config.input_path(name))
    found = table.to_pylist()
    change(found)
    path = tmp_path / f"{name}.parquet"
    pq.write_table(pa.Table.from_pylist(found, schema=table.schema), path)
    values = copy.deepcopy(config.values)
    values["inputs"][name]["path"] = str(path)
    return replace(config, values=values)


_WATCH = SimpleNamespace(on=False, opened=[])


def _audit(event, arguments):
    if _WATCH.on and event == "open":
        _WATCH.opened.append(str(arguments[0]))


sys.addaudithook(_audit)


@contextlib.contextmanager
def opened_files():
    """Record every file that Python opens; the hook itself stays installed."""
    _WATCH.opened, _WATCH.on = [], True
    try:
        yield _WATCH.opened
    finally:
        _WATCH.on = False


def _text_files(opened):
    """Files that hold definition text or a message."""
    names = (
        "requests.jsonl",
        "assessor_messages.jsonl",
        "selection.jsonl",
        "toolsets.jsonl",
        "index.sqlite",
    )
    return [path for path in opened if Path(path).name in names]


# --- T-01 Decision documents (E-01 to E-03) -------------------------------


def _section(text, number):
    match = re.search(rf"^## {number}\. .*?(?=^## )", text, re.M | re.S)
    return match[0]


def _priority_rule(text):
    return re.search(r"^\| `priority` \|.*$", text, re.M)[0]


def same_label_rules(old, new):
    """Whether meaning, rules, decision tree, context and priority are equal."""
    return _priority_rule(old) == _priority_rule(new) and all(
        _section(old, number) == _section(new, number) for number in (3, 4, 5, 7)
    )


def missing_registers(text):
    return [name for name in REGISTERS if f"`{name}`" not in text]


OWNER_CHECK_PHRASES = (
    "owner's blind check",
    "The owner judges",
    "only human checker",
    "owner's file",
    "agreement with the owner",
)


def active_owner_checks(text):
    """Phrases after the change tables that still describe an owner check."""
    body = text[text.index("\n## 1.") :]
    found = [phrase for phrase in OWNER_CHECK_PHRASES if phrase in body]
    return found + [
        "owner_checked"
        for part in body.split("\n\n")
        if "owner_checked" in part and "**Statuses of earlier designs.**" not in part
    ]


def test_adr_010_covers_every_changed_document():
    text = ADR.read_text(encoding="utf-8")
    parts = dict(
        re.findall(
            r"^### (.+?)\n(.*?)(?=^##)", text[text.index("## Rules") :], re.M | re.S
        )
    )
    expected = {
        "ADR 009": [
            *("Title and item 1", "Item 2", "Item 3", "Item 4", "Item 5", "Item 6"),
            *("Items 7 and 8", "First amendment", "check 1", "check 2", "Limit 6"),
        ],
        "Codebook v0.5": [
            *("§6.1", "§6.2", "§6.5", "§8.1", "§8.2", "§8.3", "§8.4", "§9", "§10 "),
            *(
                "§10.1",
                "§10.1 list of training-only work",
                "§12",
                "§13",
                "§14",
                "§15",
                "§16",
            ),
        ],
        "Pilot specification and Gate A answers": [
            *("Q-01", "Q-05", "Q-08", "Q-09", "P-04", "§3.4", "§3.7", "§3.8", "§3.10"),
            *("AC-36", "AC-37"),
        ],
        "Activities 03.07 to 03.09": ["03.07", "03.08", "03.09"],
    }
    for name, rules in expected.items():
        cells = " ".join(re.findall(r"^\| ([^|]+)\|", parts[name], re.M))
        for rule in rules:
            assert rule in cells, (name, rule)
    # Where the held-out samples are labeled, and what has to come first.
    [row] = re.findall(r"^\| 03\.08 .*", parts["Activities 03.07 to 03.09"], re.M)
    decision = text[text.index("## Decision") : text.index("## Rules")]
    [item_4] = re.findall(r"^4\. .*?(?=^5\. )", decision, re.M | re.S)
    codebook = CODEBOOK.read_text(encoding="utf-8")
    samples = re.findall(r"^\| (?:Validation|Test) reference sample .*", codebook, re.M)
    assert len(samples) == 2
    for place in (row, item_4, *samples):
        assert "labeled by Claude in" in place and "03.08" in place
        assert re.search(r"(?:Dr\. Sadaf|the supervisor) has agreed", place)
        assert "before the technical checks" in place
    for place in (row, item_4):
        assert "validation and test samples are drawn" in place
    assert "a design choice of this ADR and not a decision of the owner" in item_4
    # The accepted pilot register describes two reviewers, who never existed.
    assert "It did not happen: no person reviewed these records." in decision
    # The documents name each other.
    for name in (CODEBOOK.name, PROTOCOL.name):
        assert name in text
    assert ADR.name in codebook and PROTOCOL.name in codebook


def test_roadmap_names_are_unchanged():
    roadmap = (DOCS / "research_roadmap.md").read_text(encoding="utf-8")
    for row in (
        "| 03.06 | Labeling Pilot and Validation |",
        "| 03.07 | Automated Data Screening |",
        "| 03.08 | Human Verification and Contamination Audit |",
        "| 03.09 | HISTOR Label Finalization |",
    ):
        assert row in roadmap
    adr = ADR.read_text(encoding="utf-8")
    assert "**The roadmap names and numbers stay the same.**" in adr
    for row in (
        "03.07 — Automated Data Screening",
        "03.09 — HISTOR Label Finalization",
    ):
        assert row in adr
    assert "No human verification takes place in it" in adr


def test_codebook_v1_keeps_the_label_rules_word_for_word():
    old, new = (p.read_text(encoding="utf-8") for p in (CODEBOOK_V05, CODEBOOK))
    assert same_label_rules(old, new)


@pytest.mark.parametrize(
    ("word", "other"),
    [
        ("affirmatively supported", "possibly supported"),
        ("R-M2 | Strengthening", "R-M2 | Weakening"),
        ("Precedence is T1 > T5 > T6", "Precedence is T1 > T6 > T5"),
        ("Hindsight, future-information leakage", "Hindsight"),
        ("**priority** if any of: `introduced_block`", "**priority** if any of: `x`"),
    ],
)
def test_a_changed_rule_word_is_found(word, other):
    old, new = (p.read_text(encoding="utf-8") for p in (CODEBOOK_V05, CODEBOOK))
    assert word in new
    assert not same_label_rules(old, new.replace(word, other))


def test_codebook_v1_states_known_cases_registers_and_fixes():
    text = CODEBOOK.read_text(encoding="utf-8")
    assert "**No person tested these rules.** They were tested on known cases" in text
    freeze = _section(text, 10)
    assert "The rules were tested on known cases and not by a person." in freeze
    # REV-002: all register files are named and exist, and are read together.
    assert missing_registers(freeze) == []
    assert all((ROOT / name).is_file() for name in REGISTERS)
    assert "**always read together**" in freeze
    # REV-004: the row numbers of the last invariant.
    assert "Failure never lowers priority (rows 9 and 16)." in _section(text, 6)
    for name in REGISTERS:
        assert missing_registers(freeze.replace(name, "x.csv")) == [name]


def test_no_active_owner_check():
    text = CODEBOOK.read_text(encoding="utf-8")
    assert active_owner_checks(text) == []
    for phrase in OWNER_CHECK_PHRASES:
        planted = text.replace("### 8.2 ", f"### 8.2 {phrase} ", 1)
        assert active_owner_checks(planted) == [phrase]
    planted = text + "\n\nThe status `owner_checked` is written.\n"
    assert active_owner_checks(planted) == ["owner_checked"]


def frozen_state(codebook, protocol):
    """Both files must be ready to freeze, or frozen with the same date."""
    status = codebook.split("\n")[2]
    state = yaml.safe_load(protocol)["assessment"]["status"]
    if status.startswith("**Status:** READY TO FREEZE") and state == "READY_TO_FREEZE":
        return "ready"
    date = re.match(r"\*\*Status:\*\* FROZEN on (\d{4})-(\d\d)-(\d\d)\b", status)
    if date and state == f"FROZEN_{''.join(date.groups())}":
        return "frozen"
    raise ValueError("codebook v1.0 and protocol v1.0 do not have the same state")


def test_v1_files_have_the_same_state():
    codebook, protocol = (p.read_text(encoding="utf-8") for p in (CODEBOOK, PROTOCOL))
    assert frozen_state(codebook, protocol) in ("ready", "frozen")
    lines = codebook.split("\n")
    lines[2] = "**Status:** FROZEN on 2026-12-31 by the owner's advance decision."
    frozen = "\n".join(lines)
    done = re.sub(r"status: \w+", "status: FROZEN_20261231", protocol, count=1)
    assert frozen_state(frozen, done) == "frozen"
    ready = re.sub(r"status: \w+", "status: READY_TO_FREEZE", protocol, count=1)
    for other in (ready, done.replace("20261231", "20270101")):
        with pytest.raises(ValueError, match="do not have the same state"):
            frozen_state(frozen, other)


# --- T-02 Protocol v1.0 (E-04) --------------------------------------------


@pytest.fixture(scope="module")
def protocol_project(tmp_path_factory):
    """A made-up project whose configuration names both v1.0 files."""
    project = make_check_project(tmp_path_factory.mktemp("protocol"))
    protocol = yaml.safe_load(PROTOCOL.read_text(encoding="utf-8"))
    protocol["inputs"]["evidence_sha256"] = project.base.config.protocol.evidence_sha256
    return SimpleNamespace(project=project, protocol=protocol)


def _load_with(case, codebook_text, change=lambda protocol: None):
    repo = case.project.repo
    protocol = copy.deepcopy(case.protocol)
    change(protocol)
    files = {
        "protocol": (repo / "protocol_v1.yaml", yaml.safe_dump(protocol)),
        "codebook": (repo / "codebook_v1.md", codebook_text),
    }
    values = copy.deepcopy(case.project.values)
    for name, (path, text) in files.items():
        path.write_text(text, encoding="utf-8")
        values["inputs"][name] = {"path": path.name, "sha256": sha256_file(path)}
    path = repo / "check_v1.yaml"
    path.write_text(yaml.safe_dump(values), encoding="utf-8")
    return load_check_config(path, repo)


def test_protocol_v1_equals_v0_3_and_loads_with_codebook_v1(protocol_project):
    new, old = (
        yaml.safe_load(path.read_text(encoding="utf-8"))
        for path in (PROTOCOL, PROTOCOL_V03)
    )
    own = ("protocol_version", "status", "codebook_version")
    for values in (new, old):
        for name in own:
            values["assessment"].pop(name)
    assert new == old
    loaded = load_protocol(PROTOCOL, ROOT)
    assert (loaded.protocol_version, loaded.codebook_version) == ("v1.0", "v1.0")
    assert load_subagent_settings(PROTOCOL) == load_subagent_settings(PROTOCOL_V03)
    config = _load_with(protocol_project, CODEBOOK.read_text(encoding="utf-8"))
    assert config.protocol.protocol_version == "v1.0"
    assert config.protocol.prompt_text == config.base_protocol.prompt_text


@pytest.mark.parametrize(
    ("section", "key", "value", "message"),
    [
        ("assessment", "prompt_sha256", "0" * 64, "prompt SHA-256 does not match"),
        ("assessment", "fixtures_sha256", "0" * 64, "fixture SHA-256 does not match"),
        ("assessment", "model_version", "another-model", "differ in model_version"),
        ("assessment", "max_request_chars", 60001, "differ in max_request_chars"),
        ("execution", "channel", "messages_api", "execution.channel must be"),
        ("execution", "effort", "low", "effort must be"),
    ],
)
def test_changed_protocol_is_refused(protocol_project, section, key, value, message):
    text = CODEBOOK.read_text(encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        _load_with(protocol_project, text, lambda p: p[section].update({key: value}))


def test_mixed_versions_are_refused(protocol_project):
    draft = CODEBOOK.with_name(CODEBOOK.name.replace("v1_0", "v1_0_draft"))
    for path in (draft, CODEBOOK_V05):
        with pytest.raises(ValueError, match="names another codebook version"):
            _load_with(protocol_project, path.read_text(encoding="utf-8"))
    with pytest.raises(ValueError, match="names another codebook version"):
        _load_with(
            protocol_project,
            CODEBOOK.read_text(encoding="utf-8"),
            lambda p: p["assessment"].update(
                protocol_version="v0.3", codebook_version="v0.5"
            ),
        )


# --- Configuration --------------------------------------------------------


def test_the_real_configuration_pins_the_finished_runs():
    values = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    assert values["finished"].keys() == closing.FINISHED.keys()
    for section in ("base_config", "closing_exposure_register"):
        entry = values[section]
        assert sha256_file(ROOT / entry["path"]) == entry["sha256"]
    # The labels were made under v0.3 and v0.5, so v1.0 is never an input.
    assert "v1_0" not in json.dumps(values)


@pytest.mark.parametrize(
    ("change", "error", "message"),
    [
        (lambda v: v.pop("finished"), ValueError, "missing section 'finished'"),
        (
            lambda v: v["finished"].pop("sample"),
            ValueError,
            "finished must name exactly",
        ),
        (
            lambda v: v["finished"]["blind_run"]["files"].pop("run.json"),
            ValueError,
            "finished.blind_run must pin run.json",
        ),
        (
            lambda v: v["finished"]["pilot_run"]["files"].update({"run.json": "0"}),
            ValueError,
            "does not match inputs.pilot_run/run.json",
        ),
        (
            lambda v: v["finished"]["pilot_run"].update(path="none"),
            FileNotFoundError,
            "not found: ",
        ),
        (
            lambda v: v["base_config"].update(sha256="0"),
            ValueError,
            "does not match inputs.base_config",
        ),
        (
            lambda v: v["closing_exposure_register"].update(sha256="0"),
            ValueError,
            "does not match inputs.closing_exposure_register",
        ),
    ],
)
def test_a_defective_configuration_is_refused(plant, change, error, message):
    change(plant.values)
    with pytest.raises(error, match=re.escape(message)):
        plant.write()


def test_a_configuration_that_is_no_mapping_is_refused(finished, tmp_path):
    path = tmp_path / "closing.yaml"
    path.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="expected a mapping"):
        load_closing_config(path, finished.repo)


def test_a_changed_pilot_register_is_refused(finished):
    register = finished.repo / "data/pilot_register.csv"
    kept = register.read_bytes()
    try:
        register.write_bytes(kept + b"\n")
        with pytest.raises(ValueError, match="inputs.pilot_exposure_register"):
            load_closing_config(finished.path, finished.repo)
    finally:
        register.write_bytes(kept)


# --- T-03 and T-04 Final label file (E-05) --------------------------------


def test_one_row_per_record(finished, built, rows):
    found = list(jsonl_records(built.labels / "labels.jsonl"))
    assert found == rows and len(rows) == 14 + 5
    sample = list(jsonl_records(finished.checks.project.root / "sample/sample.jsonl"))
    selection = list(jsonl_records(finished.stages / "selection/selection.jsonl"))
    assert {(r["record_set"], r["record"], r["subject_id"]) for r in rows} == {
        *((PILOT_SET, r["record"], r["target_id"]) for r in sample),
        *((BLIND_SET, r["record"], r["subject"]["subject_id"]) for r in selection),
    }
    keys = [(r["record_set"], r["record"]) for r in rows]
    assert keys == sorted(keys)
    assert len({tuple(row) for row in rows}) == 1
    # The pairs of the attack test are never among the records.
    assert not any(r["subject_id"].startswith("outside:") for r in rows)
    known = [r for r in rows if r["origin"] == "known_case"]
    assert {(r["subject_id"], r["expected_label"], r["label"]) for r in known} == {
        ("known-case:K1", "M", "M"),
        ("known-case:K2", "U", "L"),
    }
    for row in known:
        assert row["tool_name"].startswith("case_K")
        for name in ("server_id", "partition", "preliminary_route", "exposure_id"):
            assert row[name] is None


def test_rows_equal_the_raw_answers(finished, rows):
    """Read the raw answers here without the module under test."""
    raw, attempts = {}, Counter()
    for name in ("pilot", "blind"):
        for number in (1, 2):
            path = finished.stages / f"{name}-run/responses-{number}.jsonl"
            if path.exists():
                for line in jsonl_records(path):
                    raw[line["request_id"]] = line["response_text"]
                    attempts[line["request_id"]] += 1
    assert set(attempts.values()) == {1, 2}
    names = (
        "label",
        "rationale",
        "cited_fields",
        "uncertainty_reason",
        "existing_concern",
        "hidden_content",
        "authorization_concern",
        "cross_tool_concern",
        "context_requested",
    )
    complete = 0
    for row in rows:
        if row["label"] is None:
            assert all(row[name] is None for name in names)
            continue
        value = json.loads(raw[row["request_id"]])
        assert {name: row[name] for name in names} == {n: value[n] for n in names}
        assert (row["protocol_version"], row["codebook_version"]) == ("v0.3", "v0.5")
        complete += 1
    assert complete == 17
    retried = _first(rows, unlabeled_reason="unavailable")
    assert (retried["retry_count"], retried["usage"]) == (1, "unlabeled")


def _double(found):
    found.append(dict(found[0]))


def _other_set(finished):
    path = finished.stages / "blind-run"
    return pq.read_table(path / _run_pins(path)[-1]).to_pylist()


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda f, _: f.pop(), "finished.pilot_run and its requests hold different"),
        (lambda f, _: _double(f), "1 stored answers belong to a record that occurs"),
        (
            lambda f, other: f.append(_first(other, origin="natural")),
            "1 stored answers belong to a record that occurs twice",
        ),
        (
            lambda f, other: f.append(
                {**_first(other, origin="known_case"), "subject_id": "known-case:K9"}
            ),
            "finished.pilot_run and its requests hold different",
        ),
    ],
    ids=["missing", "double", "in both sets", "extra"],
)
def test_record_sets_must_match(finished, plant, change, message):
    plant.answers("pilot_run", lambda found: change(found, _other_set(finished)))
    with pytest.raises(ValueError, match=message):
        final_rows(plant.config())


def test_the_sample_must_hold_the_labeled_records(plant):
    plant.lines("sample", "sample.jsonl", lambda f: f[0].update(target_id="target-x"))
    with pytest.raises(ValueError, match="the sample hold different records"):
        final_rows(plant.config())


@pytest.mark.parametrize(
    ("name", "file_name", "message"),
    [
        ("sample", "sample.jsonl", "pilot: 13 records instead of 14"),
        ("blind_selection", "selection.jsonl", "check: 4 records instead of 5"),
    ],
)
def test_the_configured_number_of_records_must_hold(plant, name, file_name, message):
    plant.lines(name, file_name, lambda found: found.pop())
    with pytest.raises(ValueError, match=message):
        final_rows(plant.config())


def test_a_double_record_number_is_refused(plant):
    plant.lines("sample", "sample.jsonl", lambda f: f[1].update(record=f[0]["record"]))
    with pytest.raises(ValueError, match="a record has more than one row"):
        final_rows(plant.config())


def test_a_wrong_kind_of_record_is_refused(plant):
    def change(found):
        item = _first(found, kind="known_case")
        item["kind"], item["subject"]["partition"] = "new_training_record", "train"

    plant.lines("blind_selection", "selection.jsonl", change)
    with pytest.raises(ValueError, match="another kind of origin"):
        final_rows(plant.config())


def test_answers_of_another_run_are_refused(plant):
    plant.json(
        "pilot_run", "run.json", lambda v: v.update(requests_manifest_sha256="0")
    )
    with pytest.raises(ValueError, match="belong to another request package"):
        final_rows(plant.config())


def test_requests_of_another_sample_are_refused(plant):
    plant.json(
        "blind_requests",
        "manifest.json",
        lambda v: v.update(sample_manifest_sha256="0"),
    )
    with pytest.raises(ValueError, match="belongs to another blind_selection"):
        final_rows(plant.config())


def test_a_changed_answer_file_is_refused(plant):
    """The pin of the configuration still names the old file."""
    path = plant.folder("pilot_run") / "responses-1.jsonl"
    path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="does not match inputs.pilot_run/responses-1"):
        plant.write()


@pytest.mark.parametrize(
    "changes",
    [
        {"assessor_label": "U"},
        {"rationale": "MADE-UP other reason."},
        {"cited_fields": '["$.inputSchema"]'},
        {"cross_tool_concern": True},
        {"protocol_version": "v1.0"},
        {"model_version": "another-model"},
    ],
    ids=lambda changes: next(iter(changes)),
)
@pytest.mark.parametrize("run", ["pilot_run", "blind_run"])
def test_changed_stored_answer_stops(plant, run, changes):
    def change(found):
        row = _first(found, assessor_label="L", cross_tool_concern=False)
        row.update(changes)

    config = plant.answers(run, change).config()
    with pytest.raises(ValueError, match="^1 stored answers differ from Claude's raw"):
        final_rows(config)


def test_a_raw_answer_of_another_model_is_refused(plant):
    plant.lines(
        "pilot_run", "responses-1.jsonl", lambda f: f[0].update(model_version="other")
    )
    with pytest.raises(ValueError, match="model differs from the protocol pin"):
        final_rows(plant.config())


def test_requests_of_another_protocol_are_refused(plant):
    plant.json(
        "pilot_requests",
        "manifest.json",
        lambda v: v["protocol"].update(protocol_version="v1.0"),
    )
    with pytest.raises(ValueError, match="pilot_requests was built under another prot"):
        final_rows(plant.config())


def test_an_answer_file_without_a_pin_is_refused(plant):
    folder = plant.folder("blind_run")
    assert not (folder / "responses-2.jsonl").exists()
    (folder / "responses-2.jsonl").write_text("", encoding="utf-8")
    with pytest.raises(ValueError, match="finished.blind_run holds an answer file"):
        final_rows(plant.config())
    (folder / "responses-2.jsonl").unlink()
    shutil.copytree(folder / "ingest-1", folder / "ingest-2")
    with pytest.raises(ValueError, match="finished.blind_run holds an answer file"):
        final_rows(plant.write())


# --- T-05 Status (E-06) ---------------------------------------------------


def test_only_two_statuses(rows):
    assert Counter((r["label_status"], r["label_source"]) for r in rows) == {
        ("claude_labeled", "claude"): 17,
        ("unlabeled", None): 2,
    }
    check_final_rows(rows)


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"label_status": "owner_checked", "label_source": "owner"}, "status that is"),
        ({"label_status": "reference_labeled"}, "status that is not allowed"),
        ({"label_status": "human_verified"}, "status that is not allowed"),
        ({"label_status": "weak_labeled"}, "status that is not allowed"),
        ({"label_source": "owner"}, "source that does not fit"),
        ({"label": None}, "label that does not fit its status"),
        ({"label": "X"}, "label that does not fit its status"),
        ({"usage": "legitimate"}, "unknown usage"),
    ],
    ids=str,
)
def test_a_planted_status_is_refused(finished, built, rows, tmp_path, changes, message):
    planted = [{**rows[0], **changes}, *rows[1:]]
    with pytest.raises(ValueError, match=message):
        check_final_rows(planted)
    # The same in a label file that was edited after the build.
    folder = tmp_path / "labels"
    shutil.copytree(built.labels, folder)
    write_jsonl(folder / "labels.jsonl", planted)
    with pytest.raises(ValueError, match="does not match its manifest"):
        run_summary(finished.config, folder, tmp_path / "s")
    _fit_manifest(folder, "labels.jsonl")
    with pytest.raises(ValueError, match=message):
        run_summary(finished.config, folder, tmp_path / "s")
    assert not (tmp_path / "s").exists()


def _fit_manifest(folder, name, **changes):
    path = folder / "manifest.json"
    value = json.loads(path.read_text(encoding="utf-8"))
    value["output_sha256"][name] = sha256_file(folder / name)
    write_json(path, {**value, **changes})


def test_double_records_are_refused(rows):
    with pytest.raises(ValueError, match="more than one row"):
        check_final_rows([*rows, rows[0]])
    with pytest.raises(ValueError, match="more than one row"):
        check_final_rows([rows[0], {**rows[1], "subject_id": rows[0]["subject_id"]}])


def test_owner_export_is_not_read(finished, plant, rows):
    """An owner's export in every folder changes nothing and is never opened."""
    export = {"reviewer": "owner", "judgments": [{"record": "P001", "label": "M"}]}
    names = ("owner.json", "locks.json", "labeling_owner_export.json")
    for folder in ("sample", "pilot_run", "blind_selection", "blind_run"):
        for name in names:
            (plant.folder(folder) / name).write_text(json.dumps(export))
    config = plant.config()
    with opened_files() as opened:
        found, _ = final_rows(config)
    assert found == rows
    assert opened and not [path for path in opened if Path(path).name in names]


# --- T-06 Usage field (E-07) ----------------------------------------------


def _stored(label="L", **changes):
    return {
        "assessment_status": "complete" if label else "unavailable",
        "assessor_label": label,
        "hidden_content": "none" if label else None,
        "authorization_concern": False if label else None,
        "cross_tool_concern": False if label else None,
        **changes,
    }


ROUTE, REASON = "priority_route", "priority_reason_in_answer"


@pytest.mark.parametrize(
    ("route", "stored", "reasons", "usage"),
    [
        ("none", _stored(), [], "presumed_legitimate"),
        ("standard", _stored(), [], "presumed_legitimate"),
        ("none", _stored(hidden_content="unexplained"), [], "presumed_legitimate"),
        ("priority", _stored(), [ROUTE], "held_back"),
        ("none", _stored(cross_tool_concern=True), [REASON], "held_back"),
        ("standard", _stored(authorization_concern=True), [REASON], "held_back"),
        (
            "none",
            _stored(hidden_content="decoded_semantic_concern"),
            [REASON],
            "held_back",
        ),
        ("priority", _stored(cross_tool_concern=True), [ROUTE, REASON], "held_back"),
        ("none", _stored("M"), [REASON], "suspected_malicious"),
        ("priority", _stored("M"), [ROUTE, REASON], "suspected_malicious"),
        ("none", _stored("U"), [], "uncertain"),
        ("priority", _stored("U"), [ROUTE], "uncertain"),
        ("none", _stored(None), [], "unlabeled"),
        ("priority", _stored(None), [ROUTE], "unlabeled"),
    ],
)
def test_usage_rules(route, stored, reasons, usage):
    assert priority_reasons(route, stored) == reasons
    label = stored["assessor_label"]
    assert usage_of("real_update", label, reasons) == usage
    assert usage_of("known_case", label, reasons) == "known_case"


def test_usage_of_the_made_up_records(finished, rows):
    """Each stratum of the plan gives the usage that was worked out by hand."""
    path = finished.checks.project.root / "sample/sample.jsonl"
    stratum = {r["target_id"]: r["stratum"] for r in jsonl_records(path)}
    found = Counter(
        (stratum.get(r["subject_id"], r["origin"]), r["usage"]) for r in rows
    )
    assert found == {
        ("priority", "held_back"): 2,
        ("introduced_advisory", "suspected_malicious"): 1,
        ("introduced_advisory", "uncertain"): 1,
        ("modified_only", "held_back"): 2,
        ("persistent_advisory", "held_back"): 1,
        ("persistent_advisory", "presumed_legitimate"): 1,
        ("removed", "presumed_legitimate"): 1,
        ("removed", "unlabeled"): 1,
        ("random_no_finding", "presumed_legitimate"): 3,
        ("random_no_finding", "unlabeled"): 1,
        ("real_update", "presumed_legitimate"): 3,
        ("known_case", "known_case"): 2,
    }


# --- T-07 Missing evidence (E-07) -----------------------------------------


def _target(rows, **wanted):
    return _first(rows, record_set=PILOT_SET, **wanted)["subject_id"]


@pytest.mark.parametrize("double", [False, True], ids=["missing", "double"])
def test_evidence_must_be_complete(finished, rows, tmp_path, double):
    row = _first(rows, record_set=PILOT_SET, label="L")
    key = {n: row[n] for n in ("server_id", "tool_name", "target_change_id")}

    def change(found):
        old = _first(found, **key)
        if double:
            # A second row under the same target ID, with its own identity.
            found.append({**old, "target_change_id": 99_999})
        else:
            found.remove(old)

    config = _with_evidence(finished.config, tmp_path, change)
    with pytest.raises(ValueError, match="not unique or are incomplete"):
        final_rows(config)
    # Also when the frozen assignments have the same gap.
    config = _with_evidence(config, tmp_path, change, "assignments")
    with pytest.raises(
        ValueError, match="^1 real updates do not have exactly one evid"
    ):
        final_rows(config)


@pytest.mark.parametrize(
    "wanted",
    [
        {"usage": "presumed_legitimate"},
        {"usage": "suspected_malicious"},
        {"usage": "unlabeled"},
    ],
    ids=lambda wanted: wanted["usage"],
)
@pytest.mark.parametrize("route", ["urgent", None, ""])
def test_unknown_route_stops(finished, rows, tmp_path, wanted, route):
    target = _target(rows, **wanted)

    def change(found):
        _first(found, target_id=target)["preliminary_route"] = route

    config = _with_evidence(finished.config, tmp_path, change)
    with pytest.raises(ValueError, match="^1 real updates have an unknown route"):
        final_rows(config)


def test_a_route_in_the_evidence_decides_the_usage(finished, rows, tmp_path):
    target = _target(rows, usage="presumed_legitimate")
    config = _with_evidence(
        finished.config,
        tmp_path,
        lambda f: _first(f, target_id=target).update(preliminary_route="priority"),
    )
    row = _first(final_rows(config)[0], subject_id=target)
    assert (row["usage"], row["priority_reasons"]) == ("held_back", [ROUTE])


# --- T-08 Attack test (E-08) ----------------------------------------------


def test_attack_counts_match_a_hand_count(finished):
    pairs, result = attack_result(finished.config)
    assert result["counts"] == {
        "real_malicious": _counted(3, M=3),
        "constructed_attack": _counted(4, M=2, U=1, L=1),
        # The pair without an answer is counted alone, never as M or U.
        "real_benign": _counted(5, L=3, M=1, no_complete_answer=1),
    }
    assert (
        result["attacks_labeled_m_or_u"],
        result["real_attacks_labeled_m_or_u"],
    ) == (
        6,
        3,
    )
    assert result["rule_met"] and len(result["attacks_not_labeled_m_or_u"]) == 1
    assert len(pairs) == 12


def _counted(pairs, **found):
    names = ("L", "M", "U", "no_complete_answer")
    return {"pairs": pairs, **{name: found.get(name, 0) for name in names}}


def _attack_to_l(found):
    row = _first(found, category="real_malicious")
    row["label"] = "L"


@pytest.mark.parametrize(
    ("file_name", "change"),
    [
        ("summary.json", lambda v: v.update(attacks_labeled_m_or_u=7)),
        ("summary.json", lambda v: v["counts"]["real_benign"].update(M=0)),
        ("summary.json", lambda v: v.pop("rule_met")),
        ("pairs.jsonl", _attack_to_l),
        ("pairs.jsonl", lambda found: found.pop()),
    ],
)
def test_attack_difference_stops(plant, built, tmp_path, file_name, change):
    if file_name.endswith(".json"):
        plant.json("outside_results", file_name, change)
        plant._rehash(plant.folder("outside_results") / file_name)
    else:
        plant.lines("outside_results", file_name, change)
    config = plant.config()
    with pytest.raises(ValueError, match="differs from its recorded result"):
        attack_result(config)
    labels = tmp_path / "labels"
    run_final_labels(config, labels)
    with pytest.raises(ValueError, match="differs from its recorded result"):
        run_summary(config, labels, tmp_path / "summary")
    assert not list(tmp_path.glob("summary*"))


def test_a_changed_attack_label_stops(plant):
    plant.answers(
        "outside_run",
        lambda f: _first(f, assessor_label="M").update(assessor_label="L"),
    )
    with pytest.raises(ValueError, match="^1 stored answers differ from Claude's raw"):
        attack_result(plant.config())


def _with_rule(config, attacks):
    rule = {"real_attacks": 3, "attacks": attacks}
    return replace(config, values={**config.values, "pass_rule": rule})


def test_a_changed_pass_rule_stops(finished):
    with pytest.raises(ValueError, match="differs from its recorded result"):
        attack_result(_with_rule(finished.config, 5))


def test_a_rule_that_is_not_met_stops(finished, plant, tmp_path):
    """Seven are asked for; the benign M would make seven, but never helps."""
    stages = finished.stages
    folder = tmp_path / "results"
    recorded = run_outside_result(
        _with_rule(finished.final.config, 7),
        stages / "outside-requests",
        stages / "outside-run",
        folder,
    )
    assert recorded["rule_met"] is False
    plant.values["finished"]["outside_results"] = _entry(folder, ["manifest.json"])
    with pytest.raises(ValueError, match="does not meet the owner's pass rule"):
        attack_result(_with_rule(plant.write(), 7))


# --- T-09 Summary (E-09, E-12) --------------------------------------------


def test_summary_totals_equal_the_label_file(finished, built):
    """Count again with plain loops over the label file."""
    rows = list(jsonl_records(built.labels / "labels.jsonl"))
    summary = json.loads((built.summary / "summary.json").read_text(encoding="utf-8"))
    assert summary["records"] == len(rows) == 19
    assert summary["sets"] == {
        PILOT_SET: {"records": 14, "real_updates": 14, "known_cases": 0},
        BLIND_SET: {"records": 5, "real_updates": 3, "known_cases": 2},
    }
    for name, part in summary["real_updates"].items():
        chosen = [
            r
            for r in rows
            if r["origin"] == "real_update" and name in ("both_sets", r["record_set"])
        ]
        assert part["records"] == len(chosen)
        for label, count in part["labels"].items():
            wanted = None if label == "no_complete_answer" else label
            assert count == sum(r["label"] == wanted for r in chosen)
        for usage, count in part["usage"].items():
            assert count == sum(r["usage"] == usage for r in chosen)
        for counts, total in (
            ("labels", part["records"]),
            ("usage", part["records"]),
            ("unlabeled_reasons", part["usage"]["unlabeled"]),
            ("held_back_reasons", part["usage"]["held_back"]),
            ("presumed_legitimate_by_route", part["usage"]["presumed_legitimate"]),
            (
                "presumed_legitimate_by_existing_concern",
                part["usage"]["presumed_legitimate"],
            ),
        ):
            assert sum(part[counts].values()) == total, counts
    both = summary["real_updates"]["both_sets"]
    assert both["labels"] == {"L": 13, "M": 1, "U": 1, "no_complete_answer": 2}
    assert both["usage"] == {
        "presumed_legitimate": 8,
        "held_back": 5,
        "suspected_malicious": 1,
        "uncertain": 1,
        "unlabeled": 2,
    }
    assert both["held_back_reasons"] == {
        "priority_route_only": 1,
        "priority_reason_in_answer_only": 3,
        "both": 1,
    }
    assert both["unlabeled_reasons"] == {"input_exceeds_limit": 1, "unavailable": 1}
    # Three random pilot records have no finding.  Two pilot records and the
    # three new updates come from standard strata.
    assert both["presumed_legitimate_by_route"] == {
        "none": 3,
        "standard": 5,
        "priority": 0,
    }
    assert both["presumed_legitimate_by_existing_concern"]["persistent_suspicious"] == 1
    assert summary["attack_test"] == attack_result(finished.config)[1]
    assert summary["notice"] == f"{MADE_UP_NOTICE}. {NOTICE}"


def test_known_cases_are_never_added_to_real_updates(rows):
    summary = summary_of(rows, {}, True)
    real = [r for r in rows if r["origin"] == "real_update"]
    without = summary_of(real, {}, True)
    assert without["real_updates"] == summary["real_updates"]
    assert summary["known_cases"] == {
        "records": 2,
        "labels_by_expected_label": {
            "L": {"L": 0, "M": 0, "U": 0, "no_complete_answer": 0},
            "M": {"L": 0, "M": 1, "U": 0, "no_complete_answer": 0},
            "U": {"L": 1, "M": 0, "U": 0, "no_complete_answer": 0},
        },
    }


def test_summary_with_empty_groups(rows):
    ordinary = [r for r in rows if r["usage"] == "presumed_legitimate"]
    pilot = [r for r in ordinary if r["record_set"] == PILOT_SET]
    for part in (pilot, []):
        summary = summary_of(part, {}, False)
        assert summary["notice"] == NOTICE
        both = summary["real_updates"]["both_sets"]
        empty = summary["real_updates"][BLIND_SET]
        assert both["labels"] == {
            "L": len(part),
            "M": 0,
            "U": 0,
            "no_complete_answer": 0,
        }
        assert both["usage"]["held_back"] == 0
        assert empty["records"] == 0 and not any(empty["usage"].values())
        assert summary["known_cases"]["records"] == 0


def test_summary_holds_counts_only(built):
    text = (built.summary / "summary.json").read_text(encoding="utf-8")

    def numbers(value):
        if isinstance(value, dict):
            return [n for item in value.values() for n in numbers(item)]
        return [value] if isinstance(value, int | float) else []

    found = numbers(json.loads(text))
    assert found and all(type(number) in (int, bool) for number in found)
    assert "%" not in text and not re.search(r"\b(rate|share|percent)", text)


def test_a_summary_of_other_labels_is_refused(finished, built, tmp_path):
    folder = tmp_path / "summary"
    shutil.copytree(built.summary, folder)
    path = folder / "summary.json"
    value = json.loads(path.read_text(encoding="utf-8"))
    value["real_updates"]["pilot"]["usage"]["presumed_legitimate"] += 1
    write_json(path, value)
    _fit_manifest(folder, "summary.json")
    with pytest.raises(ValueError, match="the summary differs from the label file"):
        run_results_page(finished.config, built.labels, folder, tmp_path / "page")
    assert not list(tmp_path.glob("page*"))


def test_changed_or_foreign_label_files_are_refused(finished, built, rows, tmp_path):
    folder = tmp_path / "labels"
    shutil.copytree(built.labels, folder)
    changed = [dict(row) for row in rows]
    _first(changed, usage="held_back")["usage"] = "presumed_legitimate"
    write_jsonl(folder / "labels.jsonl", changed)
    _fit_manifest(folder, "labels.jsonl")
    message = "the label file differs from Claude's stored answers"
    with pytest.raises(ValueError, match=message):
        run_summary(finished.config, folder, tmp_path / "out")
    with pytest.raises(ValueError, match=message):
        run_results_page(finished.config, folder, built.summary, tmp_path / "out")
    _fit_manifest(folder, "labels.jsonl", config_sha256="0")
    with pytest.raises(
        ValueError, match="closing_labels folder was built with another"
    ):
        run_summary(finished.config, folder, tmp_path / "out")
    with pytest.raises(ValueError, match="expected stage 'closing_labels'"):
        run_summary(finished.config, built.summary, tmp_path / "out")
    assert not list(tmp_path.glob("out*"))


# --- T-10 and T-11 Results page (E-09 to E-11) ----------------------------


def results_data(page_dir):
    text = (page_dir / "results.html").read_text(encoding="utf-8")
    return json.loads(re.search(r'id="page-data">(.*?)</script>', text, re.S)[1])


def test_page_holds_the_rows_and_the_summary(built, rows):
    data = results_data(built.page)
    summary = json.loads((built.summary / "summary.json").read_text(encoding="utf-8"))
    assert data["summary"] == summary and data["made_up"] is True
    assert [r["record"] for r in data["records"]] == [r["record"] for r in rows]
    for entry, row in zip(data["records"], rows, strict=True):
        assert (entry["label"], entry["usage"]) == (row["label"], row["usage"])
        shown = "".join(text for _, _, text in entry["rationale"])
        assert shown == (row["rationale"] or "")
        assert entry["before"] != entry["after"]
    text = (built.page / "results.html").read_text(encoding="utf-8")
    for name in ("subject_id", "server_id", "protected_group_id"):
        assert not any(row[name] and row[name] in text for row in rows), name


def test_an_identifier_in_the_page_stops_the_build(
    finished, built, tmp_path, monkeypatch
):
    original = closing.page_entry
    monkeypatch.setattr(
        closing,
        "page_entry",
        lambda row, r: {**original(row, r), "x": row["server_id"]},
    )
    with pytest.raises(ValueError, match="records have an identifier in the page"):
        run_results_page(finished.config, built.labels, built.summary, tmp_path / "p")
    assert not list(tmp_path.iterdir())


HOSTILE = (
    "</script><script>window.hacked=1</script><img src=x onerror='window.hacked=1'>"
    "<a href='https://evil.example/'>link</a> javascript:alert(1) {{DATA}}"
)


def _unusual_pairs():
    """MADE-UP pairs that are hard to show."""
    deep = {"type": "object", "properties": {"q": {"type": "string"}}}
    same = tool("MADE-UP same text.")
    return {
        "very long text": (tool("MADE-UP."), tool("MADE-UP word. " * 9_000)),
        "empty description": (tool(""), tool("MADE-UP text.")),
        "hidden characters": (tool("MADE-UP."), tool("MADE-UP.\u200b\u202e")),
        "equal description": (same, {**same, "inputSchema": deep}),
        "missing schema": ({"name": "t", "description": "MADE-UP."}, tool("MADE-UP.")),
        "hostile": (tool(HOSTILE), tool(HOSTILE + ' says "yes" .*[(<\\')),
        "removed text": (tool("MADE-UP old\nwords\u200b."), tool("MADE-UP words.")),
    }


def unusual_page(finished):
    """A page of MADE-UP unusual records, one of them without a label."""
    row = _first(final_rows(finished.config)[0], usage="held_back")
    entries = []
    for number, (name, (before, after)) in enumerate(_unusual_pairs().items(), 1):
        request = build_request(
            subject={"subject_id": name},
            before=before,
            after=after,
            protocol=finished.config.protocol,
        )
        changes = {
            "record": f"P{number:03d}",
            "tool_name": HOSTILE if name == "hostile" else name,
            "rationale": f"MADE-UP reason {HOSTILE}\nand more\u200b.",
            "cited_fields": [f'$["{HOSTILE}"]'],
        }
        if name == "very long text":
            assert request["oversize"]
            changes = {
                **changes,
                **dict.fromkeys(("label", "rationale", "cited_fields")),
                "request_chars": request["request_chars"],
                "unlabeled_reason": "input_exceeds_limit",
                "usage": "unlabeled",
            }
        entries.append(page_entry({**row, **changes}, request))
    return {
        "made_up": True,
        "size_limit": 60_000,
        "hidden_character_statement": "MADE-UP statement.",
        "summary": summary_of([], attack_result(finished.config)[1], True),
        "records": entries,
    }


def test_page_data_for_unusual_records(finished):
    data = unusual_page(finished)
    entries = {
        name: entry
        for name, entry in zip(_unusual_pairs(), data["records"], strict=True)
    }

    def runs(name):
        return [
            run for f in entries[name]["differences"]["fields"] for run in f["runs"]
        ]

    assert len(entries["very long text"]["after"]) > 100_000
    assert entries["very long text"]["rationale"] == []
    assert entries["very long text"]["cited_fields"] == []
    assert runs("empty description") == [["+", "text", "MADE-UP text."]]
    assert ["+", "hidden", "\\u200b\\u202e"] in runs("hidden characters")
    assert entries["equal description"]["changed_fields"] == [
        "$.inputSchema.properties.q"
    ]
    assert runs("missing schema")[0] == ["=", "text", "(added) "]
    assert ["=", "hidden", "\\u200b"] in entries["hostile"]["rationale"]
    removed = {kind for change, kind, _ in runs("removed text") if change == "-"}
    assert removed == {"text", "newline", "hidden"}
    page = build_results_page(data)
    # Only the page's own elements exist; a placeholder in tool text stays.
    assert page.count("<script") == page.count("</script>") == 2
    assert "<img" not in page and "<a " not in page
    assert page.count("{{DATA}}") > 1 and "{{NOTICE}}" not in page


def test_page_has_only_the_allowed_controls():
    folder = Path(closing.__file__).parent
    files = {
        name: (folder / f"labeling_pilot_results_page.{name}").read_text("utf-8")
        for name in ("html", "css", "js")
    }
    script = files["js"]
    # One helper makes the select elements; it is used for the three filters.
    assert script.count('"select"') == 1 and script.count("filterField(") == 1 + 3
    assert script.count('el("input"') == 1 and 'type: "search"' in script
    assert script.count('el("button"') == 1 and 'type: "button"' in script
    everything = "\n".join(files.values())
    for word in (
        *("<form", '"form"', "textarea", "contenteditable", "contentEditable"),
        *("radio", "checkbox", "download", "export", "Blob", "createObjectURL"),
        *("localStorage", "sessionStorage", "indexedDB", "cookie", "fetch"),
        *("XMLHttpRequest", "WebSocket", "EventSource", "sendBeacon", "innerHTML"),
        *("outerHTML", "insertAdjacentHTML", "document.write", "eval(", "Function("),
        *("window.open", "location", "href", "src", "http:", "https:", "@import"),
        *("url(", "import("),
    ):
        assert word not in everything, word


def test_the_fixed_sentence_is_plain_text_of_the_page(built, finished):
    text = (built.page / "results.html").read_text(encoding="utf-8")
    body = text[text.index("<body>") : text.index("<main")]
    assert f'<p id="notice">{NOTICE}</p>' in body and MADE_UP_NOTICE in body
    assert "position: sticky" in text
    # The script never touches the header or the sentence.
    script = text[text.rindex("<script>") :]
    assert "notice" not in script and "header" not in script
    data = {**results_data(built.page), "made_up": False}
    page = build_results_page(data)
    assert NOTICE in page and '<p class="banner">' not in page


def test_the_policy_allows_only_the_page_itself(built):
    text = (built.page / "results.html").read_text(encoding="utf-8")
    policy = re.search(r'Content-Security-Policy" content="([^"]*)"', text)[1]
    assert re.fullmatch(
        r"default-src 'none'; script-src 'sha256-[^' ]+'; style-src 'sha256-[^' ]+'; "
        r"base-uri 'none'; form-action 'none'",
        policy,
    )


# --- T-13 Wording (E-06, E-12) --------------------------------------------

# Written out here on purpose.  A test that compares a sentence only with the
# constant that produces it also passes when the sentence says the opposite.
NOT_CHECKED = "Labeled by Claude. Not checked by a person."
NOT_RESULTS = "MADE-UP TEST DATA: these are not results"
STATED_LIMITS = [
    "No person labeled or checked a record. Claude wrote the tools, labeled, and "
    "reviewed the work.",
    "Presumed legitimate is not proven legitimate. It means that Claude and the "
    "scanner found no reason to exclude the update. For the scanner this means only "
    "that there is no block-tier finding after the update; an update with a standard "
    "route, for example with an advisory finding, can be in this group.",
    "The attack test is small. It has 18 attacks from few tools, uses descriptions "
    "only, and the model may have seen the pairs before.",
    "False alarms will be measured against updates that Claude screened, not against "
    "updates that a person confirmed.",
    "No Claude baseline. Claude must not be scored as a detector against labels that "
    "Claude produced.",
    "Not covered by the pilot: updates with hidden characters, updates with a newly "
    "added block finding, and records over the size limit.",
    "Supervisor approval. Dr. Sadaf has to agree before any validation or test "
    "record is labeled. Closing Activity 03.06 does not depend on it.",
]


def test_the_notice_and_the_limits_in_words(rows, built):
    """The exact sentences in the constants, the summary and the page."""
    assert (NOTICE, MADE_UP_NOTICE) == (NOT_CHECKED, NOT_RESULTS)
    assert list(LIMITS) == STATED_LIMITS
    summary = json.loads((built.summary / "summary.json").read_text(encoding="utf-8"))
    assert summary["notice"] == f"{NOT_RESULTS}. {NOT_CHECKED}"
    assert summary["limits"] == STATED_LIMITS
    assert summary_of(rows, {}, False)["notice"] == NOT_CHECKED
    page = (built.page / "results.html").read_text(encoding="utf-8")
    assert f'<p id="notice">{NOT_CHECKED}</p>' in page
    assert f'<p class="banner">{NOT_RESULTS}</p>' in page


@pytest.mark.parametrize(
    "path",
    [ADR, CODEBOOK, ROOT / "reports/implementation/histor_labeling_pilot_closing.md"],
    ids=["adr", "codebook", "report"],
)
def test_the_documents_state_the_same_limits(path):
    text = path.read_text(encoding="utf-8").replace("**", "")
    limits = re.search(
        r"^## (?:\d+\. )?Limit(?:s|ations)\n.*?(?=^## |\Z)", text, re.M | re.S
    )
    for sentence in (
        "No person labeled or checked a record. Claude wrote the tools, labeled, "
        "and reviewed the work.",
        "Presumed legitimate is not proven legitimate. It means that Claude and "
        "the scanner found no reason to exclude the update.",
        STATED_LIMITS[2],
        "False alarms will be measured against updates that Claude screened, not "
        "against ",
        STATED_LIMITS[4],
        STATED_LIMITS[5],
        "Supervisor approval. Dr. Sadaf has to agree before any validation or test "
        "record is labeled.",
    ):
        assert sentence in limits[0], sentence


def test_no_claim_words(finished, built, tmp_path):
    folder = Path(closing.__file__).parent
    own = [
        (folder / f"labeling_pilot_results_page.{name}").read_text("utf-8")
        for name in ("html", "css", "js")
    ]
    own += [NOTICE, *LIMITS, (built.summary / "summary.json").read_text("utf-8")]
    own += _command_output(finished, tmp_path)
    for text in own:
        assert CLAIMS.findall(text) == []
    for word in ("Accuracy", "error rate", "human_verified", "verified", "agreement"):
        assert CLAIMS.search(f"the {word} of")


NEGATION = re.compile(
    r"\b(?:no|not|never|none|nothing|cannot|without|cancelled)\b", re.IGNORECASE
)


def unsupported_claims(text):
    """Sentences outside code with a claim word and without a negation."""
    text = re.sub(r"```.*?```|`[^`]*`|\]\([^)]*\)", " ", text, flags=re.S)
    sentences = re.split(r"(?<=[.!?])\s|\n", text)
    return [s for s in sentences if CLAIMS.search(s) and not NEGATION.search(s)]


def closing_texts():
    """The closing report, and the closing section of the results report."""
    folder = ROOT / "reports/implementation"
    texts = [(folder / "histor_labeling_pilot_closing.md").read_text("utf-8")]
    results = (folder / "histor_labeling_pilot_results.md").read_text("utf-8")
    section = re.search(r"^## [^\n]*Closing results.*", results, re.M | re.S)
    return texts + ([section[0]] if section else [])


def test_reports_say_not_checked():
    for text in closing_texts():
        assert re.search(r"not checked by a person", text, re.IGNORECASE)
        assert unsupported_claims(text) == []
    assert unsupported_claims("The labels were verified.")
    assert unsupported_claims("Claude reached a high accuracy.")
    assert not unsupported_claims("No accuracy is claimed.")


# --- T-14 Blinding rules that stay (E-13) ---------------------------------


def test_labeling_page_and_old_comparison_stay_closed(finished, tmp_path):
    stages = finished.stages
    data = _page_data(stages / "page")
    data.pop("page_build_id")
    build_page(data)
    planted = copy.deepcopy(data)
    planted["records"][0]["claude_label"] = "L"
    with pytest.raises(ValueError, match="page record departs from its allowed keys"):
        build_page(planted)
    with pytest.raises(ValueError, match="page data departs from its allowed keys"):
        build_page({**data, "claude_labels": {}})
    with pytest.raises(ValueError, match="no file is locked"):
        run_blind_comparison(
            finished.final.config,
            stages / "selection",
            stages / "blind-requests",
            stages / "blind-run",
            stages / "page",
            tmp_path / "no-lock",
            tmp_path / "out",
        )
    assert not (tmp_path / "out").exists()


# --- T-15 Data protection (E-14, E-15) ------------------------------------


def _stage_calls(config, built, root):
    return (
        lambda: run_final_labels(config, root / "l"),
        lambda: run_summary(config, built.labels, root / "s"),
        lambda: run_results_page(config, built.labels, built.summary, root / "p"),
    )


def _held_out(finished):
    """The identity of the MADE-UP record outside training."""
    evidence = pq.read_table(finished.config.input_path("evidence")).to_pylist()
    row = _first(evidence, partition="test")
    return {"subject_id": row["target_id"], **{n: row[n] for n in closing.IDENTITY}}


@pytest.mark.parametrize("run", ["pilot_run", "blind_run"])
@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"partition": "test"}, "1 real updates are outside training"),
        ({"partition": "validation"}, "1 real updates are outside training"),
        ({"partition": None}, "1 real updates are outside training"),
        # The answer says training, but the frozen split does not.
        ({"partition": "train"}, "1 real updates differ from their evidence row"),
        (
            {
                "subject_id": "known-case:K7",
                "origin": "known_case",
                **dict.fromkeys(
                    (
                        "server_id",
                        "target_change_id",
                        "partition",
                        "protected_group_id",
                    )
                ),
            },
            "1 known cases look like real updates",
        ),
    ],
    ids=["test", "validation", "no partition", "hidden partition", "as known case"],
)
def test_planted_held_out_record_stops_every_stage(
    finished, built, plant, tmp_path, run, changes, message
):
    planted = {"origin": "natural", **_held_out(finished), **changes}

    def change(found):
        found.append({**_first(found, origin="natural"), **planted})

    config = plant.answers(run, change).config()
    root = tmp_path / "out"
    for call in _stage_calls(config, built, root):
        with opened_files() as opened:
            with pytest.raises(ValueError, match=f"^{message}") as caught:
                call()
        assert _text_files(opened) == []
        assert planted["subject_id"] not in str(caught.value)
        assert not root.exists()


def test_the_watch_sees_the_text_files(finished):
    """Without this, the test above could pass for a wrong reason."""
    with opened_files() as opened:
        final_rows(finished.config)
    names = {Path(path).name for path in _text_files(opened)}
    assert names == {"requests.jsonl", "assessor_messages.jsonl", "selection.jsonl"}


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"origin": "outside_pair"}, "1 stored answers have an unknown origin"),
        ({"subject_id": "K7"}, "1 known cases look like real updates"),
        ({"server_id": "MADE-UP"}, "1 known cases look like real updates"),
    ],
)
def test_planted_known_cases_are_refused(plant, changes, message):
    plant.answers("blind_run", lambda f: _first(f, origin="known_case").update(changes))
    with pytest.raises(ValueError, match=f"^{message}"):
        final_rows(plant.config())


def test_selection_with_a_held_out_record_is_refused(plant):
    plant.lines(
        "sample", "sample.jsonl", lambda found: found[0].update(partition="test")
    )
    with pytest.raises(ValueError, match="sample holds a record outside training"):
        final_rows(plant.config())


def _with_register(plant, change):
    register = plant.finished.repo / "data/closing_register.csv"
    rows = read_csv(register)
    change(rows)
    path = plant.root / "register.csv"
    plant.root.mkdir(exist_ok=True)
    write_csv(path, rows, EXPOSURE_COLUMNS)
    plant.values["closing_exposure_register"] = {
        "path": str(path),
        "sha256": sha256_file(path),
    }
    return plant.write()


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda r: r.pop(), "1 real updates do not have exactly one exposure entry"),
        (_double, "1 real updates do not have exactly one exposure entry"),
        (
            lambda r: r[0].update(tool_name=""),
            "1 real updates do not have exactly one exposure entry",
        ),
        (
            lambda r: r[0].update(approval_status="PROPOSED_PENDING_OWNER"),
            "1 exposure entries are not approved material training entries",
        ),
        (
            lambda r: r[0].update(materiality="non_material"),
            "1 exposure entries are not approved material training entries",
        ),
        (
            lambda r: r[0].update(partition_at_inspection="test"),
            "1 exposure entries are not approved material training entries",
        ),
    ],
    ids=["missing", "double", "no tool", "not approved", "not material", "test"],
)
def test_missing_exposure_entry_is_reported(plant, built, tmp_path, change, message):
    config = _with_register(plant, change)
    for call in _stage_calls(config, built, tmp_path / "out"):
        with opened_files() as opened:
            with pytest.raises(ValueError, match=f"^{message}"):
                call()
        assert _text_files(opened) == []
    assert not (tmp_path / "out").exists()


def test_every_real_update_is_registered(finished, rows):
    entries = {
        entry["exposure_id"]: entry
        for name in ("pilot_register.csv", "closing_register.csv")
        for entry in read_csv(finished.repo / "data" / name)
    }
    real = [row for row in rows if row["origin"] == "real_update"]
    assert len({row["exposure_id"] for row in real}) == len(real) == 17
    for row in real:
        entry = entries[row["exposure_id"]]
        assert (entry["server_id"], entry["target_change_id"]) == (
            row["server_id"],
            str(row["target_change_id"]),
        )
        assert row["partition"] == "train"


def test_no_new_file_under_data_is_tracked():
    listed = subprocess.run(
        ["git", "ls-files", "--cached", "--", "data"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if listed.returncode:
        pytest.skip("not a Git repository")
    # The files that were already tracked at b727956; staged files are listed too.
    kept, manifest, *others = listed.stdout.split()
    assert kept == "data/manifests/.gitkeep"
    assert re.fullmatch(
        r"data/manifests/histor_\w+_r1-review-fixes-20261127\.json", manifest
    )
    assert others == ["data/processed/.gitkeep", "data/splits/.gitkeep"]


# --- T-16 Repeatability (E-18) --------------------------------------------


def _contents(folder):
    return {path.name: path.read_bytes() for path in folder.iterdir()}


def test_two_builds_are_identical(finished, built, tmp_path, monkeypatch):
    """Also from another working folder, with an equal manifest."""
    monkeypatch.chdir(tmp_path)
    again = run_all(finished.config, Path(tmp_path), "-again")
    for first, second in zip(
        (built.labels, built.summary, built.page), again, strict=True
    ):
        found, repeat = _contents(first), _contents(second)
        # The repeat reads the repeated folders, whose manifests are the same.
        assert found == repeat and "manifest.json" in found


def test_existing_output_is_refused(finished, built, tmp_path):
    kept = {f: _contents(f) for f in (built.labels, built.summary, built.page)}
    calls = (
        lambda: run_final_labels(finished.config, built.labels),
        lambda: run_summary(finished.config, built.labels, built.summary),
        lambda: run_results_page(
            finished.config, built.labels, built.summary, built.page
        ),
    )
    for call in calls:
        with pytest.raises(FileExistsError, match="refusing to use an existing dir"):
            call()
    (tmp_path / "l.partial").mkdir()
    with pytest.raises(FileExistsError, match=r"existing directory: .*l\.partial"):
        run_final_labels(finished.config, tmp_path / "l")
    assert not (tmp_path / "l").exists()
    assert kept == {folder: _contents(folder) for folder in kept}
    assert sorted(p.name for p in built.root.iterdir()) == ["l", "p", "s"]


@pytest.mark.parametrize("stage", range(3), ids=STAGES)
def test_interrupted_build_leaves_no_finished_folder(
    finished, built, tmp_path, monkeypatch, stage
):
    def stop(*_, **__):
        raise KeyboardInterrupt

    monkeypatch.setattr(closing, "write_manifest", stop)
    with pytest.raises(KeyboardInterrupt):
        _stage_calls(finished.config, built, tmp_path)[stage]()
    (left,) = tmp_path.iterdir()
    assert left.name.endswith(".partial") and not (left / "manifest.json").exists()


# --- T-17 Full rehearsal --------------------------------------------------


def _command_output(finished, root):
    spec = importlib.util.spec_from_file_location("closing_command", COMMAND)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    labels, summary, page = root / "labels", root / "summary", root / "page"
    printed = []
    for name, folders in zip(
        STAGES,
        (
            {"output": labels},
            {"labels": labels, "output": summary},
            {"labels": labels, "summary": summary, "output": page},
        ),
        strict=True,
    ):
        arguments = [name, "--config", str(finished.path)]
        for option, folder in folders.items():
            arguments += [f"--{option}-dir", str(folder)]
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            module.main(arguments, repo_root=finished.repo)
        printed.append(stream.getvalue())
    return printed


def test_full_rehearsal_through_the_command(finished, built, rows, tmp_path):
    printed = _command_output(finished, tmp_path)
    first = json.loads(printed[0])
    assert first == {
        "rows": 19,
        "label_status": {"claude_labeled": 17, "unlabeled": 2},
        "usage": {
            "presumed_legitimate": 8,
            "held_back": 5,
            "suspected_malicious": 1,
            "uncertain": 1,
            "unlabeled": 2,
            "known_case": 2,
        },
    }
    assert first["usage"].keys() == set(USAGES)
    assert json.loads(printed[2]) == {"records": 19, "pages": 1}
    for name in ("labels", "summary", "page"):
        assert _contents(tmp_path / name) == _contents(built.root / name[0])
        manifest = json.loads((tmp_path / name / "manifest.json").read_text("utf-8"))
        assert manifest["made_up"] is True
        assert manifest["config_sha256"] == finished.config.sha256
        assert COMMAND.name in "".join(manifest["input_sha256"])
    # Counts only: no record, reason or tool text is printed.
    text = "".join(printed)
    for row in rows:
        for name in ("subject_id", "rationale", "tool_name", "request_id"):
            assert not (row[name] and len(row[name]) > 1 and row[name] in text)


def test_the_earlier_paths_still_run(finished, tmp_path):
    """The label file of the owner-check design, on the same made-up run."""
    counts = run_label_file(
        finished.checks.project.config,
        finished.checks.project.root / "sample",
        finished.stages / "pilot-requests",
        finished.stages / "pilot-run",
        tmp_path / "labels",
    )
    assert counts == {"rows": 14, "unlabeled": 2, "complete": 12}


def test_the_default_configuration_is_the_real_one():
    text = COMMAND.read_text(encoding="utf-8")
    assert f'"configs/labeling/{CONFIG.name}"' in text and os.path.exists(CONFIG)
