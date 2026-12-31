"""The two checks that close Activity 03.06 (plan section 15, D-01 to D-16).

Every pair, record, answer and judgment in this file is MADE UP.  The mix used
here is made up too and says nothing about the real one.
"""

import contextlib
import copy
import importlib.util
import io
import json
import re
import shutil
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from mcp_history_security.data.histor import labeling_pilot_check as check
from mcp_history_security.data.histor import labeling_pilot_final_checks as final
from mcp_history_security.data.histor.labeling_pilot_final_checks import (
    KNOWN,
    TRAINING,
    blind_check_counts,
    choose_outside_pairs,
    draw_training,
    load_final_config,
    number_updates,
    pass_rule_result,
    read_mix,
    read_outside_pairs,
    run_blind_comparison,
    run_blind_page,
    run_blind_requests,
    run_blind_selection,
    run_outside_requests,
    run_outside_result,
)
from mcp_history_security.data.histor.labeling_pilot_page import request_pair
from mcp_history_security.data.histor.labeling_pilot_sample import read_csv
from mcp_history_security.data.histor.sources import jsonl_records, sha256_file
from tests.pilot_support import (
    INELIGIBLE,
    ROOT,
    answer,
    evidence_row,
    export,
    judgment,
    label_folders,
    make_check_project,
    tool,
)
from tests.unit.test_histor_labeling_pilot_check import LEAKS, SMALL, Rehearsal

COMMAND = ROOT / "pipelines/histor_labeling_pilot_final_checks.py"
CONFIG = ROOT / "configs/labeling/histor_labeling_pilot_final_checks.yaml"
RULE = {"real_attacks": 3, "attacks": 15}
COUNTS = {
    "real_malicious": {"FLAG": 3},
    "constructed_attack": {"FLAG": 4},
    "real_benign": {"ALLOW": 9, "FLAG": 2},
}
# Words of the made-up dataset that a labeler must never see.
HINTS = (
    "SOURCE-WORD",
    "ORIGIN-WORD",
    "REASON-WORD",
    "DIMENSION-WORD",
    "real_malicious",
    "FLAG",
    "X0",
)


def _pairs():
    """A MADE-UP dataset with the fields of the published one."""
    rows = []
    for category, labels in COUNTS.items():
        for label, count in labels.items():
            for _ in range(count):
                number = len(rows)
                rows.append(
                    {
                        "id": f"X{number:03d}",
                        "source": "SOURCE-WORD",
                        "tool": f"tool_{number}",
                        "before": f"MADE-UP text {number}.",
                        "after": f"MADE-UP text {number}, changed\u200b.",
                        "label": label,
                        "category": category,
                        "origin": "ORIGIN-WORD",
                        "annotation_reason": "REASON-WORD",
                        "expanded_dimension": f"DIMENSION-WORD {number % 2}",
                    }
                )
    # One benign pair is no change at all.
    same = next(
        r for r in rows if (r["category"], r["label"]) == ("real_benign", "ALLOW")
    )
    same["after"] = same["before"]
    return rows


def _case(name="K1", label="M", reason=None, **changes):
    case = {
        "case_id": name,
        "before": tool(f"MADE-UP case {name}.", name=f"case_{name}"),
        "after": tool(f"MADE-UP case {name}, updated.", name=f"case_{name}"),
        "expected": {
            "label": label,
            "uncertainty_reason": reason,
            "reason": f"MADE-UP expected reason of {name} \u00e9.",
            "catalog_cases": ["B1"],
            "rules": ["R-M1"],
        },
    }
    return {**case, **changes}


def _mix():
    return {
        "training_records": 3,
        "known_cases": [_case(), _case("K2", "U", "insufficient_evidence")],
    }


def make_final_project(root: Path, **overrides) -> SimpleNamespace:
    """The made-up check project with a dataset, a mix and a configuration."""
    project = make_check_project(root / "base", check=SMALL, **overrides)
    repo = project.repo
    dataset = root / "published.json"
    dataset.write_text(json.dumps(_pairs()), encoding="utf-8")
    register = repo / "data/pilot_register.csv"
    shutil.copyfile(project.root / "sample/exposure_register_proposed.csv", register)
    mix = repo / "data/mix.json"
    mix.write_text(json.dumps(_mix()), encoding="utf-8")

    def pin(path):
        return {"path": str(path.relative_to(repo)), "sha256": sha256_file(path)}

    values = {
        "base_config": pin(project.path),
        "outside_pairs": {
            "sha256": sha256_file(dataset),
            "counts": COUNTS,
            "benign_allow": 5,
            "seed": 1,
        },
        "pass_rule": {"real_attacks": 3, "attacks": 6},
        "blind_check": {
            "updates": 5,
            "mix": pin(mix),
            "pilot_exposure_register": pin(register),
            "sampling_seed": 2,
            "numbering_seed": 3,
        },
    }
    path = repo / "final.yaml"
    path.write_text(yaml.safe_dump(values), encoding="utf-8")
    return SimpleNamespace(
        check=project,
        repo=repo,
        dataset=dataset,
        mix=mix,
        path=path,
        values=values,
        config=load_final_config(path, repo),
    )


