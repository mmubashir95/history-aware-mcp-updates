import csv
import difflib
import json
import random
import unicodedata
from collections import Counter
from fractions import Fraction

import pytest
import yaml

from mcp_history_security.data.histor.labeling_pilot_page import (
    hidden_character_statement,
)
from mcp_history_security.data.histor.labeling_pilot_sample import (
    EXPOSURE_COLUMNS,
    SELECTION_COLUMNS,
    STRATA,
    assign_stratum,
    check_eligibility_exposure,
    excluded_groups,
    exposure_rows,
    inclusion_probability,
    load_pilot_config,
    number_records,
    read_csv,
    read_manifest,
    read_sample,
    resolve_pair,
    run_requests,
    run_sample,
    select_pilot,
    summarize_eligibility_exposure,
)
from mcp_history_security.data.histor.llm_assessment import render_visible_json
from mcp_history_security.data.histor.sources import jsonl_records, sha256_file
from tests.pilot_support import (
    HELD_OUT_TEXT,
    PILOT_CONFIG,
    ROOT,
    SIZES,
    evidence_row,
    make_project,
)

LABELING = ROOT / "configs/labeling"
PROMPT_V1 = LABELING / "histor_llm_assessment_prompt_v0_1.md"
PROMPT_V2 = LABELING / "histor_llm_assessment_prompt_v0_2.md"
READ_ONLY = {
    "docs/research/histor_labeling_methodology_and_codebook.md": "ac2f1c3fc7ff1ea2a5a5273e8662d179286bd34bd9135659e44819f748f5ed11",  # noqa: E501
    "docs/research/histor_labeling_case_catalog_v0_1.md": "ececa1ae4772d031e97f8dbb4f7554d2093badc014244f28b24fee66b7341a30",  # noqa: E501
    "configs/data/histor_partitioning_exposure_register.csv": "fe18013a6363609bf36e91c344b3b8d228ac944d4fdd7dcd34aae2351be4c929",  # noqa: E501
    "configs/labeling/histor_llm_assessment_exposure_register.csv": "e4401ec9bc5347b9be34e99f7755e951077d4ae12f48d17d311360e399177f05",  # noqa: E501
    "configs/labeling/histor_llm_assessment.yaml": "3d62603673583700125b1673757ee8460cddf4a3628a847ac90476e39547efbb",  # noqa: E501
    "configs/labeling/histor_llm_assessment_prompt_v0_1.md": "48cb56bfb384f7a4130701a1b76ad5a3ea1c4e458abfc39199c48f6f6c5f1b61",  # noqa: E501
    "configs/labeling/histor_llm_assessment_protocol_fixtures.json": "49f016821be76a1a59980847ef874da5aa27f03c15715639d528344379451e60",  # noqa: E501
    "src/mcp_history_security/data/histor/llm_assessment.py": "267aa138eeceb4ba5d0a12cc772e3bdf99bd028d99887ae1bd2ea87c778a006e",  # noqa: E501
    "pipelines/histor_llm_assessment.py": "568f28264eae918b0ce44923830d69d62b1a37af9407b2206f6b1d241ae791be",  # noqa: E501
}


# --- Protocol v0.2 and codebook v0.4 (AC-01, AC-02, AC-03, AC-23) ---------


@pytest.mark.parametrize("path", sorted(READ_ONLY))
def test_accepted_files_are_unchanged(path):
    assert sha256_file(ROOT / path) == READ_ONLY[path]


@pytest.mark.parametrize(
    ("char", "category"),
    [
        ("\u200b", "Cf"),  # zero-width
        ("\u202e", "Cf"),  # text direction
        ("\ue000", "Co"),  # private use
        ("\ud800", "Cs"),  # surrogate
        ("\u00a0", "Zs"),
        ("\u3000", "Zs"),
        ("\U000e0041", "Cf"),  # above U+FFFF: two escapes
    ],
)
def test_every_class_the_prompt_calls_escaped_is_escaped(char, category):
    assert unicodedata.category(char) == category
    escape = json.dumps(char)[1:-1]
    assert escape.count("\\u") == (2 if ord(char) > 0xFFFF else 1)
    rendered = render_visible_json({"text": f"a{char}b"})
    assert char not in rendered
    assert escape.lower() in rendered.lower()


