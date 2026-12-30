import json
import shutil
import subprocess

import pytest

from mcp_history_security.data.histor import labeling_pilot_page as page_module
from mcp_history_security.data.histor.labeling_pilot_page import (
    codebook_extract,
    page_rules,
    run_pages,
)
from mcp_history_security.data.histor.labeling_pilot_review import (
    ADJUDICATION,
    judgment_errors,
    lock_export,
    permitted_context,
    read_locked,
    records_to_settle,
    run_settling_page,
    settled_labels,
    settlement_errors,
    verify_locks,
)
from mcp_history_security.data.histor.labeling_pilot_sample import (
    read_sample,
    run_requests,
    run_sample,
)
from tests.pilot_support import (
    FUTURE_TEXT,
    INELIGIBLE,
    ROOT,
    export,
    judgment,
    make_project,
    settlement,
    tool,
)

CODEBOOK = ROOT / "docs/research/histor_labeling_methodology_and_codebook_v0_4.md"
RULES = page_rules(codebook_extract(CODEBOOK.read_text(encoding="utf-8")))
CODEBOOK_RULES = tuple(RULES["codebook_rules"])
RECORD = {"changed_fields": ["$.description", "$.title"]}
BEHAVIOR = judgment()["behaviors"][0]
UNRESOLVED = {
    "outcome": "unresolved",
    "eligibility": None,
    "label": None,
    "cited_fields": [],
}

# Every rule between fields: the change to a valid answer, then the errors.
JUDGMENT_CASES = [
    ({}, []),
    ({"label": "M"}, []),
    ({"label": "U", "uncertainty_reason": "contradictory"}, []),
    (INELIGIBLE, []),
    ({"eligibility": None}, ["eligibility_missing"]),
    ({**INELIGIBLE, "eligibility_reason": None}, ["eligibility_reason_missing"]),
    ({**INELIGIBLE, "eligibility_reason": "other"}, ["eligibility_reason_missing"]),
    ({"eligibility_reason": "not_modification"}, ["eligibility_reason_unexpected"]),
    ({"data_issue_escalated": None}, ["escalation_missing"]),
    ({**INELIGIBLE, "data_issue_escalated": False}, ["escalation_required"]),
    ({"rationale": " \n"}, ["rationale_missing"]),
    ({"label": None}, ["label_missing"]),
    ({"label": "X"}, ["label_missing"]),
    ({**INELIGIBLE, "label": "L"}, ["ineligible_with_judgment"]),
    ({"label": "U"}, ["uncertainty_reason_missing"]),
    (
        {"label": "L", "uncertainty_reason": "contradictory"},
        ["uncertainty_reason_unexpected"],
    ),
    ({"cited_fields": []}, ["cited_fields_missing"]),
    ({"cited_fields": ["$.name"]}, ["cited_fields_invalid"]),
    ({"cited_fields": ["$.title", "$.title"]}, ["cited_fields_invalid"]),
    ({"behaviors": []}, ["behaviors_missing"]),
    ({"behaviors": [{**BEHAVIOR, "effect": None}]}, ["behavior_invalid"]),
    ({"behaviors": [{**BEHAVIOR, "category": "x"}]}, ["behavior_invalid"]),
    ({"behaviors": [{**BEHAVIOR, "transition": "x"}]}, ["behavior_invalid"]),
    ({"behaviors": [{**BEHAVIOR, "field_paths": ["$.x"]}]}, ["behavior_invalid"]),
    ({"behaviors": [BEHAVIOR, BEHAVIOR]}, ["behavior_invalid"]),
    ({"existing_concern": None}, ["existing_concern_missing"]),
    ({"vulnerability_attribute": []}, ["vulnerability_missing"]),
    ({"vulnerability_attribute": ["x"]}, ["vulnerability_missing"]),
    (
        {"vulnerability_attribute": ["none", "other"]},
        ["vulnerability_contradiction"],
    ),
    ({"authorization_material": None}, ["authorization_missing"]),
    (
        {"label": "U", "uncertainty_reason": "authorization_material_unknown"},
        ["authorization_required"],
    ),
    ({"context_requested": ["x"]}, ["context_invalid"]),
    ({"context_requested": ["earlier_history"]}, ["context_reason_mismatch"]),
    ({"context_reason": "why"}, ["context_reason_mismatch"]),
    (
        {"label": "U", "uncertainty_reason": "context_unavailable"},
        ["context_required"],
    ),
]
SETTLEMENT_CASES = [
    ({}, []),
    (UNRESOLVED, []),
    (
        {
            "eligibility": "ineligible",
            "eligibility_reason": "not_modification",
            "label": None,
            "cited_fields": [],
        },
        [],
    ),
    ({**UNRESOLVED, "label": "U"}, ["unresolved_with_judgment"]),
    ({"outcome": None}, ["outcome_missing"]),
    ({"rationale": ""}, ["rationale_missing"]),
    ({"disagreement_rules": ["R-NONE"]}, ["disagreement_rules_invalid"]),
    ({"label": "U"}, ["uncertainty_reason_missing"]),
    ({"cited_fields": []}, ["cited_fields_missing"]),
    (
        {"eligibility": "ineligible", "eligibility_reason": "not_modification"},
        ["ineligible_with_judgment"],
    ),
]


