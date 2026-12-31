"""Label file, check sample, page, lock and comparison (T-07 to T-10, T-12
to T-18).

Every record, answer and judgment in this file is MADE UP.
"""

import contextlib
import csv
import importlib.util
import io
import json
import re
import shutil
from collections import Counter
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import pytest

from mcp_history_security.data.histor import labeling_pilot_check as check
from mcp_history_security.data.histor.labeling_pilot_analysis import (
    STRATA,
    compute_measures,
    exact_interval,
)
from mcp_history_security.data.histor.labeling_pilot_check import (
    LABEL_STATUSES,
    check_label_rows,
    check_sizes,
    group_counts,
    label_rows,
    lock_owner_export,
    rate_rows,
    run_check_page,
    run_check_sample,
    run_comparison,
    run_label_file,
    select_check,
    weighted_agreement,
)
from mcp_history_security.data.histor.labeling_pilot_review import read_locked
from mcp_history_security.data.histor.labeling_pilot_subagent import (
    _ingest_records,
)
from mcp_history_security.data.histor.sources import jsonl_records, sha256_file
from tests.pilot_support import (
    INELIGIBLE,
    ROOT,
    answer,
    export,
    judgment,
    label_folders,
    make_check_project,
    model_line,
    save_session,
    session_entries,
)
from tests.unit.test_histor_labeling_pilot_analysis import made_up_record

COMMAND = ROOT / "pipelines/histor_labeling_pilot_check.py"
RULES = {"marked_target": 15, "page_target": 30, "least_l": 15}
# The small made-up sample needs smaller targets.
SMALL = {"marked_target": 3, "page_target": 8, "least_l": 4}


def _command():
    spec = importlib.util.spec_from_file_location("pilot_check_command", COMMAND)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# --- T-08 and T-09 Check sample -------------------------------------------


def _labeled(marked, uncertain, ordinary, other=0):
    labels = ["M"] * marked + ["U"] * uncertain + ["L"] * ordinary + [None] * other
    return [
        {
            "record": f"P{number:03d}",
            "claude_label": label,
            "label_status": "claude_labeled" if label else "unlabeled",
        }
        for number, label in enumerate(labels, 1)
    ]


@pytest.mark.parametrize(
    ("population", "selected"),
    [
        ((3, 20, 71), (3, 12, 15)),
        ((0, 5, 89), (0, 5, 25)),
        ((0, 0, 94), (0, 0, 30)),
        ((15, 10, 69), (15, 0, 15)),
        ((5, 10, 79), (5, 10, 15)),
        ((22, 10, 62), (22, 0, 15)),
        ((2, 3, 9), (2, 3, 9)),
        ((40, 40, 4), (40, 0, 4)),
        ((0, 0, 0), (0, 0, 0)),
    ],
)
def test_check_sample_follows_the_rules(population, selected):
    sizes = check_sizes(dict(zip("MUL", population, strict=True)), **RULES)
    assert sizes == dict(zip("MUL", selected, strict=True))
    rows = _labeled(*population, other=6)
    chosen = select_check(rows, seed=1, **RULES)
    label = {row["record"]: row["claude_label"] for row in rows}
    assert Counter(row["group"] for row in chosen) == {
        name: size for name, size in sizes.items() if size
    }
    assert len({row["record"] for row in chosen}) == len(chosen)
    for row in chosen:
        group = row["group"]
        assert label[row["record"]] == group
        chance = Fraction(sizes[group], population["MUL".index(group)])
        assert Fraction(row["selection_probability"]) == chance


def test_probabilities_by_hand():
    chosen = select_check(_labeled(3, 20, 71), seed=5, **RULES)
    assert {(r["group"], r["selection_probability"]) for r in chosen} == {
        ("M", "1"),
        ("U", "3/5"),
        ("L", "15/71"),
    }


def test_row_order_and_repeats_do_not_change_the_draw():
    rows = _labeled(3, 20, 71)
    first = select_check(rows, seed=9, **RULES)
    assert first == select_check(rows[::-1], seed=9, **RULES)
    assert first != select_check(rows, seed=10, **RULES)


def test_repeated_draws_match_the_stated_probability():
    rows, draws = _labeled(3, 20, 71), 4000
    seen = Counter()
    for seed in range(draws):
        seen.update(row["record"] for row in select_check(rows, seed=seed, **RULES))
    for row in rows:
        chance = {"M": 1, "U": 12 / 20, "L": 15 / 71}[row["claude_label"]]
        # Five standard errors: a wrong probability of one record would show.
        allowed = 5 * (chance * (1 - chance) / draws) ** 0.5
        assert abs(seen[row["record"]] / draws - chance) <= allowed


# --- T-07 Label file ------------------------------------------------------


def _assessment(target, label="L", **changes):
    value = {
        "target_id": target,
        "assessor_label": label,
        "assessment_status": "complete",
        "not_run_reason": None,
        "codebook_version": "v0.5",
        "protocol_version": "v0.3",
        "model_version": "made-up-model",
    }
    return {**value, **changes}


def _label_case():
    sample = [
        {"record": f"P{number:03d}", "target_id": f"t{number}"}
        for number in (5, 4, 3, 2, 1)
    ]
    failed = {"label": None, "assessment_status": "unavailable"}
    long = {
        "label": None,
        "assessment_status": "not_run",
        "not_run_reason": "input_exceeds_limit",
    }
    assessments = {
        "t1": _assessment("t1"),
        "t2": _assessment("t2", "M"),
        "t3": _assessment("t3", "L"),
        "t4": _assessment("t4", **failed),
        "t5": _assessment("t5", **long),
    }
    return sample, assessments


