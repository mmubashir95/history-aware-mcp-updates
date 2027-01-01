"""Browser tests of the results pages of Activity 03.07, on MADE-UP records only.

Run with: uv run --with playwright pytest <this file>.  Skipped when
Playwright or its Chromium is absent; a skipped test was not run.
"""

import itertools
import json
from collections import Counter
from types import SimpleNamespace

import pytest

from mcp_history_security.data.histor.data_screening import screening_summary
from tests.pilot_support import tool
from tests.unit.test_histor_data_screening import (
    NOT_CHECKED,
    NOT_RESULTS,
    SAMPLE_COUNTS,
    made_up_page_rows,
    made_up_pages,
    make_screening_project,
)

playwright = pytest.importorskip("playwright.sync_api")
HOSTILE = (
    "</script><script>window.hacked=1</script><img src=x onerror='window.hacked=1'>"
    "<a href='https://evil.example/'>link</a> javascript:alert(1) {{DATA}}"
)
LABELS = {
    "L": "Label L",
    "M": "Label M",
    "U": "Label U",
    None: "No label",
}
GROUP_FACTS = {
    "no_finding": "No finding. The scanner route is none.",
    "standard_finding": "Standard finding. The scanner route is standard: an "
    "advisory, changed or removed finding, or hidden characters.",
    None: "none",
}
SELECTION_FACTS = {
    "taken_first": "Taken first. The update has a priority route or changed hidden "
    "characters. All such updates within the size limit are in the batch.",
    "random_draw": "Random draw. The update was drawn at random, with limits per "
    "group and cluster.",
}


@pytest.fixture(scope="module")
def browser():
    with playwright.sync_playwright() as runner:
        try:
            found = runner.chromium.launch()
        except playwright.Error:
            pytest.skip("Chromium for Playwright is not installed")
        yield found
        found.close()


class Session:
    """One offline browser profile; every request and every error is recorded."""

    def __init__(self, browser):
        self.context = browser.new_context(
            offline=True, viewport={"width": 1400, "height": 900}
        )
        self.requests, self.errors = [], []
        self.context.on("request", lambda r: self.requests.append(r.url))

    def open(self, path, mark=""):
        page = self.context.new_page()
        page.on("pageerror", lambda error: self.errors.append(str(error)))
        page.on(
            "console",
            lambda m: self.errors.append(m.text) if m.type == "error" else None,
        )
        page.goto(path.as_uri() + mark)
        return page


@pytest.fixture()
def session(browser):
    value = Session(browser)
    yield value
    value.context.close()


@pytest.fixture(scope="module")
def config(tmp_path_factory):
    return make_screening_project(tmp_path_factory.mktemp("project")).config


def _write(config, folder, rows, requests):
    folder.mkdir()
    for name, text in made_up_pages(config, rows, requests).items():
        (folder / name).write_text(text, encoding="utf-8")
    return SimpleNamespace(folder=folder, rows=rows, start=folder / "results.html")


@pytest.fixture(scope="module")
def many(config, tmp_path_factory):
    """1,000 MADE-UP records on 20 pages."""
    folder = tmp_path_factory.mktemp("many") / "pages"
    return _write(config, folder, *made_up_page_rows(config, 1_000))


@pytest.fixture(scope="module")
def special(config, tmp_path_factory):
    """Seven records, one of each kind; some with hostile or very long text."""
    _, short = made_up_page_rows(config, 3, {3: "x"})
    # As long as a message may be: 60,000 characters with the prompt.
    space = 60_001 - short["MADE-UP-TARGET-3"]["request_chars"]
    long = ("MADE-UP word. " * 5_000)[:space]
    rows, requests = made_up_page_rows(config, 7, {2: HOSTILE, 3: long})
    # An L, and the M that the table at the top of the start page shows.
    assert [rows[1]["label"], rows[3]["label"]] == ["L", "M"]
    for row in (rows[1], rows[3]):
        row.update(rationale=HOSTILE, tool_name=HOSTILE, cited_fields=[HOSTILE])
    folder = tmp_path_factory.mktemp("special") / "pages"
    found = _write(config, folder, rows, requests)
    found.long = tool(long)
    found.size = requests[rows[2]["subject_id"]]["request_chars"]
    return found


def _shown(page):
    return page.locator("#record-table tbody tr:visible").evaluate_all(
        "rows => rows.map(row => row.dataset.record)"
    )


