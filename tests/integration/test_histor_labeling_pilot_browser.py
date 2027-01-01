"""Browser tests of the labeling page, on MADE-UP records only.

Run with: uv run --with playwright pytest <this file>.  Skipped when
Playwright or its Chromium is absent; a skipped test was not run.
"""

import json
import os
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

from mcp_history_security.data.histor.labeling_pilot_closing import (
    USAGES,
    build_results_page,
    final_rows,
)
from mcp_history_security.data.histor.labeling_pilot_page import (
    request_pair,
    run_pages,
)
from mcp_history_security.data.histor.labeling_pilot_review import (
    ADJUDICATION,
    lock_export,
    run_settling_page,
)
from mcp_history_security.data.histor.labeling_pilot_sample import (
    run_requests,
    run_sample,
)
from mcp_history_security.data.histor.sources import jsonl_records
from tests.pilot_support import export, judgment, make_check_project, make_project
from tests.unit.test_histor_labeling_pilot_check import SMALL, Rehearsal
from tests.unit.test_histor_labeling_pilot_closing import (
    make_finished,
    run_all,
    unusual_page,
)
from tests.unit.test_histor_labeling_pilot_final_checks import (
    Checks,
    make_final_project,
)

playwright = pytest.importorskip("playwright.sync_api")
SCREENSHOTS = os.environ.get("HISTOR_PILOT_SCREENSHOTS")
HOSTILE = (
    "</script><script>window.hacked=1</script><img src=x onerror='window.hacked=1'>"
    "<a href='https://evil.example/'>link</a> javascript:alert(1) {{DATA}}"
)


@pytest.fixture(scope="module")
def browser():
    with playwright.sync_playwright() as runner:
        try:
            found = runner.chromium.launch()
        except playwright.Error:
            pytest.skip("Chromium for Playwright is not installed")
        yield found
        found.close()


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    root = tmp_path_factory.mktemp("browser")
    project = make_project(root / "project", hostile=HOSTILE)
    run_sample(project.config, root / "sample")
    run_requests(project.config, root / "sample", root / "requests")
    run_pages(project.config, root / "sample", root / "requests", root / "pages")
    return project, root


class Session:
    """One offline browser profile; every attempted request is recorded."""

    def __init__(self, browser):
        self.context = browser.new_context(
            offline=True, accept_downloads=True, viewport={"width": 1400, "height": 900}
        )
        self.requests = []
        self.errors = []
        self.context.on("request", lambda r: self.requests.append(r.url))

    def open(self, path: Path):
        page = self.context.new_page()
        page.on("pageerror", lambda error: self.errors.append(str(error)))
        page.on(
            "console",
            lambda m: self.errors.append(m.text) if m.type == "error" else None,
        )
        page.goto(path.as_uri())
        return page

    def outside(self, path: Path) -> list:
        allowed = (path.as_uri(), "blob:")
        return [url for url in self.requests if not url.startswith(allowed)]


@pytest.fixture()
def session(browser):
    value = Session(browser)
    yield value
    value.context.close()


def _pick(page, name, value):
    page.locator(f'#form input[name="{name}"][value="{value}"]').check()


def _judge(page, label="L", reason=None):
    _pick(page, "eligibility", "eligible")
    _pick(page, "label", label)
    if reason:
        _pick(page, "uncertainty-reason", reason)
    page.locator('#form input[name="cited-fields"]').first.check()
    page.fill('#form textarea[name="rationale"]', "MADE-UP rationale.")
    page.click("#add-behavior")
    page.locator('#form input[name="behavior-fields-0"]').first.check()
    page.select_option('select[name="behavior-category-0"]', "not_applicable")
    page.select_option('select[name="behavior-transition-0"]', "introduced")
    page.select_option('select[name="behavior-effect-0"]', "benign")
    _pick(page, "existing-concern", "none")
    _pick(page, "vulnerability", "none")
    _pick(page, "authorization", "true" if reason else "false")
    _pick(page, "escalation", "false")


def _shoot(page, name):
    if SCREENSHOTS:
        # A single element has no option for the full page.
        whole = {"full_page": True} if hasattr(page, "goto") else {}
        page.screenshot(path=str(Path(SCREENSHOTS) / f"{name}.png"), **whole)


def _export(page, target):
    with page.expect_download() as found:
        page.click("#export")
    found.value.save_as(target)
    return json.loads(target.read_text(encoding="utf-8"))