def test_label_file_has_one_row_with_source_and_status():
    sample, assessments = _label_case()
    judgments = {"P002": judgment("P002"), "P003": judgment("P003", **INELIGIBLE)}
    rows = label_rows(sample, assessments, judgments)
    names = ("label", "label_source", "label_status", "reason", "claude_label")
    assert {r["record"]: tuple(r[name] for name in names) for r in rows} == {
        "P001": ("L", "claude", "claude_labeled", None, "L"),
        "P002": ("L", "owner", "owner_checked", None, "M"),
        "P003": (None, "owner", "owner_checked", "not_modification", "L"),
        "P004": (None, None, "unlabeled", "unavailable", None),
        "P005": (None, None, "unlabeled", "input_exceeds_limit", None),
    }
    assert [row["record"] for row in rows] == sorted(row["record"] for row in rows)
    assert rows[1]["owner_label"] == "L" and rows[2]["owner_eligibility"]
    before = {row["label_status"] for row in label_rows(sample, assessments)}
    assert before == {"claude_labeled", "unlabeled"}


def test_label_file_needs_the_same_records():
    sample, assessments = _label_case()
    with pytest.raises(ValueError, match="different records"):
        label_rows(sample[1:], assessments)
    with pytest.raises(ValueError, match="outside the sample"):
        label_rows(sample, assessments, {"T01": judgment("T01")})


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"label_status": "reference_labeled"}, "not allowed"),
        ({"label_status": "human_verified"}, "not allowed"),
        ({"label_source": "owner"}, "source"),
        ({"label_status": "owner_checked"}, "source"),
        ({"label": None}, "needs a reason"),
        ({"label": "X"}, "needs a reason"),
    ],
)
def test_forbidden_label_rows_are_refused(change, message):
    row = label_rows(*_label_case())[0]
    check_label_rows([row])
    with pytest.raises(ValueError, match=message):
        check_label_rows([{**row, **change}])


# --- T-13 and T-14 Rates --------------------------------------------------


def _pairs(**answers):
    """Rows from strings such as M="MML": the owner's answers per group."""
    return [
        {"claude_label": group, "owner_label": None if a == "-" else a}
        for group, given in answers.items()
        for a in given
    ]


def _rates(population, context=None, claude=0, **answers):
    groups = group_counts(_pairs(**answers), population)
    context = context or dict.fromkeys("LMU", 0)
    rows = rate_rows(groups, context, claude)
    found = {(r["measure"], r["group"], r["detail"]): r for r in rows}
    assert len(found) == len(rows)
    return found


def test_every_checked_record_is_counted_once_in_its_group():
    groups = group_counts(_pairs(M="ML-", U="UUM", L="LLU"), {"M": 3, "U": 9, "L": 8})
    assert groups["M"] == {
        "labeled": 3,
        "checked": 3,
        "L": 1,
        "M": 1,
        "U": 0,
        "ineligible": 1,
    }
    for group in groups.values():
        answers = (group[name] for name in ("L", "M", "U", "ineligible"))
        assert sum(answers) == group["checked"]


def test_weighted_agreement_by_hand():
    found = weighted_agreement({"M": (3, 3, 2), "U": (20, 12, 9), "L": (71, 15, 14)})
    assert found["value"] == pytest.approx((2 + 20 * 9 / 12 + 71 * 14 / 15) / 94)
    ends = [round(found[name], 3) for name in ("value", "low", "high")]
    assert ends == [0.886, 0.590, 0.980]
    assert (found["labeled"], found["checked"], found["agreed"]) == (94, 30, 25)


def test_weighted_agreement_equals_inverse_probability_weighting():
    parts = {"M": (3, 3, 2), "U": (20, 12, 9), "L": (71, 15, 14)}
    rows = select_check(_labeled(3, 20, 71), seed=2, **RULES)
    total = Fraction(0)
    for group, (_, _, agreed) in parts.items():
        members = [r for r in rows if r["group"] == group][:agreed]
        total += sum(1 / Fraction(r["selection_probability"]) for r in members)
    assert weighted_agreement(parts)["value"] == pytest.approx(float(total / 94))


def test_weighted_agreement_special_cases():
    whole = weighted_agreement({"M": (3, 3, 2), "U": (0, 0, 0), "L": (5, 5, 5)})
    assert whole["value"] == whole["low"] == whole["high"] == 7 / 8
    single = weighted_agreement({"L": (94, 30, 30)})
    low, high = exact_interval(30, 30)
    ends = [single[name] for name in ("value", "low", "high")]
    assert ends == pytest.approx([1, low, high])
    assert weighted_agreement({"M": (15, 15, 9), "U": (4, 0, 0)}) is None
    assert weighted_agreement({"M": (0, 0, 0)}) is None
    one = weighted_agreement({"L": (9, 1, 0)})
    assert one["value"] == one["low"] == 0 and one["high"] == pytest.approx(0.975)


