"""Activity 03.07, Automated Data Screening (plan, T-01 to T-21).

Every record, answer and label that a test prints is MADE UP.  The tests of the
documents and of the configuration read the real files.
"""

import contextlib
import copy
import importlib.util
import io
import json
import re
import shutil
import subprocess
from collections import Counter
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
import yaml

from mcp_history_security.data.histor import data_screening as screening
from mcp_history_security.data.histor import labeling_pilot_subagent as subagent
from mcp_history_security.data.histor.data_screening import (
    ACTIVITY,
    SCREENING_COLUMNS,
    build_screening_page,
    collect_screening,
    compared_answers,
    export_screening,
    exposure_entries,
    isolation_breaks,
    joined_script,
    labeled_targets,
    load_screening_config,
    number_screening,
    open_screening,
    read_screening_sample,
    registered_exposure,
    remaining_updates,
    run_screening_fixtures,
    run_screening_labels,
    run_screening_pages,
    run_screening_requests,
    run_screening_sample,
    run_screening_summary,
    run_sizes,
    scanner_group,
    screening_limits,
    screening_pages,
    screening_rows,
    screening_summary,
    select_screening,
)
from mcp_history_security.data.histor.labeling_pilot_channel import ChannelSetupError
from mcp_history_security.data.histor.labeling_pilot_closing import (
    priority_reasons,
    usage_of,
)
from mcp_history_security.data.histor.labeling_pilot_sample import (
    ACTIVITY as PILOT_ACTIVITY,
)
from mcp_history_security.data.histor.labeling_pilot_sample import (
    EXPOSURE_COLUMNS,
    read_csv,
    write_csv,
    write_json,
    write_jsonl,
    write_manifest,
    write_request_package,
)
from mcp_history_security.data.histor.labeling_pilot_subagent import (
    IsolationError,
    ModelMismatchError,
    export_messages,
    fixture_package,
)
from mcp_history_security.data.histor.llm_assessment import build_request
from mcp_history_security.data.histor.sources import (
    definition_hash,
    jsonl_records,
    sha256_file,
)
from tests.pilot_support import (
    HELD_OUT_TEXT,
    ROOT,
    answer,
    evidence_row,
    label_folders,
    make_check_project,
    model_line,
    numbered,
    request_id_of,
    save_session,
    session_entries,
    session_start,
    tool,
    tool_call,
    tool_result,
    user_text,
)
from tests.unit.test_histor_labeling_pilot_closing import (
    CLAIMS,
    REGISTERS,
    _stored,
    _text_files,
    opened_files,
    unsupported_claims,
)

COMMAND = ROOT / "pipelines/histor_data_screening.py"
CONFIG = ROOT / "configs/labeling/histor_data_screening.yaml"
ADR = ROOT / "docs/decisions/011_training_screening_batch.md"
SPECIFICATION = ROOT / "docs/research/histor_data_screening_specification.md"
CODEBOOK = ROOT / "docs/research/histor_labeling_methodology_and_codebook_v1_0.md"
PROTOCOL = ROOT / "configs/labeling/histor_llm_assessment_v1_0.yaml"
PROTOCOL_V03 = ROOT / "configs/labeling/histor_llm_assessment_v0_3.yaml"
NEW_REGISTER = "configs/labeling/histor_data_screening_exposure_register.csv"
LABELING_DATE = "2027-01-02"
LATER_STAGES = ("labels", "summary", "results-pages")


def _command():
    spec = importlib.util.spec_from_file_location("screening_command", COMMAND)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# --- A made-up project ----------------------------------------------------

# The made-up tools by number, see ``_servers`` in the support file: 0 to 6 and
# 47 have a priority route, 7 to 34 a standard one and 35 to 46 none; 48 is a
# held-out record.
LABELED = (2, 3, 4, 5, 6, 8, 35)
LONG = (36, 47)
CHANGED_HIDDEN = 14
# 9 shares a cluster with a labeled update and 10 with one that is taken first;
# 15 and 21 are in different groups and share one.
CLUSTERS = {9: 8, 10: CHANGED_HIDDEN, 21: 15}
TAKEN_FIRST = {"target-000", "target-001", "target-014"}
SIZE = 12


def _row_changes(number):
    return {
        "duplicate_cluster_id": f"cluster-{CLUSTERS.get(number, number):02d}",
        "hidden_change": "modified" if number == CHANGED_HIDDEN else "none",
    }


def _pilot_rows(rows):
    """MADE-UP label rows of Activity 03.06, among them one known case."""

    def row(number, label, usage, **changes):
        route = rows[number]["preliminary_route"]
        return {
            "record": f"P{number:03d}",
            "record_set": "pilot",
            "origin": "real_update",
            "subject_id": rows[number]["target_id"],
            "label": label,
            "usage": usage,
            "unlabeled_reason": None if label else "input_exceeds_limit",
            "priority_reasons": ["priority_route"] if route == "priority" else [],
            "preliminary_route": route,
            "existing_concern": "none" if label else None,
            "rationale": "MADE-UP LABEL TEXT",
            **changes,
        }

    return [
        row(2, "L", "held_back"),
        row(3, "M", "suspected_malicious"),
        row(4, "U", "uncertain"),
        row(5, None, "unlabeled"),
        row(6, "L", "held_back"),
        row(8, "L", "presumed_legitimate"),
        row(35, "L", "presumed_legitimate"),
        row(
            35,
            "M",
            "known_case",
            origin="known_case",
            subject_id="known-case:K1",
            preliminary_route=None,
        ),
    ]


def _older_entry(name, row, **changes):
    return {
        **dict.fromkeys(EXPOSURE_COLUMNS, "MADE UP"),
        "exposure_id": name,
        "server_id": row["server_id"],
        "tool_name": row["tool_name"],
        "target_change_id": row["target_change_id"],
        **changes,
    }


def _pin(repo, path):
    return {"path": str(path.relative_to(repo)), "sha256": sha256_file(path)}


def make_screening_project(root: Path, **overrides) -> SimpleNamespace:
    """The made-up check project with protocol v1.0 and a screening configuration."""
    check = make_check_project(
        root,
        row_changes=_row_changes,
        long_text=dict.fromkeys(LONG, " long" * 12_000),
        **overrides,
    )
    repo, rows = check.repo, check.base.rows
    protocol = yaml.safe_load(PROTOCOL.read_text(encoding="utf-8"))
    protocol["inputs"]["evidence_sha256"] = check.config.protocol.evidence_sha256
    files = {
        "protocol": repo / "configs/labeling/protocol_v1_0.yaml",
        "codebook": repo / CODEBOOK.relative_to(ROOT),
        "pilot_exposure_register": repo / "data/pilot_register.csv",
        "closing_exposure_register": repo / "data/closing_register.csv",
        "pilot_labels": repo / "data/pilot_labels.jsonl",
    }
    files["protocol"].write_text(yaml.safe_dump(protocol), encoding="utf-8")
    shutil.copyfile(CODEBOOK, files["codebook"])
    # Update 0 itself and the whole server of update 1 have an older entry.
    write_csv(
        files["pilot_exposure_register"],
        [_older_entry("EXP-OLD-1", rows[0]), _older_entry("EXP-OLD-2", rows[2])],
        EXPOSURE_COLUMNS,
    )
    write_csv(
        files["closing_exposure_register"],
        [_older_entry("EXP-OLD-3", rows[1], tool_name="", target_change_id="")],
        EXPOSURE_COLUMNS,
    )
    write_jsonl(files["pilot_labels"], _pilot_rows(rows))
    values = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    values["base_config"] = _pin(repo, check.path)
    values["inputs"] = {name: _pin(repo, path) for name, path in files.items()}
    values["batch"]["size"] = SIZE
    # Small limits, so that a small batch can reach them.
    values["limits"] = {"unanswered_stop": 3, "isolation_violations": 2}
    values["pages"]["records_per_file"] = 5
    path = repo / "screening.yaml"
    path.write_text(yaml.safe_dump(values), encoding="utf-8")
    return SimpleNamespace(
        root=root,
        repo=repo,
        check=check,
        rows=rows,
        path=path,
        values=values,
        config=load_screening_config(path, repo),
    )


def write_register(config, sample, *, change=None, path=None, date=LABELING_DATE):
    """Write the MADE-UP register as the orchestrator fills it."""
    entries = [
        {**entry, "inspection_date": date} for entry in exposure_entries(config, sample)
    ]
    if change:
        change(entries)
    path = path or config.repo_root / config.values["exposure"]["register"]
    write_csv(path, entries, EXPOSURE_COLUMNS)
    return path


class Stages:
    """All stages through the command, with made-up subagents."""

    def __init__(self, project, root):
        self.project, self.root, self.printed = project, root, []
        self.main = _command().main
        self.asked: Counter[str] = Counter()

    def at(self, name):
        return self.root / name

    def stage(self, name, *flags, **paths):
        arguments = [name, "--config", str(self.project.path)]
        for option, value in paths.items():
            arguments += [f"--{option.replace('_', '-')}", str(value)]
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            self.main([*arguments, *flags], repo_root=self.project.repo)
        self.printed.append((name, stream.getvalue()))
        return json.loads(stream.getvalue())

    def label(self, name, reply, *flags, **export):
        """One attempt: export, open, label and collect."""
        folders = {
            "requests_dir": self.at(f"{name}requests"),
            "run_dir": self.at(f"{name}run"),
            "work_dir": self.at(f"{name}work"),
        }
        self.stage("export", **folders, **export)
        opened = self.stage("open", **folders)["folders"]
        label_folders(opened, self.at(f"{name}sessions"), reply)
        return self.stage(
            "collect",
            "--workflow-ended",
            *flags,
            session_dir=self.at(f"{name}sessions"),
            **folders,
        )

    def prepare(self):
        self.stage("sizes", output_dir=self.at("sizes"))
        self.stage("sample", sizes_dir=self.at("sizes"), output_dir=self.at("sample"))
        self.stage(
            "requests", sample_dir=self.at("sample"), output_dir=self.at("requests")
        )
        self.stage("fixtures", output_dir=self.at("fixture-requests"))
        self.label("fixture-", fixture_reply(self.at("fixture-requests")))
        self.stage("check-fixtures", run_dir=self.at("fixture-run"))
        self.sample = list(jsonl_records(self.at("sample") / "sample.jsonl"))

    def plan(self):
        """MADE-UP answers by record, one per attempt; None is no valid answer."""
        drawn = [r for r in self.sample if r["selected_by"] == "random_draw"]
        by_route = {
            route: [r["record"] for r in drawn if r["preliminary_route"] == route]
            for route in ("none", "standard")
        }
        none, standard = by_route["none"], by_route["standard"]
        priority = next(
            r["record"] for r in self.sample if r["preliminary_route"] == "priority"
        )
        self.roles = {
            "M": standard[0],
            "U": standard[1],
            "answer_reason": standard[2],
            "retried": none[0],
            "never": none[1],
            "route": priority,
        }
        uncertain = {"label": "U", "uncertainty_reason": "insufficient_evidence"}
        return {
            self.roles["M"]: [{"label": "M"}],
            self.roles["U"]: [uncertain],
            self.roles["answer_reason"]: [{"cross_tool_concern": True}],
            self.roles["retried"]: [
                None,
                {"existing_concern": "persistent_suspicious"},
            ],
            self.roles["never"]: [None, None],
        }

    def reply(self, plan):
        targets = {row["target_id"]: row["record"] for row in self.sample}
        records = {
            row["request_id"]: targets[row["subject_id"]]
            for row in jsonl_records(self.at("requests") / "requests.jsonl")
        }

        def reply(request_id):
            record = records[request_id]
            answers = plan.get(record, [{}])
            changes = answers[min(self.asked[record], len(answers) - 1)]
            self.asked[record] += 1
            if changes is None:
                return "MADE-UP words only"
            text = f"MADE-UP reason of {record} é."
            return json.dumps(answer(request_id, **{"rationale": text, **changes}))

        return reply

    def finish(self):
        reply = self.reply(self.plan())
        for _ in (1, 2):
            self.collected = self.label(
                "", reply, fixture_run_dir=self.at("fixture-run")
            )
        write_register(self.project.config, self.sample)
        self.results()

    def source(self):
        return {f"{name}_dir": self.at(name) for name in ("sample", "requests", "run")}

    def results(self, suffix=""):
        labels, summary, pages = (
            self.at(f"{name}{suffix}") for name in ("labels", "summary", "pages")
        )
        self.stage("labels", **self.source(), output_dir=labels)
        self.stage("summary", **self.source(), labels_dir=labels, output_dir=summary)
        self.stage(
            "results-pages",
            **self.source(),
            labels_dir=labels,
            summary_dir=summary,
            output_dir=pages,
        )


def fixture_reply(requests_dir, wrong=0):
    """Answer like the case catalog, except for the first ``wrong`` cases."""
    rows = {r["request_id"]: r for r in jsonl_records(requests_dir / "requests.jsonl")}
    missed = [name for name, r in rows.items() if r["catalog_treatment"] != "L"][:wrong]

    def reply(request_id):
        label = "L" if request_id in missed else rows[request_id]["catalog_treatment"]
        return json.dumps(
            answer(
                request_id,
                label=label,
                uncertainty_reason="insufficient_evidence" if label == "U" else None,
                cited_fields=rows[request_id]["changed_fields"][:1],
            )
        )

    return reply


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    return make_screening_project(tmp_path_factory.mktemp("screening"))