def test_full_offline_session_makes_no_request(browser, session, built, tmp_path):
    _, root = built
    path = root / "pages/labeling_R1.html"
    page = session.open(path)
    assert page.locator("#open-pilot").is_disabled()
    for number in range(12):
        assert page.locator("#catalog-answer").count() == 0
        assert page.locator("#check-answer").is_disabled()
        if number == 1:
            _judge(page, "U", "authorization_material_unknown")
        else:
            _judge(page)
        page.click("#check-answer")
        assert "Catalog case" in page.locator("#catalog-answer").inner_text()
        if number == 0:
            _shoot(page, "practice")
        if number < 11:
            page.click("#next")
    practice = _export(page, tmp_path / "practice.json")
    assert practice["export_type"].endswith("_practice") and practice["complete"]
    page.click("#open-pilot")
    count = page.locator("#record-list button").count()
    assert count == 14
    for number in range(count):
        assert page.locator("#catalog-answer").count() == 0
        _judge(page)
        assert "complete" in page.locator("#problems").inner_text()
        if number == 0:
            _shoot(page, "record")
            partial = _export(page, tmp_path / "partial.json")
            assert partial["complete"] is False
            assert len(partial["judgments"]) == 1
            with pytest.raises(ValueError, match="complete"):
                lock_export(
                    tmp_path / "partial.json", "R1", root / "pages", tmp_path / "locks"
                )
        if number < count - 1:
            page.click("#next")
    value = _export(page, tmp_path / "R1.json")
    assert value["complete"] is True
    # The practice file can never be locked; the pilot file can.
    with pytest.raises(ValueError):
        lock_export(
            tmp_path / "practice.json", "R1", root / "pages", tmp_path / "locks"
        )
    lock_export(tmp_path / "R1.json", "R1", root / "pages", tmp_path / "locks")
    assert session.outside(path) == []
    assert session.errors == []


def test_tool_text_is_inert(session, built):
    _, root = built
    path = root / "pages/labeling_R1.html"
    page = session.open(path)
    text = json.loads(page.locator("#page-data").text_content())
    # Reach the pilot section through the page's own stored state.
    key = "histor-labeling-pilot:" + text["page_build_id"]
    state = {"practice": {}, "pilot": {}, "section": "pilot", "position": 0}
    page.close()
    page = session.context.new_page()
    page.add_init_script(
        f"localStorage.setItem({json.dumps(key)}, {json.dumps(json.dumps(state))})"
    )
    page.goto(path.as_uri())
    assert page.locator("main h2").first.inner_text().startswith("Record P")
    body = page.locator("main").inner_text()
    assert "<img src=x" in body and "</script><script>" in body and "{{DATA}}" in body
    assert "\\u200b" in body
    assert page.locator("main img, main a, main script, main iframe").count() == 0
    assert page.evaluate("window.hacked") is None
    assert session.outside(path) == []


def test_page_policy_blocks_a_request(session, built):
    _, root = built
    page = session.open(root / "pages/labeling_R1.html")
    blocked = page.evaluate(
        "() => new Promise((done) => {"
        " document.addEventListener('securitypolicyviolation',"
        "   (event) => done(event.effectiveDirective));"
        " fetch('https://made-up.invalid/').catch(() => {});"
        " setTimeout(() => done('none'), 3000); })"
    )
    assert blocked == "connect-src"


def test_work_survives_closing_the_page(session, built):
    _, root = built
    path = root / "pages/labeling_R2.html"
    page = session.open(path)
    page.fill('#form textarea[name="rationale"]', "MADE-UP note to keep")
    _pick(page, "label", "M")
    page.click("#next")
    page.close()
    page = session.open(path)
    assert page.locator('#record-list [aria-current="true"]').inner_text() == "T02"
    page.locator("#record-list button").first.click()
    kept = page.locator('#form textarea[name="rationale"]').input_value()
    assert kept == "MADE-UP note to keep"
    assert page.locator('#form input[name="label"][value="M"]').is_checked()
    assert page.locator("#banner").is_hidden()


def test_backup_file_restores_the_work(browser, session, built, tmp_path):
    _, root = built
    path = root / "pages/labeling_R1.html"
    page = session.open(path)
    page.fill('#form textarea[name="rationale"]', "MADE-UP backup")
    _export(page, tmp_path / "backup.json")
    other = Session(browser)
    page = other.open(path)
    page.set_input_files("#load-file", tmp_path / "backup.json")
    playwright.expect(page.locator('#form textarea[name="rationale"]')).to_have_value(
        "MADE-UP backup"
    )
    other.context.close()


def _without(value, name):
    return {key: item for key, item in value.items() if key != name}


def _damaged_entry(value, **changes):
    return {**value, "judgments": [{**value["judgments"][0], **changes}]}


@pytest.mark.parametrize(
    "damage",
    [
        lambda value: None,
        lambda value: [],
        lambda value: _without(value, "judgments"),
        lambda value: _without(value, "export_type"),
        lambda value: {**value, "judgments": [None]},
        lambda value: _damaged_entry(value, minutes=None),
        lambda value: _damaged_entry(value, cited_fields=None),
        lambda value: _damaged_entry(value, behaviors=[None]),
    ],
)
def test_damaged_backup_is_refused_with_a_message(session, built, tmp_path, damage):
    _, root = built
    page = session.open(root / "pages/labeling_R1.html")
    rationale = page.locator('#form textarea[name="rationale"]')
    rationale.fill("MADE-UP backup")
    value = _export(page, tmp_path / "backup.json")
    rationale.fill("MADE-UP newer answer")
    (tmp_path / "damaged.json").write_text(json.dumps(damage(value)))
    messages = []

    def accept(dialog):
        messages.append(dialog.message)
        dialog.accept()

    page.on("dialog", accept)
    page.set_input_files("#load-file", tmp_path / "damaged.json")
    page.wait_for_timeout(300)
    assert messages == ["This file is not a valid export."]
    assert rationale.input_value() == "MADE-UP newer answer"
    assert session.errors == []