def test_rates_have_count_denominator_and_interval():
    found = _rates(
        {"M": 3, "U": 20, "L": 71},
        context={"M": 0, "U": 2, "L": 1},
        claude=4,
        M="MML",
        U="U" * 9 + "LM-",
        L="L" * 12 + "MU-",
    )
    row = found["owner_said_m_or_u", "L", "M_or_U"]
    assert (row["count"], row["denominator"], row["labeled_records"]) == (2, 15, 71)
    assert (row["low"], row["high"]) == exact_interval(2, 15)
    assert found["owner_said_m_or_u", "L", "M"]["count"] == 1
    assert found["owner_said_m_or_u", "L", "U"]["count"] == 1
    assert found["agreement_with_owner", "U", "owner_U"]["count"] == 9
    whole = found["agreement_with_owner", "M", "owner_M"]
    assert whole["note"] == "all records of this group were checked"
    # Ineligible: never an agreement, but still in the denominator.
    assert found["owner_said_ineligible", "L", ""]["count"] == 1
    assert found["owner_context_requests", "U", ""]["count"] == 2
    claude = found["claude_context_requests", "all_labeled", ""]
    assert (claude["count"], claude["denominator"]) == (4, 94)
    total = found["weighted_agreement_with_owner", "all_labeled", ""]
    assert total["value"] == pytest.approx((2 + 20 * 9 / 12 + 71 * 12 / 15) / 94)
    # The unweighted share of the enriched page is never given as a rate.
    assert total["value"] != pytest.approx(total["count"] / total["denominator"])
    assert "not weighted" in total["note"]
    # No plain rate joins the groups.
    groups = {key[1] for key in found if key[0] == "agreement_with_owner"}
    assert groups == {"M", "U", "L"}


def test_zero_events_keep_their_interval():
    found = _rates({"M": 0, "U": 0, "L": 94}, L="L" * 30)
    row = found["owner_said_m_or_u", "L", "M_or_U"]
    assert (row["count"], row["value"], row["low"]) == (0, 0, 0)
    assert round(row["high"], 3) == 0.116
    empty = found["agreement_with_owner", "M", "owner_M"]
    assert (empty["value"], empty["low"], empty["note"]) == (
        None,
        None,
        "not estimable",
    )
    assert found["weighted_agreement_with_owner", "all_labeled", ""]["value"] == 1


def test_all_answers_differ():
    found = _rates({"M": 2, "U": 2, "L": 9}, M="LL", U="ML", L="MUM")
    for group in "MUL":
        assert found["agreement_with_owner", group, f"owner_{group}"]["value"] == 0
    row = found["weighted_agreement_with_owner", "all_labeled", ""]
    assert row["value"] == row["low"] == 0 and row["high"] < 1


def test_a_group_without_a_check_has_no_estimate():
    found = _rates({"M": 15, "U": 4, "L": 60}, M="M" * 15, L="L" * 15)
    empty = found["agreement_with_owner", "U", "owner_U"]
    assert empty["value"] is None and "took no record" in empty["note"]
    total = found["weighted_agreement_with_owner", "all_labeled", ""]
    assert total["value"] is None and total["note"].startswith("not estimable")
    covered = found["weighted_agreement_with_owner", "L+M", ""]
    assert (covered["value"], covered["labeled_records"]) == (1, 75)


def test_whole_sample_rows_have_counts_but_no_interval():
    """REV-003: the enriched pilot sample gets no interval of its own."""
    strata = [*STRATA] * 3
    records = [made_up_record(n, name) for n, name in enumerate(strata, 1)]
    rows = compute_measures(records, ("R1", "R2"), seed=1, draws=50)
    ends = ("exact_low", "exact_high", "bootstrap_low", "bootstrap_high")
    whole = [r for r in rows if r["scope"] == "sample_description"]
    assert whole and any(r["count"] is not None for r in whole)
    assert any(r["value"] is not None and r["denominator"] for r in whole)
    for row in whole:
        assert all(row[name] is None for name in ends), row["measure"]
        assert row["bootstrap_draws_not_estimable"] is None
    # Rows of one stratum keep theirs.
    rest = [r for r in rows if r["scope"] in STRATA and r["denominator"]]
    assert any(r["exact_low"] is not None for r in rest)
    assert any(r["bootstrap_low"] is not None for r in rest)


# --- T-18 Full rehearsal --------------------------------------------------


def _paths(root):
    names = (
        "requests",
        "fixture-requests",
        "fixture-run",
        "fixture-work",
        "run",
        "work",
        "labels",
        "selection",
        "page",
        "locks",
        "final",
        "results",
    )
    return SimpleNamespace(
        root=root,
        fixture_sessions=root / "fixture-sessions",
        sessions=root / "sessions",
        **{name.replace("-", "_"): root / name for name in names},
    )