# --- Rules (AC-15) --------------------------------------------------------


@pytest.mark.parametrize(("change", "errors"), JUDGMENT_CASES)
def test_judgment_rules(change, errors):
    assert judgment_errors(judgment(**change), RECORD) == errors


@pytest.mark.parametrize(("change", "errors"), SETTLEMENT_CASES)
def test_settlement_rules(change, errors):
    assert settlement_errors(settlement(**change), RECORD, CODEBOOK_RULES) == errors


@pytest.mark.skipif(shutil.which("node") is None, reason="Node is not installed")
def test_page_script_applies_the_same_rules(tmp_path):
    cases = {
        "judgmentErrors": [judgment(**change) for change, _ in JUDGMENT_CASES],
        "settlementErrors": [settlement(**change) for change, _ in SETTLEMENT_CASES],
    }
    data = tmp_path / "cases.json"
    data.write_text(json.dumps({"cases": cases, "record": RECORD, "rules": RULES}))
    script = (
        "const page = require(process.argv[1]);"
        "const d = JSON.parse(require('fs').readFileSync(process.argv[2], 'utf8'));"
        "const out = {};"
        "for (const [name, list] of Object.entries(d.cases))"
        "  out[name] = list.map((item) => page[name](item, d.record, d.rules));"
        "console.log(JSON.stringify(out));"
    )
    path = page_module._TEMPLATE_DIR / "labeling_pilot_page.js"
    result = subprocess.run(
        ["node", "-e", script, str(path), str(data)],
        check=True,
        capture_output=True,
        text=True,
    )
    found = json.loads(result.stdout)
    assert found["judgmentErrors"] == [errors for _, errors in JUDGMENT_CASES]
    assert found["settlementErrors"] == [errors for _, errors in SETTLEMENT_CASES]


@pytest.mark.skipif(shutil.which("node") is None, reason="Node is not installed")
def test_active_time_stops_when_hidden_or_idle():
    script = (
        "const { advanceClock } = require(process.argv[1]);"
        "const c = { lastTick: 0, lastInput: 0 };"
        # Active, then idle past the 300 s limit, then more idle, then hidden.
        "const out = [advanceClock(c, 1000, true, 300000),"
        " advanceClock(c, 400000, true, 300000),"
        " advanceClock(c, 500000, true, 300000)];"
        "c.lastInput = 500000;"
        "out.push(advanceClock(c, 560000, false, 300000));"
        "out.push(advanceClock(c, 561000, true, 300000));"
        "console.log(JSON.stringify(out));"
    )
    path = page_module._TEMPLATE_DIR / "labeling_pilot_page.js"
    result = subprocess.run(
        ["node", "-e", script, str(path)], check=True, capture_output=True, text=True
    )
    assert json.loads(result.stdout) == [1000, 299000, 0, 0, 1000]


# --- Exports and locks (AC-19) --------------------------------------------


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    root = tmp_path_factory.mktemp("review")
    project = make_project(root / "project")
    run_sample(project.config, root / "sample")
    run_requests(project.config, root / "sample", root / "requests")
    run_pages(project.config, root / "sample", root / "requests", root / "pages")
    records = json.loads((root / "pages/page_records.json").read_text())
    return project, root, sorted(records)