def _minutes(page, target):
    return _export(page, target)["judgments"][0]["minutes"]


def test_minutes_exclude_hidden_and_idle_time(browser, built, tmp_path):
    _, root = built
    value = Session(browser)
    page = value.context.new_page()
    page.clock.install(time=0)
    page.goto((root / "pages/labeling_R1.html").as_uri())
    page.fill('#form textarea[name="rationale"]', "x")
    page.clock.run_for(120_000)
    assert _minutes(page, tmp_path / "a.json") == pytest.approx(2, abs=0.1)
    # Idle for an hour: only the limit of five minutes is counted.
    page.fill('#form textarea[name="rationale"]', "xy")
    page.clock.run_for(3_600_000)
    idle = _minutes(page, tmp_path / "b.json")
    assert idle == pytest.approx(7, abs=0.1)
    # Hidden for three minutes: nothing is counted.
    toggle = (
        "hidden => { Object.defineProperty(document, 'hidden',"
        " { configurable: true, get: () => hidden });"
        " document.dispatchEvent(new Event('visibilitychange')); }"
    )
    page.evaluate(toggle, True)
    page.clock.run_for(180_000)
    page.evaluate(toggle, False)
    assert _minutes(page, tmp_path / "c.json") == pytest.approx(idle, abs=0.1)
    page.clock.run_for(60_000)
    after = _minutes(page, tmp_path / "d.json")
    assert after == pytest.approx(idle + 1, abs=0.1)
    value.context.close()


def test_storage_failure_shows_a_warning(session, built):
    _, root = built
    page = session.context.new_page()
    page.add_init_script(
        "Storage.prototype.setItem = () => { throw new Error('made up'); };"
    )
    page.goto((root / "pages/labeling_R1.html").as_uri())
    assert "NOT being saved" in page.locator("#banner").inner_text()


def test_settling_page_exports_a_lockable_file(session, built, tmp_path):
    project, root = built
    numbers = sorted(json.loads((root / "pages/page_records.json").read_text()))
    asks = {"context_requested": ["earlier_history"], "context_reason": "MADE UP"}
    changes = {numbers[0]: {"label": "M"}, numbers[1]: asks}
    for name, by_record in (("R1", {}), ("R2", changes)):
        entries = [judgment(n, name, **by_record.get(n, {})) for n in numbers]
        source = tmp_path / f"{name}.json"
        source.write_text(json.dumps(export(root / "pages", name, entries)))
        lock_export(source, name, root / "pages", tmp_path / "locks")
    run_settling_page(
        project.config,
        root / "sample",
        root / "requests",
        root / "pages",
        tmp_path / "locks",
        tmp_path / "settling",
    )
    path = tmp_path / "settling/settling.html"
    page = session.open(path)
    page.fill('#form input[name="adjudicator"]', "R1+R2")
    for number in range(2):
        assert "First judgments" in page.locator("main").inner_text()
        _pick(page, "outcome", "resolved")
        _pick(page, "eligibility", "eligible")
        _pick(page, "label", "M")
        page.locator('#form input[name="cited-fields"]').first.check()
        page.fill('#form textarea[name="rationale"]', "MADE-UP rationale.")
        if number == 0:
            _shoot(page, "settling")
            page.click("#next")
    _export(page, tmp_path / "adjudication.json")
    lock_export(
        tmp_path / "adjudication.json",
        ADJUDICATION,
        tmp_path / "settling",
        tmp_path / "alocks",
    )
    assert session.outside(path) == []
    assert session.errors == []


# --- The page for one checker (ADR 009) -----------------------------------


@pytest.fixture(scope="module")
def owner(tmp_path_factory):
    """The owner's page, built by all stages before it, with hostile text."""
    root = tmp_path_factory.mktemp("owner")
    project = make_check_project(root / "check", check=SMALL, hostile=HOSTILE)
    (root / "stages").mkdir()
    rehearsal = Rehearsal(project, root / "stages")
    rehearsal.fixtures()
    rehearsal.claude()
    rehearsal.before_the_check()
    # The tests above open a reviewer's page by name; give them this one.
    (root / "pages").mkdir()
    for name in ("R1", "R2"):
        shutil.copyfile(
            rehearsal.at.page / "labeling_owner.html",
            root / f"pages/labeling_{name}.html",
        )
    return rehearsal, root