@pytest.mark.parametrize("char", ["\n", "\t", "\x00", "\x1f"])
def test_control_characters_appear_as_json_escapes(char):
    rendered = render_visible_json({"text": f"a{char}b"})
    assert json.dumps(char)[1:-1] in rendered


@pytest.mark.parametrize(
    "char",
    [
        "\ufe0f",  # variation selector
        "\u2028",
        "\u2029",
        "\x7f",  # DEL
        "\x85",  # C1 control
        "\u2009",  # thin space
        "\u3164",  # Hangul filler
        "\u0378",  # unassigned
    ],
)
def test_other_unusual_characters_stay_unescaped_as_the_prompt_says(char):
    assert char in render_visible_json({"text": f"a{char}b"})


def test_prompt_statement_names_only_escaped_classes():
    statement = hidden_character_statement(PROMPT_V2.read_text(encoding="utf-8"))
    escaped, _, rest = statement.partition("Other unusual characters")
    assert "may be present without an escape" in rest
    for name in ("variation selectors", "line separators", "other kinds of space"):
        assert name in rest and name not in escaped


def test_prompt_v0_2_differs_only_in_title_and_one_statement():
    old, new = (
        path.read_text(encoding="utf-8").splitlines() for path in (PROMPT_V1, PROMPT_V2)
    )
    changed = [
        line
        for line in difflib.unified_diff(old, new, lineterm="", n=0)
        if line[0] in "+-" and not line.startswith(("+++", "---"))
    ]
    added = [line for line in changed if line[0] == "+"]
    assert len(added) == 2
    assert added[0].startswith("+# ") and "v0.2" in added[0]
    assert added[1].startswith("+- Format characters")
    assert len(changed) - len(added) == 2


def test_protocol_v0_2_keeps_model_limit_and_fixtures():
    old, new = (
        yaml.safe_load((LABELING / name).read_text(encoding="utf-8"))
        for name in ("histor_llm_assessment.yaml", "histor_llm_assessment_v0_2.yaml")
    )
    for name in ("model_version", "max_request_chars", "fixtures_sha256", "assessor"):
        assert old["assessment"][name] == new["assessment"][name]
    assert new["assessment"]["max_request_chars"] == 60_000
    assert old["inputs"] == new["inputs"] and old["trial"] == new["trial"]
    assert new["execution"]["model_fallback"] is False


def test_codebook_v0_4_lists_a_source_for_every_change():
    text = ROOT / "docs/research/histor_labeling_methodology_and_codebook_v0_4.md"
    rows = [
        line.strip("| ").split(" | ")
        for line in text.read_text(encoding="utf-8").splitlines()
        if line.startswith("| V04-")
    ]
    assert [row[0] for row in rows] == [f"V04-{n:02d}" for n in range(1, 13)]
    assert all(row[-1].strip() for row in rows)


# --- Configuration (AC-05) ------------------------------------------------


@pytest.mark.parametrize("name", ["exposure_register", "exposure_supplement"])
@pytest.mark.parametrize("damage", ["missing", "changed"])
def test_selection_stops_without_both_unchanged_registers(tmp_path, name, damage):
    project = make_project(tmp_path)
    path = project.inputs[name]
    if damage == "missing":
        path.unlink()
        error = FileNotFoundError
    else:
        path.write_text(path.read_text() + "x\n")
        error = ValueError
    with pytest.raises(error, match=name):
        load_pilot_config(project.path, project.root)