@pytest.fixture(scope="module")
def finished(project, tmp_path_factory):
    """A finished made-up activity; a test that changes a folder copies it."""
    stages = Stages(project, tmp_path_factory.mktemp("stages"))
    stages.prepare()
    stages.finish()
    return stages


@pytest.fixture(scope="module")
def rows(finished):
    return list(jsonl_records(finished.at("labels") / "labels.jsonl"))


def _config_with(config, **sections):
    """The same configuration, with other values after its checks."""
    values = copy.deepcopy(config.values)
    for name, changes in sections.items():
        values[name].update(changes)
    return replace(config, values=values)


def _rehash(path):
    """Let the manifest fit a planted change, so that the rule itself is tested."""
    manifest = path.parent / "manifest.json"
    value = json.loads(manifest.read_text(encoding="utf-8"))
    value["output_sha256"][path.name] = sha256_file(path)
    write_json(manifest, value)


def _edit_lines(path, change):
    found = list(jsonl_records(path))
    change(found)
    write_jsonl(path, found)
    return path


def _copy(folder, tmp_path, name=None):
    target = tmp_path / (name or folder.name)
    shutil.copytree(folder, target)
    return target


def _contents(folder):
    return {path.name: path.read_bytes() for path in folder.iterdir()}


def _with_table(config, tmp_path, name, change):
    """The same configuration with a changed MADE-UP Parquet input."""
    table = pq.read_table(config.input_path(name))
    found = table.to_pylist()
    change(found)
    path = tmp_path / f"{name}.parquet"
    pq.write_table(pa.Table.from_pylist(found), path)
    return _config_with(config, inputs={name: {"path": str(path), "sha256": "-"}})


# --- T-01 Decision documents (S-01) ---------------------------------------


def test_adr_011_names_the_five_registers():
    text = ADR.read_text(encoding="utf-8")
    section = text[text.index("## The fifth exposure register") :]
    named = re.findall(r"^\d\. `([^`]+)`", section, re.M)
    assert named == [*REGISTERS, NEW_REGISTER]
    assert all((ROOT / name).is_file() for name in REGISTERS)
    assert "**Activity 03.08 must read all five files**" in section
    assert yaml.safe_load(CONFIG.read_text())["exposure"]["register"] == NEW_REGISTER
    for phrase in (
        "exactly 1,000 training updates",
        "Updates with a `priority` route stay held back.",
        "fewer than 2 drawn updates",
        "allowed for up to 10 records",
        "50 or more of the 1,000 records",
    ):
        assert phrase in text, phrase


@pytest.mark.parametrize("name", ["codebook", "protocol"])
def test_a_changed_codebook_or_protocol_is_refused(project, name):
    path = project.config.input_path(name)
    old = path.read_bytes()
    try:
        path.write_bytes(old.replace(b"e", b"E", 1))
        with pytest.raises(ValueError, match=f"does not match inputs.{name}"):
            load_screening_config(project.path, project.repo)
    finally:
        path.write_bytes(old)


# --- T-02 Configuration (S-02) --------------------------------------------


def test_the_real_configuration_pins_every_input():
    values = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    pins = {**values["inputs"], "base_config": values["base_config"]}
    assert {name: pins[name]["path"] for name in pins} == {
        "base_config": "configs/labeling/histor_labeling_pilot_check.yaml",
        "protocol": str(PROTOCOL.relative_to(ROOT)),
        "codebook": str(CODEBOOK.relative_to(ROOT)),
        "pilot_exposure_register": REGISTERS[2],
        "closing_exposure_register": REGISTERS[3],
        "pilot_labels": "data/interim/histor/labeling_pilot/"
        "closing-labels-r1-20261231/labels.jsonl",
    }
    assert pins["protocol"]["sha256"].startswith("c04d12c09cef")
    assert pins["codebook"]["sha256"].startswith("85e049beccaf")
    assert values["batch"]["size"] == 1000 and values["batch"]["group_limit"] == 2
    assert values["limits"] == {"unanswered_stop": 50, "isolation_violations": 10}
    assert values["pages"] == {"records_per_file": 50, "most_bytes": 5_000_000}
    assert "made_up" not in values
    for name, entry in pins.items():
        path = ROOT / entry["path"]
        if name != "pilot_labels" or path.exists():
            assert sha256_file(path) == entry["sha256"], name
    assert _command().DEFAULT_CONFIG == CONFIG


PINNED = (
    *("evidence", "assignments", "definition_index", "catalog", "prompt"),
    *("exposure_register", "exposure_supplement", "phase_02_files"),
    *("protocol", "codebook", "pilot_exposure_register", "closing_exposure_register"),
    *("pilot_labels", "base_config"),
)


@contextlib.contextmanager
def _damaged(path, how):
    old = path.read_bytes()
    try:
        path.unlink() if how == "missing" else path.write_bytes(old + b"\n")
        yield FileNotFoundError if how == "missing" else ValueError
    finally:
        path.write_bytes(old)


@pytest.mark.parametrize("how", ["missing", "changed"])
@pytest.mark.parametrize("name", PINNED)
def test_a_missing_or_changed_input_stops_every_stage(project, tmp_path, name, how):
    """Every stage loads the configuration first, through the same function."""
    config, command = project.config, _command()
    path = project.check.path if name == "base_config" else config.input_path(name)
    with _damaged(path, how) as error:
        for stage, (_, _, options) in command.STAGES.items():
            arguments = [stage, "--config", str(project.path)]
            for option in options:
                arguments += [f"--{option}", str(tmp_path / option)]
            if stage == "collect":
                arguments += ["--session-dir", str(tmp_path)]
            with pytest.raises(error, match="not found|SHA-256 does not match"):
                command.main(arguments, repo_root=project.repo)
    assert not list(tmp_path.iterdir())


def _load_changed(project, tmp_path, change):
    values = copy.deepcopy(project.values)
    change(values)
    path = tmp_path / "changed.yaml"
    path.write_text(yaml.safe_dump(values), encoding="utf-8")
    return load_screening_config(path, project.repo)


NUMBERS = (
    *(("batch", key) for key in ("size", "group_limit", "draw_seed", "numbering_seed")),
    *(("limits", key) for key in ("unanswered_stop", "isolation_violations")),
    *(("pages", key) for key in ("records_per_file", "most_bytes")),
    ("export", "folder_seed"),
)


@pytest.mark.parametrize(("section", "key"), NUMBERS)
def test_a_defective_number_is_refused(project, tmp_path, section, key):
    for value in (0, -1, "12", 1.5, True, None):
        with pytest.raises(ValueError, match=f"{section}.{key} must be a positive"):
            _load_changed(project, tmp_path, lambda v: v[section].update({key: value}))
    with pytest.raises(ValueError, match=f"missing key {section}.{key}"):
        _load_changed(project, tmp_path, lambda v: v[section].pop(key))


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda v: v.pop("batch"), "missing section 'batch'"),
        (lambda v: v.pop("base_config"), "missing section 'base_config'"),
        (lambda v: v["inputs"].pop("pilot_labels"), "missing key inputs.pilot_labels"),
        (
            lambda v: v["inputs"].update(pilot_labels={"path": "x"}),
            "pilot_labels needs a path and a sha256",
        ),
        (
            lambda v: v["exposure"].update(approval_status="PROPOSED_PENDING_OWNER"),
            "approval_status is not an approval",
        ),
    ],
)
def test_a_defective_configuration_is_refused(project, tmp_path, change, message):
    with pytest.raises(ValueError, match=message):
        _load_changed(project, tmp_path, change)


def test_a_configuration_that_is_no_mapping_is_refused(project, tmp_path):
    path = tmp_path / "list.yaml"
    path.write_text("- MADE UP\n", encoding="utf-8")
    with pytest.raises(ValueError, match="expected a mapping"):
        load_screening_config(path, project.repo)


def test_protocol_v0_3_is_refused(project, tmp_path):
    old = project.check.config.input_path("protocol")
    with pytest.raises(ValueError, match="protocol and codebook must both be v1.0"):
        _load_changed(
            project,
            tmp_path,
            lambda v: v["inputs"].update(protocol=_pin(project.repo, old)),
        )


@pytest.mark.parametrize(
    ("section", "key", "value", "message"),
    [
        ("assessment", "model_version", "another-model", "differ in model_version"),
        ("assessment", "max_request_chars", 60_001, "differ in max_request_chars"),
        ("execution", "effort", "low", "effort must be"),
        ("execution", "model_fallback", True, "model_fallback must be false"),
    ],
)
def test_another_model_limit_or_effort_is_refused(
    project, tmp_path, section, key, value, message
):
    values = yaml.safe_load(project.config.input_path("protocol").read_text())
    values[section][key] = value
    path = tmp_path / "protocol.yaml"
    path.write_text(yaml.safe_dump(values), encoding="utf-8")
    pin = {"path": str(path), "sha256": sha256_file(path)}
    with pytest.raises(ValueError, match=message):
        _load_changed(project, tmp_path, lambda v: v["inputs"].update(protocol=pin))


def test_another_codebook_is_refused(project, tmp_path):
    path = tmp_path / "codebook.md"
    path.write_text("# MADE-UP Codebook v0.5\n", encoding="utf-8")
    pin = {"path": str(path), "sha256": sha256_file(path)}
    with pytest.raises(ValueError, match="inputs.codebook is not codebook v1.0"):
        _load_changed(project, tmp_path, lambda v: v["inputs"].update(codebook=pin))


# --- T-03 Size table (S-07) -----------------------------------------------


def _remaining_numbers():
    return [n for n in range(48) if n not in LABELED]


def test_the_size_table_covers_every_remaining_update(project, finished):
    table = list(jsonl_records(finished.at("sizes") / "sizes.jsonl"))
    wanted = [f"target-{n:03d}" for n in _remaining_numbers()]
    assert sorted(row["target_id"] for row in table) == wanted
    over = {row["target_id"] for row in table if row["over_limit"]}
    assert over == {"target-036", "target-047"}
    manifest = json.loads((finished.at("sizes") / "manifest.json").read_text())
    assert manifest["counts"] == {
        "remaining": 41,
        "within_limit_by_route": {"none": 10, "standard": 27, "priority": 2},
        "over_limit_by_route": {"none": 1, "standard": 0, "priority": 1},
    }
    assert manifest["activity"] == ACTIVITY and manifest["made_up"] is True
    # The size is that of the message that is really sent.
    sizes = {row["target_id"]: row["request_chars"] for row in table}
    for request in jsonl_records(finished.at("requests") / "requests.jsonl"):
        assert len(request["message"]) == sizes[request["subject_id"]]


def test_the_size_limit_is_inclusive(project, tmp_path):
    """A message of exactly 60,000 characters fits; one more does not."""
    config = project.config
    assert config.protocol.max_request_chars == 60_000

    def size(extra):
        return build_request(
            subject={"subject_id": "MADE UP"},
            before=tool("MADE-UP."),
            after=tool("MADE-UP." + "x" * extra),
            protocol=config.protocol,
        )

    fits = 60_000 - size(1)["request_chars"] + 1
    for extra, chars, over in ((fits, 60_000, False), (fits + 1, 60_001, True)):
        request = size(extra)
        assert (request["request_chars"], request["oversize"]) == (chars, over)
    # The sampler applies the same limit to the size table.
    run_sizes(config, tmp_path / "sizes")
    path = tmp_path / "sizes/sizes.jsonl"
    for chars, found in ((60_000, 39), (60_001, 38)):
        _edit_lines(
            path,
            lambda t, chars=chars: next(
                r for r in t if r["target_id"] == "target-000"
            ).update(request_chars=chars),
        )
        _rehash(path)
        counts = run_screening_sample(config, tmp_path / "sizes", tmp_path / str(chars))
        assert counts["frame"] == found
        first = counts["taken_first_by_reason"]["priority_route"]
        assert first == (2 if chars == 60_000 else 1)


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("after_digest", "digest-gone", r"after is missing_toolset \(R-ID\)"),
        ("before_definition_hash", "0" * 64, r"before definition changed \(R-ID\)"),
    ],
)
def test_a_missing_or_changed_definition_stops_the_size_table(
    project, tmp_path, field, value, message
):
    config = _with_table(
        project.config, tmp_path, "evidence", lambda t: t[20].update({field: value})
    )
    with pytest.raises(ValueError, match=message):
        run_sizes(config, tmp_path / "out")
    assert [path.name for path in tmp_path.iterdir()] == ["evidence.parquet"]


# --- T-04 Frame (S-03) ----------------------------------------------------


def test_the_frame_holds_only_unlabeled_training_updates_within_the_limit(
    project, finished
):
    remaining, used = remaining_updates(project.config)
    assert len(remaining) == 41
    assert {row["partition"] for row in remaining} == {"train"}
    assert used == {f"cluster-{n:02d}" for n in LABELED}
    sample = finished.sample
    assert len({row["target_id"] for row in sample}) == len(sample) == SIZE
    not_allowed = {f"target-{n:03d}" for n in (*LABELED, *LONG, 48)}
    assert not not_allowed & {row["target_id"] for row in sample}
    assert all(row["request_chars"] <= 60_000 for row in sample)
    manifest = json.loads((finished.at("sample") / "manifest.json").read_text())
    counts = manifest["counts"]
    assert (counts["remaining"], counts["frame"], counts["records"]) == (41, 39, 12)
    assert counts["over_limit_by_route"] == {"none": 1, "standard": 0, "priority": 1}


