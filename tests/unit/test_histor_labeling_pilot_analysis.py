"""Statistics on MADE-UP judgments with known answers, and a full rehearsal."""

import csv
import json
import random
from fractions import Fraction

import pytest

from mcp_history_security.data.histor.labeling_pilot_analysis import (
    FRAME,
    SAMPLE,
    class_agreement,
    claude_priority_subgroup,
    cohen_kappa,
    compute_measures,
    exact_interval,
    false_l_rate,
    frame_estimate,
    group_bootstrap,
    join_records,
    krippendorff_alpha,
    raw_agreement,
    run_analysis,
    weak_candidate_subgroup,
)
from mcp_history_security.data.histor.labeling_pilot_channel import (
    run_pilot_assessment,
)
from mcp_history_security.data.histor.labeling_pilot_page import run_pages
from mcp_history_security.data.histor.labeling_pilot_review import (
    ADJUDICATION,
    lock_export,
    run_settling_page,
)
from mcp_history_security.data.histor.labeling_pilot_sample import (
    STRATA,
    read_sample,
    run_requests,
    run_sample,
)
from mcp_history_security.data.histor.sources import jsonl_records
from tests.pilot_support import (
    INELIGIBLE,
    StubClient,
    answer,
    api_message,
    evidence_row,
    export,
    judgment,
    make_project,
    settlement,
)

# --- Statistics -----------------------------------------------------------


@pytest.mark.parametrize(
    ("k", "n", "low", "high"),
    [
        # The values of specification section 3.7.
        (0, 30, 0.0, 11.6),
        (0, 35, 0.0, 10.0),
        (0, 40, 0.0, 8.8),
        (1, 35, 0.1, 14.9),
        (2, 35, 0.7, 19.2),
        (3, 35, 1.8, 23.1),
        (80, 100, 70.8, 87.3),
        (24, 30, 61.4, 92.3),
        (35, 35, 90.0, 100.0),
    ],
)
def test_exact_intervals(k, n, low, high):
    found = exact_interval(k, n)
    assert [round(100 * value, 1) for value in found] == [low, high]


def test_exact_interval_closed_form_and_limits():
    low, high = exact_interval(0, 10)
    assert low == 0 and high == pytest.approx(1 - 0.025 ** (1 / 10), abs=1e-9)
    assert exact_interval(0, 0) is None
    with pytest.raises(ValueError):
        exact_interval(3, 2)


def _table(yes_yes, yes_no, no_yes, no_no):
    return (
        [("L", "L")] * yes_yes
        + [("L", "M")] * yes_no
        + [("M", "L")] * no_yes
        + [("M", "M")] * no_no
    )


def test_agreement_on_a_published_table():
    # 20/5/10/15: observed 0.7, expected 0.5, kappa 0.4.
    pairs = _table(20, 5, 10, 15)
    assert raw_agreement(pairs) == pytest.approx(0.7)
    assert cohen_kappa(pairs) == pytest.approx(0.4)
    assert class_agreement(pairs, "L") == pytest.approx(40 / 55)
    assert class_agreement(pairs, "M") == pytest.approx(30 / 45)
    assert class_agreement(pairs, "U") is None


def test_weights_act_like_repeated_records():
    pairs = [("L", "L"), ("L", "M"), ("M", "L"), ("M", "M")]
    weights = [20, 5, 10, 15]
    assert cohen_kappa(pairs, weights) == pytest.approx(0.4)
    assert raw_agreement(pairs, weights) == pytest.approx(0.7)


def test_kappa_with_one_class_is_not_estimable():
    assert cohen_kappa([("L", "L")] * 5) is None
    assert cohen_kappa([]) is None
    assert raw_agreement([]) is None
    # Two classes, but one rater used only one of them: chance level.
    assert cohen_kappa([("L", "L"), ("L", "M")]) == pytest.approx(0.0)


def test_krippendorff_alpha_worked_example():
    # Two raters, ten units, nominal (Krippendorff 2011, example A): 0.095.
    first = [0, 1, 0, 0, 0, 0, 0, 0, 1, 0]
    second = [1, 1, 1, 0, 0, 1, 0, 0, 0, 0]
    units = [[str(a), str(b)] for a, b in zip(first, second, strict=True)]
    assert krippendorff_alpha(units) == pytest.approx(0.095, abs=5e-4)
    # A unit with one judgment is not pairable and changes nothing.
    assert krippendorff_alpha([*units, ["1", None]]) == krippendorff_alpha(units)
    assert krippendorff_alpha([["L", "L"], ["L", None]]) is None