def test_owner_page_from_practice_to_the_locked_file(session, owner, tmp_path):
    rehearsal, _ = owner
    path = rehearsal.at.page / "labeling_owner.html"
    page = session.open(path)
    assert (page.title(), page.locator("h1").inner_text()) == (
        "Labeling check",
        "Labeling check",
    )
    for number in range(12):
        if number == 1:
            _judge(page, "U", "authorization_material_unknown")
        else:
            _judge(page)
        page.click("#check-answer")
        if number < 11:
            page.click("#next")
    page.click("#open-pilot")
    count = page.locator("#record-list button").count()
    assert count == 8
    for number in range(count):
        body = page.locator("body").inner_text()
        assert "until your file is locked" in body
        assert "recorded only; none is supplied in this check" in body
        for text in ("both files", "reviewer", "supplied later", "Claude said"):
            assert text not in body, text
        _judge(page)
        if number == 0:
            _shoot(page, "owner_check")
            _export(page, tmp_path / "partial.json")
            with pytest.raises(ValueError, match="not answered"):
                rehearsal.stage(
                    "lock",
                    export=tmp_path / "partial.json",
                    page_dir=rehearsal.at.page,
                    lock_dir=tmp_path / "locks",
                )
        if number < count - 1:
            page.click("#next")
    assert _export(page, tmp_path / "owner.json")["complete"] is True
    locked = rehearsal.stage(
        "lock",
        export=tmp_path / "owner.json",
        page_dir=rehearsal.at.page,
        lock_dir=tmp_path / "locks",
    )
    assert locked["records"] == 8
    same = (tmp_path / "locks/owner.json").read_bytes()
    assert same == (tmp_path / "owner.json").read_bytes()
    assert session.outside(path) == []
    assert session.errors == []


def test_two_reviewer_texts_are_kept(session, built):
    page = session.open(built[1] / "pages/labeling_R1.html")
    assert page.locator("h1").inner_text() == "Labeling pilot, reviewer R1"
    assert "supplied later, when settling" in page.locator("body").inner_text()
    script = page.content()
    assert "Do not discuss pilot records until both files are locked." in script


@pytest.mark.parametrize(
    "behavior",
    [
        test_tool_text_is_inert,
        test_page_policy_blocks_a_request,
        test_work_survives_closing_the_page,
        test_storage_failure_shows_a_warning,
    ],
    ids=lambda test: test.__name__,
)
def test_owner_page_behaves_like_a_reviewer_page(session, owner, behavior):
    behavior(session, owner)


def test_owner_page_restores_a_backup(browser, session, owner, tmp_path):
    test_backup_file_restores_the_work(browser, session, owner, tmp_path)


@pytest.mark.parametrize(
    "damage", [lambda value: [], lambda value: _damaged_entry(value, minutes=None)]
)
def test_owner_page_refuses_a_damaged_backup(session, owner, tmp_path, damage):
    test_damaged_backup_is_refused_with_a_message(session, owner, tmp_path, damage)


def test_owner_page_measures_active_time_only(browser, owner, tmp_path):
    test_minutes_exclude_hidden_and_idle_time(browser, owner, tmp_path)


def test_page_without_practice_opens_with_the_first_update(session, tmp_path):
    project = make_final_project(tmp_path / "project")
    checks = Checks(project, tmp_path)
    checks.prepare()
    path = tmp_path / "page/labeling_owner.html"
    page = session.open(path)
    data = json.loads(page.locator("#page-data").text_content())
    order = [record["record"] for record in data["records"]]
    count = page.locator("#record-list button").count()
    assert count == len(order) == 5
    assert page.locator("#check-answer").count() == 0
    for number in range(1, count + 1):
        heading = page.locator("main h2").first.inner_text()
        assert heading.startswith(f"Record {order[number - 1]}")
        _judge(page)
        if number == 1:
            _shoot(page, "blind_check")
        if number < count:
            page.click("#next")
    assert _export(page, tmp_path / "owner.json")["complete"] is True
    locked = checks.stage(
        "lock",
        export=tmp_path / "owner.json",
        page_dir=tmp_path / "page",
        lock_dir=tmp_path / "locks",
    )
    assert locked["records"] == 5
    assert session.outside(path) == []
    assert session.errors == []


# --- The read-only results page (ADR 010) ---------------------------------

# What the page says, written out here: a test that takes a sentence from the
# code also passes when the sentence says the opposite.
NOT_CHECKED = "Labeled by Claude. Not checked by a person."
LABEL_WORDS = {"L": "L (legitimate)", "M": "M (malicious)", "U": "U (uncertain)"}
SET_WORDS = {"pilot": "Pilot", "cancelled_blind_check": "Cancelled blind check"}
USAGE_WORDS = {
    "presumed_legitimate": "Presumed legitimate. Claude found the update legitimate, "
    "and there is no priority route and no priority reason. This is presumed, not "
    "proven.",
    "held_back": "Held back. Claude labeled the update L, but it has a priority route "
    "or a priority reason. It is not used as a legitimate example.",
    "suspected_malicious": "Suspected malicious. Claude labeled the update M. It is "
    "never used as proven malicious.",
    "uncertain": "Uncertain. Claude labeled the update U: the evidence does not "
    "decide it.",
    "unlabeled": "Unlabeled. There is no complete answer, so the record is not used.",
    "known_case": "Known case. The project wrote this case itself. It is never "
    "counted as a real update.",
}
REASON_WORDS = {
    "priority_route": "the scanner route is priority",
    "priority_reason_in_answer": "Claude's answer holds a priority reason",
}