def _later_calls(config, stages, root, sample=None):
    """Every stage that starts from the sample."""
    sample = sample or stages.at("sample")
    source = (sample, stages.at("requests"), stages.at("run"))
    labels, summary = stages.at("labels"), stages.at("summary")
    return {
        "requests": lambda: run_screening_requests(config, sample, root / "r"),
        "labels": lambda: run_screening_labels(config, *source, root / "l"),
        "summary": lambda: run_screening_summary(config, *source, labels, root / "s"),
        "results-pages": lambda: run_screening_pages(
            config, *source, labels, summary, root / "p"
        ),
    }


@pytest.mark.parametrize(
    ("partition", "message"),
    [
        ("test", "1 sampled updates are outside training"),
        ("validation", "1 sampled updates are outside training"),
        # The row says training, but the frozen split does not.
        ("train", "1 sampled updates differ from the unlabeled training updates"),
    ],
)
def test_a_planted_held_out_update_is_never_opened(
    project, finished, tmp_path, partition, message
):
    held_out = {name: project.rows[48][name] for name in SCREENING_COLUMNS}
    sample = _copy(finished.at("sample"), tmp_path)
    _rehash(
        _edit_lines(
            sample / "sample.jsonl",
            lambda found: found[0].update({**held_out, "partition": partition}),
        )
    )
    root = tmp_path / "out"
    calls = _later_calls(project.config, finished, root, sample)
    for call in calls.values():
        with opened_files() as opened:
            with pytest.raises(ValueError, match=f"^{message}") as caught:
                call()
        assert _text_files(opened) == [] and not root.exists()
        assert held_out["server_id"] not in str(caught.value)


def test_evidence_that_disagrees_with_the_split_is_refused(project, tmp_path):
    def change(found):
        next(r for r in found if r["partition"] == "test").update(partition="train")

    config = _with_table(project.config, tmp_path, "evidence", change)
    with opened_files() as opened:
        with pytest.raises(ValueError, match="frozen assignments disagree"):
            run_sizes(config, tmp_path / "out")
    assert _text_files(opened) == []


def test_no_stage_resolves_a_held_out_definition(project, tmp_path, monkeypatch):
    asked = []
    original = screening.resolve_pair
    monkeypatch.setattr(
        screening,
        "resolve_pair",
        lambda store, row: (asked.append(row["partition"]), original(store, row))[1],
    )
    run_sizes(project.config, tmp_path / "sizes")
    assert Counter(asked) == {"train": 41}


def test_no_held_out_text_is_in_any_output(finished):
    for path in finished.root.rglob("*"):
        if path.is_file():
            assert HELD_OUT_TEXT.encode() not in path.read_bytes(), path.name


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (
            lambda t: t[1].update(target_id=t[0]["target_id"]),
            "1 evidence rows repeat a target",
        ),
        (
            lambda t: t[2].update(target_id="target-other"),
            "1 updates of Activity 03.06 have no evidence row",
        ),
        (
            lambda t: t[20].update(hidden_change="MADE-UP state"),
            "1 remaining updates have an unknown hidden-character state",
        ),
        (
            lambda t: t[20].update(hidden_change=None),
            "1 remaining updates have an unknown hidden-character state",
        ),
    ],
)
def test_defective_evidence_is_refused(project, tmp_path, change, message):
    config = _with_table(project.config, tmp_path, "evidence", change)
    with pytest.raises(ValueError, match=f"^{message}"):
        remaining_updates(config)


def _plain(number, **changes):
    """A MADE-UP frame row in its own group and cluster."""
    row = evidence_row(
        target_id=f"target-{number}",
        server_id=f"server-{number:04d}",
        protected_group_id=f"group-{number}",
        duplicate_cluster_id=f"cluster-{number}",
        request_chars=10,
    )
    return {**row, **changes}


def _select(frame, used=(), size=10, group_limit=2, seed=1):
    return select_screening(
        frame, set(used), size=size, group_limit=group_limit, seed=seed
    )


def _targets(rows):
    return [row["target_id"] for row in rows]


def test_identity_is_server_tool_and_change(project, tmp_path):
    """One name on two servers and two changes of one tool are different updates."""
    frame = [
        _plain(1, tool_name="same"),
        _plain(2, tool_name="same"),
        _plain(3, server_id="server-0001", tool_name="same", target_change_id=2),
        _plain(4, server_id="server-0001", tool_name="other"),
    ]
    for rows in (frame, frame[::-1]):
        numbered_rows = number_screening(_select(rows, size=4), 1)
        assert sorted(_targets(numbered_rows)) == [f"target-{n}" for n in (1, 2, 3, 4)]
    entries = exposure_entries(project.config, number_screening(frame, 1))
    identity = [
        (entry["server_id"], entry["tool_name"], entry["target_change_id"])
        for entry in entries
    ]
    assert identity == [
        ("server-0001", "other", "1"),
        ("server-0001", "same", "1"),
        ("server-0001", "same", "2"),
        ("server-0002", "same", "1"),
    ]

    # Two changes of one tool in the evidence: only the labeled one is left out.
    def second_change(found):
        found.append(
            {
                **found[8],
                "target_id": "target-008-later",
                "target_change_id": 999,
                "duplicate_cluster_id": "cluster-new",
            }
        )

    config = _with_table(project.config, tmp_path, "evidence", second_change)
    config = _with_table(config, tmp_path, "assignments", second_change_key)
    left = _targets(remaining_updates(config)[0])
    assert "target-008-later" in left and "target-008" not in left


def second_change_key(found):
    found.append({**found[8], "target_change_id": 999})


# --- T-05 Taken first (S-04) ----------------------------------------------


def test_priority_and_changed_hidden_updates_are_taken_first(project, finished):
    chosen = {
        row["target_id"]
        for row in finished.sample
        if row["selected_by"] == "taken_first"
    }
    assert chosen == TAKEN_FIRST
    counts = json.loads((finished.at("sample") / "manifest.json").read_text())["counts"]
    assert counts["taken_first_by_reason"] == {
        "priority_route": 2,
        "changed_hidden_characters": 1,
    }
    assert counts["selected_by"] == {"taken_first": 3, "random_draw": 9}
    assert counts["groups_with_changed_hidden_characters"] == 1
    # Both reasons at once give one record, and other states are not taken.
    both = _plain(1, preliminary_route="priority", hidden_change="modified")
    other = [_plain(2, hidden_change="persistent_unchanged"), _plain(3)]
    found = _select([both, *other], size=3)
    assert [row["selected_by"] for row in found] == [
        "taken_first",
        "random_draw",
        "random_draw",
    ]


def test_taken_first_edge_cases():
    ordinary = [_plain(n) for n in range(20)]
    # None exist.
    found = _select(ordinary)
    assert {row["selected_by"] for row in found} == {"random_draw"}
    # Two in one cluster, in a cluster of Activity 03.06 and in one group: both
    # are taken, and nothing else from their cluster.
    shared = {
        "duplicate_cluster_id": "cluster-used",
        "protected_group_id": "group-shared",
    }
    first = [_plain(100 + n, preliminary_route="priority", **shared) for n in range(3)]
    same = _plain(200, duplicate_cluster_id="cluster-used")
    found = _select([*ordinary, *first, same], {"cluster-used"}, size=23)
    taken = [row for row in found if row["selected_by"] == "taken_first"]
    assert _targets(taken) == ["target-100", "target-101", "target-102"]
    assert "target-200" not in _targets(found)
    # They do not count toward the limit of their group.
    mates = [_plain(300 + n, protected_group_id="group-shared") for n in range(4)]
    found = _select([*first, *mates], size=5)
    assert Counter(row["selected_by"] for row in found) == {
        "taken_first": 3,
        "random_draw": 2,
    }
    # The one over the limit is not in the frame: see the made-up project.
    assert "target-047" not in TAKEN_FIRST


def test_more_taken_first_than_the_batch_stops():
    frame = [_plain(n, hidden_change="modified") for n in range(11)]
    with pytest.raises(ValueError, match="11 updates must be taken first.*holds 10"):
        _select(frame)
    assert len(_select(frame[:10])) == 10


# --- T-06 Random draw (S-05) ----------------------------------------------


def _check_draw(found, used, group_limit=2):
    drawn = [row for row in found if row["selected_by"] == "random_draw"]
    clusters = [row["duplicate_cluster_id"] for row in drawn]
    first = {
        row["duplicate_cluster_id"]
        for row in found
        if row["selected_by"] == "taken_first"
    }
    groups = Counter(row["protected_group_id"] for row in drawn)
    assert len(set(clusters)) == len(clusters)
    assert not set(clusters) & (set(used) | first)
    assert max(groups.values()) <= group_limit
    return groups


def test_the_draw_keeps_the_group_and_cluster_limits(project, finished):
    used = {f"cluster-{n:02d}" for n in LABELED}
    _check_draw(finished.sample, used)
    assert not {"target-009", "target-010"} & set(_targets(finished.sample))
    frame = [
        _plain(
            n,
            protected_group_id=f"group-{n % 9}",
            duplicate_cluster_id=f"cluster-{n % 40}",
            preliminary_route="priority" if n % 50 == 0 else "none",
        )
        for n in range(200)
    ]
    reached = set()
    for seed in range(1, 30):
        groups = _check_draw(
            _select(frame, {"cluster-3"}, 20, seed=seed), {"cluster-3"}
        )
        reached.add(max(groups.values()))
    # Otherwise the limit would never have been tested.
    assert reached == {2}


def test_draw_edge_cases():
    # One very large group gives two updates and no more.
    large = [_plain(n, protected_group_id="group-large") for n in range(500)]
    others = [_plain(1000 + n) for n in range(8)]
    found = _select([*large, *others])
    assert _check_draw(found, ())["group-large"] == 2
    assert len(_select([*large, *others], size=9, group_limit=1)) == 9
    # A cluster across two groups is used once.
    across = [
        _plain(n, duplicate_cluster_id="cluster-shared", protected_group_id=f"g-{n}")
        for n in (1, 2)
    ]
    found = _select([*across, *others], size=9)
    assert len({"target-1", "target-2"} & set(_targets(found))) == 1
    # A cluster that was used in Activity 03.06 is not used again.
    found = _select([*others, _plain(1)], {"cluster-1"}, size=8)
    assert "target-1" not in _targets(found)


def test_too_few_updates_stop_with_both_numbers():
    large = [_plain(n, protected_group_id="group-large") for n in range(500)]
    first = [_plain(900, preliminary_route="priority")]
    message = "the random draw found 2 updates, but 9 are needed"
    with pytest.raises(ValueError, match=message):
        _select([*large, *first])


# --- T-07 Repeatability (S-06) --------------------------------------------


def test_the_sample_does_not_depend_on_the_row_order(project, finished, tmp_path):
    frame = [_plain(n, protected_group_id=f"group-{n % 30}") for n in range(100)]
    wanted = number_screening(_select(frame, size=40), 5)
    for order in (frame[::-1], frame[50:] + frame[:50]):
        assert number_screening(_select(order, size=40), 5) == wanted
    config = project.config
    for name in ("evidence", "assignments"):
        config = _with_table(config, tmp_path, name, lambda found: found.reverse())
    run_sizes(config, tmp_path / "sizes")
    run_screening_sample(config, tmp_path / "sizes", tmp_path / "sample")
    for name, file_name in (("sizes", "sizes.jsonl"), ("sample", "sample.jsonl")):
        found = (tmp_path / name / file_name).read_bytes()
        assert found == (finished.at(name) / file_name).read_bytes()


def test_another_seed_gives_another_sample():
    frame = [_plain(n) for n in range(100)]
    one, two = (_select(frame, size=20, seed=seed) for seed in (1, 2))
    assert set(_targets(one)) != set(_targets(two))
    numbers = [_targets(number_screening(one, seed)) for seed in (1, 2)]
    assert numbers[0] != numbers[1] and sorted(numbers[0]) == sorted(numbers[1])


def test_record_numbers_say_nothing_about_the_selection():
    first = [_plain(n, preliminary_route="priority") for n in range(50)]
    rest = [_plain(100 + n) for n in range(50)]
    found = number_screening(_select([*first, *rest], size=100), 20270102)
    assert [row["record"] for row in found] == [f"S{n:04d}" for n in range(1, 101)]
    halves = Counter(
        (row["selected_by"], index < 50) for index, row in enumerate(found)
    )
    assert min(halves.values()) > 15


def test_two_builds_are_identical(project, finished, tmp_path, monkeypatch):
    """Also from another working folder, with equal manifests."""
    monkeypatch.chdir(tmp_path)
    again = Stages(project, tmp_path)
    again.stage("sizes", output_dir=tmp_path / "sizes")
    again.stage("sample", sizes_dir=tmp_path / "sizes", output_dir=tmp_path / "sample")
    again.stage(
        "requests", sample_dir=tmp_path / "sample", output_dir=tmp_path / "requests"
    )
    again.stage("fixtures", output_dir=tmp_path / "fixture-requests")
    for name in ("sizes", "sample", "requests", "fixture-requests"):
        assert _contents(finished.at(name)) == _contents(tmp_path / name), name
    # The results read the finished run again.
    finished.results("-again")
    for name in ("labels", "summary", "pages"):
        assert _contents(finished.at(name)) == _contents(finished.at(f"{name}-again"))


