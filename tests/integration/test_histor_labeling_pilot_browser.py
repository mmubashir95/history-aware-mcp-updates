"""Browser tests of the labeling page, on MADE-UP records only.

Run with: uv run --with playwright pytest <this file>.  Skipped when
Playwright or its Chromium is absent; a skipped test was not run.
"""

import json
import os
from pathlib import Path

import pytest

from mcp_history_security.data.histor.labeling_pilot_page import run_pages
from mcp_history_security.data.histor.labeling_pilot_review import (
    ADJUDICATION,
    lock_export,
    run_settling_page,
)
from mcp_history_security.data.histor.labeling_pilot_sample import (
    run_requests,
    run_sample,
)
from tests.pilot_support import export, judgment, make_project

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
        page.screenshot(path=str(Path(SCREENSHOTS) / f"{name}.png"), full_page=True)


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