class Rehearsal:
    """All stages through the command, with made-up subagents and owner."""

    # Claude's made-up answer by position in the pilot order of the records.
    LABELS = "MMUU"
    FAILS = 4
    REFUSED_ONCE = 5

    def __init__(self, project, root):
        self.project, self.at = project, _paths(root)
        self.main = _command().main
        sample = jsonl_records(project.root / "sample/sample.jsonl")
        records = {row["target_id"]: row["record"] for row in sample}
        self.output: list[str] = []
        self.records = records

    def stage(self, name, *flags, **paths):
        arguments = [name, "--config", str(self.project.path)]
        for option, value in paths.items():
            arguments += [f"--{option.replace('_', '-')}", str(value)]
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            self.main([*arguments, *flags], repo_root=self.project.repo)
        text = printed.getvalue()
        self.output.append(text)
        return json.loads(text)

    def fixtures(self):
        at = self.at
        assert self.stage("fixtures", output_dir=at.fixture_requests)
        folders = {
            "requests_dir": at.fixture_requests,
            "run_dir": at.fixture_run,
            "work_dir": at.fixture_work,
        }
        self.stage("export", **folders)
        requests = {
            row["request_id"]: row
            for row in jsonl_records(at.fixture_requests / "requests.jsonl")
        }

        def reply(request_id):
            row = requests[request_id]
            label = row["catalog_treatment"]
            reason = "insufficient_evidence" if label == "U" else None
            fields = row["changed_fields"][:1]
            return json.dumps(
                answer(
                    request_id,
                    label=label,
                    uncertainty_reason=reason,
                    cited_fields=fields,
                )
            )

        opened = self.stage("open", **folders)["folders"]
        label_folders(opened, at.fixture_sessions, reply)
        self.stage(
            "collect", "--workflow-ended", session_dir=at.fixture_sessions, **folders
        )
        self.stage("check-fixtures", run_dir=at.fixture_run)

    def claude(self):
        at, root = self.at, self.project.root
        self.stage(
            "requests",
            sample_dir=root / "sample",
            source_requests_dir=root / "source",
            output_dir=at.requests,
        )
        requests = sorted(
            (self.records[row["subject_id"]], row)
            for row in jsonl_records(at.requests / "requests.jsonl")
        )
        sent = [row["request_id"] for _, row in requests if not row["oversize"]]
        self.failed, self.refused = sent[self.FAILS], sent[self.REFUSED_ONCE]
        folders = {
            "requests_dir": at.requests,
            "run_dir": at.run,
            "work_dir": at.work,
        }

        def reply(request_id):
            if request_id == self.failed:
                return "MADE-UP words only"
            position = sent.index(request_id)
            label = self.LABELS[position] if position < len(self.LABELS) else "L"
            return json.dumps(
                answer(
                    request_id,
                    label=label,
                    rationale=f"MADE-UP opinion {position} \u00e9 <b>.",
                    uncertainty_reason="context_unavailable" if label == "U" else None,
                    context_requested=["earlier_history"] if label == "U" else [],
                )
            )

        for attempt in (1, 2):
            self.stage("export", fixture_run_dir=at.fixture_run, **folders)
            opened = self.stage("open", **folders)["folders"]
            label_folders(opened, at.sessions, reply)
            if attempt == 1:
                self._refuse(opened, at.sessions)
            collected = self.stage(
                "collect", "--workflow-ended", session_dir=at.sessions, **folders
            )
        return collected

    def _refuse(self, folders, sessions):
        for folder in map(Path, folders):
            if self.refused in (folder / "message.md").read_text(encoding="utf-8"):
                (folder / "answer.json").unlink()
                entries = session_entries(folder, "x")[:4]
                entries.append(model_line(stop_reason="refusal"))
                save_session(sessions, folder.name, entries)

    def before_the_check(self):
        at, sample = self.at, self.project.root / "sample"
        source = {"sample_dir": sample, "requests_dir": at.requests, "run_dir": at.run}
        self.stage("labels", output_dir=at.labels, **source)
        self.stage("select", labels_dir=at.labels, output_dir=at.selection)
        self.stage("page", selection_dir=at.selection, output_dir=at.page, **source)
        self.source = source

    def owner(self):
        """Judge like Claude, except for one change per label group."""
        selection = list(jsonl_records(self.at.selection / "selection.jsonl"))
        by_group = {name: [] for name in "MUL"}
        for row in selection:
            by_group[row["group"]].append(row["record"])
        uncertain = {
            "label": "U",
            "uncertainty_reason": "contradictory",
            "rationale": "MADE-UP owner words.",
        }
        changes = {
            by_group["M"][0]: {"label": "M"},
            by_group["M"][1]: {"label": "L"},
            by_group["U"][0]: uncertain,
            by_group["L"][0]: uncertain,
            by_group["L"][1]: dict(INELIGIBLE),
            by_group["L"][2]: {
                "context_requested": ["earlier_history"],
                "context_reason": "MADE-UP reason",
            },
        }
        self.groups, self.changes = by_group, changes
        numbers = sorted(row["record"] for row in selection)
        return [judgment(n, "owner", **changes.get(n, {})) for n in numbers]

    def lock(self):
        at = self.at
        value = export(at.page, "owner", self.owner())
        self.export = at.root / "owner_export.json"
        self.export.write_text(json.dumps(value, indent=1), encoding="utf-8")
        self.before_lock = "".join(self.output)
        return self.stage(
            "lock", export=self.export, page_dir=at.page, lock_dir=at.locks
        )

    def results(self):
        at = self.at
        checked = {"page_dir": at.page, "lock_dir": at.locks}
        self.stage("labels", output_dir=at.final, **self.source, **checked)
        return self.stage(
            "compare",
            labels_dir=at.labels,
            selection_dir=at.selection,
            output_dir=at.results,
            **self.source,
            **checked,
        )

    def all(self):
        self.fixtures()
        self.collected = self.claude()
        self.before_the_check()
        self.locked = self.lock()
        self.summary = self.results()
        return self


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    root = tmp_path_factory.mktemp("check")
    return make_check_project(root, check=SMALL, long_text={33: " long" * 12_000})


@pytest.fixture(scope="module")
def done(project, tmp_path_factory):
    """One finished rehearsal; tests must not change its folders."""
    return Rehearsal(project, tmp_path_factory.mktemp("rehearsal")).all()