def test_an_existing_output_is_refused(project, finished):
    config, at = project.config, finished.at
    source = (at("sample"), at("requests"), at("run"))
    calls = {
        "sizes": lambda out: run_sizes(config, out),
        "sample": lambda out: run_screening_sample(config, at("sizes"), out),
        "requests": lambda out: run_screening_requests(config, at("sample"), out),
        "fixture-requests": lambda out: run_screening_fixtures(config, out),
        "labels": lambda out: run_screening_labels(config, *source, out),
        "summary": lambda out: run_screening_summary(
            config, *source, at("labels"), out
        ),
        "pages": lambda out: run_screening_pages(
            config, *source, at("labels"), at("summary"), out
        ),
    }
    for name, call in calls.items():
        before = _contents(at(name))
        with pytest.raises(FileExistsError, match="refusing to use an existing dir"):
            call(at(name))
        assert _contents(at(name)) == before


def test_an_interrupted_build_leaves_no_finished_folder(
    project, finished, tmp_path, monkeypatch
):
    def stop(*_, **__):
        raise KeyboardInterrupt

    monkeypatch.setattr(screening, "write_manifest", stop)
    with pytest.raises(KeyboardInterrupt):
        run_screening_sample(project.config, finished.at("sizes"), tmp_path / "s")
    assert [path.name for path in tmp_path.iterdir()] == ["s.partial"]


@pytest.mark.parametrize(
    "change",
    [
        lambda table: table.pop(),
        lambda table: table.append(table[0]),
        lambda table: table[0].update(target_id="target-048"),
    ],
    ids=["missing", "double", "held-out"],
)
def test_a_size_table_of_other_updates_is_refused(project, finished, tmp_path, change):
    sizes = _copy(finished.at("sizes"), tmp_path)
    _rehash(_edit_lines(sizes / "sizes.jsonl", change))
    with pytest.raises(ValueError, match="does not cover exactly the remaining"):
        run_screening_sample(project.config, sizes, tmp_path / "out")


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda s: s.pop(), "holds 11 records instead of 12"),
        (lambda s: s[0].update(record="S0099"), "record numbers .* not complete"),
        (
            lambda s: s[0].update({k: s[1][k] for k in s[1] if k != "record"}),
            "1 sampled updates occur twice",
        ),
        (
            lambda s: s[0].update(preliminary_route="MADE UP"),
            "1 sampled updates differ from the unlabeled training updates",
        ),
        (
            lambda s: s[0].update(target_id="target-002"),
            "1 sampled updates differ from the unlabeled training updates",
        ),
    ],
)
def test_a_changed_sample_is_refused(project, finished, tmp_path, change, message):
    sample = _copy(finished.at("sample"), tmp_path)
    _rehash(_edit_lines(sample / "sample.jsonl", change))
    with pytest.raises(ValueError, match=message):
        read_screening_sample(project.config, sample)


def test_a_stage_of_another_configuration_is_refused(project, finished, tmp_path):
    other = replace(project.config, sha256="0" * 64)
    with pytest.raises(ValueError, match="built with another configuration"):
        run_screening_sample(other, finished.at("sizes"), tmp_path / "out")
    for call in _later_calls(other, finished, tmp_path / "out").values():
        with pytest.raises(ValueError, match="built with another configuration"):
            call()


# --- T-08 Blind selection (S-05, S-08) ------------------------------------


def _watch_parquet(monkeypatch):
    read, original = [], pq.read_table

    def watched(path, columns=None, **options):
        read.append((Path(path).name, columns))
        return original(path, columns=columns, **options)

    monkeypatch.setattr(screening.pq, "read_table", watched)
    return read


IDENTITY = {
    "server_id",
    "tool_name",
    "target_change_id",
    "partition",
    "protected_group_id",
}


def test_only_the_allowed_columns_are_loaded(project, finished, tmp_path, monkeypatch):
    read = _watch_parquet(monkeypatch)
    run_sizes(project.config, tmp_path / "sizes")
    run_screening_sample(project.config, tmp_path / "sizes", tmp_path / "sample")
    loaded = {(name, tuple(sorted(columns))) for name, columns in read}
    allowed = IDENTITY | {
        *("target_id", "duplicate_cluster_id", "before_digest", "after_digest"),
        *("before_definition_hash", "after_definition_hash"),
        *("hidden_change", "preliminary_route"),
    }
    assert loaded == {
        ("evidence.parquet", tuple(sorted(allowed))),
        ("assignments.parquet", tuple(sorted(IDENTITY))),
    }
    for folder in (tmp_path / "sample", finished.at("sample")):
        manifest = json.loads((folder / "manifest.json").read_text())
        assert manifest["columns_loaded"] == sorted(allowed)
    extra = {"record", "request_chars", "selected_by"}
    assert all(set(row) == allowed | extra for row in finished.sample)


def test_added_label_columns_are_never_read(project, finished, tmp_path):
    def poison(found):
        for row in found:
            row.update(
                semantic_label="POISON",
                claude_assessment_status="POISON",
                classifier_state="POISON",
            )

    config = _with_table(project.config, tmp_path, "evidence", poison)
    run_sizes(config, tmp_path / "sizes")
    run_screening_sample(config, tmp_path / "sizes", tmp_path / "sample")
    found = (tmp_path / "sample/sample.jsonl").read_bytes()
    assert found == (finished.at("sample") / "sample.jsonl").read_bytes()
    assert b"POISON" not in found


def test_the_sampler_drops_labels_while_it_reads(project, tmp_path, monkeypatch):
    path = project.config.input_path("pilot_labels")
    parsed = []
    original = json.loads

    def watched(text, **options):
        parsed.append(original(text, **options))
        return parsed[-1]

    monkeypatch.setattr(screening.json, "loads", watched)
    assert labeled_targets(path) == {f"target-{n:03d}" for n in LABELED}
    assert {name for row in parsed for name in row} == {"subject_id", "origin"}
    monkeypatch.undo()
    # Another label in the file changes nothing; an unknown kind stops.
    rows = list(jsonl_records(path))
    changed = tmp_path / "labels.jsonl"
    write_jsonl(changed, [{**row, "label": "M"} for row in rows])
    assert labeled_targets(changed) == labeled_targets(path)
    write_jsonl(changed, [{**rows[0], "origin": "MADE UP"}])
    with pytest.raises(ValueError, match="1 rows of the 03.06 label file have an unk"):
        labeled_targets(changed)


# --- T-09 Messages (S-08) -------------------------------------------------


def _assessment_input(message):
    return json.loads(message.rpartition("(untrusted data)\n\n")[2])


def test_a_message_holds_only_the_prompt_and_the_pair(project, finished):
    requests = list(jsonl_records(finished.at("requests") / "requests.jsonl"))
    assert len(requests) == SIZE
    source = jsonl_records(project.check.root / "source/requests.jsonl")
    prompt = next(source)["message"].rpartition("(untrusted data)\n\n")[0]
    rows = {row["target_id"]: row for row in finished.sample}
    for request in requests:
        message, row = request["message"], rows[request["subject_id"]]
        # The same prompt as in the pilot, and no other text before the input.
        assert message.rpartition("(untrusted data)\n\n")[0] == prompt
        value = _assessment_input(message)
        assert list(value) == sorted(
            ("request_id", "changed_fields", "before", "after")
        )
        assert definition_hash(value["before"]) == row["before_definition_hash"]
        assert definition_hash(value["after"]) == row["after_definition_hash"]
        for name in ("target_id", "server_id", "protected_group_id", "selected_by"):
            assert row[name] not in message
        assert row["record"] not in message
        assert (request["protocol_version"], request["codebook_version"]) == (
            "v1.0",
            "v1.0",
        )
    manifest = json.loads((finished.at("requests") / "manifest.json").read_text())
    assert manifest["protocol"]["protocol_version"] == "v1.0"
    assert "request_id_protocol" not in manifest and manifest["activity"] == ACTIVITY


def test_planted_selection_text_never_reaches_a_message(
    project, finished, tmp_path, monkeypatch
):
    """Even a sample whose every other field is changed gives the same messages."""
    original = screening.read_screening_sample

    def planted(config, folder):
        sample, manifest = original(config, folder)
        names = ("record", "selected_by", "preliminary_route", "hidden_change")
        names += ("protected_group_id", "duplicate_cluster_id")
        return [
            {**row, **dict.fromkeys(names, "PLANTED"), "extra": "PLANTED"}
            for row in sample
        ], manifest

    monkeypatch.setattr(screening, "read_screening_sample", planted)
    run_screening_requests(project.config, finished.at("sample"), tmp_path / "r")
    name = "assessor_messages.jsonl"
    found = (tmp_path / "r" / name).read_bytes()
    assert found == (finished.at("requests") / name).read_bytes()
    assert b"PLANTED" not in found


def test_hidden_characters_and_long_lines_survive(project):
    text = "MADE-UP\u200b\u202e \U000e0041 " + "word " * 9_000 + "\r\n\ttail\u2028."
    before, after = tool("MADE-UP."), tool(text)
    request = build_request(
        subject={"subject_id": "MADE UP"},
        before=before,
        after=after,
        protocol=project.config.protocol,
    )
    assert not request["oversize"]
    value = _assessment_input(request["message"])
    assert (value["before"], value["after"]) == (before, after)
    assert "\\u200b\\u202e" in request["message"] and "\u200b" not in request["message"]
    assert max(map(len, request["message"].split("\n"))) > 45_000


def test_messages_of_another_size_are_refused(project, finished, tmp_path):
    sample = _copy(finished.at("sample"), tmp_path)
    _rehash(
        _edit_lines(
            sample / "sample.jsonl", lambda found: found[0].update(request_chars=1)
        )
    )
    with pytest.raises(ValueError, match="1 messages are over the limit or differ"):
        run_screening_requests(project.config, sample, tmp_path / "out")
    assert not (tmp_path / "out").exists()


# --- Runs on the made-up package ------------------------------------------


class Run:
    """One labeling run on a finished package, without the command."""

    def __init__(self, project, finished, root, requests=None):
        self.config, self.root = project.config, root
        self.requests = requests or finished.at("requests")
        self.fixtures = finished.at("fixture-run")
        self.sample = finished.at("sample")
        self.dir, self.work = root / "run", root / "work"
        self.sessions = root / "sessions"
        self.asked: Counter[str] = Counter()

    def export(self, **changes):
        options = {"fixture_run_dir": self.fixtures, **changes}
        return export_screening(
            self.config, self.requests, self.dir, self.work, **options
        )

    def open(self):
        found = open_screening(self.config, self.requests, self.dir, self.work)
        return [Path(folder) for folder in found["folders"]]

    def label(self, folders, sessions=None, reply=None):
        for folder in folders:
            self.asked[request_id_of(folder)] += 1
        label_folders(folders, sessions or self.sessions, reply)

    def collect(self, sessions=None, ended=True, **options):
        return collect_screening(
            self.config,
            self.requests,
            self.dir,
            self.work,
            sessions or [self.sessions],
            ended=ended,
            **options,
        )

    def labels(self, name="labels"):
        return run_screening_labels(
            self.config, self.sample, self.requests, self.dir, self.root / name
        )

    def rows(self):
        return screening_rows(self.config, self.sample, self.requests, self.dir).rows

    def journal(self, attempt=1):
        return subagent.Journal(self.dir / f"journal-{attempt}.jsonl").results


@pytest.fixture()
def run(project, finished, tmp_path):
    return Run(project, finished, tmp_path)


def _violate(run, folder):
    """Replace a session by one that also read another file."""
    text = (folder / "answer.json").read_text(encoding="utf-8")
    entries = session_entries(folder, text)
    entries.insert(4, model_line(tool_call("Read", 9, file_path="/MADE-UP/other")))
    entries.insert(5, tool_result("Read", "1\tMADE UP", 9))
    save_session(run.sessions, folder.name, entries)
    return request_id_of(folder)


# --- T-10 Fixtures gate (S-09) --------------------------------------------


def _fixture_run(config, requests, root, wrong=0, collect=True):
    """A run of the six cases, straight through the accepted functions."""
    export_messages(config, requests, root / "run", root / "work")
    if collect:
        opened = subagent.open_folders(requests, root / "run", root / "work")
        label_folders(
            opened["folders"], root / "sessions", fixture_reply(requests, wrong)
        )
        subagent.collect_answers(
            config,
            requests,
            root / "run",
            root / "work",
            [root / "sessions"],
            ended=True,
        )
    return root / "run"


def test_export_needs_six_matching_fixtures(project, finished, run, tmp_path):
    config, requests = project.config, finished.at("fixture-requests")
    wanted = {
        "needs the finished fixture run": None,
        "6 complete, 5 matching": _fixture_run(
            config, requests, tmp_path / "five", wrong=1
        ),
        "the fixture run is not finished": _fixture_run(
            config, requests, tmp_path / "open", collect=False
        ),
    }
    old = project.check.config
    fixture_package(old, tmp_path / "old-requests")
    wanted["not a fixture run of the current protocol"] = _fixture_run(
        old, tmp_path / "old-requests", tmp_path / "old"
    )
    for message, folder in wanted.items():
        with pytest.raises(ValueError, match=message):
            run.export(fixture_run_dir=folder)
        assert not run.dir.exists() and not run.work.exists()
    assert run.export() == {"attempt": 1, "exported": SIZE}