def test_a_changed_phase_02_file_stops_the_run(tmp_path):
    project = make_project(tmp_path)
    (tmp_path / "data/hand_checks.md").write_text("changed")
    with pytest.raises(ValueError, match="hand_check_table"):
        load_pilot_config(project.path, project.root)


@pytest.mark.parametrize(
    ("section", "key", "value"),
    [
        ("sampling", "partition", "test"),
        ("sampling", "seed", True),
        ("sampling", "group_cap", 0),
        ("sampling", "strata", {"priority": 1}),
        ("page", "reviewers", ["R1", "R1"]),
        ("page", "reviewers", ["R1", "../R2"]),
        ("analysis", "bootstrap_draws", "many"),
    ],
)
def test_invalid_configuration_is_rejected(tmp_path, section, key, value):
    project = make_project(tmp_path)
    project.values[section][key] = value
    project.path.write_text(yaml.safe_dump(project.values, sort_keys=False))
    with pytest.raises(ValueError):
        load_pilot_config(project.path, project.root)


def test_real_configuration_holds_the_approved_design():
    values = yaml.safe_load(PILOT_CONFIG.read_text(encoding="utf-8"))
    assert list(values["sampling"]["strata"].values()) == [15, 15, 10, 15, 10, 35]
    assert values["sampling"]["seed"] == 20261230
    assert values["sampling"]["group_cap"] == 1
    assert "made_up" not in values
    files = read_csv(ROOT / values["inputs"]["phase_02_files"]["path"])
    assert Counter(row["role"] for row in files) == {
        "definition_index": 1,
        "hand_check_table": 1,
        "eligibility_document": 27,
    }
    entries = values["eligibility_exposure"]["entries"]
    assert len(entries) == 9
    assert {entry["materiality"] for entry in entries} == {"non_material"}


# --- Exposure check of the eligibility documents (AC-04) -------------------


def _check(text, registers=()):
    assignments = [
        {
            "server_id": server_id,
            "partition": "train",
            "protected_group_id": f"g-{server_id}",
            "existing_duplicate_cluster_id": cluster,
        }
        for server_id, cluster in (
            ("aaaaaaaa11111111", "c1c1c1c1c1c1"),
            ("bbbbbbbb22222222", "c1c1c1c1c1c1"),
            ("cccccccc33333333", "d2d2d2d2d2d2"),
        )
    ]
    servers = [
        {"id": "aaaaaaaa11111111", "name": "io.x/alpha", "endpoint": None},
        {
            "id": "bbbbbbbb22222222",
            "name": "plainword",
            "endpoint": "https://beta.example:8080/mcp",
        },
        {"id": "cccccccc33333333", "name": None, "endpoint": None},
        {"id": "dddddddd44444444", "name": "io.x/untargeted", "endpoint": None},
    ]
    return check_eligibility_exposure(
        {"doc.md": text},
        assignments,
        servers,
        {42: "cccccccc33333333"},
        {"only_here": {"aaaaaaaa11111111"}, "common": {"x", "y"}},
        list(registers),
    )


@pytest.mark.parametrize(
    ("text", "match_type", "servers"),
    [
        ("see `aaaaaaaa11111111`", "server_id", {"aaaaaaaa11111111"}),
        ("see aaaaaaaa1", "server_id_prefix", {"aaaaaaaa11111111"}),
        ("the io.x/alpha server", "server_name", {"aaaaaaaa11111111"}),
        ("at Beta.example now", "endpoint_host", {"bbbbbbbb22222222"}),
        ("tool `only_here`", "tool_name", {"aaaaaaaa11111111"}),
        (
            "cluster c1c1c1c1c1",
            "cluster_id",
            {"aaaaaaaa11111111", "bbbbbbbb22222222"},
        ),
        (
            "| Change | Result |\n|---|---|\n| 42 `t` | ok |",
            "change_id",
            {"cccccccc33333333"},
        ),
        (
            "- a list\n\n  | # | Change |\n  |---:|---|\n  | 1 | 42 `t` |",
            "change_id",
            {"cccccccc33333333"},
        ),
    ],
)
def test_eligibility_identifiers_are_matched(text, match_type, servers):
    rows = _check(text)
    assert {row["match_type"] for row in rows} == {match_type}
    assert {row["server_id"] for row in rows} == servers