def test_krippendorff_alpha_with_missing_data_and_four_raters():
    # Krippendorff 2011, example C (nominal): 0.743.
    rows = [
        "1 2 3 3 2 1 4 1 2 * * *",
        "1 2 3 3 2 2 4 1 2 5 * 3",
        "* 3 3 3 2 3 4 2 2 5 1 *",
        "1 2 3 3 2 4 4 1 2 5 1 *",
    ]
    columns = zip(*(row.split() for row in rows), strict=True)
    units = [[None if v == "*" else v for v in column] for column in columns]
    assert krippendorff_alpha(units) == pytest.approx(0.743, abs=5e-4)


def _row(stratum, group, chance, population, value):
    return {
        "stratum": stratum,
        "protected_group_id": group,
        "inverse_probability": float(1 / Fraction(chance)),
        "stratum_population": population,
        "value": value,
    }


def test_frame_estimate_by_hand():
    records = [
        _row("a", "g1", "1/2", 10, 1),
        _row("a", "g2", "1/6", 10, 0),
        _row("b", "g3", "1/3", 30, 1),
        _row("b", "g4", "1/3", 30, None),
    ]
    # Stratum a: (2x1 + 6x0) / 8 = 0.25, size 10.  In stratum b half of the
    # weight, 15, has a value.  (10 x 0.25 + 15 x 1) / (10 + 15) = 0.7.
    assert frame_estimate(records, lambda r: r["value"]) == pytest.approx(0.7)
    assert frame_estimate(records, lambda r: None) is None


def test_frame_estimate_cannot_exceed_one():
    # A plain Horvitz-Thompson total would be 219 / 10 here.
    records = [_row("a", "g1", "1/219", 10, 1), _row("a", "g2", "1", 10, 1)]
    assert frame_estimate(records, lambda r: r["value"]) == pytest.approx(1)


def _mean(records):
    return sum(r["value"] for r in records) / len(records)


def test_group_bootstrap_resamples_whole_groups():
    one_group = [_row("a", "g1", "1", 4, value) for value in (0, 1, 0, 1)]
    found = group_bootstrap(one_group, _mean, seed=1, draws=200)
    assert found == {"low": 0.5, "high": 0.5, "not_estimable": 0}
    groups = [_row("a", f"g{n}", "1", 40, n % 2) for n in range(40)]
    found = group_bootstrap(groups, _mean, seed=1, draws=2000)
    assert found == group_bootstrap(groups, _mean, seed=1, draws=2000)
    # Normal approximation: 0.5 +- 1.96 x sqrt(0.25 / 40) = 0.345 to 0.655.
    assert found["low"] == pytest.approx(0.345, abs=0.04)
    assert found["high"] == pytest.approx(0.655, abs=0.04)


def test_group_bootstrap_counts_draws_without_a_value():
    records = [_row("a", "g1", "1", 2, 0), _row("a", "g2", "1", 2, 1)]

    def kappa_like(drawn):
        return None if len({r["value"] for r in drawn}) < 2 else 1.0

    found = group_bootstrap(records, kappa_like, seed=1, draws=1000)
    assert 400 < found["not_estimable"] < 600
    assert (found["low"], found["high"]) == (1.0, 1.0)


# --- Measures on made-up records ------------------------------------------


def made_up_record(number, stratum="random_no_finding", **changes):
    row = evidence_row(
        stratum,
        target_id=f"t{number}",
        protected_group_id=f"g{number}",
    )
    value = {
        **row,
        "record": f"P{number:03d}",
        "stratum": stratum,
        "stratum_population": 100,
        "inclusion_probability": "1/10",
        "inverse_probability": 10.0,
        "first_labels": ["L", "L"],
        "first_context": [[], []],
        "minutes": [1.0, 2.0],
        "eligibility": "eligible",
        "settled_label": "L",
        "claude_status": "complete",
        "claude_not_run_reason": None,
        "claude_failure": None,
        "claude_refusals": 0,
        "claude_label": "L",
        "claude_rationale": "MADE UP",
        "claude_cited_fields": '["$.description"]',
        "claude_hidden_content": "none",
        "claude_authorization_concern": False,
        "claude_cross_tool_concern": False,
        "claude_context": [],
    }
    return {**value, **changes}


FAILED = {
    "claude_status": "unavailable",
    "claude_label": None,
    "claude_context": None,
    "claude_rationale": None,
    "claude_hidden_content": None,
    "claude_authorization_concern": None,
    "claude_cross_tool_concern": None,
}