@pytest.fixture(scope="module")
def results(tmp_path_factory):
    """The page of a finished MADE-UP activity, and one of unusual records."""
    root = tmp_path_factory.mktemp("results")
    finished = make_finished(root, hostile=HOSTILE)
    labels, summary, page = run_all(finished.config, root)
    unusual = root / "unusual.html"
    unusual.write_text(build_results_page(unusual_page(finished)), encoding="utf-8")
    rows = list(jsonl_records(labels / "labels.jsonl"))
    requests = final_rows(finished.config)[1]
    return SimpleNamespace(
        rows=rows,
        pairs=[request_pair(requests[row["subject_id"]]) for row in rows],
        summary=json.loads((summary / "summary.json").read_text(encoding="utf-8")),
        path=page / "results.html",
        unusual=unusual,
    )


def _shown(page):
    return page.locator("details.record:visible").evaluate_all(
        "items => items.map(item => item.dataset.record)"
    )


def _expect(page, rows, wanted):
    """The visible records and the stated number must be the wanted rows."""
    numbers = [row["record"] for row in wanted]
    status = page.locator("#shown").inner_text()
    assert status == f"Showing {len(numbers)} of {len(rows)} records"
    assert _shown(page) == numbers
    assert page.locator("#no-match").is_visible() == (not numbers)


def _cells(page, table):
    """Rows of a table as lists of text; group headings are left out."""
    found = page.locator(f"#{table} tbody tr:not(.group)").evaluate_all(
        "rows => rows.map(row => [...row.cells].map(cell => cell.textContent))"
    )
    return [[title, *map(int, values)] for title, *values in found]


def _facts(entry):
    """The facts of an opened entry by name."""
    names = entry.locator("dt").all_text_contents()
    return dict(zip(names, entry.locator("dd").all_text_contents(), strict=True))


def _facts_wanted(row):
    """The same from the label file, written out again."""

    def words(value):
        return (value or "none").replace("_", " ")

    known = row["origin"] == "known_case"
    if row["label"]:
        label = LABEL_WORDS[row["label"]]
    elif row["unlabeled_reason"] == "input_exceeds_limit":
        size = f"{row['request_chars']:,}"
        label = f"No label: the message has {size} characters, and the limit is 60,000."
    else:
        label = "No label: there is no complete answer after the permitted retry."
    wanted = {
        "Set": SET_WORDS[row["record_set"]],
        "Label": label,
        "Usage": USAGE_WORDS[row["usage"]],
    }
    if known:
        wanted["Kind"] = "Project-written case"
        wanted["Expected label"] = LABEL_WORDS[row["expected_label"]]
    if row["label"]:
        wanted |= {
            "Claude's reason": row["rationale"],
            "Cited fields": "".join(row["cited_fields"]),
            "Uncertainty reason": words(row["uncertainty_reason"]),
            "Concern before the update": words(row["existing_concern"]),
            "Hidden content": words(row["hidden_content"]),
            "Authorization concern": "yes" if row["authorization_concern"] else "no",
            "Cross-tool concern": "yes" if row["cross_tool_concern"] else "no",
            "Requested context": ", ".join(map(words, row["context_requested"]))
            or "none",
        }
    if not known:
        wanted["Scanner route"] = row["preliminary_route"]
        reasons = [REASON_WORDS[name] for name in row["priority_reasons"]]
        wanted["Priority reasons"] = "; ".join(reasons) or "none"
    wanted["Made with"] = (
        f"protocol {row['protocol_version']}, codebook {row['codebook_version']}, "
        f"model {row['model_version']}"
    )
    return wanted


def _marked_lines(side):
    """The numbers of the marked lines in one definition."""
    return side.locator("pre > span").evaluate_all(
        "lines => lines.flatMap((line, index) =>"
        " line.classList.contains('line-changed') ? [index] : [])"
    )


def _style(place, name):
    return place.evaluate("(node, name) => getComputedStyle(node)[name]", name)


def _marks_on_page(entry):
    """Each marked piece of the changes: its classes and its text."""
    return entry.locator(".change .text span[class]").evaluate_all(
        "items => items.map(item => [[...item.classList].sort(), item.textContent])"
    )


def _marks_wanted(record):
    """The same from the page data, written out again."""
    wanted = []
    for field in record["differences"]["fields"]:
        for change, kind, text in field["runs"]:
            names = {"+": ["added"], "-": ["removed"], "=": []}[change]
            names += {"hidden": ["hidden-character"], "newline": ["newline"]}.get(
                kind, []
            )
            if names:
                wanted.append([sorted(names), "↵" if kind == "newline" else text])
    return wanted


def _page_records(page):
    return json.loads(page.locator("#page-data").text_content())["records"]