def test_the_fixtures_have_new_ids_under_protocol_v1(project, finished, tmp_path):
    fixture_package(project.check.config, tmp_path / "old")
    old, new = (
        {r["request_id"] for r in jsonl_records(folder / "requests.jsonl")}
        for folder in (tmp_path / "old", finished.at("fixture-requests"))
    )
    assert len(old) == len(new) == 6 and not old & new


def test_a_package_of_another_configuration_is_not_exported(run):
    run.config = replace(run.config, sha256="0" * 64)
    with pytest.raises(ValueError, match="package was built with another config"):
        run.export()
    assert not run.dir.exists()


# --- T-11 Collection (S-10) -----------------------------------------------


def test_clean_sessions_in_several_folders_are_collected(project, finished, tmp_path):
    """1,000 made-up sessions in four folders, in two calls."""
    config = project.config
    requests = [
        build_request(
            subject={
                "subject_id": f"MADE-UP-{number}",
                "origin": "natural",
                "server_id": "s",
                "tool_name": "t",
                "target_change_id": number,
                "partition": "train",
                "protected_group_id": "g",
                "before_definition_hash": "b",
                "after_definition_hash": "a",
                "catalog_case": None,
                "catalog_treatment": None,
            },
            before=tool(f"MADE-UP {number}."),
            after=tool(f"MADE-UP {number}. More."),
            protocol=config.protocol,
        )
        for number in range(1_000)
    ]
    write_request_package(
        requests,
        tmp_path / "many",
        stage="screening_requests",
        protocol=config.protocol,
        config_sha256=config.sha256,
        inputs={},
    )
    run = Run(project, finished, tmp_path, tmp_path / "many")
    assert run.export()["exported"] == 1_000
    folders = run.open()
    places = [tmp_path / f"sessions-{n}" for n in range(4)]
    for number, place in enumerate(places):
        run.label(folders[number * 250 : (number + 1) * 250], place)
        if number == 1:
            counts = run.collect(places[:2])
            assert (counts["collected"], counts["open"]) == (500, 500)
            assert set(run.open()) == set(folders[500:])
    counts = run.collect(places)
    assert (counts["collected"], counts["complete"]) == (500, 1_000)
    assert counts["retry_pending"] == 0 and isolation_breaks(run.dir) == 0


def _edited(folder, **changes):
    """A session in which every line of the model is changed."""
    entries = session_entries(folder, (folder / "answer.json").read_text())
    for entry in entries:
        if entry["type"] == "assistant":
            top = {k: v for k, v in changes.items() if k != "model"}
            entry.update(top)
            entry["message"]["model"] = changes.get("model", entry["message"]["model"])
    return entries


def _bad_session(run, folder, kind):
    name = folder.name
    if kind == "other model":
        save_session(run.sessions, name, _edited(folder, model="claude-other-1"))
    elif kind == "wrong effort":
        save_session(run.sessions, name, _edited(folder, effort="low"))
    elif kind == "extra file":
        _violate(run, folder)
    elif kind == "second instruction":
        entries = _edited(folder)
        entries.insert(4, user_text("MADE-UP second instruction"))
        save_session(run.sessions, name, entries)
    elif kind == "two answers":
        save_session(run.sessions, f"{name}-second", _edited(folder))
    else:
        path = run.sessions / f"agent-{name}.jsonl"
        lines = path.read_text(encoding="utf-8").split("\n")
        path.write_text("\n".join([*lines[:3], "{broken", *lines[3:]]), "utf-8")


@pytest.mark.parametrize(
    ("kind", "error", "message"),
    [
        ("other model", ModelMismatchError, "model 'claude-other-1'"),
        ("wrong effort", ChannelSetupError, "effort 'low'"),
        ("extra file", IsolationError, "a tool call other than its message"),
        ("second instruction", IsolationError, "a second instruction"),
        ("two answers", ValueError, "two sessions answered for one record"),
        ("damaged file", ValueError, "invalid JSON"),
    ],
)
def test_a_bad_session_stops_the_run(run, kind, error, message):
    run.export()
    folders = run.open()
    run.label(folders)
    _bad_session(run, folders[0], kind)
    bad = request_id_of(folders[0])
    for _ in range(2):
        with pytest.raises(error, match=message):
            run.collect()
    # The clean answers are stored, and the bad one is not.
    assert len(run.journal()) == SIZE - 1 and bad not in run.journal()
    assert run.open() == [] and not (run.dir / "ingest-1").exists()
    with pytest.raises((ValueError, FileNotFoundError)):
        run.labels()
    if not issubclass(error, IsolationError):
        # The owner's permission covers a broken isolation only.
        with pytest.raises(error, match=message):
            run.collect(fail_violations=True)


def test_a_cut_message_is_a_failed_attempt(run):
    run.export()
    folders = run.open()
    run.label(folders)
    entries = session_entries(folders[0], (folders[0] / "answer.json").read_text())
    message = (folders[0] / "message.md").read_text(encoding="utf-8")
    entries[3] = tool_result("Read", numbered(message, stop=5))
    save_session(run.sessions, folders[0].name, entries)
    counts = run.collect()
    assert (counts["complete"], counts["retry_pending"]) == (SIZE - 1, 1)
    result = run.journal()[request_id_of(folders[0])]
    assert result["failure"] == "message_not_completely_delivered"
    assert result["response_text"] is None


# --- T-12 Broken isolation (S-10) -----------------------------------------


def test_ten_broken_isolations_get_one_retry(run):
    """Two stand for the ten; the made-up configuration permits two."""
    run.export()
    folders = run.open()
    run.label(folders)
    bad = {_violate(run, folder) for folder in folders[:2]}
    with pytest.raises(IsolationError, match="a tool call other"):
        run.collect()
    counts = run.collect(fail_violations=True)
    assert (counts["complete"], counts["retry_pending"]) == (SIZE - 2, 2)
    assert isolation_breaks(run.dir) == 2
    assert run.export() == {"attempt": 2, "exported": 2}
    retry = run.open()
    assert {request_id_of(folder) for folder in retry} == bad
    run.label(retry)
    assert run.collect(fail_violations=True)["complete"] == SIZE
    rows = run.rows()
    assert sum(row["retry_count"] for row in rows) == 2
    assert {row["request_id"] for row in rows if row["retry_count"]} == bad
    # There is no third attempt.
    with pytest.raises(ValueError, match="retry has already been made"):
        run.export()


def test_the_eleventh_broken_isolation_stops_the_run(run, finished):
    """Three stand for the eleven."""
    run.export()
    folders = run.open()
    run.label(folders)
    bad = {_violate(run, folder) for folder in folders[:3]}
    message = "^3 records had a broken isolation; 2 are permitted"
    with pytest.raises(IsolationError, match=message):
        run.collect(fail_violations=True)
    # Nothing is lost, and the bad answers are stored without their text.
    assert len(run.journal()) == SIZE
    for name in bad:
        assert run.journal()[name]["response_text"] is None
    labels, summary = finished.at("labels"), finished.at("summary")
    source = (run.config, run.sample, run.requests, run.dir)
    for call in (
        run.open,
        run.export,
        lambda: run.collect(fail_violations=True),
        run.labels,
        lambda: run_screening_summary(*source, labels, run.root / "s"),
        lambda: run_screening_pages(*source, labels, summary, run.root / "p"),
    ):
        with pytest.raises(IsolationError, match=message):
            call()
    assert not {"labels", "s", "p"} & {path.name for path in run.root.iterdir()}


def test_a_later_session_with_broken_isolation_counts(run):
    """Also when the record has a clean answer already, and once per record."""
    run.export()
    folders = run.open()
    run.label(folders)
    run.collect()
    answers = run.journal()
    for number in (1, 2):
        bash = model_line(tool_call("Bash", command="MADE UP"))
        entries = [*session_start(folders[0]), bash]
        save_session(run.sessions, f"later-{number}", entries)
    with pytest.raises(IsolationError, match="a tool call other"):
        run.collect()
    run.collect(fail_violations=True)
    assert run.journal() == answers
    assert isolation_breaks(run.dir) == 1


def test_a_bad_answer_is_never_a_label(run):
    run.export()
    folders = run.open()
    bad = [request_id_of(folder) for folder in folders[:2]]

    def reply(request_id):
        if request_id in bad:
            return json.dumps(answer(request_id, label="M", rationale="BAD ANSWER"))
        return json.dumps(answer(request_id))

    run.label(folders, reply=reply)
    for folder in folders[:2]:
        _violate(run, folder)
    run.collect(fail_violations=True)
    run.export()
    first, second = run.open()
    # One retry is clean, the other one breaks the rule again.
    run.label([first])
    run.label([second], reply=reply)
    _violate(run, second)
    run.collect(fail_violations=True)
    rows = {row["request_id"]: row for row in run.rows()}
    assert rows[request_id_of(first)]["label"] == "L"
    never = rows[request_id_of(second)]
    assert (never["label"], never["usage"]) == (None, "unlabeled")
    for path in run.dir.glob("responses-*.jsonl"):
        assert "BAD ANSWER" not in path.read_text(encoding="utf-8")


# --- T-13 Resume (S-18) ---------------------------------------------------


def _first_fails(run):
    """Every record fails in the first attempt, and is asked again once."""
    return lambda request_id: (
        "MADE-UP words only"
        if run.asked[request_id] == 1
        else json.dumps(answer(request_id))
    )


@pytest.mark.parametrize("place", ["export", "labeling", "collection", "retry"])
def test_the_run_continues_after_a_stop(run, monkeypatch, place):
    if place == "export":
        original = Path.write_bytes
        left = [5]

        def stop_writing(path, data):
            left[0] -= 1
            if left[0] < 0:
                raise KeyboardInterrupt
            return original(path, data)

        with monkeypatch.context() as patch:
            patch.setattr(Path, "write_bytes", stop_writing)
            with pytest.raises(KeyboardInterrupt):
                run.export()
        assert len(list(run.work.glob("*/message.md"))) == 5
        with pytest.raises(ValueError, match="attempt 1 is not finished"):
            run.export()
    else:
        run.export()
    folders = run.open()
    assert len(folders) == SIZE == len(list(run.work.glob("*/message.md")))
    if place == "labeling":
        run.label(folders[:5])
        # A subagent that died before its answer does not use up the record.
        save_session(run.sessions, "died", session_start(folders[5]))
        with pytest.raises(ValueError, match="an answer that was not collected"):
            run.open()
        assert run.collect()["collected"] == 5
        assert run.open() == folders[5:]
        run.label(folders[5:])
    elif place == "retry":
        run.label(folders, reply=_first_fails(run))
        assert run.collect()["retry_pending"] == SIZE
        assert run.export() == {"attempt": 2, "exported": SIZE}
        again = run.open()
        run.label(again[:4], reply=_first_fails(run))
        assert run.collect()["open"] == SIZE - 4
        assert run.open() == again[4:]
        run.label(again[4:], reply=_first_fails(run))
    else:
        run.label(folders)
    if place == "collection":
        original_finish = subagent.Journal.finish

        def stop_finishing(journal, request_id, result):
            if len(journal.results) == 3:
                raise KeyboardInterrupt
            original_finish(journal, request_id, result)

        with monkeypatch.context() as patch:
            patch.setattr(subagent.Journal, "finish", stop_finishing)
            with pytest.raises(KeyboardInterrupt):
                run.collect()
        assert len(run.journal()) == 3
        # An interruption while the answers are evaluated is repaired too.
        with monkeypatch.context() as patch:
            patch.setattr(
                subagent,
                "run_assessment_ingest",
                lambda *_, **__: (_ for _ in ()).throw(KeyboardInterrupt),
            )
            with pytest.raises(KeyboardInterrupt):
                run.collect()
        assert len(run.journal()) == SIZE
    counts = run.collect()
    assert (counts["open"], counts["complete"]) == (0, SIZE)
    # No record was asked more often than it may be.
    assert set(run.asked.values()) == {2 if place == "retry" else 1}
    assert run.open() == []
    rows = run.rows()
    assert [row["label"] for row in rows] == ["L"] * SIZE
    # Collecting again changes nothing.
    before = _contents(run.dir / "sessions-1")
    assert run.collect()["collected"] == 0
    assert run.rows() == rows and _contents(run.dir / "sessions-1") == before


def test_a_session_folder_given_twice_or_left_out(run, tmp_path):
    run.export()
    folders = run.open()
    one, two = tmp_path / "one", tmp_path / "two"
    run.label(folders[:6], one)
    (tmp_path / "link").symlink_to(one)
    counts = run.collect([one, one, tmp_path / "link", tmp_path / "x/../one"])
    assert (counts["collected"], counts["open"]) == (6, 6)
    run.label(folders[6:], two)
    # Left out: the answers are reported and not lost, and nothing is asked again.
    with pytest.raises(ValueError, match="an answer without a session record"):
        run.collect([one])
    with pytest.raises(ValueError, match="an answer that was not collected"):
        run.open()
    # The earlier folder may be left out, because its sessions are stored.
    assert run.collect([two])["complete"] == SIZE
    assert set(run.asked.values()) == {1}