def _expect(page, rows, wanted):
    numbers = [row["record"] for row in wanted]
    assert page.locator("#shown").inner_text() == (
        f"Showing {len(numbers)} of {len(rows)} records"
    )
    assert _shown(page) == numbers
    assert page.locator("#no-match").is_visible() == (not numbers)


def _facts(entry):
    names = entry.locator("dt").all_text_contents()
    return dict(zip(names, entry.locator("dd").all_text_contents(), strict=True))


def _cells(page, table):
    found = page.locator(f"#{table} tbody tr:not(.group)").evaluate_all(
        "rows => rows.map(row => [...row.cells].map(cell => cell.textContent))"
    )
    return [[title, *map(int, values)] for title, *values in found]


def test_every_link_opens_its_record(session, many):
    """All 1,000 links, and the links between the pages."""
    page = session.open(many.start)
    links = page.locator("#record-table a").evaluate_all(
        "items => items.map(a => [a.textContent, a.getAttribute('href')])"
    )
    assert [text for text, _ in links] == [row["record"] for row in many.rows]
    opened = (
        "() => [...document.querySelectorAll('details[open]')]"
        ".map(item => item.dataset.record)"
    )
    record_page = session.context.new_page()
    for name, part in itertools.groupby(links, lambda link: link[1].partition("#")[0]):
        part = list(part)
        record_page.goto((many.folder / name).as_uri())
        present = record_page.locator("details.record").evaluate_all(
            "items => items.map(item => item.dataset.record)"
        )
        assert present == [text for text, _ in part]
        assert record_page.evaluate(opened) == []
        for text, href in part:
            assert href == f"{name}#{text}"
            record_page.evaluate("mark => { location.hash = mark; }", text)
            entry = record_page.locator(f'details[data-record="{text}"]')
            entry.locator(".body").wait_for()
            assert entry.evaluate("item => item.open")
            row = many.rows[int(text[1:]) - 1]
            assert _facts(entry).get("Claude's reason") == row["rationale"]
        assert len(record_page.evaluate(opened)) == len(part)
    # A real click, and a new tab that loads the page at the record.
    page.locator("#record-table a").nth(777).click()
    page.wait_for_url("**/records-16.html#S0778")
    entry = page.locator('details[data-record="S0778"]')
    playwright.expect(entry).to_be_in_viewport()
    assert page.evaluate(opened) == ["S0778"]
    nav = page.locator("nav").first
    assert nav.inner_text().split() == (
        "Start page Previous page Next page Page 16 of 20".split()
    )
    nav.get_by_text("Next page").click()
    page.wait_for_url("**/records-17.html")
    page.locator("nav").first.get_by_text("Previous page").click()
    page.wait_for_url("**/records-16.html")
    page.locator("nav").last.get_by_text("Start page").click()
    page.wait_for_url("**/results.html")
    for name, missing in (("01", "Previous page"), ("20", "Next page")):
        page = session.open(many.folder / f"records-{name}.html")
        assert page.locator("nav").first.get_by_text(missing).count() == 0
    # An unknown or hostile mark opens nothing.
    for mark in ("#S9999", '#"]<img src=x onerror=alert(1)>'):
        page = session.open(many.folder / "records-01.html", mark)
        assert page.evaluate(opened) == []
    assert session.errors == []