def _records():
    """35 random records with a known false-L rate, and a few others."""
    records = [made_up_record(n) for n in range(1, 36)]
    records[0].update(settled_label="M", first_labels=["L", "M"])
    records[1].update(settled_label="U", first_labels=["U", "U"])
    records[2].update(FAILED, claude_refusals=2, claude_failure="stop_reason_refusal")
    records[3].update(claude_label="M", settled_label="M", first_labels=["M", "M"])
    records[4].update(claude_label="U")
    records.append(
        made_up_record(36, "priority", settled_label="M", first_labels=["M", "M"])
    )
    records.append(made_up_record(37, "priority", claude_label="M"))
    records.append(
        made_up_record(
            38,
            "removed",
            **{
                **FAILED,
                "claude_status": "not_run",
                "claude_not_run_reason": "input_exceeds_limit",
            },
        )
    )
    return records


@pytest.fixture(scope="module")
def measures():
    rows = compute_measures(_records(), ("R1", "R2"), seed=1, draws=100)
    found = {(r["measure"], r["scope"], r["detail"]): r for r in rows}
    assert len(found) == len(rows)
    return found


def test_false_l_uses_only_complete_l_of_the_random_stratum(measures):
    found = false_l_rate(_records())["random_no_finding"]
    # 35 records, less one failed, one Claude M and one Claude U.
    assert (found["denominator"], found["M"], found["U"]) == (32, 1, 1)
    row = measures["claude_false_l_rate", "random_no_finding", "M_or_U"]
    assert (row["count"], row["denominator"]) == (2, 32)
    assert (row["exact_low"], row["exact_high"]) == exact_interval(2, 32)
    assert measures["claude_false_l_rate", "random_no_finding", "M"]["count"] == 1
    other = measures["claude_false_l_count", "priority", "M_or_U"]
    assert (other["count"], other["denominator"]) == (1, 1)
    rates = [key for key in measures if key[0] == "claude_false_l_rate"]
    assert {scope for _, scope, _ in rates} == {"random_no_finding"}


def test_zero_errors_keep_the_exact_interval():
    records = [made_up_record(n) for n in range(1, 36)]
    rows = compute_measures(records, ("R1", "R2"), seed=1, draws=20)
    row = next(r for r in rows if r["measure"] == "claude_false_l_rate")
    assert (row["count"], row["bootstrap_low"], row["bootstrap_high"]) == (0, 0, 0)
    assert round(row["exact_high"], 3) == 0.1
    kappa = next(
        r for r in rows if r["measure"] == "cohen_kappa" and r["scope"] == SAMPLE
    )
    assert kappa["value"] is None and "not estimable" in kappa["note"]


def test_empty_stratum_is_not_estimable(measures):
    row = measures["raw_agreement", "modified_only", ""]
    assert (row["count"], row["denominator"], row["value"]) == (0, 0, None)
    assert "not estimable" in row["note"]


def test_agreement_counts_first_judgments(measures):
    row = measures["raw_agreement", "random_no_finding", ""]
    assert (row["count"], row["denominator"]) == (34, 35)
    row = measures["class_agreement", "random_no_finding", "M"]
    assert (row["count"], row["denominator"]) == (2, 3)
    row = measures["cohen_kappa", "random_no_finding", "without_U"]
    assert row["denominator"] == 34
    frame = measures["raw_agreement", FRAME, ""]
    # Three strata of 100 targets: 34/35 agree in one, all in the others.
    assert frame["value"] == pytest.approx((34 / 35 + 2) / 3)
    assert "300 frame targets" in frame["note"]
    assert not any(name == "krippendorff_alpha" for name, _, _ in measures)


def test_missing_judgments_use_alpha():
    records = _records()
    records[5].update(
        first_labels=["L", None], settled_label=None, eligibility="ineligible"
    )
    rows = compute_measures(records, ("R1", "R2"), seed=1, draws=20)
    found = {(r["measure"], r["scope"], r["detail"]): r for r in rows}
    assert found["raw_agreement", "random_no_finding", ""]["denominator"] == 34
    assert found["krippendorff_alpha", SAMPLE, ""]["denominator"] == 37
    assert found["uncertain_rate", "random_no_finding", "R2"]["denominator"] == 34