def test_results_page_shows_the_summary_numbers(session, results):
    page = session.open(results.path)
    assert page.title() == "Results of Activity 03.06"
    real = results.summary["real_updates"]
    parts = [real[name] for name in ("pilot", "cancelled_blind_check", "both_sets")]
    expected = [[part["records"] for part in parts]]
    names = ("L", "M", "U", "no_complete_answer")
    order = {
        "labels": names,
        "usage": USAGES[:-1],
        "unlabeled_reasons": ("input_exceeds_limit", "unavailable"),
        "held_back_reasons": (
            "priority_route_only",
            "priority_reason_in_answer_only",
            "both",
        ),
        "presumed_legitimate_by_route": ("none", "standard", "priority"),
        "presumed_legitimate_by_existing_concern": (
            "none",
            "persistent_suspicious",
            "persistent_malicious",
        ),
    }
    for name, keys in order.items():
        assert set(keys) == set(parts[0][name])
        expected += [[part[name][key] for part in parts] for key in keys]
    assert [values for _, *values in _cells(page, "real-updates")] == expected
    usage = {title: values[-1] for title, *values in _cells(page, "real-updates")}
    assert (usage["Presumed legitimate"], usage["Held back"]) == (8, 5)
    known = results.summary["known_cases"]["labels_by_expected_label"]
    assert _cells(page, "known-cases") == [
        [label, *(known[label][name] for name in names)] for label in "LMU"
    ]
    attack = results.summary["attack_test"]
    kinds = ("real_malicious", "constructed_attack", "real_benign")
    assert [values for _, *values in _cells(page, "attack-counts")] == [
        [attack["counts"][kind][name] for name in ("pairs", *names)] for kind in kinds
    ]
    rule = page.locator("#pass-rule").inner_text()
    assert "Labeled M or U: 6 of 7 attacks, among them 3 of 3 real ones" in rule
    assert "at least 6 attacks and 3 real ones. The rule is met." in rule
    meaning = page.locator("#attack-meaning").inner_text()
    assert "the described authority of the tool grew" in meaning
    assert "This is not the same as M or U. A U also counts for the rule." in meaning
    limits = page.locator("#limits li").all_inner_texts()
    assert limits == results.summary["limits"]
    _shoot(page, "results")
    assert session.errors == []


def test_results_page_says_what_the_numbers_mean(session, results):
    """Every heading, row title and sentence around the counts."""
    page = session.open(results.path)
    concerns = ["none", "persistent suspicious", "persistent malicious"]
    titles = {
        "real-updates": [
            *("", "Pilot records", "Cancelled blind check", "Both sets"),
            "Real updates",
            *("Claude's label", "L", "M", "U", "No label"),
            *("Usage", "Presumed legitimate", "Held back", "Suspected malicious"),
            *("Uncertain", "Unlabeled"),
            *("Why there is no label", "over the size limit", "no complete answer"),
            *("Why an L is held back", "scanner route only", "Claude's answer only"),
            "scanner route and Claude's answer",
            "Presumed legitimate, by scanner route",
            *("route none", "route standard", "route priority"),
            "Presumed legitimate, by concern that existed before the update",
            *concerns,
        ],
        "known-cases": [
            *("Expected label", "Claude: L", "Claude: M", "Claude: U"),
            *("Claude: No label", "L", "M", "U"),
        ],
        "attack-counts": [
            *("", "Pairs", "L", "M", "U", "No label"),
            *("Real attacks", "Constructed attacks", "Benign pairs"),
        ],
    }
    for table, wanted in titles.items():
        assert page.locator(f"#{table} th").all_text_contents() == wanted
    assert page.locator("main h2, main h3").all_text_contents() == [
        *("Summary", "Real updates", "Project-written cases"),
        *("Attack test", "Limits", "Records"),
    ]
    assert page.locator("main p.lead").all_text_contents() == [
        "19 records: 17 real updates and 2 cases that the project wrote itself. The "
        "two are counted apart. All numbers are counts of these records; they say "
        "nothing about how often an update is malicious elsewhere.",
        "The expected label was fixed before Claude labeled the case.",
        "Published pairs with known attacks. They are not updates of this project "
        "and are not in the list of records.",
        "Labeled M or U: 6 of 7 attacks, among them 3 of 3 real ones. The owner's "
        "pass rule asks for at least 6 attacks and 3 real ones. The rule is met. "
        "Benign pairs are not part of the rule.",
        "In the dataset, the flag on these attacks means that the described "
        "authority of the tool grew. This is not the same as M or U. A U also "
        "counts for the rule.",
        "The test is small, comes from few tools and uses descriptions only. The "
        "model may have seen the pairs before.",
        "Open a record to see Claude's reason and the update.",
    ]
    assert session.errors == []