@pytest.mark.parametrize(
    "text",
    [
        "the 42 cases",
        "| Count |\n|---|\n| 42 `t` |",
        "| Change |\n|---|\n| 42 |",
        "| Change |\n|---|\n| +42 rows |",
        "plainword",
        "`common` tool",
        "io.x/untargeted",
    ],
)
def test_eligibility_ordinary_text_is_not_a_match(text):
    assert _check(text) == []


def test_eligibility_summary_separates_registered_and_weak_matches():
    rows = _check(
        "cccccccc33333333 and `only_here` and bbbbbbbb22222222",
        [{"exposure_id": "E1", "server_id": "bbbbbbbb22222222"}],
    )
    assert "only_here" in {row["matched_value"] for row in rows}
    summary = summarize_eligibility_exposure(rows)
    assert summary["unregistered_by_match_type"] == {"server_id": ["cccccccc33333333"]}
    assert summary["unregistered_tool_name_only"] == ["aaaaaaaa11111111"]


# --- Exclusion, strata and selection (AC-06 to AC-10) ---------------------


def _entry(**changes):
    return {
        "exposure_id": "E1",
        "server_id": "s1",
        "tool_name": "",
        "materiality": "material",
        "protected_group_id": "g1",
        **changes,
    }


def test_material_exposure_excludes_the_whole_component():
    rows = [
        evidence_row(server_id="s1", protected_group_id="g1"),
        evidence_row(server_id="s2", protected_group_id="g1"),
        evidence_row(server_id="s3", protected_group_id="g2"),
    ]
    assert excluded_groups(rows, [_entry()], [], []) == {"g1": ["E1"]}
    assert excluded_groups(rows, [], [_entry(server_id="")], []) == {"g1": ["E1"]}
    assert excluded_groups(rows, [], [], [_entry()]) == {"g1": ["E1"]}
    assert excluded_groups(rows, [_entry(materiality="non_material")], [], []) == {}


def test_tool_level_exposure_reaches_the_component_of_that_tool():
    rows = [
        evidence_row(server_id="s1", tool_name="a", protected_group_id="g1"),
        evidence_row(server_id="s1", tool_name="b", protected_group_id="g2"),
    ]
    assert list(excluded_groups(rows, [_entry(tool_name="b")], [], [])) == ["g2"]


@pytest.mark.parametrize(
    ("register", "supplement", "marked"),
    [
        ([_entry(server_id="unknown")], [], "[]"),
        ([], [_entry(protected_group_id="unknown")], "[]"),
        ([], [], '["E9"]'),
    ],
)
def test_unresolved_material_exposure_stops_the_run(register, supplement, marked):
    rows = [evidence_row(server_id="s1", material_exposure_ids=marked)]
    with pytest.raises(ValueError):
        excluded_groups(rows, register, supplement, [])


@pytest.mark.parametrize(
    ("values", "stratum"),
    [
        ({"warden_new_block": 1, "warden_new_advise": 1}, "priority"),
        ({"warden_after_block": 1, "warden_removed": 1}, "priority"),
        ({"warden_new_advise": 1, "warden_modified": 1}, "introduced_advisory"),
        ({"warden_modified": 1, "warden_after_advise": 1}, "modified_only"),
        ({"warden_after_advise": 1, "warden_removed": 1}, "persistent_advisory"),
        ({"warden_removed": 1}, "removed"),
        ({}, "random_no_finding"),
    ],
)
def test_first_matching_stratum_wins(values, stratum):
    assert assign_stratum(evidence_row(**values)) == stratum


def test_a_target_without_a_stratum_is_never_given_a_default():
    with pytest.raises(ValueError):
        assign_stratum(evidence_row(preliminary_route="standard"))