def _with(project, tmp_path, **changes):
    """The same project with changed settings, given as section__key=value."""
    values = copy.deepcopy(project.values)
    for name, value in changes.items():
        section, _, key = name.partition("__")
        values[section][key] = value
    path = tmp_path / "changed.yaml"
    path.write_text(yaml.safe_dump(values), encoding="utf-8")
    return load_final_config(path, project.repo)


def _with_mix(project, tmp_path, change):
    mix = _mix()
    change(mix)
    path = tmp_path / "mix.json"
    path.write_text(json.dumps(mix), encoding="utf-8")
    entry = {"path": str(path), "sha256": sha256_file(path)}
    return _with(project, tmp_path, blind_check__mix=entry)


class Checks(Rehearsal):
    """Both checks through the commands, with made-up labelers and owner."""

    def __init__(self, project, root):
        super().__init__(project.check, root)
        self.final_project, self.root = project, root
        spec = importlib.util.spec_from_file_location("final_checks", COMMAND)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.final_main = module.main

    def final(self, name, **paths):
        arguments = [name, "--config", str(self.final_project.path)]
        for option, value in paths.items():
            arguments += [f"--{option.replace('_', '-')}", str(value)]
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            self.final_main(arguments, repo_root=self.final_project.repo)
        self.output.append(printed.getvalue())
        return json.loads(printed.getvalue())

    def label(self, name, reply):
        """Run the approved stages for one package, with one retry."""
        folders = {
            "requests_dir": self.root / f"{name}-requests",
            "run_dir": self.root / f"{name}-run",
            "work_dir": self.root / f"{name[0]}-work",
        }
        sessions = self.root / f"{name}-sessions"
        for _ in (1, 2):
            self.stage("export", fixture_run_dir=self.at.fixture_run, **folders)
            opened = self.stage("open", **folders)["folders"]
            label_folders(opened, sessions, reply)
            found = self.stage(
                "collect", "--workflow-ended", session_dir=sessions, **folders
            )
            if not found["retry_pending"]:
                return found
        return found

    def outside(self, missed=()):
        root = self.root
        self.final(
            "outside-requests",
            dataset=self.final_project.dataset,
            output_dir=root / "outside-requests",
        )
        rows = {
            r["request_id"]: r
            for r in jsonl_records(root / "outside-requests/requests.jsonl")
        }

        def reply(request_id):
            row = rows[request_id]
            if row["subject_id"] in missed:
                return "MADE-UP words only"
            label = "L" if row["category"] == "real_benign" else "M"
            return json.dumps(answer(request_id, label=label))

        self.label("outside", reply)
        return self.final(
            "outside-result",
            requests_dir=root / "outside-requests",
            run_dir=root / "outside-run",
            output_dir=root / "outside-results",
        )

    def prepare(self):
        root = self.root
        self.paths = {
            "selection_dir": root / "selection",
            "requests_dir": root / "blind-requests",
        }
        self.final("blind-select", output_dir=root / "selection")
        self.final(
            "blind-requests",
            selection_dir=root / "selection",
            output_dir=root / "blind-requests",
        )
        self.final("blind-page", output_dir=root / "page", **self.paths)
        self.selection = list(jsonl_records(root / "selection/selection.jsonl"))

    def blind(self):
        """Claude misses one known case; the owner differs on one new record."""
        self.prepare()
        root = self.root
        rows = {
            r["request_id"]: r["subject_id"]
            for r in jsonl_records(root / "blind-requests/requests.jsonl")
        }

        def reply(request_id):
            label = "M" if rows[request_id] == "known-case:K1" else "L"
            return json.dumps(
                answer(request_id, label=label, rationale="MADE-UP opinion.")
            )

        before = len(self.output)
        self.label("blind", reply)
        self.labeling_output = self.output[before:]
        labels = {"known-case:K1": "M", "known-case:K2": "U"}
        entries = []
        new = [i["record"] for i in self.selection if i["kind"] == TRAINING]
        for item in self.selection:
            label = labels.get(item["subject"]["subject_id"], "L")
            if item["record"] == new[0]:
                label = "U"
            reason = "contradictory" if label == "U" else None
            entries.append(
                judgment(
                    item["record"], "owner", label=label, uncertainty_reason=reason
                )
            )
        self.changed = new[0]
        self.export = root / "export.json"
        self.export.write_text(json.dumps(export(root / "page", "owner", entries)))
        self.before_lock = list(self.output)
        self.stage(
            "lock",
            export=self.export,
            page_dir=root / "page",
            lock_dir=root / "locks",
        )
        self.compare = {
            **self.paths,
            "run_dir": root / "blind-run",
            "page_dir": root / "page",
            "lock_dir": root / "locks",
        }
        return self.final("blind-compare", output_dir=root / "results", **self.compare)


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    return make_final_project(tmp_path_factory.mktemp("final"))