def test_rehearsal_gives_the_known_result(done):
    # 14 records: one too long, one failed twice, one refused and then answered.
    assert done.collected["attempt"] == 2
    assert (done.collected["complete"], done.collected["unavailable"]) == (12, 1)
    summary = done.summary
    assert summary["made_up"] and summary["notice"].startswith("MADE-UP")
    assert summary["claude"] == {
        "complete": 12,
        "uncertain": 2,
        "refused_at_least_once": 1,
        "retried": 2,
        "failed_after_retry": 1,
        "over_size_limit": 1,
    }
    assert summary["label_status"] == {
        "claude_labeled": 4,
        "owner_checked": 8,
        "unlabeled": 2,
    }
    # 2 M, 2 U and 8 L with small targets: all M, one U and five L.
    chosen = {name: len(records) for name, records in done.groups.items()}
    assert chosen == {"M": 2, "U": 1, "L": 5}
    assert done.locked["records"] == 8
    with (done.at.results / "rates.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    rates = {(r["measure"], r["group"], r["detail"]): r for r in rows}
    share = rates["weighted_agreement_with_owner", "all_labeled", ""]
    # M 1 of 2, U 1 of 1 (stands for 2), L 3 of 5 (stands for 8).
    assert float(share["value"]) == pytest.approx((1 + 2 + 8 * 3 / 5) / 12)
    said = rates["owner_said_m_or_u", "L", "M_or_U"]
    assert (said["count"], said["denominator"]) == ("1", "5")
    asked = rates["claude_context_requests", "all_labeled", ""]
    assert (asked["count"], asked["denominator"]) == ("2", "12")
    assert summary["owner_minutes"] == {
        "records": 8,
        "total": 20.0,
        "mean": 2.5,
        "median": 2.5,
        "minimum": 2.5,
        "maximum": 2.5,
    }


def test_differences_hold_both_reasons(done):
    found = jsonl_records(done.at.results / "differences.jsonl")
    rows = {row["record"]: row for row in found}
    marked, ordinary = done.groups["M"], done.groups["L"]
    assert rows.keys() == {marked[1], ordinary[0], ordinary[1]}
    assert rows[marked[1]]["kinds"] == ["label differs"]
    assert "ineligible" in rows[ordinary[1]]["kinds"][0]
    row = rows[ordinary[0]]
    assert (row["claude_label"], row["owner_label"]) == ("L", "U")
    assert row["claude_rationale"].startswith("MADE-UP opinion")
    assert row["owner_rationale"] == "MADE-UP owner words."
    context = list(jsonl_records(done.at.results / "context_requests.jsonl"))
    assert Counter(r["requested_by"] for r in context) == {"claude": 2, "owner": 1}
    assert context[-1]["reason"] == "MADE-UP reason"


def test_final_label_file_keeps_both_labels(done):
    rows = {r["record"]: r for r in jsonl_records(done.at.final / "labels.jsonl")}
    assert len(rows) == 14
    changed = rows[done.groups["M"][1]]
    assert (changed["label"], changed["claude_label"]) == ("L", "M")
    assert changed["label_status"] == "owner_checked"
    ineligible = rows[done.groups["L"][1]]
    assert (ineligible["label"], ineligible["reason"]) == (None, "not_modification")
    reasons = Counter(r["reason"] for r in rows.values() if not r["label_source"])
    assert reasons == {"unavailable": 1, "input_exceeds_limit": 1}
    # The first label file is not touched by the lock.
    first = Counter(
        r["label_status"] for r in jsonl_records(done.at.labels / "labels.jsonl")
    )
    assert first == {"claude_labeled": 12, "unlabeled": 2}


def test_nothing_before_the_lock_tells_a_label_count_or_the_page_size(done):
    before = [json.loads(text) for text in done.output if text in done.before_lock]
    assert len(before) == len(done.output) - 3
    text = json.dumps(before)
    assert not re.search(r'"[LMU]"|selection_prob|group|shortfall|records_per', text)
    assert {"selected": True} in before
    assert {"page_built": True, "practice_cases": 12} in before
    assert {"rows": 14, "complete": 12, "unlabeled": 2} in before


def test_generated_files_claim_no_more_than_agreement_with_the_owner(done):
    at = done.at
    forbidden = re.compile(
        r"inter.?rater|inter.?annotator|kappa|reference.label|ground.truth|"
        r"human.(verified|label)|verified.label|accuracy",
        re.I,
    )
    names = [
        *(at.results / n for n in ("rates.csv", "summary.json", "differences.jsonl")),
        at.results / "manifest.json",
        at.final / "labels.jsonl",
        at.labels / "labels.jsonl",
    ]
    for path in names:
        assert not forbidden.search(path.read_text(encoding="utf-8")), path.name
    assert not forbidden.search(done.output[-1])
    assert "agreement_with_owner" in (at.results / "rates.csv").read_text()
    assert set(LABEL_STATUSES) == {"claude_labeled", "owner_checked", "unlabeled"}


def test_two_runs_in_different_folders_give_identical_files(done, project, tmp_path):
    again = Rehearsal(project, tmp_path / "elsewhere")
    again.at.root.mkdir()
    again.all()
    compared = 0
    folders = ("requests", "labels", "selection", "page", "locks", "final", "results")
    for name in folders:
        first, second = getattr(done.at, name), getattr(again.at, name)
        assert {p.name for p in first.iterdir()} == {p.name for p in second.iterdir()}
        for path in first.iterdir():
            # locks.json names the time of the lock.
            if path.name != "locks.json":
                same = path.read_bytes() == (second / path.name).read_bytes()
                # After the lock a manifest holds the hash of locks.json.
                late = name in ("final", "results") and path.name == "manifest.json"
                assert same or late, path
                compared += 1
    assert compared > 15


def test_manifests_name_their_inputs_and_code(done):
    for name in ("labels", "selection", "page", "final", "results"):
        manifest = json.loads((getattr(done.at, name) / "manifest.json").read_text())
        assert "pipelines/histor_labeling_pilot_check.py" in manifest["input_sha256"]
        assert "labeling_pilot_check.py" in manifest["code_sha256"]


def test_existing_output_folders_are_refused(done, project):
    at, config = done.at, project.config
    sample = project.root / "sample"
    source = (sample, at.requests, at.run)
    with pytest.raises(FileExistsError, match="existing directory"):
        run_label_file(config, *source, at.labels)
    with pytest.raises(FileExistsError, match="existing directory"):
        run_check_sample(config, at.labels, at.selection)
    with pytest.raises(FileExistsError, match="existing directory"):
        run_check_page(config, *source, at.selection, at.page)
    with pytest.raises(FileExistsError, match="existing directory"):
        run_comparison(
            config, *source, at.labels, at.selection, at.page, at.locks, at.results
        )
    with pytest.raises(FileExistsError, match="owner is already locked"):
        lock_owner_export(config, done.export, at.page, at.locks)


# --- Links between the stages ---------------------------------------------


def _labels(done, project, output, **changes):
    paths = {
        "sample": project.root / "sample",
        "requests": done.at.requests,
        "run": done.at.run,
        **changes,
    }
    return run_label_file(project.config, *paths.values(), output)


def test_too_many_missing_answers_stop_the_run(done, project, tmp_path):
    config = SimpleNamespace(
        values={"limits": {"unanswered_stop": 1}}, sha256="0", reviewers=("owner",)
    )
    paths = (project.root / "sample", done.at.requests, done.at.run)
    # The record over the size limit was never sent and does not count.
    with pytest.raises(ValueError, match="^1 sent requests have no complete answer"):
        run_label_file(config, *paths, tmp_path / "labels")
    config.values["limits"]["unanswered_stop"] = 2
    assert run_label_file(config, *paths, tmp_path / "labels")["complete"] == 12


def test_the_final_label_file_needs_page_and_lock(done, project, tmp_path):
    paths = (project.root / "sample", done.at.requests, done.at.run, tmp_path / "x")
    with pytest.raises(ValueError, match="needs the page and the locked file"):
        run_label_file(project.config, *paths, page_dir=done.at.page)


def _copy(source, target, name, change):
    """Copy a stage folder, change one file and repair the manifest."""
    shutil.copytree(source, target)
    path = target / name
    path.write_text(change(path.read_text(encoding="utf-8")), encoding="utf-8")
    manifest = json.loads((target / "manifest.json").read_text())
    if name in manifest["output_sha256"]:
        manifest["output_sha256"][name] = sha256_file(path)
        (target / "manifest.json").write_text(json.dumps(manifest))
    return target


@pytest.mark.parametrize("partition", ["validation", "test"])
def test_a_held_out_record_stops_every_stage(done, project, tmp_path, partition):
    sample = _copy(
        project.root / "sample",
        tmp_path / "sample",
        "sample.jsonl",
        lambda text: text.replace('"train"', f'"{partition}"', 1),
    )
    with pytest.raises(ValueError, match="outside training"):
        _labels(done, project, tmp_path / "labels", sample=sample)
    # The page checks the sample again; here its link is made to fit first.
    requests = _copy(
        done.at.requests,
        tmp_path / "requests",
        "manifest.json",
        lambda text: text.replace(
            sha256_file(project.root / "sample/manifest.json"),
            sha256_file(sample / "manifest.json"),
        ),
    )
    selection = _copy(
        done.at.selection,
        tmp_path / "selection",
        "manifest.json",
        lambda text: text.replace(
            sha256_file(project.root / "sample/manifest.json"),
            sha256_file(sample / "manifest.json"),
        ).replace(
            sha256_file(done.at.requests / "manifest.json"),
            sha256_file(requests / "manifest.json"),
        ),
    )
    with pytest.raises(ValueError, match="outside training"):
        run_check_page(
            project.config, sample, requests, done.at.run, selection, tmp_path / "page"
        )


def _touched(directory, target):
    """The same content with another manifest: a different package."""
    shutil.copytree(directory, target)
    manifest = json.loads((target / "manifest.json").read_text())
    (target / "manifest.json").write_text(json.dumps(manifest | {"note": "MADE UP"}))
    return target


def test_files_of_different_runs_are_not_mixed(done, project, tmp_path):
    at, sample = done.at, project.root / "sample"
    other_sample = _touched(sample, tmp_path / "sample")
    with pytest.raises(ValueError, match="request package belongs to another sample"):
        _labels(done, project, tmp_path / "x", sample=other_sample)
    with pytest.raises(
        ValueError, match="assessments belong to another request package"
    ):
        other = _touched(at.requests, tmp_path / "requests")
        _labels(done, project, tmp_path / "x", requests=other)
    with pytest.raises(ValueError, match="belongs to another sample folder"):
        run_check_page(
            project.config,
            other_sample,
            at.requests,
            at.run,
            at.selection,
            tmp_path / "x",
        )

    def compare(**changes):
        paths = {
            "sample": sample,
            "requests": at.requests,
            "run": at.run,
            "labels": at.labels,
            "selection": at.selection,
            "page": at.page,
            "lock": at.locks,
            **changes,
        }
        return run_comparison(project.config, *paths.values(), tmp_path / "results")

    with pytest.raises(ValueError, match="locked file belongs to another sample"):
        compare(sample=other_sample)
    with pytest.raises(ValueError, match="do not belong together: labels"):
        compare(labels=_touched(at.labels, tmp_path / "labels"))
    with pytest.raises(ValueError, match="do not belong together: selection"):
        compare(selection=_touched(at.selection, tmp_path / "selection"))
    assert not (tmp_path / "results").exists()


def test_the_locked_file_must_cover_the_check_sample(
    done, project, monkeypatch, tmp_path
):
    at = done.at
    locked = check._owner_judgments
    monkeypatch.setattr(
        check, "_owner_judgments", lambda *a: dict(list(locked(*a).items())[1:])
    )
    with pytest.raises(ValueError, match="hold other records"):
        run_comparison(
            project.config,
            project.root / "sample",
            at.requests,
            at.run,
            at.labels,
            at.selection,
            at.page,
            at.locks,
            tmp_path / "results",
        )


def test_an_open_retry_stops_the_label_file(project, done, tmp_path):
    run = tmp_path / "run"
    shutil.copytree(done.at.run, run)
    shutil.rmtree(run / "ingest-2")
    with pytest.raises(ValueError, match="retry has not been made"):
        _labels(done, project, tmp_path / "labels", run=run)


def test_a_sample_without_any_complete_answer_gives_no_page(project, done, tmp_path):
    def drop(text):
        rows = [json.loads(line) for line in text.splitlines()]
        none = {
            "label": None,
            "label_source": None,
            "label_status": "unlabeled",
            "reason": "unavailable",
        }
        return "".join(json.dumps({**row, **none}) + "\n" for row in rows)

    labels = _copy(done.at.labels, tmp_path / "labels", "labels.jsonl", drop)
    with pytest.raises(ValueError, match="no record has a complete answer"):
        run_check_sample(project.config, labels, tmp_path / "selection")


# --- T-10 Blinding --------------------------------------------------------


def _build(done, project, output):
    at = done.at
    return run_check_page(
        project.config,
        project.root / "sample",
        at.requests,
        at.run,
        at.selection,
        output,
    )


def test_page_holds_the_selected_records_and_nothing_about_them(done):
    page = done.at.page
    assert sorted(path.name for path in page.iterdir()) == [
        "labeling_owner.html",
        "manifest.json",
        "page_records.json",
    ]
    text = (page / "labeling_owner.html").read_text(encoding="utf-8")
    start = text.index('id="page-data">') + len('id="page-data">')
    data = json.loads(text[start : text.index("</script>", start)])
    chosen = sorted(sum(done.groups.values(), []))
    order = [record["record"] for record in data["records"]]
    assert sorted(order) == chosen and order != chosen
    assert (data["kind"], len(data["practice"])) == ("owner_check", 12)
    everything = "".join(path.read_text(encoding="utf-8") for path in page.iterdir())
    for word in ("MADE-UP opinion", "selection_probability", "claude_label", "stratum"):
        assert word not in everything


def test_order_and_numbers_do_not_depend_on_the_label_group(done, project, tmp_path):
    """Swapping the groups of the same records leaves the page unchanged."""

    def swap(text):
        rows = [json.loads(line) for line in text.splitlines()]
        groups = [row["group"] for row in rows][::-1]
        for row, group in zip(rows, groups, strict=True):
            row["group"] = group
        return "".join(json.dumps(row) + "\n" for row in rows)

    selection = _copy(
        done.at.selection, tmp_path / "selection", "selection.jsonl", swap
    )
    run_check_page(
        project.config,
        project.root / "sample",
        done.at.requests,
        done.at.run,
        selection,
        tmp_path / "page",
    )
    for name in ("labeling_owner.html", "page_records.json"):
        assert (tmp_path / "page" / name).read_bytes() == (
            done.at.page / name
        ).read_bytes()


LEAKS = {
    "label in a record": (lambda r: r.update(claude_label="M"), "allowed keys"),
    "changed text": (
        lambda r: r.update(after=r["after"] + "Claude said M"),
        "more than its pair",
    ),
    "stratum": (lambda r: r.update(stratum="priority"), "allowed keys"),
    "probability": (
        lambda r: r.update(selection_probability="1/2"),
        "allowed keys",
    ),
    "field list": (lambda r: r["changed_fields"].append("M"), "more than its pair"),
}


@pytest.mark.parametrize(("leak", "message"), LEAKS.values(), ids=LEAKS.keys())
def test_a_planted_leak_in_a_record_stops_the_build(
    done, project, tmp_path, monkeypatch, leak, message
):
    original, calls = check.page_record, []

    def planted(number, before, after):
        record = original(number, before, after)
        # Only the page gets the leak; the later check builds a clean record.
        if len(calls) < 8:
            calls.append(number)
            if len(calls) == 1:
                leak(record)
        return record

    monkeypatch.setattr(check, "page_record", planted)
    with pytest.raises(ValueError, match=message):
        _build(done, project, tmp_path / "page")
    assert not (tmp_path / "page").exists()


@pytest.mark.parametrize("key", ["group", "claude_label", "seed"])
def test_a_planted_page_key_stops_the_build(done, project, tmp_path, monkeypatch, key):
    original = check._common_data
    monkeypatch.setattr(
        check, "_common_data", lambda *a: {**original(*a), key: "made up"}
    )
    with pytest.raises(ValueError, match="page data departs from its allowed keys"):
        _build(done, project, tmp_path / "page")
    assert not (tmp_path / "page").exists()


def _first(done, name):
    ingest = done.at.run / "ingest-2"
    return next(r[name] for r in _ingest_records(ingest) if r["rationale"])


@pytest.mark.parametrize(
    ("value", "message"),
    [
        (lambda d: "target-0", "identifier"),
        (lambda d: _first(d, "request_id"), "identifier"),
        (lambda d: _first(d, "rationale"), "rationale"),
        (lambda d: json.dumps(_first(d, "rationale"))[1:-1], "rationale"),
    ],
)
def test_a_planted_text_in_a_file_stops_the_build(
    done, project, tmp_path, monkeypatch, value, message
):
    text = value(done)
    if text == "target-0":
        text = next(iter(done.records))
    original = check.build_page
    monkeypatch.setattr(
        check,
        "build_page",
        lambda data: (original(data)[0] + f"<!-- {text} -->", "made-up"),
    )
    with pytest.raises(ValueError, match=message) as error:
        _build(done, project, tmp_path / "page")
    assert text not in str(error.value)
    assert not (tmp_path / "page").exists()


@pytest.mark.parametrize(
    ("name", "change"),
    [
        ("page_records.json", lambda v: v.update(P999={})),
        ("page_records.json", lambda v: v.pop(min(v))),
        ("page_records.json", lambda v: next(iter(v.values())).update(group="M")),
        ("manifest.json", lambda v: v.update(shortfall=2)),
        ("manifest.json", lambda v: v["counts"].update(marked=2)),
        ("manifest.json", lambda v: v["input_sha256"].update(seed="1")),
    ],
)
def test_a_planted_key_in_the_side_files_stops_the_build(
    done, project, tmp_path, monkeypatch, name, change
):
    original = check.write_manifest if name == "manifest.json" else check.write_json

    def planted(first, *arguments, **options):
        original(first, *arguments, **options)
        path = first / name if first.is_dir() else first
        value = json.loads(path.read_text(encoding="utf-8"))
        change(value)
        path.write_text(json.dumps(value), encoding="utf-8")

    monkeypatch.setattr(check, original.__name__, planted)
    with pytest.raises(ValueError, match=rf"{name.split('.')[0]} ?(\.json )?departs"):
        _build(done, project, tmp_path / "page")
    assert not (tmp_path / "page").exists()


# --- T-12 Lock ------------------------------------------------------------


def _locked(done, project, tmp_path, change):
    value = json.loads(done.export.read_text(encoding="utf-8"))
    change(value)
    path = tmp_path / "export.json"
    path.write_text(json.dumps(value), encoding="utf-8")
    return lock_owner_export(project.config, path, done.at.page, tmp_path / "locks")


def test_the_owner_file_is_locked_byte_for_byte(done):
    locked = done.at.locks / "owner.json"
    assert locked.read_bytes() == done.export.read_bytes()
    found, _ = read_locked(done.at.locks, done.at.page, ("owner",))
    assert len(found["owner"]) == 8


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda v: v["judgments"].pop(0), "missing records"),
        (lambda v: v["judgments"][0].update(label=None), "label_missing"),
        (lambda v: v["judgments"].append(v["judgments"][0]), "duplicate"),
        (lambda v: v["judgments"][0].update(record="P999"), "unknown records"),
        (lambda v: v["judgments"][0].update(record="T01"), "unknown records"),
        (lambda v: v["judgments"][0].update(extra=1), "unexpected fields"),
        (lambda v: v.update(page_build_id="made-up"), "page_build_id does not match"),
        (lambda v: v.update(reviewer="R1"), "reviewer does not match"),
        (lambda v: v.update(complete=False), "complete does not match"),
        (lambda v: v.pop("judgments"), "top-level"),
    ],
)
def test_a_defective_export_is_refused(done, project, tmp_path, change, message):
    with pytest.raises(ValueError, match=message):
        _locked(done, project, tmp_path, change)
    assert not (tmp_path / "locks").exists()