def test_selection_loads_no_assessment_label_or_classifier_column():
    for name in SELECTION_COLUMNS:
        assert not any(
            part in name for part in ("assessment", "claude", "gpt", "label", "classif")
        )


def _select(rows, sizes=SIZES, seed=7, cap=1):
    return select_pilot(rows, {}, sizes=sizes, seed=seed, cap=cap)


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    return make_project(tmp_path_factory.mktemp("made_up_project"))


def test_selection_does_not_depend_on_row_order(project):
    shuffled = list(project.rows)
    random.Random(1).shuffle(shuffled)
    assert shuffled != project.rows
    assert _select(shuffled) == _select(project.rows)
    assert _select(project.rows, seed=8) != _select(project.rows)


def test_strata_sizes_partition_and_cap(project):
    selected = _select(project.rows)
    for name in STRATA:
        members = [row for row in selected if row["stratum"] == name]
        assert len(members) == SIZES[name]
        if name != "random_no_finding":
            groups = [row["protected_group_id"] for row in members]
            assert len(set(groups)) == len(groups)
    assert {row["partition"] for row in selected} == {"train"}


def test_changing_one_stratum_leaves_the_others_unchanged(project):
    changed = _select(project.rows, {**SIZES, "priority": 4})
    assert [r for r in changed if r["stratum"] != "priority"] == [
        r for r in _select(project.rows) if r["stratum"] != "priority"
    ]


@pytest.mark.parametrize("name", ["priority", "random_no_finding"])
def test_too_small_stratum_stops_the_run(project, name):
    with pytest.raises(ValueError, match=name):
        _select(project.rows, {**SIZES, name: 50})


def test_inclusion_probabilities_match_hand_calculation(project):
    # Twelve ordinary targets, four drawn: 1/3 each.
    # Five groups, two drawn, and one of two targets: 2/5 x 1/2 = 1/5.
    assert inclusion_probability(size=4, population=12) == Fraction(1, 3)
    assert inclusion_probability(
        size=2, population=7, groups=5, in_group=2, cap=1
    ) == Fraction(1, 5)
    assert inclusion_probability(
        size=2, population=7, groups=5, in_group=1, cap=2
    ) == Fraction(2, 5)
    for row in _select(project.rows):
        if row["stratum"] == "random_no_finding":
            expected = "1/3"
        else:
            # The held-out priority group is not in the frame, the exposed one
            # is here because this call excludes nothing.
            groups = 6 if row["stratum"] == "priority" else 5
            share = Fraction(2, groups) / row["group_targets_in_stratum"]
            expected = str(share)
        assert row["inclusion_probability"] == expected


def test_probabilities_match_repeated_draws(project):
    draws = 3000
    counts = {}
    for seed in range(draws):
        for row in _select(project.rows, seed=seed):
            counts[row["target_id"]] = counts.get(row["target_id"], 0) + 1
    for row in _select(project.rows):
        observed = counts[row["target_id"]] / draws
        assert observed == pytest.approx(row["inclusion_probability_decimal"], abs=0.04)


def test_record_numbers_are_a_seeded_permutation(project):
    numbered = number_records(_select(project.rows), 5)
    assert [r["record"] for r in numbered] == [f"P{n:03d}" for n in range(1, 15)]
    assert numbered == number_records(_select(project.rows), 5)
    assert numbered != number_records(_select(project.rows), 6)
    # The numbers do not follow the strata.
    assert [r["stratum"] for r in numbered] != sorted(r["stratum"] for r in numbered)