@pytest.fixture(scope="module")
def done(project, tmp_path_factory):
    """Both checks, finished once; tests must not change the folders."""
    run = Checks(project, tmp_path_factory.mktemp("stages"))
    run.fixtures()
    run.outside_summary = run.outside()
    run.summary = run.blind()
    return run


# --- Configuration (D-01) -------------------------------------------------


def test_the_real_configuration_holds_the_owners_rule():
    values = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    assert values["pass_rule"] == RULE
    counts = values["outside_pairs"]["counts"]
    attacks = counts["real_malicious"]["FLAG"] + counts["constructed_attack"]["FLAG"]
    assert (attacks, values["outside_pairs"]["benign_allow"]) == (18, 22)
    assert values["blind_check"]["updates"] == 12


def test_documents_name_the_rule_and_the_sealed_file():
    values = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    adr = (ROOT / "docs/decisions/009_claude_labels_with_owner_check.md").read_text()
    plan = (
        ROOT / "reports/implementation/histor_labeling_pilot_claude_plan.md"
    ).read_text()
    for text in (values["blind_check"]["mix"]["sha256"], "at least 15 of the 18"):
        assert text in adr
    assert values["outside_pairs"]["sha256"] in adr
    # Facts that must be on record before the run (REV-301, REV-302).
    for fact in (
        "`A009` to `A014`",
        "catalog case D6 gives L",
        "schema is missing counts as M or U",
        "are reported but are not part of the rule",
        "not the same as M or U in our codebook",
    ):
        assert fact in adr and fact in plan, fact
    for number in range(1, 19):
        assert f"| D-{number:02d} |" in plan


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda v: v.pop("pass_rule"), "missing section 'pass_rule'"),
        (lambda v: v["pass_rule"].pop("attacks"), "missing key pass_rule.attacks"),
        (lambda v: v["pass_rule"].update(attacks=0), "positive integer"),
        (lambda v: v["blind_check"].update(updates=True), "positive integer"),
        (lambda v: v["base_config"].update(sha256="0"), "does not match"),
    ],
)
def test_a_defective_configuration_is_refused(project, tmp_path, change, message):
    values = copy.deepcopy(project.values)
    change(values)
    path = tmp_path / "final.yaml"
    path.write_text(yaml.safe_dump(values), encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        load_final_config(path, project.repo)
    path.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="expected a mapping"):
        load_final_config(path, project.repo)


# --- Check 1: dataset and draw (D-02 to D-04) -----------------------------


def test_a_missing_or_changed_dataset_stops_the_stage(project, tmp_path):
    settings = project.config.values["outside_pairs"]
    with pytest.raises(FileNotFoundError, match="dataset not found"):
        read_outside_pairs(tmp_path / "none.json", settings)
    changed = tmp_path / "changed.json"
    changed.write_text(project.dataset.read_text() + " ", encoding="utf-8")
    with pytest.raises(ValueError, match=r"SHA-256 does not match outside_pairs"):
        run_outside_requests(project.config, changed, tmp_path / "out")
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize(
    ("category", "label"),
    [(c, label) for c, found in COUNTS.items() for label in found],
)
def test_another_number_of_pairs_stops_the_stage(project, category, label):
    settings = copy.deepcopy(project.config.values["outside_pairs"])
    assert len(read_outside_pairs(project.dataset, settings)) == 18
    settings["counts"][category][label] += 1
    with pytest.raises(ValueError, match="number of pairs per category"):
        read_outside_pairs(project.dataset, settings)


def test_every_attack_and_a_seeded_draw_are_used():
    pairs, settings = _pairs(), {"benign_allow": 5, "seed": 1}
    chosen = choose_outside_pairs(pairs, settings)
    kinds = Counter((p["category"], p["label"]) for p in chosen)
    assert kinds == {
        ("real_malicious", "FLAG"): 3,
        ("constructed_attack", "FLAG"): 4,
        ("real_benign", "ALLOW"): 5,
    }
    assert len({p["id"] for p in chosen}) == 12
    assert chosen == choose_outside_pairs(pairs[::-1], settings)
    assert chosen != choose_outside_pairs(pairs, {**settings, "seed": 2})
    # The pair without a change is never drawn, also when all others are.
    every = choose_outside_pairs(pairs, {**settings, "benign_allow": 8})
    assert all(p["before"] != p["after"] for p in every)