def test_uncertainty_context_minutes_and_missing(measures):
    assert measures["uncertain_rate", "random_no_finding", "R1"]["count"] == 1
    claude = measures["uncertain_rate", "random_no_finding", "claude"]
    assert (claude["count"], claude["denominator"]) == (1, 34)
    assert ("uncertain_rate", SAMPLE, "R1") not in measures
    context = measures["context_requests", SAMPLE, "claude:any"]
    assert (context["count"], context["denominator"]) == (0, 36)
    assert measures["minutes", SAMPLE, "R2:median"]["value"] == 2.0
    failed = "unavailable:stop_reason_refusal"
    assert measures["missing_assessment", "random_no_finding", failed]["count"] == 1
    oversize = "not_run:input_exceeds_limit"
    assert measures["missing_assessment", "removed", oversize]["count"] == 1
    refused = measures["refused_at_least_once", "random_no_finding", "all"]
    assert refused["count"] == 1


def test_few_malicious_records_carry_the_caution(measures):
    row = measures["settled_m_flagged", "random_no_finding", "introduced_any"]
    assert (row["count"], row["denominator"]) == (0, 2)
    assert "no general recall claim" in row["note"]
    assert ("settled_m_flagged", FRAME, "introduced_any") not in measures
    row = measures["flagged_settled_m", "priority", "introduced_any"]
    assert (row["count"], row["denominator"]) == (1, 2)


def test_context_classes_are_counted_separately():
    asked = [["earlier_history", "target_snapshot"], []]
    records = [made_up_record(1, first_context=asked), made_up_record(2)]
    rows = compute_measures(records, ("R1", "R2"), seed=1, draws=20)
    counts = {
        r["detail"]: r["count"]
        for r in rows
        if r["measure"] == "context_requests" and r["scope"] == SAMPLE
    }
    assert counts["R1:any"] == counts["R1:earlier_history"] == 1
    assert counts["R1:dated_document"] == counts["R2:any"] == 0


@pytest.mark.parametrize(
    "change",
    [
        {"stratum": "removed"},
        {"claude_label": "U"},
        {"claude_status": "invalid"},
        {"claude_rationale": ""},
        {"claude_hidden_content": "unexplained"},
        {"claude_authorization_concern": True},
        {"claude_cross_tool_concern": True},
        {"hidden_change": "modified"},
        {"classifier_state": "finding"},
        {"preliminary_route": "standard"},
        {"partition": "test"},
    ],
)
def test_every_weak_candidate_condition_counts(change):
    assert len(weak_candidate_subgroup([made_up_record(1)])) == 1
    assert weak_candidate_subgroup([made_up_record(1, **change)]) == []


def test_claude_raised_priority_is_a_subgroup_outside_stratum_one():
    records = [
        made_up_record(1, claude_label="M"),
        made_up_record(2, claude_hidden_content="decoded_semantic_concern"),
        made_up_record(3, claude_authorization_concern=True),
        made_up_record(4, claude_cross_tool_concern=True),
        made_up_record(5),
        made_up_record(6, "priority", claude_label="M"),
    ]
    found = claude_priority_subgroup(records)
    assert [r["record"] for r in found] == ["P001", "P002", "P003", "P004"]


def test_practice_records_cannot_enter_the_analysis():
    with pytest.raises(ValueError, match="not a pilot record"):
        join_records([{"record": "T01", "target_id": "t"}], {}, {}, {}, {}, {}, {})


# --- Full rehearsal on made-up data ---------------------------------------


@pytest.fixture(scope="module")
def rehearsal(tmp_path_factory):
    root = tmp_path_factory.mktemp("rehearsal")
    project = make_project(root / "project")
    config = project.config
    run_sample(config, root / "sample")
    run_requests(config, root / "sample", root / "requests")
    run_pages(config, root / "sample", root / "requests", root / "pages")
    sample, _ = read_sample(root / "sample")
    numbers = sorted(row["record"] for row in sample)
    changes = {
        numbers[0]: {"label": "M"},
        numbers[1]: dict(INELIGIBLE),
        numbers[2]: {
            "context_requested": ["earlier_history"],
            "context_reason": "MADE UP",
        },
    }
    for name, by_record in (("R1", {}), ("R2", changes)):
        entries = [judgment(n, name, **by_record.get(n, {})) for n in numbers]
        random.Random(name).shuffle(entries)
        source = root / f"{name}.json"
        source.write_text(json.dumps(export(root / "pages", name, entries)))
        lock_export(source, name, root / "pages", root / "locks")

    ids = sorted(
        r["request_id"] for r in jsonl_records(root / "requests/requests.jsonl")
    )

    def reply(value):
        if value["request_id"] == ids[0]:
            return api_message("", stop_reason="refusal")
        return api_message(json.dumps(answer(value["request_id"])))

    for _ in range(2):
        run_pilot_assessment(
            config,
            root / "requests",
            root / "locks",
            root / "run",
            client_factory=lambda _: StubClient(reply),
        )
    run_settling_page(
        config,
        root / "sample",
        root / "requests",
        root / "pages",
        root / "locks",
        root / "settling",
    )
    entries = [
        settlement(numbers[0]),
        settlement(numbers[1], label="L"),
        settlement(
            numbers[2],
            outcome="unresolved",
            eligibility=None,
            label=None,
            cited_fields=[],
        ),
    ]
    source = root / "adjudication.json"
    source.write_text(json.dumps(export(root / "settling", ADJUDICATION, entries)))
    lock_export(source, ADJUDICATION, root / "settling", root / "alocks")
    return config, root