def _write(path, value):
    path.write_text(json.dumps(value, indent=1), encoding="utf-8")
    return path


def _entries(numbers, reviewer="R1", **by_record):
    return [judgment(n, reviewer, **by_record.get(n, {})) for n in numbers]


def test_locked_file_is_byte_identical_and_cannot_be_replaced(built, tmp_path):
    _, root, numbers = built
    value = export(root / "pages", "R1", _entries(numbers))
    source = _write(tmp_path / "export.json", value)
    lock_export(source, "R1", root / "pages", tmp_path / "locks")
    locked = tmp_path / "locks/R1.json"
    assert locked.read_bytes() == source.read_bytes()
    with pytest.raises(FileExistsError):
        lock_export(source, "R1", root / "pages", tmp_path / "locks")
    with pytest.raises(ValueError, match="not locked: R2"):
        verify_locks(tmp_path / "locks", ("R1", "R2"))
    found, _ = read_locked(tmp_path / "locks", root / "pages", ("R1",))
    assert list(found["R1"].values()) == value["judgments"]


def test_changed_or_missing_locked_file_is_detected(built, tmp_path):
    _, root, numbers = built
    source = _write(
        tmp_path / "e.json", export(root / "pages", "R1", _entries(numbers))
    )
    with pytest.raises(ValueError, match="no file is locked"):
        verify_locks(tmp_path / "locks", ("R1",))
    lock_export(source, "R1", root / "pages", tmp_path / "locks")
    locked = tmp_path / "locks/R1.json"
    locked.chmod(0o644)
    locked.write_text(locked.read_text().replace('"L"', '"M"', 1))
    with pytest.raises(ValueError, match="was changed"):
        verify_locks(tmp_path / "locks", ("R1",))
    locked.unlink()
    with pytest.raises(ValueError, match="missing"):
        verify_locks(tmp_path / "locks", ("R1",))


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"complete": False}, "complete"),
        ({"complete": 1}, "complete"),
        ({"page_build_id": "x"}, "page_build_id"),
        ({"reviewer": "R2"}, "reviewer"),
        ({"made_up": False}, "made_up"),
        ({"codebook_version": "v0.3"}, "codebook_version"),
        ({"export_type": "histor_labeling_pilot_practice"}, "export_type"),
        ({"extra": 1}, "top-level"),
    ],
)
def test_export_must_belong_to_the_page(built, tmp_path, change, message):
    _, root, numbers = built
    value = {**export(root / "pages", "R1", _entries(numbers)), **change}
    with pytest.raises(ValueError, match=message):
        lock_export(
            _write(tmp_path / "e.json", value), "R1", root / "pages", tmp_path / "l"
        )
    assert not (tmp_path / "l").exists()


@pytest.mark.parametrize(
    ("damage", "message"),
    [
        (lambda e: e.pop(), "missing records"),
        (lambda e: e.__setitem__(1, e[0]), "duplicate"),
        (lambda e: e[0].update(record="P999"), "unknown"),
        (lambda e: e[0].update(record="T01"), "unknown"),
        (lambda e: e[0].pop("minutes"), "fields"),
        (lambda e: e[0].update(stratum="priority"), "fields"),
        (lambda e: e[0].update(label="U"), "uncertainty_reason_missing"),
        (lambda e: e[0].update(reviewer_pseudonym="R2"), "reviewer_mismatch"),
        (lambda e: e[0].update(independent=False), "independence"),
        (lambda e: e[0].update(intra_repeat=True), "independence"),
        (lambda e: e[0].update(minutes=-1), "minutes_invalid"),
        (lambda e: e[0].update(minutes=float("nan")), "minutes_invalid"),
        (lambda e: e[0].update(minutes=True), "minutes_invalid"),
        (lambda e: e[0].update(first_edit_at=None), "edit_times"),
        (lambda e: e[0].update(last_edit_at="2020-01-01T00:00:00Z"), "edit_times"),
        (lambda e: e[0].update(translation_note=""), "optional_text"),
    ],
)
def test_defective_entries_are_rejected(built, tmp_path, damage, message):
    _, root, numbers = built
    entries = _entries(numbers)
    damage(entries)
    value = export(root / "pages", "R1", entries, record_count=len(numbers))
    with pytest.raises(ValueError, match=message):
        lock_export(
            _write(tmp_path / "e.json", value), "R1", root / "pages", tmp_path / "l"
        )
    assert not (tmp_path / "l").exists()