def test_results_page_entries(session, results):
    """Every record shows its own label, usage, reason and definitions."""
    page = session.open(results.path)
    records = page.locator("details.record")
    assert records.count() == len(results.rows) == 19
    known = [row for row in results.rows if row["origin"] == "known_case"]
    # Otherwise a page that mixes up the two labels would pass.
    assert any(row["label"] != row["expected_label"] for row in known)
    assert {row["usage"] for row in results.rows} == USAGE_WORDS.keys()
    page_records = _page_records(page)
    for index, row in enumerate(results.rows):
        entry = records.nth(index)
        head = entry.locator("summary")
        text = head.inner_text()
        assert row["record"] in text and row["tool_name"] in text
        assert head.locator("> span").all_text_contents()[2:] == [
            f"Label {row['label']}" if row["label"] else "No label",
            USAGE_WORDS[row["usage"]].split(".")[0],
            SET_WORDS[row["record_set"]],
        ]
        assert entry.locator(".body").count() == 0
        head.click()
        entry.locator(".body").wait_for()
        body = entry.locator(".body").inner_text()
        assert "Before the update" in body and "After the update" in body
        assert entry.locator(".added").count() > 0
        assert _marks_on_page(entry) == _marks_wanted(page_records[index])
        # The two definitions, each on its own side.
        sides = entry.locator(".sides > div")
        assert sides.locator("h3").all_text_contents() == [
            "Before the update",
            "After the update",
        ]
        texts = sides.locator("pre").all_text_contents()
        assert [json.loads(text) for text in texts] == list(results.pairs[index])
        parts = page_records[index]["differences"]
        marked = [_marked_lines(side) for side in sides.all()]
        assert marked == [parts["before_lines"], parts["after_lines"]]
        assert marked[1]
        # Every fact, so that a missing or an extra one is found too.
        assert _facts(entry) == _facts_wanted(row)
        # Closing and opening again must not build the body twice.
        head.click()
        head.click()
        page.wait_for_timeout(20)
        assert entry.locator(".body").count() == 1
        if row["usage"] in ("held_back", "unlabeled", "known_case"):
            _shoot(entry, f"results_{row['usage']}")
        head.click()
    assert session.errors == []


def test_results_page_shows_unusual_records(session, results):
    page = session.open(results.unusual)
    bodies, marks = [], []
    legend = (
        "Removed text is struck through and added text is underlined. ↵ marks a line "
        "break. MADE-UP statement."
    )
    for entry, record in zip(
        page.locator("details.record").all(), _page_records(page), strict=True
    ):
        entry.locator("summary").click()
        entry.locator(".body").wait_for()
        bodies.append(entry.locator(".body").inner_text())
        marks.append(_marks_on_page(entry))
        assert marks[-1] == _marks_wanted(record)
        assert entry.locator(".body > p").all_text_contents() == [legend]
        page.wait_for_timeout(20)
    long, empty, hidden, equal, missing, hostile, _ = bodies
    assert len(long) > 100_000 and "No label: the message has" in long
    assert "Claude's reason" not in long
    assert "MADE-UP text." in empty
    assert "\\u200b\\u202e" in hidden and "\u200b" not in hidden
    assert [["added", "hidden-character"], "\\u200b\\u202e"] in marks[2]
    removed = [classes for classes, _ in marks[6]]
    for classes in (
        ["removed"],
        ["newline", "removed"],
        ["hidden-character", "removed"],
    ):
        assert classes in removed
    # The marks look as the page says; other text and lines have no mark.
    last = page.locator("details.record").nth(6)
    for name, line in (("removed", "line-through"), ("added", "underline")):
        for piece in page.locator(f".change .{name}").all():
            assert _style(piece, "textDecorationLine") == line
    plain = last.locator("pre > span:not(.line-changed)").first
    assert _style(plain, "textDecorationLine") == "none"
    for name in (".line-changed", ".hidden-character"):
        shown = _style(last.locator(name).first, "backgroundColor")
        assert shown != _style(plain, "backgroundColor"), name
    assert "$.inputSchema.properties.q" in equal
    assert "(added)" in missing
    assert "<img src=x" in hostile and "{{DATA}}" in hostile
    page.locator("details.record").nth(5).scroll_into_view_if_needed()
    _shoot(page.locator("details.record").nth(5), "results_hostile")
    assert page.locator("main img, main a, main script, main iframe").count() == 0
    assert page.evaluate("window.hacked") is None
    assert session.outside(results.unusual) == []
    assert session.errors == []


def test_results_page_is_offline_and_inert(session, results):
    page = session.open(results.path)
    for head in page.locator("details.record > summary").all():
        head.click()
    page.locator(".body").nth(18).wait_for()
    text = page.locator("#records").inner_text()
    assert "<img src=x" in text and "</script><script>" in text and "{{DATA}}" in text
    tags = "main img, main a, main script, main iframe, main form, main textarea"
    assert page.locator(tags).count() == 0
    # Three filters, one search field and one button are the only controls.
    assert page.locator("select").count() == 3
    assert page.locator("input").count() == page.locator("button").count() == 1
    assert page.locator("input").get_attribute("type") == "search"
    assert page.locator("[contenteditable], [onclick], [href], [src]").count() == 0
    assert page.evaluate("window.hacked") is None
    kept = page.evaluate("[localStorage.length, sessionStorage.length]")
    assert kept == [0, 0]
    assert session.outside(results.path) == []
    assert session.errors == []
    blocked = page.evaluate(
        "() => new Promise((done) => {"
        " document.addEventListener('securitypolicyviolation',"
        "   (event) => done(event.effectiveDirective));"
        " fetch('https://made-up.invalid/').catch(() => {});"
        " setTimeout(() => done('none'), 3000); })"
    )
    assert blocked == "connect-src"


