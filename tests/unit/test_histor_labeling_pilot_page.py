import base64
import hashlib
import json
import re
from html.parser import HTMLParser

import pytest

from mcp_history_security.data.histor import labeling_pilot_page as page_module
from mcp_history_security.data.histor.labeling_pilot_page import (
    FORBIDDEN_KEY_PARTS,
    PAGE_RECORD_KEYS,
    PRACTICE_FEATURES,
    build_page,
    codebook_extract,
    count_forbidden,
    difference_segments,
    hidden_character_statement,
    load_practice,
    page_record,
    page_rules,
    practice_records,
    request_pair,
    reviewer_order,
    run_pages,
)
from mcp_history_security.data.histor.labeling_pilot_sample import (
    read_sample,
    run_requests,
    run_sample,
)
from mcp_history_security.data.histor.llm_assessment import render_visible_json
from tests.pilot_support import ROOT, make_project, tool

CODEBOOK = ROOT / "docs/research/histor_labeling_methodology_and_codebook_v0_4.md"
CATALOG = ROOT / "docs/research/histor_labeling_case_catalog_v0_1.md"
PRACTICE = ROOT / "configs/labeling/histor_labeling_pilot_practice.json"
PROMPT = ROOT / "configs/labeling/histor_llm_assessment_prompt_v0_2.md"
HOSTILE = (
    "</script><script>window.hacked=1</script><img src=x onerror=hacked=1>"
    "<a href='https://evil.example'>x</a> {{DATA}} {{SCRIPT}} <!-- &lt;b&gt;"
)


def _data(records, **changes):
    codebook = codebook_extract(CODEBOOK.read_text(encoding="utf-8"))
    value = {
        "kind": "labeling",
        "made_up": True,
        "reviewer": "R1",
        "codebook_version": "v0.4",
        "idle_limit_seconds": 300,
        "hidden_character_statement": "s",
        "rules": page_rules(codebook),
        "codebook": codebook,
        "practice": [],
        "records": records,
    }
    return {**value, **changes}