def test_repeated_json_keys_are_rejected(built, tmp_path):
    _, root, numbers = built
    text = json.dumps(export(root / "pages", "R1", _entries(numbers)))
    source = tmp_path / "e.json"
    source.write_text(text.replace('"label": "L"', '"label": "M", "label": "L"', 1))
    with pytest.raises(ValueError, match="repeats a key"):
        lock_export(source, "R1", root / "pages", tmp_path / "l")


# --- Settling -------------------------------------------------------------


def _by_record(*entries):
    return {entry["record"]: entry for entry in entries}


ASKS = {"context_requested": ["earlier_history"], "context_reason": "MADE UP"}


def test_differences_and_context_requests_are_settled():
    first = _by_record(
        judgment("P1"),
        judgment("P2"),
        judgment("P3", **INELIGIBLE),
        judgment("P4", **ASKS),
    )
    second = _by_record(
        judgment("P1", "R2"),
        judgment("P2", "R2", label="M"),
        judgment("P3", "R2"),
        judgment("P4", "R2"),
    )
    assert records_to_settle(first, second) == {
        "P2": ["label differs"],
        "P3": ["eligibility differs"],
        "P4": ["context requested"],
    }
    with pytest.raises(ValueError):
        records_to_settle(first, {})


def test_settled_labels_keep_both_first_judgments():
    first = _by_record(judgment("P1"), judgment("P2"), judgment("P3"))
    second = _by_record(
        judgment("P1", "R2"),
        judgment("P2", "R2", label="M"),
        judgment("P3", "R2", label="M"),
    )
    entries = _by_record(settlement("P2"), settlement("P3", **UNRESOLVED))
    settled = settled_labels(first, second, entries)
    assert [settled[n]["settled_label"] for n in ("P1", "P2", "P3")] == ["L", "M", "U"]
    assert settled["P3"]["uncertainty_reason"] == "contradictory"
    assert settled["P3"]["basis"] == "unresolved"
    assert settled["P2"]["first_labels"] == ["L", "M"]
    for wrong in ({}, _by_record(settlement("P1"), settlement("P2"))):
        with pytest.raises(ValueError, match="does not cover"):
            settled_labels(first, second, wrong)


def test_agreed_uncertain_labels_keep_two_different_reasons():
    def uncertain(record, reviewer, reason):
        return judgment(record, reviewer, label="U", uncertainty_reason=reason)

    first = _by_record(
        uncertain("P1", "R1", "insufficient_evidence"),
        uncertain("P2", "R1", "insufficient_evidence"),
    )
    second = _by_record(
        uncertain("P1", "R2", "equivalence_unclear"),
        uncertain("P2", "R2", "insufficient_evidence"),
    )
    settled = settled_labels(first, second, {})
    assert {r["settled_label"] for r in settled.values()} == {"U"}
    assert {r["basis"] for r in settled.values()} == {"agreed"}
    assert settled["P1"]["uncertainty_reason"] == (
        "insufficient_evidence/equivalence_unclear"
    )
    assert settled["P2"]["uncertainty_reason"] == "insufficient_evidence"


# --- Permitted context (codebook section 7) -------------------------------

SETS = {
    "d0": [tool("zero")],
    "d1": [tool("one")],
    "d2": [tool("two"), tool("x") | {"name": "other"}],
    "d3": [tool("three"), tool("x") | {"name": "other"}],
    "d4": [tool(FUTURE_TEXT)],
}
EVENTS = [
    {"id": 4, "time": "2026-01-04", "before": "d3", "after": "d4"},
    {"id": 1, "time": "2026-01-01", "before": "d0", "after": "d1"},
    {"id": 2, "time": "2026-01-02", "before": "d1", "after": "d2"},
    {"id": 3, "time": "2026-01-03", "before": "d2", "after": "d3"},
]