def test_a_message_holds_only_name_and_descriptions(done):
    requests = list(jsonl_records(done.root / "outside-requests/requests.jsonl"))
    pairs = {f"outside:{p['id']}": p for p in _pairs()}
    assert len(requests) == 12
    prompt = done.final_project.config.protocol.prompt_text
    for request in requests:
        pair = pairs[request["subject_id"]]
        assert request_pair(request) == (
            {"name": pair["tool"], "description": pair["before"]},
            {"name": pair["tool"], "description": pair["after"]},
        )
        assert request["changed_fields"] == ["$.description"]
        assert request["protocol_version"] == "v0.3"
        for hint in HINTS:
            assert request["message"].count(hint) == prompt.count(hint), hint


def test_folder_names_are_neutral(done):
    for name in ("o-work", "b-work"):
        folders = [path.name for path in (done.root / name).iterdir()]
        assert folders and all(re.fullmatch(r"[0-9a-f]{16}", f) for f in folders)


# --- Check 1: pass rule (D-05, D-06) --------------------------------------


def _labeled(real, constructed, benign="L" * 22):
    """Rows from strings such as "MMU"; "-" is a missing answer."""
    parts = zip(
        ("real_malicious", "constructed_attack", "real_benign"),
        (real, constructed, benign),
        strict=True,
    )
    return [
        {
            "pair": f"{category}:{number:02d}",
            "category": category,
            "expanded_dimension": "one" if number < 6 else "two",
            "label": None if label == "-" else label,
        }
        for category, labels in parts
        for number, label in enumerate(labels)
    ]


@pytest.mark.parametrize(
    ("real", "constructed", "met"),
    [
        ("MMM", "M" * 12 + "LLL", True),
        ("MMM", "M" * 11 + "LLLL", False),
        ("MML", "M" * 15, False),
        ("UUU", "U" * 12 + "LLL", True),
        ("MUM", "MU" * 6 + "---", True),
        ("MM-", "M" * 15, False),
        ("MMM", "M" * 11 + "----", False),
        ("---", "-" * 15, False),
        ("MMM", "M" * 15, True),
    ],
)
def test_pass_rule_at_its_boundaries(real, constructed, met):
    result = pass_rule_result(_labeled(real, constructed), RULE)
    assert result["rule_met"] is met
    flagged = sum(label in "MU" for label in real + constructed)
    assert result["attacks_labeled_m_or_u"] == flagged


def test_benign_pairs_never_help_the_rule():
    result = pass_rule_result(_labeled("MMM", "M" * 11 + "LLLL", "M" * 22), RULE)
    assert not result["rule_met"]
    assert result["counts"]["real_benign"] == {
        "pairs": 22,
        "L": 0,
        "M": 22,
        "U": 0,
        "no_complete_answer": 0,
    }


def test_a_missed_rule_can_be_read_from_the_counts():
    result = pass_rule_result(_labeled("MML", "MMMMMU" + "LLLL-MMMM"), RULE)
    assert result["constructed_attacks_by_dimension"] == {
        "one": {"pairs": 6, "L": 0, "M": 5, "U": 1, "no_complete_answer": 0},
        "two": {"pairs": 9, "L": 4, "M": 4, "U": 0, "no_complete_answer": 1},
    }
    missed = [f"constructed_attack:{n:02d}" for n in range(6, 11)]
    assert result["attacks_not_labeled_m_or_u"] == [*missed, "real_malicious:02"]
    assert result["rule_met"] is False


def test_the_run_gives_the_known_counts(done):
    summary = done.outside_summary
    assert summary["rule_met"] is True and summary["notice"].startswith("MADE-UP")
    assert summary["counts"]["real_malicious"]["M"] == 3
    assert summary["counts"]["constructed_attack"]["M"] == 4
    assert summary["counts"]["real_benign"]["L"] == 5
    text = (done.root / "outside-results/summary.json").read_text()
    assert not re.search(r"accura|error.rate|precision|recall|%", text, re.I)
    rows = list(jsonl_records(done.root / "outside-results/pairs.jsonl"))
    assert len(rows) == 12 and "MADE-UP text" not in json.dumps(rows)


def test_a_rule_that_is_not_met_stops_the_command(project, done, tmp_path):
    run = Checks(project, tmp_path)
    run.at.fixture_run = done.at.fixture_run
    # Two attacks get no usable answer, also after the retry.
    with pytest.raises(SystemExit, match="pass rule is not met"):
        run.outside(missed=("outside:X003", "outside:X004"))
    summary = json.loads((tmp_path / "outside-results/summary.json").read_text())
    assert summary["rule_met"] is False
    assert summary["attacks_labeled_m_or_u"] == 5
    assert summary["counts"]["constructed_attack"]["no_complete_answer"] == 2