# --- T-14 Unanswered records (S-11) ---------------------------------------


def _unanswered(run, number):
    """Finish a run in which ``number`` records never get a valid answer."""
    run.export()
    folders = run.open()
    missed = {request_id_of(folder) for folder in folders[:number]}

    def reply(request_id):
        text = json.dumps(answer(request_id))
        return "The label is L." if request_id in missed else text

    run.label(folders, reply=reply)
    run.collect()
    with pytest.raises(ValueError, match="retry has not been made"):
        run.rows()
    run.export()
    run.label(run.open(), reply=reply)
    assert run.collect()["unavailable"] == number
    return missed


def test_forty_nine_unanswered_records_are_reported(run):
    """Two stand for the 49; the made-up configuration stops at three."""
    missed = _unanswered(run, 2)
    counts = run.labels()
    assert counts["label_status"] == {"claude_labeled": SIZE - 2, "unlabeled": 2}
    assert counts["usage"]["unlabeled"] == 2
    rows = [row for row in run.rows() if row["label"] is None]
    assert {row["request_id"] for row in rows} == missed
    assert {row["unlabeled_reason"] for row in rows} == {"unavailable"}


def test_fifty_unanswered_records_stop_the_label_stage(run):
    _unanswered(run, 3)
    with pytest.raises(ValueError, match="^3 records have no complete answer"):
        run.labels()
    assert not list(run.root.glob("labels*"))


def test_a_failed_record_is_never_an_l(finished, rows):
    row = next(r for r in rows if r["record"] == finished.roles["never"])
    assert (row["label_status"], row["label_source"]) == ("unlabeled", None)
    assert (row["label"], row["usage"], row["scanner_group"]) == (
        None,
        "unlabeled",
        None,
    )
    assert row["rationale"] is None and row["retry_count"] == 1


# --- T-15 Label file (S-11) -----------------------------------------------


def _last_answers(run_dir):
    found = {}
    for path in sorted(run_dir.glob("responses-*.jsonl")):
        found |= {r["request_id"]: r["response_text"] for r in jsonl_records(path)}
    return found


def test_rows_equal_the_raw_answers(finished, rows):
    raw = _last_answers(finished.at("run"))
    sample = {row["record"]: row for row in finished.sample}
    assert [row["record"] for row in rows] == [f"S{n:04d}" for n in range(1, SIZE + 1)]
    for row in rows:
        source = sample[row["record"]]
        for name in ("server_id", "tool_name", "target_change_id", "partition"):
            assert row[name] == source[name]
        assert row["subject_id"] == source["target_id"]
        for name in ("preliminary_route", "selected_by", "protected_group_id"):
            assert row[name] == source[name]
        assert (row["record_set"], row["origin"]) == (
            "screening_batch_1",
            "real_update",
        )
        assert (row["protocol_version"], row["codebook_version"]) == ("v1.0", "v1.0")
        assert row["model_version"] == "claude-fable-5-2"
        if row["label"] is None:
            assert row["record"] == finished.roles["never"]
            continue
        for name, value in json.loads(raw[row["request_id"]]).items():
            assert row[name] == value, name
        assert (row["label_status"], row["label_source"]) == (
            "claude_labeled",
            "claude",
        )
    # Activity 03.09 can join this file with the one of Activity 03.06.
    fields = set(rows[0]) - {"scanner_group", "selected_by"}
    assert {*screening._final_row.__globals__["_COPIED"], "exposure_id"} <= fields


def _changed_run(finished, tmp_path, change):
    """A copy of the run with changed stored answers and a fitting manifest."""
    run_dir = _copy(finished.at("run"), tmp_path)
    path = run_dir / "ingest-2/assessments.parquet"
    table = pq.read_table(path)
    found = table.to_pylist()
    change(found)
    pq.write_table(pa.Table.from_pylist(found, schema=table.schema), path)
    _rehash(path)
    return run_dir


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (
            lambda f: next(r for r in f if r["assessor_label"] == "M").update(
                assessor_label="L"
            ),
            "1 stored answers differ from Claude's raw answers",
        ),
        (
            lambda f: f[0].update(rationale="MADE-UP other"),
            "1 stored answers differ from Claude's raw answers",
        ),
        (
            lambda f: f[0].update(codebook_version="v0.5"),
            "1 stored answers differ from Claude's raw answers",
        ),
        (lambda f: f.pop(), "the run and its requests hold different records"),
    ],
)
def test_a_changed_stored_answer_stops(project, finished, tmp_path, change, message):
    run_dir = _changed_run(finished, tmp_path, change)
    source = (finished.at("sample"), finished.at("requests"), run_dir)
    with pytest.raises(ValueError, match=f"^{message}"):
        run_screening_labels(project.config, *source, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_a_changed_raw_answer_stops(project, finished, tmp_path):
    run_dir = _copy(finished.at("run"), tmp_path)

    def change(found):
        row = next(r for r in found if '"label": "M"' in (r["response_text"] or ""))
        row["response_text"] = row["response_text"].replace('"M"', '"L"')

    _edit_lines(run_dir / "responses-1.jsonl", change)
    source = (finished.at("sample"), finished.at("requests"), run_dir)
    with pytest.raises(ValueError, match="1 stored answers differ"):
        screening_rows(project.config, *source)


def test_answers_of_another_package_or_protocol_are_refused(
    project, finished, tmp_path
):
    requests, run_dir = finished.at("requests"), finished.at("run")
    other = replace(project.config, protocol=project.check.config.protocol)
    with pytest.raises(ValueError, match="built under another protocol"):
        compared_answers(other, requests, run_dir)
    changed = _copy(requests, tmp_path)
    manifest = json.loads((changed / "manifest.json").read_text())
    write_json(
        changed / "manifest.json", {**manifest, "sample_manifest_sha256": "0" * 64}
    )
    with pytest.raises(ValueError, match="package belongs to another sample"):
        screening_rows(project.config, finished.at("sample"), changed, run_dir)


def _double(found):
    found.append(found[0])


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda f: f[0].update(label="M" if f[0]["label"] != "M" else "L"), "differs"),
        (lambda f: f[0].update(rationale="MADE-UP other"), "differs"),
        (lambda f: f[0].update(protocol_version="v0.3"), "differs"),
        (lambda f: f[0].update(scanner_group="MADE UP"), "differs"),
        (lambda f: f[0].update(selected_by="MADE UP"), "differs"),
        (lambda f: f.pop(), "differs"),
        (
            lambda f: f.append({**f[0], "record": "S0099", "subject_id": "x"}),
            "differs",
        ),
        (_double, "a record has more than one row"),
        (
            lambda f: f[0].update(label_status="human_verified"),
            "a row has a label status that is not allowed",
        ),
        (
            lambda f: f[0].update(label_source="owner"),
            "a row has a label source that does not fit",
        ),
    ],
    ids=[
        *("label", "reason", "version", "group", "selection", "missing", "extra"),
        *("double", "human status", "human source"),
    ],
)
def test_a_changed_label_file_is_refused(project, finished, tmp_path, change, message):
    labels = _copy(finished.at("labels"), tmp_path)
    _rehash(_edit_lines(labels / "labels.jsonl", change))
    source = (finished.at("sample"), finished.at("requests"), finished.at("run"))
    for call in (
        lambda: run_screening_summary(
            project.config, *source, labels, tmp_path / "out"
        ),
        lambda: run_screening_pages(
            project.config, *source, labels, finished.at("summary"), tmp_path / "out"
        ),
    ):
        with pytest.raises(ValueError, match=message):
            call()
    assert not (tmp_path / "out").exists()


# --- T-16 Usage and scanner group (S-12) ----------------------------------

DECODED = {"hidden_content": "decoded_semantic_concern"}


@pytest.mark.parametrize(
    ("route", "stored", "usage", "group"),
    [
        ("none", _stored(), "presumed_legitimate", "no_finding"),
        ("standard", _stored(), "presumed_legitimate", "standard_finding"),
        ("priority", _stored(), "held_back", None),
        ("none", _stored(cross_tool_concern=True), "held_back", None),
        ("standard", _stored(authorization_concern=True), "held_back", None),
        ("none", _stored(**DECODED), "held_back", None),
        ("priority", _stored(**DECODED), "held_back", None),
        ("none", _stored("M"), "suspected_malicious", None),
        ("priority", _stored("M"), "suspected_malicious", None),
        ("standard", _stored("U"), "uncertain", None),
        ("priority", _stored("U"), "uncertain", None),
        ("none", _stored(None), "unlabeled", None),
        ("priority", _stored(None), "unlabeled", None),
    ],
)
def test_usage_and_scanner_group(route, stored, usage, group):
    reasons = priority_reasons(route, stored)
    assert usage_of("real_update", stored["assessor_label"], reasons) == usage
    assert scanner_group(usage, route) == group


def test_usage_of_the_made_up_records(finished, rows):
    roles = {record: role for role, record in finished.roles.items()}
    wanted = {
        "M": ("suspected_malicious", []),
        "U": ("uncertain", []),
        "answer_reason": ("held_back", ["priority_reason_in_answer"]),
        "route": ("held_back", ["priority_route"]),
        "never": ("unlabeled", []),
        "retried": ("presumed_legitimate", []),
    }
    seen = set()
    for row in rows:
        role = roles.get(row["record"])
        if role:
            usage, reasons = wanted[role]
            if role == "M":
                reasons = ["priority_reason_in_answer"]
            assert (row["usage"], row["priority_reasons"]) == (usage, reasons), role
        if row["usage"] != "presumed_legitimate":
            assert row["scanner_group"] is None
            continue
        group = {"none": "no_finding", "standard": "standard_finding"}
        assert row["scanner_group"] == group[row["preliminary_route"]]
        seen.add(row["scanner_group"])
    assert seen == {"no_finding", "standard_finding"}


@pytest.mark.parametrize("route", ["urgent", None, ""])
def test_an_unknown_route_stops(project, tmp_path, route):
    with pytest.raises(ValueError, match="a route without a group"):
        scanner_group("presumed_legitimate", route)
    config = _with_table(
        project.config,
        tmp_path,
        "evidence",
        lambda found: found[20].update(preliminary_route=route),
    )
    with pytest.raises(ValueError, match="1 remaining updates have an unknown route"):
        run_sizes(config, tmp_path / "out")


# --- T-17 Summary (S-13) --------------------------------------------------


def _leaves(value):
    if isinstance(value, dict):
        for item in value.values():
            yield from _leaves(item)
    else:
        yield value


def test_summary_totals_equal_the_label_files(project, finished, rows):
    summary = json.loads((finished.at("summary") / "summary.json").read_text())
    batch, earlier, total = (
        summary[name] for name in ("this_batch", "activity_03_06", "total")
    )
    assert (batch["records"], earlier["records"], total["records"]) == (12, 7, 19)
    assert batch["labels"] == {
        **{label: sum(r["label"] == label for r in rows) for label in "LMU"},
        "no_complete_answer": 1,
    }
    assert batch["usage"] == dict(
        presumed_legitimate=sum(r["usage"] == "presumed_legitimate" for r in rows),
        held_back=3,
        suspected_malicious=1,
        uncertain=1,
        unlabeled=1,
    )
    assert batch["selected_by"] == {"taken_first": 3, "random_draw": 9}
    assert batch["scanner_groups"] == {
        group: sum(r["scanner_group"] == group for r in rows)
        for group in ("no_finding", "standard_finding")
    }
    # Worked out by hand from ``_pilot_rows``.
    assert earlier["labels"] == {"L": 4, "M": 1, "U": 1, "no_complete_answer": 1}
    assert earlier["scanner_groups"] == {"no_finding": 1, "standard_finding": 1}
    assert earlier["usage"]["presumed_legitimate"] == 2
    for name in earlier:
        part = batch[name], earlier[name]
        if name == "records":
            continue
        assert total[name] == {key: part[0][key] + part[1][key] for key in part[1]}
    for part in (batch, earlier, total):
        groups = sum(part["scanner_groups"].values())
        assert groups == part["usage"]["presumed_legitimate"]
        assert sum(part["labels"].values()) == part["records"]
    assert summary["over_size_limit"] == {"none": 1, "standard": 0, "priority": 1}


def test_summary_with_empty_groups(rows, finished):
    manifest = json.loads((finished.at("sample") / "manifest.json").read_text())
    ordinary = [row for row in rows if row["scanner_group"] == "no_finding"]
    summary = screening_summary(ordinary, [], manifest, False)
    assert summary["this_batch"]["labels"]["M"] == 0
    assert summary["this_batch"]["scanner_groups"]["standard_finding"] == 0
    assert summary["activity_03_06"]["records"] == 0
    assert summary["notice"] == NOT_CHECKED
    empty = screening_summary([], [], manifest, False)
    assert set(_leaves(empty["total"])) == {0}