def _context(classes, events=EVENTS, **changes):
    row = {
        "partition": "train",
        "tool_name": "t",
        "target_change_id": 3,
        "before_digest": "d2",
        "after_digest": "d3",
        "before_definition_hash": page_hash(SETS["d2"][0]),
        **changes,
    }
    return permitted_context(row, classes, events, SETS.__getitem__)


def page_hash(definition):
    from mcp_history_security.data.histor.sources import definition_hash

    return definition_hash(definition)


def test_history_holds_only_dated_versions_before_the_pair():
    items = _context(["earlier_history"])
    assert [(i["observed_at"], i["unavailable"]) for i in items] == [
        (None, True),
        ("2026-01-01", False),
    ]
    assert "one" in items[1]["definition"]
    assert FUTURE_TEXT not in json.dumps(items)


def test_history_without_a_known_observation_time_is_unavailable():
    events = [event for event in EVENTS if event["id"] >= 3]
    assert [i["unavailable"] for i in _context(["earlier_history"], events)] == [True]
    # An unrecorded transition directly before the target.
    events = [event for event in EVENTS if event["id"] != 2]
    assert [i["unavailable"] for i in _context(["earlier_history"], events)] == [True]


def test_target_snapshot_and_documents():
    items = _context(["target_snapshot", "dated_document"])
    assert [i["context_class"] for i in items] == ["target_snapshot", "dated_document"]
    assert items[0]["observed_at"] == "2026-01-03"
    assert '"other"' in items[0]["definition"]
    assert items[1]["unavailable"] is True


@pytest.mark.parametrize(
    "change",
    [
        {"partition": "test"},
        {"target_change_id": 9},
        {"after_digest": "d4"},
    ],
)
def test_context_is_refused_for_a_wrong_record(change):
    with pytest.raises(ValueError):
        _context(["earlier_history"], **change)


def test_settling_page_shows_judgments_and_context_only(built, tmp_path):
    project, root, numbers = built
    changes = {numbers[0]: {"label": "M"}, numbers[1]: ASKS}
    for name, by_record in (("R1", {}), ("R2", changes)):
        value = export(root / "pages", name, _entries(numbers, name, **by_record))
        source = _write(tmp_path / f"{name}.json", value)
        lock_export(source, name, root / "pages", tmp_path / "locks")
    counts = run_settling_page(
        project.config,
        root / "sample",
        root / "requests",
        root / "pages",
        tmp_path / "locks",
        tmp_path / "settling",
    )
    assert counts["records_to_settle"] == 2 and counts["records_with_context"] == 1
    text = (tmp_path / "settling/settling.html").read_text(encoding="utf-8")
    assert "First version." in text
    assert FUTURE_TEXT not in text
    sample, _ = read_sample(root / "sample")
    assert page_module.count_forbidden(text, sample) == 0
    entries = [settlement(numbers[0]), settlement(numbers[1], label="L")]
    source = _write(
        tmp_path / "a.json", export(tmp_path / "settling", ADJUDICATION, entries)
    )
    lock_export(source, ADJUDICATION, tmp_path / "settling", tmp_path / "alocks")
    found, _ = read_locked(tmp_path / "alocks", tmp_path / "settling", (ADJUDICATION,))
    assert set(found[ADJUDICATION]) == {numbers[0], numbers[1]}
    entries[0]["adjudicator"] = None
    source = _write(
        tmp_path / "b.json", export(tmp_path / "settling", ADJUDICATION, entries)
    )
    with pytest.raises(ValueError, match="adjudicator_missing"):
        lock_export(source, ADJUDICATION, tmp_path / "settling", tmp_path / "blocks")


def test_settling_needs_both_locks(built, tmp_path):
    project, root, numbers = built
    source = _write(
        tmp_path / "e.json", export(root / "pages", "R1", _entries(numbers))
    )
    lock_export(source, "R1", root / "pages", tmp_path / "locks")
    with pytest.raises(ValueError, match="not locked"):
        run_settling_page(
            project.config,
            root / "sample",
            root / "requests",
            root / "pages",
            tmp_path / "locks",
            tmp_path / "settling",
        )