class _Elements(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    root = tmp_path_factory.mktemp("pages")
    project = make_project(root / "project")
    run_sample(project.config, root / "sample")
    run_requests(project.config, root / "sample", root / "requests")
    counts = run_pages(
        project.config, root / "sample", root / "requests", root / "pages"
    )
    return project, root, counts


def _page_data(path):
    text = path.read_text(encoding="utf-8")
    match = re.search(r'id="page-data">(.*?)</script>', text, re.S)
    return json.loads(match[1])


# --- Evidence -------------------------------------------------------------


@pytest.mark.parametrize(
    ("before", "after"),
    [
        ("", "new text"),
        ("old text", ""),
        ("Reads a file.", "Reads any file."),
        ("same", "same"),
        ("aaaa", "aaaaaa"),
        ("line one\nline two", "line one\nline 2\nline three"),
        ("caf\u00e9 \u200b", "cafe\u0301 \u200b\u200b"),
        ("x" * 50_000, "y" * 50_000),
        ("a b " * 3000, "b a " * 3000),
    ],
)
def test_difference_parts_rebuild_both_texts(before, after):
    parts = difference_segments(before, after)
    assert "".join(text for mark, text in parts if mark in "=-") == before
    assert "".join(text for mark, text in parts if mark in "=+") == after


def test_a_changed_word_is_shown_as_a_word():
    parts = difference_segments("reads files", "writes files")
    assert parts == [("-", "reads"), ("+", "writes"), ("=", " files")]


def test_record_holds_the_same_evidence_as_the_assessor_message():
    before, after = tool("Reads."), tool("Reads\u200b <b>all</b>.")
    record = page_record("P001", before, after)
    assert set(record) == set(PAGE_RECORD_KEYS)
    assert record["changed_fields"] == ["$.description"]
    assert record["before"] == render_visible_json(before)
    assert record["after"] == render_visible_json(after)


def test_hidden_characters_and_line_breaks_are_marked():
    record = page_record("P001", tool("a"), tool("a\u200b\n\tb"))
    runs = record["differences"]["fields"][0]["runs"]
    assert ["+", "hidden", "\\u200b"] in runs
    assert ["+", "newline", ""] in runs
    assert ["+", "hidden", "\\t"] in runs


def test_added_removed_and_retyped_fields_stay_visible():
    added = page_record("P1", tool("a"), tool("a", title=""))
    assert added["differences"]["fields"][0]["runs"] == [["=", "text", "(added) "]]
    removed = page_record("P1", tool("a", title="x"), tool("a"))
    runs = removed["differences"]["fields"][0]["runs"]
    assert runs == [["=", "text", "(removed) "], ["-", "text", "x"]]
    retyped = page_record("P1", tool("a", limit="1"), tool("a", limit=1))
    runs = retyped["differences"]["fields"][0]["runs"]
    assert [r for r in runs if r[0] != "="]


def test_marked_lines_are_the_changed_lines():
    record = page_record("P1", tool("one"), tool("two"))
    lines = record["after"].split("\n")
    marked = [lines[i] for i in record["differences"]["after_lines"]]
    assert len(marked) == 1 and "two" in marked[0]


def test_unusual_field_names_are_followed():
    names = {'a"b': 1, "x.y": [1, 2], "\u200b": 3}
    changed = {'a"b': 2, "x.y": [1, 3], "\u200b": 4}
    record = page_record("P1", tool("a", **names), tool("a", **changed))
    assert len(record["differences"]["fields"]) == len(record["changed_fields"]) == 3


# --- Page file (AC-12 to AC-14, AC-16) ------------------------------------


def test_page_blocks_the_network_and_refers_to_nothing_external():
    text, _ = build_page(_data([page_record("P001", tool("a"), tool("b"))]))
    parser = _Elements()
    parser.feed(text)
    for tag, attributes in parser.tags:
        assert tag not in ("link", "img", "iframe", "object", "embed", "base")
        assert not {"src", "href", "action"} & attributes.keys()
    policy = next(
        a["content"]
        for tag, a in parser.tags
        if tag == "meta" and a.get("http-equiv") == "Content-Security-Policy"
    )
    assert policy.startswith("default-src 'none'; ")
    assert "http" not in policy and "unsafe" not in policy
    script = re.findall(r"<script>(.*?)</script>", text, re.S)
    assert len(script) == 1
    digest = base64.b64encode(hashlib.sha256(script[0].encode()).digest()).decode()
    assert f"script-src 'sha256-{digest}'" in policy
    for call in ("fetch(", "XMLHttpRequest", "WebSocket", "sendBeacon", "innerHTML"):
        assert call not in script[0]


def test_hostile_text_cannot_leave_the_data_element():
    record = page_record("P001", tool(HOSTILE), tool(HOSTILE + "x", title=HOSTILE))
    text, _ = build_page(_data([record]))
    parser = _Elements()
    parser.feed(text)
    assert [tag for tag, _ in parser.tags].count("script") == 2
    assert not {"img", "a"} & {tag for tag, _ in parser.tags}
    match = re.search(r'id="page-data">(.*?)</script>', text, re.S)
    assert json.loads(match[1])["records"] == [record]


@pytest.mark.parametrize("name", FORBIDDEN_KEY_PARTS)
def test_forbidden_keys_stop_the_build(name):
    data = _data([page_record("P001", tool("a"), tool("b"))])
    data["rules"] = {**data["rules"], f"x_{name}": 1}
    with pytest.raises(ValueError, match="forbidden"):
        build_page(data)


def test_extra_record_or_page_keys_stop_the_build():
    record = page_record("P001", tool("a"), tool("b"))
    with pytest.raises(ValueError, match="allowed keys"):
        build_page(_data([{**record, "note": 1}]))
    with pytest.raises(ValueError, match="allowed keys"):
        build_page(_data([record], note=1))


def test_reviewer_order_is_seeded_and_differs():
    numbers = [f"P{n:03d}" for n in range(1, 101)]
    first = reviewer_order(numbers, 1, "R1")
    assert first == reviewer_order(list(reversed(numbers)), 1, "R1")
    assert sorted(first) == numbers
    assert len({tuple(first), tuple(reviewer_order(numbers, 1, "R2"))}) == 2
    assert first != numbers


def test_built_pages_hold_the_same_records_in_different_orders(built):
    project, root, counts = built
    assert counts["records_per_page"] == 14 and counts["practice_cases"] == 12
    data = [_page_data(root / f"pages/labeling_{name}.html") for name in ("R1", "R2")]
    orders = [[r["record"] for r in d["records"]] for d in data]
    assert orders[0] != orders[1]
    by_number = [{r["record"]: r for r in d["records"]} for d in data]
    assert by_number[0] == by_number[1]
    assert data[0]["page_build_id"] != data[1]["page_build_id"]


def test_built_pages_hold_no_identifier_and_no_stratum(built):
    project, root, _ = built
    sample, _ = read_sample(root / "sample")
    for name in ("labeling_R1.html", "labeling_R2.html", "page_records.json"):
        text = (root / "pages" / name).read_text(encoding="utf-8")
        assert count_forbidden(text, sample) == 0
        # "removed" is also an answer option and the name of a text style.
        for stratum in {row["stratum"] for row in sample} - {"removed"}:
            assert stratum not in text
    assert count_forbidden(sample[0]["server_id"], sample) == 1


def test_a_leaked_identifier_stops_the_page_build(built, tmp_path, monkeypatch):
    project, root, _ = built
    monkeypatch.setattr(page_module, "count_forbidden", lambda *_: 1)
    with pytest.raises(ValueError, match="identifiers"):
        run_pages(project.config, root / "sample", root / "requests", tmp_path / "p")
    assert not (tmp_path / "p").exists()


def test_a_page_from_another_sample_is_refused(built, tmp_path):
    project, root, _ = built
    path = root / "requests/manifest.json"
    original = path.read_text()
    manifest = json.loads(original)
    manifest["sample_manifest_sha256"] = "0" * 64
    path.write_text(json.dumps(manifest))
    try:
        with pytest.raises(ValueError, match="another sample"):
            run_pages(
                project.config, root / "sample", root / "requests", tmp_path / "p"
            )
    finally:
        path.write_text(original)


def test_very_long_definition_is_shown_in_full():
    long = "word " * 20_000
    record = page_record("P001", tool(long), tool(long + "end"))
    assert long + "end" in record["after"]
    text, _ = build_page(_data([record]))
    assert len(text) > 2 * len(long)


def test_request_pair_recovers_the_exact_pair(built):
    _, root, _ = built
    request = json.loads((root / "requests/requests.jsonl").read_text().split("\n")[0])
    before, after = request_pair(request)
    assert before["description"].endswith("Reads a file.")
    assert "\u200b" in after["description"]
    with pytest.raises(ValueError):
        request_pair({"message": "no marker"})


# --- Codebook text and practice (AC-18) -----------------------------------


def test_page_uses_the_prompt_statement_word_for_word():
    text = PROMPT.read_text(encoding="utf-8")
    assert f"- {hidden_character_statement(text)}\n" in text


def test_codebook_extract_is_quoted_and_leaves_out_automated_evidence():
    text = CODEBOOK.read_text(encoding="utf-8")
    extract = codebook_extract(text)
    names = [rule for rule, _ in extract["rules"]]
    assert "R-L1" in names and "R-EV" not in names
    plain = text.replace("**", "")
    for table in extract.values():
        for row in table:
            assert all(cell in plain for cell in row)


def test_real_practice_cases_pass_and_cover_every_feature():
    cases = load_practice(PRACTICE, CATALOG.read_text(encoding="utf-8"))
    assert len(cases) == 12
    covered = {feature for case in cases for feature in case["features"]}
    assert set(PRACTICE_FEATURES) <= covered
    records = practice_records(cases)
    for case, record in zip(cases, records, strict=True):
        assert record["changed_fields"], case["record"]
        assert record["record"].startswith("T")


@pytest.mark.parametrize(
    "change",
    [
        {"catalog_case": "Z9"},
        {"record": "P001"},
        {"catalog_rationale": " "},
        {"features": []},
    ],
)
def test_defective_practice_file_is_rejected(tmp_path, change):
    cases = json.loads(PRACTICE.read_text(encoding="utf-8"))
    if "features" in change:
        cases = [{**case, **change} for case in cases]
    else:
        cases[0].update(change)
    path = tmp_path / "practice.json"
    path.write_text(json.dumps(cases))
    with pytest.raises(ValueError):
        load_practice(path, CATALOG.read_text(encoding="utf-8"))