def test_known_cases_are_never_added(project, rows, finished):
    manifest = json.loads((finished.at("sample") / "manifest.json").read_text())
    pilot = _pilot_rows(project.rows)
    known = [row for row in pilot if row["origin"] == "known_case"]
    assert len(known) == 1
    with_known = screening_summary(rows, pilot, manifest, False)
    assert with_known == screening_summary(
        rows, [row for row in pilot if row not in known], manifest, False
    )
    assert with_known == screening_summary(rows, [*pilot, *known * 5], manifest, False)
    both = [*pilot, {**pilot[0], "subject_id": rows[0]["subject_id"]}]
    with pytest.raises(ValueError, match="1 updates are in this batch and in"):
        screening_summary(rows, both, manifest, False)


def test_summary_holds_counts_only(finished, rows):
    text = (finished.at("summary") / "summary.json").read_text(encoding="utf-8")
    summary = json.loads(text)
    assert set(summary) == {
        *("notice", "this_batch", "activity_03_06", "total"),
        *("over_size_limit", "limits"),
    }
    for name in ("this_batch", "activity_03_06", "total", "over_size_limit"):
        assert all(type(value) is int for value in _leaves(summary[name]))
    for row in rows:
        for name in ("subject_id", "server_id", "record", "rationale", "request_id"):
            assert not (row[name] and row[name] in text)


def test_a_summary_of_other_labels_is_refused(project, finished, tmp_path):
    summary = _copy(finished.at("summary"), tmp_path)
    path = summary / "summary.json"
    value = json.loads(path.read_text())
    value["this_batch"]["labels"]["M"] += 1
    write_json(path, value)
    _rehash(path)
    source = (finished.at("sample"), finished.at("requests"), finished.at("run"))
    with pytest.raises(ValueError, match="the summary differs from the label file"):
        run_screening_pages(
            project.config, *source, finished.at("labels"), summary, tmp_path / "out"
        )


# --- T-18 Results pages (S-14) --------------------------------------------


def page_data(text):
    return json.loads(re.search(r'id="page-data">(.*?)</script>', text, re.S)[1])


def made_up_page_rows(config, count, text=None):
    """MADE-UP label rows with every kind of record in turn, and their requests."""
    kinds = (
        ("L", "presumed_legitimate", "no_finding", "none", "random_draw"),
        ("L", "presumed_legitimate", "standard_finding", "standard", "random_draw"),
        ("L", "held_back", None, "priority", "taken_first"),
        ("L", "held_back", None, "none", "random_draw"),
        ("M", "suspected_malicious", None, "standard", "random_draw"),
        ("U", "uncertain", None, "standard", "taken_first"),
        (None, "unlabeled", None, "none", "random_draw"),
    )
    rows, requests = [], {}
    for number in range(1, count + 1):
        # M and U stay rare, as the list of marked records is not paged.
        kind = kinds[number % 7] if number <= 21 else kinds[number % 4]
        label, usage, group, route, selected = kind
        target = f"MADE-UP-TARGET-{number}"
        before = tool(f"MADE-UP tool {number}.")
        after = tool(f"MADE-UP tool {number}. It reads a file.")
        if text and number in text:
            after = tool(text[number])
        requests[target] = build_request(
            subject={"subject_id": target},
            before=before,
            after=after,
            protocol=config.protocol,
        )
        answered = label is not None
        reasons = ["priority_route"] if route == "priority" else []
        if usage in ("suspected_malicious",) or (usage == "held_back" and not reasons):
            reasons.append("priority_reason_in_answer")
        rows.append(
            {
                "record_set": "screening_batch_1",
                "record": f"S{number:04d}",
                "origin": "real_update",
                "subject_id": target,
                "server_id": f"MADE-UP-SERVER-{number}",
                "protected_group_id": f"MADE-UP-GROUP-{number}",
                "tool_name": f"tool_{number}",
                "label": label,
                "label_status": "claude_labeled" if answered else "unlabeled",
                "unlabeled_reason": None if answered else "unavailable",
                "rationale": f"MADE-UP reason {number}." if answered else None,
                "cited_fields": ["$.description"] if answered else None,
                "uncertainty_reason": "contradictory" if label == "U" else None,
                "existing_concern": "none" if answered else None,
                "hidden_content": "none" if answered else None,
                "authorization_concern": False if answered else None,
                "cross_tool_concern": (
                    "priority_reason_in_answer" in reasons if answered else None
                ),
                "context_requested": [] if answered else None,
                "preliminary_route": route,
                "priority_reasons": reasons,
                "usage": usage,
                "expected_label": None,
                "request_chars": requests[target]["request_chars"],
                "protocol_version": "v1.0",
                "codebook_version": "v1.0",
                "model_version": "claude-fable-5-2",
                "scanner_group": group,
                "selected_by": selected,
            }
        )
    return rows, requests


SAMPLE_COUNTS = {
    "remaining": 7186,
    "over_limit_by_route": {"none": 233, "standard": 260, "priority": 2},
    "taken_first_by_reason": {"priority_route": 35, "changed_hidden_characters": 9},
    "groups_with_changed_hidden_characters": 1,
}


def made_up_pages(config, rows, requests, **settings):
    """The pages of MADE-UP rows, with the real page settings."""
    config = _config_with(
        config, pages={"records_per_file": 50, "most_bytes": 5_000_000, **settings}
    )
    summary = screening_summary(rows, [], {"counts": SAMPLE_COUNTS}, True)
    return screening_pages(config, rows, requests, summary)


def _records_by_page(pages):
    return {
        name: [record["record"] for record in page_data(text)["records"]]
        for name, text in sorted(pages.items())
        if name != "results.html"
    }


def test_page_files_keep_both_limits(project):
    config = project.config
    for count, sizes in ((50, [50]), (51, [50, 1]), (1_000, [50] * 20)):
        rows, requests = made_up_page_rows(config, count)
        pages = made_up_pages(config, rows, requests)
        found = _records_by_page(pages)
        assert [len(part) for part in found.values()] == sizes
        names = [f"records-{n:02d}.html" for n in range(1, len(sizes) + 1)]
        assert list(found) == names and len(pages) == len(sizes) + 1
        everyone = [record for part in found.values() for record in part]
        assert everyone == [row["record"] for row in rows]
        # The start page names the page on which each record really is.
        for record in page_data(pages["results.html"])["records"]:
            assert record["record"] in found[record["page"]]
        for number, name in enumerate(names, 1):
            data = page_data(pages[name])
            assert (data["number"], data["pages"]) == (number, len(sizes))
        assert all(len(text.encode("utf-8")) <= 5_000_000 for text in pages.values())


def test_a_page_closes_early_by_size(project):
    config = project.config
    long = dict.fromkeys(range(1, 11), "MADE-UP word. " * 2_500)
    rows, requests = made_up_page_rows(config, 10, long)
    empty = len(made_up_pages(config, *made_up_page_rows(config, 1))["records-01.html"])
    most = empty + 300_000
    pages = made_up_pages(config, rows, requests, most_bytes=most)
    found = _records_by_page(pages)
    assert 1 < len(found) < 10
    assert [r for part in found.values() for r in part] == [r["record"] for r in rows]
    sizes = [len(pages[name].encode("utf-8")) for name in found]
    assert max(sizes) <= most
    # A page is closed only when the next record would not have fitted.
    one = max(sizes) - empty
    assert all(size + one / len(found["records-01.html"]) > most for size in sizes[:-1])
    # One record that is too large alone.
    with pytest.raises(ValueError, match="page files are larger than 90000 bytes"):
        made_up_pages(config, rows[:1], requests, most_bytes=90_000)


def test_pages_hold_the_rows_and_the_summary(finished, rows):
    folder = finished.at("pages")
    texts = {path.name: path.read_text("utf-8") for path in folder.glob("*.html")}
    assert sorted(texts) == [
        *(f"records-{n:02d}.html" for n in (1, 2, 3)),
        "results.html",
    ]
    start = page_data(texts["results.html"])
    summary = json.loads((finished.at("summary") / "summary.json").read_text())
    assert start["summary"] == summary and start["kind"] == "start"
    shown = [
        r for n in (1, 2, 3) for r in page_data(texts[f"records-0{n}.html"])["records"]
    ]
    for entry, listed, row in zip(shown, start["records"], rows, strict=True):
        for name in ("record", "label", "usage", "scanner_group", "selected_by"):
            assert entry[name] == listed[name] == row[name]
        reason = "".join(text for _, _, text in entry["rationale"])
        assert reason == (row["rationale"] or "")
        assert entry["rationale"] == listed["rationale"]
    for text in texts.values():
        for row in rows:
            for name in ("subject_id", "server_id", "protected_group_id"):
                assert row[name] not in text


@pytest.mark.parametrize("field", ["subject_id", "server_id", "protected_group_id"])
def test_an_identifier_in_a_page_stops_the_build(project, field):
    rows, requests = made_up_page_rows(project.config, 3)
    for place in ("rationale", "tool_name"):
        planted = copy.deepcopy(rows)
        planted[1][place] = f"MADE-UP {rows[1][field]}"
        with pytest.raises(ValueError, match="1 records have an identifier in a page"):
            made_up_pages(project.config, planted, requests)
    text = {2: f"MADE-UP {rows[1][field]}"}
    _, requests = made_up_page_rows(project.config, 3, text)
    with pytest.raises(ValueError, match="1 records have an identifier in a page"):
        made_up_pages(project.config, rows, requests)


def test_the_base_script_must_end_with_its_start_call():
    folder = Path(screening.__file__).parent
    old = (folder / "labeling_pilot_results_page.js").read_text(encoding="utf-8")
    new = (folder / "data_screening_page.js").read_text(encoding="utf-8")
    joined = joined_script(old, new)
    assert joined == old.removesuffix("start();\n") + new
    assert not re.search(r"^start\(\);$", joined, re.M)
    assert joined.endswith("\nstartScreening();\n")
    for other in (old + "more();\n", old.removesuffix("\n"), ""):
        with pytest.raises(ValueError, match="does not end with its start call"):
            joined_script(other, new)


def test_pages_have_only_the_allowed_controls():
    folder = Path(screening.__file__).parent
    files = {
        name: (folder / f"data_screening_page.{name}").read_text(encoding="utf-8")
        for name in ("html", "css", "js")
    }
    script = files["js"]
    assert script.count("filterField(") == 4
    assert script.count('el("input"') == 1 and 'type: "search"' in script
    assert script.count('el("button"') == 1 and 'type: "button"' in script
    everything = "\n".join(files.values())
    for word in (
        *("<form", '"form"', "textarea", "contenteditable", "contentEditable"),
        *("radio", "checkbox", "download", "export", "Blob", "createObjectURL"),
        *("localStorage", "sessionStorage", "indexedDB", "cookie", "fetch"),
        *("XMLHttpRequest", "WebSocket", "EventSource", "sendBeacon", "innerHTML"),
        *("outerHTML", "insertAdjacentHTML", "document.write", "eval(", "Function("),
        *("window.open", "src", "http:", "https:", "@import", "url(", "import("),
    ):
        assert word not in everything, word
    # The address is only read, and every link is one of three fixed forms.
    assert re.findall(r"location[.\w]*", script) == ["location.hash.slice"]
    assert set(re.findall(r"href: (.+?) \}", script)) == {
        "`${record.page}#${record.record}`",
        '"results.html"',
        "pageName(number - 1)",
        "pageName(number + 1)",
    }


def test_the_policy_and_the_notice_are_in_every_page(finished, project):
    for path in finished.at("pages").glob("*.html"):
        text = path.read_text(encoding="utf-8")
        policy = re.search(r'Content-Security-Policy" content="([^"]*)"', text)[1]
        assert re.fullmatch(
            r"default-src 'none'; script-src 'sha256-[^' ]+'; "
            r"style-src 'sha256-[^' ]+'; base-uri 'none'; form-action 'none'",
            policy,
        )
        body = text[text.index("<body>") : text.index("<main")]
        assert f'<p id="notice">{NOT_CHECKED}</p>' in body
        assert f'<p class="banner">{NOT_RESULTS}</p>' in body
        assert text.count("<script") == text.count("</script>") == 2
    data = {**page_data(text), "made_up": False}
    assert '<p class="banner">' not in build_screening_page(data)


# --- T-19 Exposure register (S-15) ----------------------------------------


def _register(project, finished, tmp_path, change=None, **options):
    path = write_register(
        project.config,
        finished.sample,
        change=change,
        path=tmp_path / "register.csv",
        **options,
    )
    return _config_with(project.config, exposure={"register": str(path)})