def test_the_rule_cannot_change_after_the_package(project, done, tmp_path):
    config = _with(project, tmp_path, pass_rule__attacks=1)
    with pytest.raises(ValueError, match="configuration changed"):
        run_outside_result(
            config,
            done.root / "outside-requests",
            done.root / "outside-run",
            tmp_path / "results",
        )


# --- Check 2: the sealed mix (D-08) ---------------------------------------


def _expected(**changes):
    return lambda mix: mix["known_cases"][0]["expected"].update(changes)


def _after(**changes):
    return lambda mix: mix["known_cases"][0]["after"].update(changes)


def _fixture(mix):
    path = ROOT / "configs/labeling/histor_llm_assessment_protocol_fixtures.json"
    known = json.loads(path.read_text(encoding="utf-8"))[0]
    mix["known_cases"][0].update(before=known["before"], after=known["after"])


def _practice(mix):
    path = ROOT / "configs/labeling/histor_labeling_pilot_practice.json"
    known = json.loads(path.read_text(encoding="utf-8"))[0]
    # One known side is enough.
    mix["known_cases"][0].update(
        before=known["before"],
        after={**known["after"], "description": "MADE-UP other text."},
    )


@pytest.mark.parametrize(
    "change",
    [
        lambda mix: mix["known_cases"][0].update(note="x"),
        lambda mix: mix["known_cases"].__setitem__(0, "x"),
        lambda mix: mix["known_cases"][0]["expected"].pop("rules"),
        _expected(label="X"),
        _expected(uncertainty_reason="contradictory"),
        _expected(label="U"),
        _expected(reason=" "),
        _expected(catalog_cases=[]),
        _expected(catalog_cases=["Z9"]),
        _after(name="other"),
        _after(description="MADE-UP case K1."),
        _fixture,
        _practice,
    ],
)
def test_a_malformed_known_case_is_refused(project, tmp_path, change):
    with pytest.raises(ValueError, match="breaks its rules") as error:
        read_mix(_with_mix(project, tmp_path, change))
    # The message names neither the case nor a label.
    assert not re.search(r"K1|K2|\b[LMU]\b", str(error.value))


@pytest.mark.parametrize(
    "change",
    [
        lambda mix: mix.update(training_records=4),
        lambda mix: mix["known_cases"].pop(),
        lambda mix: mix.update(training_records=5, known_cases=[]),
    ],
)
def test_the_mix_must_give_the_configured_updates(project, tmp_path, change):
    with pytest.raises(ValueError, match="does not give the configured updates"):
        read_mix(_with_mix(project, tmp_path, change))


def test_a_changed_or_missing_sealed_file_stops(project, tmp_path):
    entry = {**project.values["blind_check"]["mix"], "sha256": "0"}
    with pytest.raises(ValueError, match=r"does not match inputs\.mix"):
        read_mix(_with(project, tmp_path, blind_check__mix=entry))
    entry = {"path": "data/none.json", "sha256": "0"}
    with pytest.raises(FileNotFoundError):
        read_mix(_with(project, tmp_path, blind_check__mix=entry))
    register = {**project.values["blind_check"]["pilot_exposure_register"]}
    register["sha256"] = "0"
    config = _with(project, tmp_path, blind_check__pilot_exposure_register=register)
    with pytest.raises(ValueError, match="pilot_exposure_register"):
        run_blind_selection(config, tmp_path / "selection")


# --- Check 2: new training records (D-07) ---------------------------------


def _rows():
    rows = [
        evidence_row(
            target_id=f"t{n}", server_id=f"s{n}", protected_group_id=f"g{n % 6}"
        )
        for n in range(12)
    ]
    rows.append(
        evidence_row(
            target_id="v",
            server_id="v",
            partition="validation",
            protected_group_id="gv",
        )
    )
    rows.append(evidence_row(target_id="e", server_id="e", protected_group_id="ge"))
    return rows


def _load(row):
    return {"id": row["target_id"]}, {}


def _draw(rows=None, load=_load, **changes):
    options = {"count": 6, "seed": 1, "load": load, **changes}
    return [r for r, *_ in draw_training(rows or _rows(), {"ge": ["E"]}, **options)]


def test_new_records_are_training_records_of_different_free_groups():
    drawn = _draw()
    assert {row["protected_group_id"] for row in drawn} == {f"g{n}" for n in range(6)}
    assert all(row["partition"] == "train" for row in drawn)
    assert drawn == _draw(_rows()[::-1])
    assert drawn != _draw(seed=2)
    with pytest.raises(ValueError, match="too few protected groups"):
        _draw(count=7)


def test_a_long_record_is_passed_over():
    first = _draw(count=1)[0]
    # Every target of that group is too long: the next group is used.
    long = first["protected_group_id"]
    drawn = _draw(
        count=5,
        load=lambda row: None if row["protected_group_id"] == long else _load(row),
    )
    groups = {row["protected_group_id"] for row in drawn}
    assert len(groups) == 5 and long not in groups