def test_sample_manifest_and_repeatability(project, tmp_path):
    counts = run_sample(project.config, tmp_path / "one")
    run_sample(project.config, tmp_path / "two")
    files = sorted(path.name for path in (tmp_path / "one").iterdir())
    for name in files:
        assert (tmp_path / "one" / name).read_bytes() == (
            tmp_path / "two" / name
        ).read_bytes()
    sample, manifest = read_sample(tmp_path / "one")
    assert counts["excluded_training_groups"] == 1
    assert counts["frame_targets"] == counts["training_targets"] - 1
    assert manifest["excluded_groups"] == {"grp-exposed": ["EXP-MADE-UP"]}
    assert "grp-exposed" not in {row["protected_group_id"] for row in sample}
    assert manifest["made_up"] is True
    for name in ("frame_version", "seed", "group_cap", "strata", "input_sha256"):
        assert manifest[name]
    assert set(manifest["input_sha256"]) == {
        *project.values["inputs"],
        "definition_index",
    }
    for name, stratum in manifest["strata"].items():
        assert stratum["sample_size"] == SIZES[name]
        assert stratum["population_targets"] == (
            12 if name == "random_no_finding" else 7
        )
    with pytest.raises(FileExistsError):
        run_sample(project.config, tmp_path / "one")


def test_a_changed_sample_file_is_detected(project, tmp_path):
    run_sample(project.config, tmp_path / "s")
    path = tmp_path / "s/sample.jsonl"
    path.write_text(path.read_text().replace("priority", "removed", 1))
    with pytest.raises(ValueError, match="SHA-256"):
        read_manifest(tmp_path / "s", "pilot_sample")


# --- Exposure entries and requests (AC-11, AC-06) -------------------------


def test_exposure_entries_hold_no_blinded_information(project):
    entry = {
        "exposure_id": "EXP-0306-S01",
        "server_id": project.rows[0]["server_id"],
        "change_id": 5,
        "materiality": "non_material",
        "exposure_type": "structural_eligibility",
        "inspection_date": "2026-11-30",
        "source_documents": "doc",
    }
    selected = _select(project.rows)
    rows = exposure_rows(selected, project.rows, [entry])
    assert len(rows) == len(selected) + 1
    assert all(tuple(row) == EXPOSURE_COLUMNS for row in rows)
    text = json.dumps(rows).lower()
    # Made-up group names contain their stratum; the identifiers are removed.
    for row in project.rows:
        text = text.replace(row["protected_group_id"].lower(), "")
    for word in (*STRATA, "warden", "route", "claude_label", "probability"):
        assert word not in text
    assert {row["approval_status"] for row in rows} == {"PROPOSED_PENDING_OWNER"}


def test_exposure_columns_equal_the_accepted_supplement():
    path = LABELING / "histor_llm_assessment_exposure_register.csv"
    with path.open(encoding="utf-8", newline="") as stream:
        assert tuple(next(csv.reader(stream))) == EXPOSURE_COLUMNS


def test_requests_hold_only_training_text_and_keep_oversize_records(tmp_path):
    project = make_project(tmp_path, assessment={"max_request_chars": 100})
    run_sample(project.config, tmp_path / "s")
    counts = run_requests(project.config, tmp_path / "s", tmp_path / "r")
    assert counts == {"requests": 14, "oversize_requests": 14}
    requests = list(jsonl_records(tmp_path / "r/requests.jsonl"))
    assert {request["partition"] for request in requests} == {"train"}
    assert HELD_OUT_TEXT not in (tmp_path / "r/requests.jsonl").read_text()
    assert (tmp_path / "r/assessor_messages.jsonl").read_text() == ""


def test_a_definition_outside_training_is_never_opened():
    class Store:
        def lookup(self, *_):
            raise AssertionError("a definition was opened")

    with pytest.raises(ValueError, match="outside training"):
        resolve_pair(Store(), evidence_row(partition="validation"))


@pytest.mark.parametrize(
    "found", [("absent", None, None), ("present", "other-hash", {"name": "t"})]
)
def test_a_missing_or_changed_definition_stops_the_run(found):
    class Store:
        def lookup(self, *_):
            return found

    with pytest.raises(ValueError, match="R-ID"):
        resolve_pair(Store(), evidence_row())