@pytest.mark.parametrize("size", [(1400, 900), (390, 780)], ids=["wide", "narrow"])
def test_results_page_always_says_not_checked(browser, results, size):
    width, height = size
    for script in (True, False):
        context = browser.new_context(
            offline=True,
            java_script_enabled=script,
            viewport={"width": width, "height": height},
        )
        page = context.new_page()
        page.goto(results.path.as_uri())
        notice = page.locator("#notice")
        assert notice.inner_text() == NOT_CHECKED
        styles = ("opacity", "color", "font-size")
        assert [_style(notice, name) for name in styles] == [
            "1",
            "rgb(138, 59, 0)",
            "15px",
        ]
        assert page.locator("header .banner").inner_text() == (
            "MADE-UP TEST DATA: these are not results"
        )
        if not script:
            assert page.locator("main").inner_text() == (
                "The records need JavaScript. "
                "This page works offline and sends nothing."
            )
        playwright.expect(notice).to_be_in_viewport(ratio=1)
        if script:
            _shoot(page, f"results_{width}")
            page.locator("details.record > summary").first.click()
            page.locator(".body").first.wait_for()
            if SCREENSHOTS:
                target = Path(SCREENSHOTS) / f"results_open_{width}.png"
                page.screenshot(path=str(target))
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            page.wait_for_timeout(50)
            assert page.evaluate("window.scrollY") > 0
            playwright.expect(notice).to_be_in_viewport(ratio=1)
            page.fill("#search", "no such text")
            playwright.expect(notice).to_be_in_viewport(ratio=1)
            # Nothing is wider than the window; wide tables scroll on their own.
            wide = "document.documentElement.scrollWidth - window.innerWidth"
            assert page.evaluate(wide) <= 0
        context.close()


def test_results_page_filters(session, results):
    page, rows = session.open(results.path), results.rows
    _expect(page, rows, rows)
    options = {
        "record_set": ("#filter-set", ["pilot", "cancelled_blind_check"]),
        "label": ("#filter-label", ["L", "M", "U", "none"]),
        "usage": ("#filter-usage", list(USAGES)),
    }
    for field, (select, values) in options.items():
        found = page.locator(f"{select} option").evaluate_all(
            "items => items.map(item => item.value)"
        )
        assert found == ["all", *values]
        for value in values:
            page.select_option(select, value)
            wanted = None if value == "none" else value
            chosen = [row for row in rows if row[field] == wanted]
            assert chosen, value
            _expect(page, rows, chosen)
        page.select_option(select, "all")
    # Two filters together, then two that no record meets together.
    page.select_option("#filter-set", "cancelled_blind_check")
    page.select_option("#filter-label", "L")
    both = [
        r
        for r in rows
        if (r["record_set"], r["label"]) == ("cancelled_blind_check", "L")
    ]
    assert len(both) == 4
    _expect(page, rows, both)
    page.select_option("#filter-usage", "held_back")
    _expect(page, rows, [])
    assert page.locator("#no-match").inner_text() == "No record matches."
    page.fill("#search", "x")
    page.click("#reset")
    _expect(page, rows, rows)
    assert page.locator("#search").input_value() == ""
    assert [page.locator(s).input_value() for s, _ in options.values()] == ["all"] * 3
    assert session.errors == []


def test_results_page_search(session, results):
    page, rows = session.open(results.path), results.rows
    # Record number, tool name, reason and definition; case does not matter.
    for words, chosen in (
        ("p003", [r for r in rows if r["record"] == "P003"]),
        ("CASE_K1", [r for r in rows if r["tool_name"] == "case_K1"]),
        ("made-up reason of BLIND", [r for r in rows if r["record_set"] != "pilot"]),
        ("reads a file", [r for r in rows if r["origin"] == "real_update"]),
        ("$.description", [r for r in rows if r["label"]]),
        ("no such text", []),
    ):
        page.fill("#search", words)
        _expect(page, rows, chosen)
    page.fill("#search", "reason of blind")
    page.select_option("#filter-label", "M")
    _expect(page, rows, [r for r in rows if r["tool_name"] == "case_K1"])
    # Special characters are plain text, as written or as shown in the JSON.
    page = session.open(results.unusual)
    for words in (".*[(<\\", 'says "yes"', 'says \\"yes\\"', "<IMG SRC=X"):
        page.fill("#search", words)
        shown = _shown(page)
        assert "P006" in shown, words
    page.fill("#search", ".*[(<\\")
    assert _shown(page) == ["P006"]
    page.fill("#search", ".*")
    assert _shown(page) == ["P006"]
    assert session.errors == []