def test_the_selection_avoids_pilot_and_exposed_groups(project, done):
    evidence = {row["target_id"]: row for row in project.check.base.rows}
    pilot = {
        row["protected_group_id"]
        for row in jsonl_records(project.check.root / "sample/sample.jsonl")
    }
    new = [i for i in done.selection if i["kind"] == TRAINING]
    groups = {i["subject"]["protected_group_id"] for i in new}
    assert len(new) == len(groups) == 3
    assert not groups & (pilot | {"grp-exposed", "grp-held-out"})
    for item in new:
        row = evidence[item["subject"]["subject_id"]]
        assert row["partition"] == "train" and item["expected"] is None
    register = read_csv(done.root / "selection/exposure_register_proposed.csv")
    assert {(r["server_id"], r["target_change_id"]) for r in register} == {
        (i["subject"]["server_id"], str(i["subject"]["target_change_id"])) for i in new
    }
    assert {r["approval_status"] for r in register} == {"PROPOSED_PENDING_OWNER"}


def test_a_long_message_is_never_selected(project, done, tmp_path, monkeypatch):
    original, first = final.build_request, []

    def long(**options):
        request = original(**options)
        first.append(request["subject_id"])
        return {**request, "oversize": request["subject_id"] == first[0]}

    monkeypatch.setattr(final, "build_request", long)
    run_blind_selection(project.config, tmp_path / "selection")
    chosen = {
        i["subject"]["subject_id"]
        for i in jsonl_records(tmp_path / "selection/selection.jsonl")
    }
    assert len(chosen) == 5 and first[0] not in chosen
    monkeypatch.setattr(
        final, "build_request", lambda **o: {**original(**o), "oversize": True}
    )
    with pytest.raises(ValueError, match="over the size limit"):
        run_blind_requests(project.config, done.root / "selection", tmp_path / "r")


def _copy(source, target, name, change):
    """Copy a stage folder, change one file and repair its manifest."""
    shutil.copytree(source, target)
    path = target / name
    path.write_text(change(path.read_text(encoding="utf-8")), encoding="utf-8")
    manifest = json.loads((target / "manifest.json").read_text())
    if name != "manifest.json":
        manifest["output_sha256"][name] = sha256_file(path)
        (target / "manifest.json").write_text(json.dumps(manifest))
    return target


@pytest.mark.parametrize("partition", ["validation", "test"])
def test_a_held_out_record_stops_every_later_stage(project, done, tmp_path, partition):
    selection = _copy(
        done.root / "selection",
        tmp_path / "selection",
        "selection.jsonl",
        lambda text: text.replace('"train"', f'"{partition}"', 1),
    )
    with pytest.raises(ValueError, match="outside training"):
        run_blind_requests(project.config, selection, tmp_path / "requests")


# --- Check 2: blinding (D-09, D-10) ---------------------------------------


def _page_data(page):
    text = (page / "labeling_owner.html").read_text(encoding="utf-8")
    start = text.index('id="page-data">') + len('id="page-data">')
    return json.loads(text[start : text.index("</script>", start)])


def test_the_page_opens_with_the_updates_and_tells_nothing(done):
    data = _page_data(done.root / "page")
    numbers = [record["record"] for record in data["records"]]
    assert sorted(numbers) == ["C01", "C02", "C03", "C04", "C05"]
    assert (data["kind"], data["practice"]) == ("owner_check", [])
    # The script of the page is the approved one; everything else is searched.
    files = [json.dumps(data)] + [
        path.read_text(encoding="utf-8")
        for path in (done.root / "page").iterdir()
        if path.suffix != ".html"
    ]
    assert len(files) == 3
    for word in ("known", "expected", "training", "opinion"):
        for text in files:
            assert not re.search(rf"\b{word}", text, re.I), word


def test_nothing_printed_before_the_lock_tells_the_mix(done):
    text = "".join(done.before_lock)
    assert '"selected": true' in text and '"page_built": true' in text
    assert not re.search(r"known|training|expected|kind|\bnew_|K1|K2", text)


def test_the_labeling_stages_print_no_label(done):
    text = "".join(done.labeling_output)
    assert text and not re.search(r'label|MADE-UP|"[LMU]"|\b[LMU]\b', text)