def test_the_error_names_every_record_that_needs_attention(done, project, tmp_path):
    numbers = []

    def change(value):
        entries = value["judgments"]
        numbers.extend(entry["record"] for entry in entries[:2])
        entries[1]["label"] = None
        del entries[0]
        value["complete"] = False

    with pytest.raises(ValueError) as error:
        _locked(done, project, tmp_path, change)
    assert f"{numbers[0]}: not answered" in str(error.value)
    assert f"{numbers[1]}: label_missing" in str(error.value)


def test_a_file_that_is_no_export_is_refused(done, project, tmp_path):
    path = tmp_path / "export.json"
    path.write_text("not JSON", encoding="utf-8")
    with pytest.raises(json.JSONDecodeError):
        lock_owner_export(project.config, path, done.at.page, tmp_path / "locks")


def test_a_changed_locked_file_gives_no_results(done, project, tmp_path):
    at, locks = done.at, tmp_path / "locks"
    shutil.copytree(at.locks, locks)
    path = locks / "owner.json"
    path.chmod(0o644)
    path.write_text(path.read_text().replace('"L"', '"M"', 1))
    with pytest.raises(ValueError, match="was changed"):
        run_comparison(
            project.config,
            project.root / "sample",
            at.requests,
            at.run,
            at.labels,
            at.selection,
            at.page,
            locks,
            tmp_path / "results",
        )
    assert not (tmp_path / "results").exists()


def test_the_command_needs_a_known_stage_and_its_folders(capsys):
    main = _command().main
    for arguments, message in (
        ([], "required: stage"),
        (["unknown"], "invalid choice"),
        (["labels"], "required: --sample-dir"),
        (["collect", "--run-dir", "x"], "required: --requests-dir"),
    ):
        with pytest.raises(SystemExit):
            main(arguments)
        assert message in capsys.readouterr().err