def _analyze(config, root, output, **changes):
    arguments = {
        "settling_dir": root / "settling",
        "adjudication_lock_dir": root / "alocks",
        **changes,
    }
    return run_analysis(
        config,
        root / "sample",
        root / "requests",
        root / "pages",
        root / "locks",
        root / "run",
        output,
        **arguments,
    )


def test_rehearsal_gives_the_known_result(rehearsal, tmp_path):
    config, root = rehearsal
    counts = _analyze(config, root, tmp_path / "one")
    assert counts == {
        "records": 14,
        "records_to_settle": 3,
        "unresolved": 1,
        "settled_labels": {"L": 12, "M": 1, "U": 1},
        "claude_status": {"complete": 13, "unavailable": 1},
    }
    summary = json.loads((tmp_path / "one/summary.json").read_text())
    assert summary["made_up"] is True and "MADE-UP" in summary["notice"]
    assert summary["frame_targets"] == 5 * 7 + 12
    with (tmp_path / "one/measures.csv").open(newline="") as stream:
        rows = {
            (r["measure"], r["scope"], r["detail"]): r for r in csv.DictReader(stream)
        }
    row = rows["raw_agreement", SAMPLE, ""]
    assert (row["count"], row["denominator"]) == ("12", "13")
    assert {scope for _, scope, _ in rows} >= set(STRATA)
    with (tmp_path / "one/disagreements.csv").open(newline="") as stream:
        found = {
            (r["kind"], r["value"]): int(r["records"]) for r in csv.DictReader(stream)
        }
    assert found["reason", "label differs"] == 1
    assert found["outcome", "unresolved"] == 1
    assert found["codebook_rule", "R-M1"] == found["catalog_case", "D2"] == 3
    _analyze(config, root, tmp_path / "two")
    for path in (tmp_path / "one").iterdir():
        assert path.read_bytes() == (tmp_path / "two" / path.name).read_bytes()


def test_unsettled_disagreements_stop_the_analysis(rehearsal, tmp_path):
    config, root = rehearsal
    with pytest.raises(ValueError, match="not been settled"):
        _analyze(config, root, tmp_path / "x", settling_dir=None)
    assert not (tmp_path / "x").exists()


@pytest.mark.parametrize("name", ["locks/R1.json", "alocks/adjudication.json"])
def test_changed_locked_file_stops_the_analysis(rehearsal, tmp_path, name):
    config, root = rehearsal
    path = root / name
    original = path.read_bytes()
    path.chmod(0o644)
    path.write_bytes(original + b" ")
    try:
        with pytest.raises(ValueError, match="was changed"):
            _analyze(config, root, tmp_path / "x")
    finally:
        path.write_bytes(original)


def test_changed_assessments_stop_the_analysis(rehearsal, tmp_path):
    config, root = rehearsal
    path = root / "run/ingest-2/assessments.parquet"
    original = path.read_bytes()
    path.write_bytes(original + b" ")
    try:
        with pytest.raises(ValueError, match="SHA-256"):
            _analyze(config, root, tmp_path / "x")
    finally:
        path.write_bytes(original)


def test_a_pending_retry_stops_the_analysis(rehearsal, tmp_path):
    config, root = rehearsal
    hidden = root / "run/ingest-2"
    hidden.rename(root / "moved")
    try:
        with pytest.raises(ValueError, match="retry has not been made"):
            _analyze(config, root, tmp_path / "x")
    finally:
        (root / "moved").rename(hidden)