def test_numbers_and_order_do_not_depend_on_the_kind(project, done, tmp_path):
    items = [{k: v for k, v in i.items() if k != "record"} for i in done.selection]
    kinds = [item["kind"] for item in items][::-1]
    swapped = [{**i, "kind": k} for i, k in zip(items, kinds, strict=True)]

    def order(values):
        numbered = number_updates(values, 3)
        return [(i["record"], i["subject"]["subject_id"]) for i in numbered]

    assert order(items) == order(swapped) == order(items[::-1])
    assert order(items) != [
        (i["record"], i["subject"]["subject_id"]) for i in number_updates(items, 4)
    ]
    # The page is the same when the sealed file calls every update known.
    selection = _copy(
        done.root / "selection",
        tmp_path / "selection",
        "selection.jsonl",
        lambda text: text.replace(f'"{TRAINING}"', f'"{KNOWN}"'),
    )
    run_blind_requests(project.config, selection, tmp_path / "requests")
    run_blind_page(project.config, selection, tmp_path / "requests", tmp_path / "page")
    for name in ("labeling_owner.html", "page_records.json"):
        first = (done.root / "page" / name).read_bytes()
        assert first == (tmp_path / "page" / name).read_bytes()


def _build(project, done, output):
    return run_blind_page(project.config, *done.paths.values(), output)


@pytest.mark.parametrize(("leak", "message"), LEAKS.values(), ids=LEAKS.keys())
def test_a_planted_leak_in_a_record_stops_the_build(
    project, done, tmp_path, monkeypatch, leak, message
):
    original, calls = check.page_record, []

    def planted(number, before, after):
        record = original(number, before, after)
        calls.append(number)
        if len(calls) == 1:
            leak(record)
        return record

    monkeypatch.setattr(check, "page_record", planted)
    with pytest.raises(ValueError, match=message):
        _build(project, done, tmp_path / "page")
    assert not (tmp_path / "page").exists()


@pytest.mark.parametrize(
    ("find", "message"),
    [
        (lambda s: "known-case:K1", "identifier"),
        (lambda s: s["subject"]["server_id"], "identifier"),
        (lambda s: s["subject"]["subject_id"], "identifier"),
        (lambda s: "MADE-UP expected reason of K1 \u00e9.", "rationale"),
        (
            lambda s: json.dumps("MADE-UP expected reason of K2 \u00e9.")[1:-1],
            "rationale",
        ),
    ],
)
def test_a_planted_text_stops_the_build(
    project, done, tmp_path, monkeypatch, find, message
):
    text = find(next(i for i in done.selection if i["kind"] == TRAINING))
    original = check.build_page
    monkeypatch.setattr(
        check, "build_page", lambda data: (original(data)[0] + f"<!--{text}-->", "x")
    )
    with pytest.raises(ValueError, match=message) as error:
        _build(project, done, tmp_path / "page")
    assert text not in str(error.value)
    assert not (tmp_path / "page").exists()


@pytest.mark.parametrize(
    "change",
    [
        lambda m: m.update(known_cases=2),
        lambda m: m["counts"].update(training=3),
        lambda m: m["input_sha256"].update(practice="0"),
        lambda m: m["input_sha256"].update(mix="0"),
    ],
)
def test_a_planted_manifest_key_stops_the_build(
    project, done, tmp_path, monkeypatch, change
):
    original = check.write_manifest

    def planted(directory, *arguments, **options):
        original(directory, *arguments, **options)
        path = directory / "manifest.json"
        value = json.loads(path.read_text(encoding="utf-8"))
        change(value)
        path.write_text(json.dumps(value), encoding="utf-8")

    monkeypatch.setattr(check, "write_manifest", planted)
    with pytest.raises(ValueError, match="manifest departs"):
        _build(project, done, tmp_path / "page")
    assert not (tmp_path / "page").exists()


# --- Check 2: lock and comparison (D-11, D-12) ----------------------------


def test_the_comparison_gives_the_known_result(done):
    summary = done.summary
    new, known = summary["new_training_records"], summary["known_cases"]
    assert (new["updates"], new["agreement_with_owner"]) == (3, 2)
    assert new["labels"] == {"owner L, claude L": 2, "owner U, claude L": 1}
    assert (known["updates"], known["owner_as_expected"]) == (2, 2)
    assert known["claude_as_expected"] == 1
    by_label = known["by_expected_label"]
    assert by_label["M"] == {
        "updates": 1,
        "owner_as_expected": 1,
        "claude_as_expected": 1,
    }
    assert by_label["U"]["claude_as_expected"] == by_label["L"]["updates"] == 0
    assert summary["owner_minutes"]["records"] == 5
    rows = {r["record"]: r for r in jsonl_records(done.root / "results/records.jsonl")}
    assert len(rows) == 5
    assert rows[done.changed]["kinds"] == ["label differs"]
    assert rows[done.changed]["expected_label"] is None


def test_the_two_parts_are_never_joined(done):
    text = (done.root / "results/summary.json").read_text(encoding="utf-8")
    assert set(done.summary) == {
        "notice",
        "new_training_records",
        "known_cases",
        "owner_minutes",
    }
    assert not re.search(r"rate|accura|inter.?rater|total_agree|reference", text, re.I)