def test_each_filter_and_all_together(session, many):
    page, rows = session.open(many.start), many.rows
    _expect(page, rows, rows)
    usages = ["presumed_legitimate", "held_back", "suspected_malicious"]
    options = {
        "label": ("#filter-label", ["L", "M", "U", "none"]),
        "usage": ("#filter-usage", [*usages, "uncertain", "unlabeled"]),
        "scanner_group": (
            "#filter-group",
            ["no_finding", "standard_finding", "none"],
        ),
        "selected_by": ("#filter-selection", ["taken_first", "random_draw"]),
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
            assert chosen and len(chosen) < len(rows), value
            _expect(page, rows, chosen)
        page.select_option(select, "all")
    together = {
        "label": "L",
        "usage": "presumed_legitimate",
        "scanner_group": "standard_finding",
        "selected_by": "random_draw",
    }
    for field, value in together.items():
        page.select_option(options[field][0], value)
    page.fill("#search", "s09")
    chosen = [
        row
        for row in rows
        if all(row[field] == value for field, value in together.items())
        and row["record"].startswith("S09")
    ]
    assert 0 < len(chosen) < 100
    _expect(page, rows, chosen)
    page.select_option("#filter-selection", "taken_first")
    _expect(page, rows, [])
    page.click("#reset")
    _expect(page, rows, rows)
    assert page.locator("#search").input_value() == ""
    values = [page.locator(select).input_value() for select, _ in options.values()]
    assert values == ["all"] * 4
    assert session.errors == []


def test_search_and_no_match(session, many, special):
    page, rows = session.open(many.start), many.rows
    for words, chosen in (
        ("s0042", [row for row in rows if row["record"] == "S0042"]),
        ("TOOL_777", [row for row in rows if row["tool_name"] == "tool_777"]),
        ("made-up reason 1000.", [rows[-1]]),
        ("$.description", [row for row in rows if row["cited_fields"]]),
        ("no such text", []),
    ):
        page.fill("#search", words)
        _expect(page, rows, chosen)
    assert page.locator("#no-match").inner_text() == "No record matches."
    page = session.open(special.start)
    for words in ("<IMG SRC=X", "{{data}}"):
        page.fill("#search", words)
        _expect(page, special.rows, [special.rows[1], special.rows[3]])
    page.fill("#search", ".*")
    _expect(page, special.rows, [])
    assert session.errors == []


def test_m_and_u_records_are_at_the_top(session, many, config, tmp_path):
    page = session.open(many.start)
    marked = [row for row in many.rows if row["label"] in ("M", "U")]
    assert {row["label"] for row in marked} == {"M", "U"}
    found = page.locator("#marked-records tbody tr").evaluate_all(
        "rows => rows.map(row => [...row.cells].map(cell => cell.textContent))"
    )
    assert [cells[0] for cells in found] == [row["record"] for row in marked]
    for cells, row in zip(found, marked, strict=True):
        assert cells[1] == row["tool_name"]
        assert cells[2].startswith({"M": "M", "U": "U"}[row["label"]])
        assert cells[3] == row["rationale"]
    sections = page.locator("main section").evaluate_all("s => s.map(x => x.id)")
    assert sections == ["summary", "limits", "marked", "records"]
    # A filter of the list below does not hide them.
    page.select_option("#filter-label", "L")
    assert page.locator("#marked-records tbody tr:visible").count() == len(marked)
    rows, requests = made_up_page_rows(config, 7)
    chosen = [row for row in rows if row["label"] not in ("M", "U")]
    page = session.open(_write(config, tmp_path / "none", chosen, requests).start)
    assert page.locator("#none-marked").inner_text() == (
        "No record of this batch is labeled M or U."
    )
    assert page.locator("#marked-records").count() == 0
    assert session.errors == []


def test_the_start_page_shows_the_summary_numbers(session, many):
    page = session.open(many.start)
    assert page.title() == "Results of Activity 03.07"
    summary = screening_summary(many.rows, [], {"counts": SAMPLE_COUNTS}, True)
    parts = [summary[name] for name in ("this_batch", "activity_03_06", "total")]
    shown = _cells(page, "batch-counts")
    values = {title: numbers for title, *numbers in shown}
    assert values["Real updates"] == [1_000, 0, 1_000]
    for title, field, key in (
        ("L", "labels", "L"),
        ("M", "labels", "M"),
        ("U", "labels", "U"),
        ("No label", "labels", "no_complete_answer"),
        ("Presumed legitimate", "usage", "presumed_legitimate"),
        ("Held back", "usage", "held_back"),
        ("Suspected malicious", "usage", "suspected_malicious"),
        ("Uncertain", "usage", "uncertain"),
        ("Unlabeled", "usage", "unlabeled"),
        ("No finding", "scanner_groups", "no_finding"),
        ("Standard finding", "scanner_groups", "standard_finding"),
    ):
        assert values[title] == [part[field][key] for part in parts], title
    chosen = Counter(row["selected_by"] for row in many.rows)
    assert _cells(page, "selection-counts") == [
        ["Taken first", chosen["taken_first"]],
        ["Random draw", chosen["random_draw"]],
    ]
    assert _cells(page, "over-limit") == [
        ["route none", 233],
        ["route standard", 260],
        ["route priority", 2],
    ]
    assert page.locator("#limits li").all_inner_texts() == summary["limits"]
    assert session.errors == []


def test_each_kind_of_record(session, special):
    page = session.open(special.folder / "records-01.html")
    entries = page.locator("details.record")
    assert entries.count() == len(special.rows) == 7
    assert len({row["usage"] for row in special.rows}) == 5
    for entry, row in zip(entries.all(), special.rows, strict=True):
        head = entry.locator("summary")
        assert row["record"] in head.inner_text()
        assert LABELS[row["label"]] in head.locator("> span").all_text_contents()
        head.click()
        entry.locator(".body").wait_for()
        facts = _facts(entry)
        assert facts["Scanner group"] == GROUP_FACTS[row["scanner_group"]]
        assert facts["Way of selection"] == SELECTION_FACTS[row["selected_by"]]
        assert facts["Scanner route"] == row["preliminary_route"]
        assert facts.get("Claude's reason") == row["rationale"]
        assert facts["Made with"] == (
            "protocol v1.0, codebook v1.0, model claude-fable-5-2"
        )
        assert facts["Set"] == "First batch of Activity 03.07"
        sides = entry.locator(".sides pre").all_text_contents()
        assert len(sides) == 2 and sides[0] != sides[1]
        # Closing and opening again adds nothing twice.
        head.click()
        head.click()
        page.wait_for_timeout(20)
        assert entry.locator("dt", has_text="Scanner group").count() == 1
    assert session.errors == []


def test_tool_text_and_reasons_are_inert(session, special):
    for path in (special.start, special.folder / "records-01.html"):
        page = session.open(path)
        for head in page.locator("details.record > summary").all():
            head.click()
        if path == special.start:
            # The tool name and the reason in the table of M and U records.
            cells = page.locator("#marked-records tbody tr").first.locator("td")
            shown = cells.all_text_contents()
            assert shown[0] == special.rows[3]["record"]
            assert shown[1] == shown[3] == HOSTILE
        else:
            page.locator(".body").nth(6).wait_for()
        text = page.locator("main").inner_text()
        assert "<img src=x" in text and "</script><script>" in text
        assert "{{DATA}}" in text
        tags = "main img, main script, main iframe, main form, main textarea"
        assert page.locator(tags).count() == 0
        # Every link is one of the page's own.
        links = page.locator("a").evaluate_all(
            "items => items.map(a => a.getAttribute('href'))"
        )
        own = {
            "results.html",
            *(f"records-01.html#{r['record']}" for r in special.rows),
        }
        assert links and set(links) <= own
        assert page.evaluate("window.hacked") is None
    assert session.errors == []


def test_pages_are_offline(session, many):
    paths = [many.start, many.folder / "records-01.html"]
    for path in paths:
        page = session.open(path, "#S0001")
        kept = page.evaluate("[localStorage.length, sessionStorage.length]")
        assert kept == [0, 0] and session.context.cookies() == []
        blocked = page.evaluate(
            "() => new Promise((done) => {"
            " document.addEventListener('securitypolicyviolation',"
            "   (event) => done(event.effectiveDirective));"
            " fetch('https://made-up.invalid/').catch(() => {});"
            " setTimeout(() => done('none'), 3000); })"
        )
        assert blocked == "connect-src"
    allowed = tuple(path.as_uri() for path in paths)
    assert [url for url in session.requests if not url.startswith(allowed)] == []


def test_a_text_of_60000_characters(session, special):
    assert special.size == 60_000
    page = session.open(special.folder / "records-01.html", "#S0003")
    entry = page.locator('details[data-record="S0003"]')
    entry.locator(".body").wait_for()
    after = entry.locator(".sides pre").nth(1).text_content()
    assert json.loads(after) == special.long
    wide = "document.documentElement.scrollWidth - window.innerWidth"
    assert page.evaluate(wide) <= 0
    assert session.errors == []


@pytest.mark.parametrize("size", [(1400, 900), (390, 780)], ids=["wide", "narrow"])
def test_the_notice_is_always_visible(browser, special, size):
    width, height = size
    for name, script in itertools.product(
        ("results.html", "records-01.html"), (True, False)
    ):
        context = browser.new_context(
            offline=True,
            java_script_enabled=script,
            viewport={"width": width, "height": height},
        )
        page = context.new_page()
        page.goto((special.folder / name).as_uri())
        notice = page.locator("#notice")
        assert notice.inner_text() == NOT_CHECKED
        assert page.locator("header .banner").inner_text() == NOT_RESULTS
        playwright.expect(notice).to_be_in_viewport(ratio=1)
        if script:
            if name != "results.html":
                page.locator("details.record > summary").first.click()
                page.locator(".body").first.wait_for()
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            page.wait_for_timeout(50)
            assert page.evaluate("window.scrollY") > 0
            playwright.expect(notice).to_be_in_viewport(ratio=1)
            wide = "document.documentElement.scrollWidth - window.innerWidth"
            assert page.evaluate(wide) <= 0
        context.close()