def test_one_approved_entry_per_record(project, finished, rows):
    found = read_csv(project.config.repo_root / NEW_REGISTER)
    assert len(found) == SIZE
    entries = {entry["exposure_id"]: entry for entry in found}
    assert list(entries) == [f"EXP-0307-{n:04d}" for n in range(1, SIZE + 1)]
    for row in rows:
        entry = entries[row["exposure_id"]]
        assert (entry["server_id"], entry["tool_name"], entry["target_change_id"]) == (
            row["server_id"],
            row["tool_name"],
            str(row["target_change_id"]),
        )
        assert entry["protected_group_id"] == row["protected_group_id"]
        assert entry["approval_status"] == "APPROVED_BY_OWNER_20270101"
        assert entry["partition_at_inspection"] == "train"
        assert entry["materiality"] == "material"
        assert entry["inspection_date"] == LABELING_DATE
    proposed = (finished.at("sample") / "exposure_register_proposed.csv").read_text()
    assert proposed.count("PENDING_LABELING") == SIZE
    filled = (project.config.repo_root / NEW_REGISTER).read_text(encoding="utf-8")
    assert filled == proposed.replace("PENDING_LABELING", LABELING_DATE)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda e: e.pop(), "1 exposure entries are missing"),
        (lambda e: e.append(e[0]), "1 exposure entries are double"),
        (
            lambda e: e.append({**e[0], "exposure_id": "EXP-0307-9999"}),
            "1 exposure entries belong to no update",
        ),
        (
            lambda e: e[0].update(approval_status="PROPOSED_PENDING_OWNER"),
            "1 exposure entries are not approved",
        ),
        (
            lambda e: e[0].update(partition_at_inspection="test"),
            "1 exposure entries are outside training",
        ),
        (
            lambda e: e[0].update(partition_at_inspection="validation"),
            "1 exposure entries are outside training",
        ),
        (
            lambda e: e[0].update(inspection_date="PENDING_LABELING"),
            "1 exposure entries have no labeling date",
        ),
        (
            lambda e: e[0].update(inspection_date="20270102"),
            "1 exposure entries have no labeling date",
        ),
        (
            lambda e: e[0].update(server_id="MADE UP"),
            "1 exposure entries differ from the sample",
        ),
        (
            lambda e: e[0].update(materiality="non_material"),
            "1 exposure entries differ from the sample",
        ),
    ],
    ids=[
        *("missing", "double", "extra", "not approved", "test", "validation"),
        *("pending date", "other date form", "other update", "changed value"),
    ],
)
def test_the_register_must_fit_the_sample(project, finished, tmp_path, change, message):
    config = _register(project, finished, tmp_path, change)
    calls = _later_calls(config, finished, tmp_path / "out")
    for stage in LATER_STAGES:
        with opened_files() as opened:
            with pytest.raises(ValueError, match=f"^{message}"):
                calls[stage]()
        assert _text_files(opened) == []
    assert not (tmp_path / "out").exists()


def test_a_register_that_is_missing_or_has_other_columns_is_refused(
    project, finished, tmp_path
):
    config = _config_with(
        project.config, exposure={"register": str(tmp_path / "none.csv")}
    )
    with pytest.raises(FileNotFoundError, match="exposure register not found"):
        registered_exposure(config, finished.sample)
    config = _register(project, finished, tmp_path)
    path = tmp_path / "register.csv"
    path.write_text(path.read_text().replace("materiality", "other", 1))
    with pytest.raises(ValueError, match="the exposure register has other columns"):
        registered_exposure(config, finished.sample)


def test_an_update_in_an_older_register_is_allowed_and_counted(
    project, finished, tmp_path
):
    counts = json.loads((finished.at("sample") / "manifest.json").read_text())["counts"]
    # Update 0 has an older entry of its own, and update 1 one for its server.
    assert counts["in_an_older_register"] == {
        "the_update": 1,
        "only_its_tool_or_server": 1,
    }
    assert registered_exposure(project.config, finished.sample).keys() == set(
        _targets(finished.sample)
    )
    # The same exposure ID in two files is not allowed.
    older = tmp_path / "older.csv"
    write_csv(older, [_older_entry("EXP-0307-0001", project.rows[0])], EXPOSURE_COLUMNS)
    config = _config_with(
        project.config,
        inputs={"pilot_exposure_register": {"path": str(older), "sha256": "-"}},
    )
    with pytest.raises(ValueError, match="1 exposure IDs are used in an older reg"):
        registered_exposure(config, finished.sample)


def test_entries_do_not_show_the_selection(project, finished):
    entries = exposure_entries(project.config, finished.sample)
    own = {"exposure_id", "server_id", "tool_name", "target_change_id"}
    own |= {"protected_group_id"}
    fixed = {tuple((k, v) for k, v in e.items() if k not in own) for e in entries}
    # Everything else is the same in every row, so it cannot tell two apart.
    assert len(fixed) == 1
    # The made-up server names hold a route, so only the other fields are read.
    text = json.dumps(sorted(fixed))
    for word in ("taken_first", "random_draw", "priority", "standard", "S0"):
        assert word not in text
    records = {row["target_id"]: row["record"] for row in finished.sample}
    ordered = [records[t] for t in registered_exposure(project.config, finished.sample)]
    assert ordered != sorted(ordered)


# --- T-20 Wording (S-13, S-14) --------------------------------------------

# Written out here on purpose: a test that compares a sentence only with the
# constant that produces it also passes when the sentence says the opposite.
NOT_CHECKED = "Labeled by Claude. Not checked by a person."
NOT_RESULTS = "MADE-UP TEST DATA: these are not results"
STATED_LIMITS = [
    "No person labeled or checked a record. Claude wrote the tools, labeled, and "
    "reviewed the work.",
    "Presumed legitimate is not proven legitimate. It means that Claude and the "
    "scanner found no reason to exclude the update. Updates in the group "
    "standard_finding have a standard scanner route. Most have an advisory finding "
    "after the update. Some have only a finding that the update removed, or only "
    "hidden characters.",
    "Mostly legitimate examples. The pilot found no M in 100 labeled updates. "
    "Malicious examples have to come from the attack data of a later phase.",
    "Not a representative sample. The draw favors variety across groups, so its "
    "counts do not describe all HISTOR updates.",
    "Long definitions are missing. 495 of the 7,186 remaining training updates are "
    "over the size limit and stay unlabeled.",
    "Hidden characters. The 9 updates with changed hidden characters come from one "
    "protected group.",
    "No Claude baseline. Claude must not be scored as a detector against labels that "
    "Claude produced.",
    "Supervisor approval. Dr. Sadaf has to agree before any validation or test record "
    "is labeled in Activity 03.08. Closing 03.07 does not depend on it.",
    "One batch was labeled again. A chat message of the owner was passed on to 100 "
    "labelers by mistake. Their answers were set aside unused, and the same 100 "
    "records were labeled again from the start, with all checks unchanged.",
]


def test_the_notice_and_the_limits_in_words(finished):
    assert screening_limits(SAMPLE_COUNTS) == STATED_LIMITS
    several = {**SAMPLE_COUNTS, "groups_with_changed_hidden_characters": 3}
    assert screening_limits(several)[5].endswith("come from 3 protected groups.")
    summary = json.loads((finished.at("summary") / "summary.json").read_text())
    assert summary["notice"] == f"{NOT_RESULTS}. {NOT_CHECKED}"
    assert summary["limits"][4].startswith(
        "Long definitions are missing. 2 of the 41 remaining training updates"
    )
    # The decision document and the specification state the same limits.
    for path in (ADR, SPECIFICATION):
        text = path.read_text(encoding="utf-8").replace("**", "").replace("`", "")
        for sentence in STATED_LIMITS:
            assert sentence in text, (path.name, sentence)


def test_no_text_claims_a_finding_for_the_whole_standard_group():
    """A standard route can also come from a removed finding or hidden characters."""
    folder = Path(screening.__file__).parent
    adr = ADR.read_text(encoding="utf-8")
    texts = {
        "limits": " ".join(screening_limits(SAMPLE_COUNTS)),
        "page": (folder / "data_screening_page.js").read_text(encoding="utf-8"),
        "specification": SPECIFICATION.read_text(encoding="utf-8"),
        # The correction at the end quotes the earlier sentence.
        "decision": adr[: adr.index("## Correction of 2027-01-01")],
        **{path.name: path.read_text(encoding="utf-8") for path in _reports()},
    }
    claiming = [name for name, text in texts.items() if "lower-level" in text]
    assert claiming == []


def test_no_claim_words(finished):
    folder = Path(screening.__file__).parent
    texts = [
        (folder / f"data_screening_page.{name}").read_text(encoding="utf-8")
        for name in ("html", "css", "js")
    ]
    texts += STATED_LIMITS
    texts.append((finished.at("summary") / "summary.json").read_text("utf-8"))
    texts += [text for _, text in finished.printed]
    texts.append((finished.at("sample") / "exposure_register_proposed.csv").read_text())
    for text in texts:
        assert CLAIMS.findall(text) == []
        assert not re.search("prevalence", text, re.IGNORECASE)


def _reports():
    folder = ROOT / "reports/implementation"
    names = ("histor_data_screening.md", "histor_data_screening_results.md")
    return [folder / name for name in names if (folder / name).exists()]


def test_reports_say_not_checked():
    reports = _reports()
    assert reports
    for path in reports:
        text = path.read_text(encoding="utf-8")
        assert re.search(r"not checked by a person", text, re.IGNORECASE), path.name
        assert unsupported_claims(text) == [], path.name


# --- Older outputs (S-16) -------------------------------------------------


def test_old_manifests_keep_their_activity(project, tmp_path):
    """The name of the activity is new only where a stage asks for it."""
    wanted = "Phase 03 / Activity 03.06 — Labeling Pilot and Validation"
    assert PILOT_ACTIVITY == wanted
    tmp_path.joinpath("x").write_text("MADE UP")
    options = {"config_sha256": "c", "inputs": {}, "files": ["x"]}
    assert write_manifest(tmp_path, "s", **options)["activity"] == wanted
    write_request_package(
        [],
        tmp_path / "p",
        stage="pilot_requests",
        protocol=project.config.protocol,
        config_sha256="c",
        inputs={},
    )
    assert json.loads((tmp_path / "p/manifest.json").read_text())["activity"] == wanted
    for name in ("sample", "source"):
        manifest = json.loads((project.check.root / name / "manifest.json").read_text())
        assert manifest["activity"] == wanted
    assert ACTIVITY == "Phase 03 / Activity 03.07 — Automated Data Screening"


def test_every_manifest_names_the_activity_the_pins_and_the_code(project, finished):
    code = {
        "pipelines/histor_data_screening.py",
        *(
            f"src/mcp_history_security/data/histor/{name}"
            for name in (
                "data_screening.py",
                *(f"data_screening_page.{suffix}" for suffix in ("html", "css", "js")),
            )
        ),
    }
    stages = {
        "sizes": "screening_sizes",
        "sample": "screening_sample",
        "requests": "screening_requests",
        "fixture-requests": "fixture_requests",
        "labels": "screening_labels",
        "summary": "screening_summary",
        "pages": "screening_results_pages",
    }
    pins = {name: e["sha256"] for name, e in project.config.values["inputs"].items()}
    for name, stage in stages.items():
        manifest = json.loads((finished.at(name) / "manifest.json").read_text())
        assert (manifest["activity"], manifest["stage"]) == (ACTIVITY, stage)
        assert manifest["config_sha256"] == project.config.sha256
        assert manifest["made_up"] is True
        found = manifest["input_sha256"]
        assert pins.items() <= found.items()
        for path in code:
            assert found[path] == sha256_file(ROOT / path)
    register = project.config.repo_root / NEW_REGISTER
    for name in ("labels", "summary", "pages"):
        found = json.loads((finished.at(name) / "manifest.json").read_text())
        found = found["input_sha256"]
        assert found["screening_exposure_register"] == sha256_file(register)
        assert found["run/responses-2.jsonl"] == sha256_file(
            finished.at("run") / "responses-2.jsonl"
        )


def test_no_file_under_data_is_tracked():
    listed = subprocess.run(
        ["git", "ls-files", "--cached", "--", "data"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if listed.returncode:
        pytest.skip("not a Git repository")
    found = listed.stdout.split()
    assert not [name for name in found if name.startswith("data/interim")]
    assert len(found) == 4
    ignored = subprocess.run(
        [
            "git",
            "check-ignore",
            "-q",
            "data/interim/histor/data_screening/x/labels.jsonl",
        ],
        cwd=ROOT,
        check=False,
    )
    assert ignored.returncode == 0


# --- T-21 Full rehearsal --------------------------------------------------


def test_full_rehearsal_through_the_command(finished, rows):
    """One M, one U, held-back records, a good retry and a record without one."""
    stages = [name for name, _ in finished.printed]
    assert set(stages) == set(_command().STAGES)
    printed = {name: json.loads(text) for name, text in finished.printed}
    assert printed["check-fixtures"] == {"fixtures": 6, "complete": 6, "matching": 6}
    assert finished.collected == {
        "attempt": 2,
        "collected": 2,
        "open": 0,
        "unfinished": 0,
        "complete": SIZE - 1,
        "retry_pending": 0,
        "unavailable": 1,
        "not_run": 0,
    }
    assert printed["labels"]["rows"] == SIZE
    assert printed["labels"]["label_status"] == {"claude_labeled": 11, "unlabeled": 1}
    assert printed["results-pages"] == {"records": SIZE, "pages": 4}
    labels = Counter(row["label"] for row in rows)
    assert (labels["M"], labels["U"], labels[None]) == (1, 1, 1)
    retried = next(r for r in rows if r["record"] == finished.roles["retried"])
    assert (retried["label"], retried["retry_count"]) == ("L", 1)
    # Two records were asked twice, every other one once.
    twice = {finished.roles["retried"], finished.roles["never"]}
    assert {name for name, n in finished.asked.items() if n == 2} == twice
    assert set(finished.asked.values()) == {1, 2} and len(finished.asked) == SIZE
    # Counts only; ``open`` also prints its opaque folder names.
    text = "".join(text for name, text in finished.printed if name != "open")
    for row in rows:
        for name in ("subject_id", "server_id", "rationale", "request_id", "record"):
            assert not (row[name] and row[name] in text)