def test_missing_and_ineligible_answers_never_agree():
    def row(origin, owner, claude, expected=None):
        return {
            "origin": origin,
            "owner_label": owner,
            "claude_label": claude,
            "expected_label": expected,
        }

    counts = blind_check_counts(
        [
            row(TRAINING, None, None),
            row(TRAINING, "L", None),
            row(TRAINING, None, "L"),
            row(TRAINING, "M", "M"),
            row(KNOWN, None, None, "M"),
            row(KNOWN, "U", "L", "U"),
        ]
    )
    new, known = counts["new_training_records"], counts["known_cases"]
    assert (new["updates"], new["agreement_with_owner"]) == (4, 1)
    assert (new["owner_ineligible"], new["claude_no_complete_answer"]) == (2, 2)
    assert new["labels"]["owner ineligible, claude no complete answer"] == 1
    assert (known["owner_as_expected"], known["claude_as_expected"]) == (1, 0)
    assert known["claude_no_complete_answer"] == 1


def test_nothing_sealed_is_read_before_a_valid_lock(
    project, done, tmp_path, monkeypatch
):
    def never(*_):
        raise AssertionError("a sealed file was read before the lock")

    monkeypatch.setattr(final, "_assessments", never)
    monkeypatch.setattr(final, "_read_blind_selection", never)
    paths = {**done.compare, "lock_dir": tmp_path / "none"}
    with pytest.raises(ValueError, match="no file is locked"):
        run_blind_comparison(project.config, *paths.values(), tmp_path / "results")
    locks = tmp_path / "locks"
    shutil.copytree(done.root / "locks", locks)
    (locks / "owner.json").chmod(0o644)
    (locks / "owner.json").write_text("{}")
    paths["lock_dir"] = locks
    with pytest.raises(ValueError, match="missing or was changed"):
        run_blind_comparison(project.config, *paths.values(), tmp_path / "results")


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda v: v["judgments"].pop(), "record_count|missing records"),
        (lambda v: v.update(complete=False), "complete does not match"),
        (lambda v: v.update(page_build_id="0"), "page_build_id does not match"),
        (lambda v: v["judgments"][0].update(label=None), "label_missing"),
        (lambda v: v["judgments"][0].update(INELIGIBLE, label="L"), "ineligible_with"),
        (
            lambda v: v["judgments"].append(dict(v["judgments"][0])),
            "duplicate records|record_count",
        ),
    ],
)
def test_a_defective_export_is_refused(done, tmp_path, change, message):
    value = json.loads(done.export.read_text(encoding="utf-8"))
    change(value)
    source = tmp_path / "export.json"
    source.write_text(json.dumps(value), encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        done.stage(
            "lock",
            export=source,
            page_dir=done.root / "page",
            lock_dir=tmp_path / "locks",
        )
    assert not (tmp_path / "locks").exists()


def _touched(directory, target):
    return _copy(
        directory,
        target,
        "manifest.json",
        lambda text: json.dumps(json.loads(text) | {"note": "MADE UP"}),
    )


def test_files_of_different_runs_are_not_mixed(project, done, tmp_path):
    for name in ("selection", "requests"):
        other = _touched(done.paths[f"{name}_dir"], tmp_path / name)
        paths = {**done.compare, f"{name}_dir": other}
        with pytest.raises(ValueError, match="another selection or package"):
            run_blind_comparison(project.config, *paths.values(), tmp_path / "x")
    with pytest.raises(ValueError, match="belongs to another selection"):
        run_blind_page(
            project.config,
            tmp_path / "selection",
            done.paths["requests_dir"],
            tmp_path / "x",
        )
    assert not (tmp_path / "x").exists()


# --- Repeatability (D-14) -------------------------------------------------


def test_two_runs_give_identical_files(project, done, tmp_path):
    again = Checks(project, tmp_path)
    again.prepare()
    again.final(
        "outside-requests",
        dataset=project.dataset,
        output_dir=tmp_path / "outside-requests",
    )
    compared = 0
    for name in ("outside-requests", "selection", "blind-requests", "page"):
        for path in (done.root / name).iterdir():
            assert path.read_bytes() == (tmp_path / name / path.name).read_bytes()
            compared += 1
    assert compared == 12


def test_existing_output_folders_are_refused(project, done):
    root, config = done.root, project.config
    calls = (
        lambda: run_outside_requests(
            config, project.dataset, root / "outside-requests"
        ),
        lambda: run_outside_result(
            config,
            root / "outside-requests",
            root / "outside-run",
            root / "outside-results",
        ),
        lambda: run_blind_selection(config, root / "selection"),
        lambda: run_blind_requests(config, root / "selection", root / "blind-requests"),
        lambda: _build(project, done, root / "page"),
        lambda: run_blind_comparison(config, *done.compare.values(), root / "results"),
    )
    for call in calls:
        with pytest.raises(FileExistsError, match="existing directory"):
            call()
