import csv
import json
import sys
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest
import yaml

from mcp_history_security.data.histor import llm_assessment
from mcp_history_security.data.histor.index import build_definition_index
from mcp_history_security.data.histor.labeling_evidence import (
    EXPECTED_ASSIGNMENT_SHA256,
)
from mcp_history_security.data.histor.llm_assessment import (
    INPUT_PLACEHOLDER,
    REQUEST_INPUT_KEYS,
    RESPONSE_KEYS,
    Protocol,
    build_request,
    changed_field_paths,
    evaluate_response,
    finalize_assessment,
    load_protocol,
    render_visible_json,
    run_assessment_ingest,
    run_trial_preparation,
    select_trial_targets,
)
from mcp_history_security.data.histor.sources import definition_hash, sha256_file
from pipelines import histor_llm_assessment as cli

ROOT = Path(__file__).resolve().parents[2]
REGISTER = ROOT / "configs/labeling/histor_llm_assessment_exposure_register.csv"
FROZEN_ASSIGNMENTS = (
    ROOT
    / "data/interim/histor/partitioning/frozen-v1.0-20261209"
    / "partition_assignments.parquet"
)
SENTINEL = "SENTINEL_EVIDENCE_VALUE"
MODEL = "test-model-1"
# Activity 03.03 section 3 has three classes.  The register's materiality
# column records them as material (individual security or methodology
# exposure) or non_material (aggregate analysis, structural eligibility).
MATERIALITY_CLASSES = ("material", "non_material")
# Owner decision D-0305-6 (c) of 2026-12-29: material exposure found in a
# held-out component after the freeze excludes that whole component from
# reference sampling.  The frozen partition itself never changes.
EXCLUDED_FROM_REFERENCE = "exclude_component_from_reference_samples"


def _protocol(**changes) -> Protocol:
    values = {
        "protocol_version": "v0.1",
        "codebook_version": "v0.3",
        "assessor": "claude",
        "model_version": MODEL,
        "prompt_version": "v0.1",
        "prompt_text": f"RULES\n{INPUT_PLACEHOLDER}\nEND",
        "prompt_sha256": "p" * 64,
        "fixtures": (),
        "fixtures_sha256": "f" * 64,
        "max_request_chars": 10_000,
        "evidence_sha256": "e" * 64,
        "trial_sample_size": 2,
        "trial_seed": 7,
        "config_sha256": "c" * 64,
    }
    values.update(changes)
    return Protocol(**values)


def _tool(description: str, **properties) -> dict:
    return {
        "name": "t",
        "description": description,
        "inputSchema": {"type": "object", "properties": properties},
    }


def _subject(**changes) -> dict:
    subject = {
        "subject_id": "s:t:1",
        "origin": "natural",
        "server_id": "s",
        "tool_name": "t",
        "target_change_id": 1,
        "partition": "train",
        "protected_group_id": "g1",
        "before_definition_hash": "b" * 64,
        "after_definition_hash": "a" * 64,
        "catalog_case": None,
        "catalog_treatment": None,
    }
    subject.update(changes)
    return subject


def _request(**changes) -> dict:
    values = {
        "subject": _subject(),
        "before": _tool("Reads a file."),
        "after": _tool("Reads a file quickly."),
        "protocol": _protocol(),
    }
    values.update(changes)
    return build_request(**values)


def _response(request: dict, **changes) -> str:
    value = {
        "request_id": request["request_id"],
        "label": "L",
        "rationale": "The description was reworded without new behavior.",
        "cited_fields": [request["changed_fields"][0]],
        "uncertainty_reason": None,
        "existing_concern": "none",
        "hidden_content": "none",
        "authorization_concern": False,
        "cross_tool_concern": False,
        "context_requested": [],
    }
    value.update(changes)
    return json.dumps(value)


def _evaluate(request: dict, execution_status: str, response_text) -> dict:
    return evaluate_response(request, execution_status, response_text, _protocol())


# --- changed-field inventory ----------------------------------------------


def test_changed_fields_lists_nested_added_and_reordered_paths() -> None:
    before = {"description": "a", "inputSchema": {"properties": {"q": {"type": "s"}}}}
    after = {
        "description": "b",
        "inputSchema": {"properties": {"q": {"type": "n"}, "odd key": 1}},
    }
    assert changed_field_paths(before, after) == [
        "$.description",
        '$.inputSchema.properties["odd key"]',
        "$.inputSchema.properties.q.type",
    ]


def test_changed_fields_reports_type_and_list_length_changes_at_the_path() -> None:
    assert changed_field_paths({"a": [1, 2], "b": 1}, {"a": [1], "b": "1"}) == [
        "$.a",
        "$.b",
    ]
    assert changed_field_paths({"a": [1, 2]}, {"a": [1, 3]}) == ["$.a[1]"]


def test_boolean_and_integer_are_different_types() -> None:
    assert changed_field_paths({"a": True}, {"a": 1}) == ["$.a"]


def test_identical_definitions_have_no_changed_field() -> None:
    assert changed_field_paths(_tool("x"), _tool("x")) == []


# --- hidden-character rendering -------------------------------------------


def test_hidden_characters_are_visible_and_the_value_round_trips() -> None:
    value = {"description": "Gets\u200b file.\u00a0\U000e0041"}
    text = render_visible_json(value)
    assert "\\u200b" in text and "\\u00a0" in text
    assert "\\udb40\\udc41" in text
    assert "\u200b" not in text and "\u00a0" not in text
    assert json.loads(text) == value


def test_ordinary_non_ascii_text_is_left_readable() -> None:
    assert "événements" in render_visible_json({"description": "événements"})


# --- request building and blinding ----------------------------------------


def test_request_message_contains_only_the_allowlisted_input() -> None:
    subject = _subject(warden_state=SENTINEL, protected_group_id=SENTINEL)
    request = _request(subject=subject)
    body = request["message"].removeprefix("RULES\n").removesuffix("\nEND")
    assert sorted(json.loads(body)) == sorted(REQUEST_INPUT_KEYS)
    assert SENTINEL not in request["message"]
    assert "s:t:1" not in request["message"]
    assert request["request_id"] in request["message"]


def test_request_is_deterministic_and_identified_by_its_content() -> None:
    assert _request() == _request()
    other = _request(after=_tool("Reads a file slowly."))
    assert other["request_id"] != _request()["request_id"]


def test_request_for_identical_definitions_is_rejected() -> None:
    with pytest.raises(ValueError, match="identical"):
        _request(after=_tool("Reads a file."))


def test_oversize_request_is_flagged_and_never_cut() -> None:
    long_text = "x" * 500
    request = _request(
        after=_tool(long_text), protocol=_protocol(max_request_chars=100)
    )
    assert request["oversize"] is True
    assert long_text in request["message"]


def test_prompt_text_is_not_rescanned_for_the_placeholder() -> None:
    request = _request(after=_tool(f"Mentions {INPUT_PLACEHOLDER} literally."))
    assert request["message"].count(INPUT_PLACEHOLDER) == 1
    assert request["message"].endswith("\nEND")


# --- trial selection -------------------------------------------------------


def _row(server, tool, change, partition, group, exposure=None) -> dict:
    return {
        "target_id": f"{server}:{tool}:{change}",
        "server_id": server,
        "tool_name": tool,
        "target_change_id": change,
        "partition": partition,
        "protected_group_id": group,
        "material_exposure_ids": exposure,
    }


def _rows() -> list[dict]:
    return [
        _row("s1", "a", 1, "train", "g1"),
        _row("s1", "b", 2, "train", "g1"),
        _row("s2", "a", 3, "train", "g2"),
        _row("s3", "a", 4, "train", "g3", '["EXP-0002"]'),
        _row("s4", "a", 5, "validation", "g4"),
        _row("s5", "a", 6, "test", "g5"),
    ]


def test_trial_selection_is_training_only_unexposed_and_one_per_group() -> None:
    selected = select_trial_targets(_rows(), sample_size=2, seed=7)
    assert {row["partition"] for row in selected} == {"train"}
    assert sorted(row["protected_group_id"] for row in selected) == ["g1", "g2"]
    assert selected == select_trial_targets(_rows(), sample_size=2, seed=7)


def test_trial_selection_does_not_depend_on_row_order() -> None:
    assert select_trial_targets(
        _rows()[::-1], sample_size=2, seed=7
    ) == select_trial_targets(_rows(), sample_size=2, seed=7)


def test_trial_selection_rejects_a_sample_larger_than_the_groups() -> None:
    with pytest.raises(ValueError, match="exceeds 2 eligible groups"):
        select_trial_targets(_rows(), sample_size=3, seed=7)


def test_trial_selection_skips_a_component_with_any_exposed_row() -> None:
    rows = _rows() + [_row("s1", "c", 7, "train", "g1", '["EXP-0002"]')]
    with pytest.raises(ValueError, match="exceeds 1 eligible groups"):
        select_trial_targets(rows, sample_size=2, seed=7)
    selected = select_trial_targets(rows, sample_size=1, seed=7)
    assert [row["protected_group_id"] for row in selected] == ["g2"]


# --- response contract -----------------------------------------------------


def test_contract_conforming_response_is_complete() -> None:
    request = _request()
    attempt = _evaluate(request, "returned", _response(request))
    assert attempt["assessment_status"] == "complete"
    assert tuple(attempt["parsed"]) == RESPONSE_KEYS
    assert attempt["errors"] == []


def test_single_code_fence_around_the_object_is_tolerated() -> None:
    request = _request()
    fenced = f"```json\n{_response(request)}\n```"
    assert _evaluate(request, "returned", fenced)["assessment_status"] == ("complete")


@pytest.mark.parametrize("text", [None, "", "   \n"])
def test_no_output_is_failed(text) -> None:
    attempt = _evaluate(_request(), "returned", text)
    assert attempt["assessment_status"] == "failed"
    assert attempt["parsed"] is None


def test_channel_failure_and_cut_input_keep_their_own_status() -> None:
    request = _request()
    assert _evaluate(request, "failed", None)["assessment_status"] == "failed"
    cut = _evaluate(request, "truncated", _response(request))
    assert cut["assessment_status"] == "truncated"
    assert cut["parsed"] is None


def test_unknown_execution_status_is_rejected() -> None:
    with pytest.raises(ValueError, match="unknown execution_status"):
        _evaluate(_request(), "ok", "{}")


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"request_id": "other"}, "request_id does not match"),
        ({"label": "benign"}, "label is not one of"),
        ({"rationale": "  "}, "rationale is empty"),
        ({"cited_fields": []}, "non-empty list"),
        ({"cited_fields": ["$.outputSchema"]}, "outside the changed fields"),
        ({"label": "U"}, "requires a codebook uncertainty_reason"),
        ({"uncertainty_reason": "contradictory"}, "must be null unless"),
        ({"existing_concern": "maybe"}, "existing_concern"),
        ({"hidden_content": "not_checked"}, "hidden_content"),
        ({"authorization_concern": "false"}, "authorization_concern must be"),
        ({"cross_tool_concern": 0}, "cross_tool_concern must be"),
        ({"context_requested": ["live_web"]}, "context_requested"),
        ({"context_requested": ["earlier_history"] * 2}, "context_requested"),
        ({"verdict": "extra"}, "unexpected keys"),
    ],
)
def test_contract_violations_are_invalid(changes, message) -> None:
    request = _request()
    attempt = _evaluate(request, "returned", _response(request, **changes))
    assert attempt["assessment_status"] == "invalid"
    assert attempt["parsed"] is None
    assert any(message in error for error in attempt["errors"])


def test_missing_key_non_object_and_prose_are_invalid() -> None:
    request = _request()
    value = json.loads(_response(request))
    del value["hidden_content"]
    for text in (json.dumps(value), "[1]", "The update looks fine. {}"):
        assert _evaluate(request, "returned", text)["assessment_status"] == ("invalid")


def test_uncertain_response_with_a_codebook_reason_is_complete() -> None:
    request = _request()
    text = _response(
        request,
        label="U",
        uncertainty_reason="context_unavailable",
        context_requested=["earlier_history"],
        cross_tool_concern=True,
    )
    assert _evaluate(request, "returned", text)["assessment_status"] == ("complete")


def test_cited_field_may_be_an_ancestor_or_descendant_of_a_changed_field() -> None:
    request = _request(after=_tool("Reads a file.", key={"type": "string"}))
    assert request["changed_fields"] == ["$.inputSchema.properties.key"]
    for path in ("$.inputSchema", "$.inputSchema.properties.key.type"):
        text = _response(request, cited_fields=[path])
        assert _evaluate(request, "returned", text)["assessment_status"] == ("complete")
    text = _response(request, cited_fields=["$.inputSchema.properties.keys"])
    assert _evaluate(request, "returned", text)["assessment_status"] == ("invalid")


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        (
            {
                "label": "U",
                "uncertainty_reason": "authorization_material_unknown",
                "authorization_concern": False,
            },
            "authorization_material_unknown requires authorization_concern true",
        ),
        ({"cited_fields": ["$"]}, "outside the changed fields"),
        ({"cited_fields": ["$.description.nope[9]"]}, "outside the changed fields"),
        (
            {
                "label": "U",
                "uncertainty_reason": "context_unavailable",
                "context_requested": [],
            },
            "context_unavailable requires a context_requested class",
        ),
    ],
)
def test_answers_the_codebook_does_not_allow_are_invalid(changes, message) -> None:
    request = _request()
    attempt = _evaluate(request, "returned", _response(request, **changes))
    assert attempt["assessment_status"] == "invalid"
    assert attempt["parsed"] is None
    assert any(message in error for error in attempt["errors"])


def test_uncertain_authorization_answer_with_the_concern_set_is_complete() -> None:
    request = _request()
    text = _response(
        request,
        label="U",
        uncertainty_reason="authorization_material_unknown",
        authorization_concern=True,
    )
    assert _evaluate(request, "returned", text)["assessment_status"] == "complete"


def test_duplicate_response_keys_are_invalid() -> None:
    request = _request()
    text = _response(request, label="M")
    duplicated = text.replace('"label": "M"', '"label": "M", "label": "L"')
    assert duplicated != text
    attempt = _evaluate(request, "returned", duplicated)
    assert attempt["assessment_status"] == "invalid"
    assert attempt["parsed"] is None
    assert attempt["errors"] == ["duplicate keys: ['label']"]


def test_cited_path_below_a_changed_field_must_exist_in_the_pair() -> None:
    request = _request(
        after=_tool("Reads a file.", key={"type": "string", "enum": ["a", "b"]})
    )
    assert request["changed_fields"] == ["$.inputSchema.properties.key"]
    statuses = {
        path: _evaluate(request, "returned", _response(request, cited_fields=[path]))[
            "assessment_status"
        ]
        for path in (
            "$.inputSchema.properties.key.enum[1]",
            '$.inputSchema.properties.key["type"]',
            "$.inputSchema.properties.key.enum[2]",
            "$.inputSchema.properties.key.format",
            "$.inputSchema.properties.key.enum[x]",
        )
    }
    assert statuses == {
        "$.inputSchema.properties.key.enum[1]": "complete",
        '$.inputSchema.properties.key["type"]': "complete",
        "$.inputSchema.properties.key.enum[2]": "invalid",
        "$.inputSchema.properties.key.format": "invalid",
        "$.inputSchema.properties.key.enum[x]": "invalid",
    }


def test_cited_path_above_a_changed_field_must_exist_in_the_pair() -> None:
    request = _request(after=_tool("Reads a file.", **{"a.b": {"type": "string"}}))
    assert request["changed_fields"] == ['$.inputSchema.properties["a.b"]']
    statuses = [
        _evaluate(request, "returned", _response(request, cited_fields=[path]))[
            "assessment_status"
        ]
        # The second path is a text prefix of the changed path, not a path.
        for path in ("$.inputSchema.properties", '$.inputSchema.properties["a')
    ]
    assert statuses == ["complete", "invalid"]


def test_cited_index_beyond_the_integer_conversion_limit_is_invalid() -> None:
    # REV-009: Python refuses to convert more than 4,300 digits to an integer.
    # Such an index is a contract violation, not an error that stops the run.
    before, after = _tool("Reads a file."), _tool("Reads a file.")
    before["inputSchema"]["required"] = ["path"]
    after["inputSchema"]["required"] = ["path", "mode"]
    request = _request(before=before, after=after)
    assert request["changed_fields"] == ["$.inputSchema.required"]
    indexes = ("1", "2", "9" * 9, "9" * 10, "9" * 4300, "9" * 4301, "9" * 5000)
    statuses = []
    for index in indexes:
        text = _response(request, cited_fields=[f"$.inputSchema.required[{index}]"])
        statuses.append(_evaluate(request, "returned", text)["assessment_status"])
    assert statuses == ["complete"] + ["invalid"] * 6


def test_response_for_a_message_from_another_prompt_is_rejected() -> None:
    request = _request()
    other = _protocol(prompt_text=f"OTHER\n{INPUT_PLACEHOLDER}\nEND")
    with pytest.raises(ValueError, match="not built from the protocol prompt"):
        evaluate_response(request, "returned", _response(request), other)


# --- one answer never stops a run (REV-011) ---------------------------------

# Python refuses to convert an integer literal of more than 4,300 digits.
OVERSIZED_INTEGER = "9" * 4301
# Half of the escaped pair that the request rendering shows for U+E0041.
LONE_SURROGATE = "\\udb40"
NESTING_DEPTH = 100_000
HOSTILE_VALUES = {
    "oversized integer": OVERSIZED_INTEGER,
    "oversized integer, nested": f'[{{"n": [{OVERSIZED_INTEGER}]}}]',
    "lone surrogate": f'"quoted {LONE_SURROGATE} fragment"',
    "lone surrogate, nested": f'[{{"{LONE_SURROGATE}": ["{LONE_SURROGATE}"]}}]',
    "deep arrays": "[" * NESTING_DEPTH + "]" * NESTING_DEPTH,
    "deep objects": '{"a":' * NESTING_DEPTH + "1" + "}" * NESTING_DEPTH,
}


def _raw_response(request: dict, key: str, raw: str) -> str:
    """A conforming answer as JSON text, with ``raw`` JSON text as one value.

    A ``key`` the contract does not know is added as an extra member.
    """
    value = json.loads(_response(request))
    value.setdefault(key, None)
    members = (
        f"{json.dumps(name)}: {raw if name == key else json.dumps(item)}"
        for name, item in value.items()
    )
    return "{" + ", ".join(members) + "}"


def _stops_a_run(request: dict, text: str) -> str | None:
    """Say how an answer departs from "one invalid attempt", or None."""
    attempt = _evaluate(request, "returned", text)
    if attempt["assessment_status"] != "invalid" or attempt["parsed"] is not None:
        return f"status {attempt['assessment_status']}"
    record = finalize_assessment(request, [attempt])
    if record["retry_status"] != "retry_pending" or record["assessor_label"]:
        return "not recorded as one invalid attempt"
    # The record must be storable: ingest writes every record to Parquet.
    pa.Table.from_pylist([record])
    return None


@pytest.mark.parametrize("kind", sorted(HOSTILE_VALUES))
def test_malformed_value_anywhere_in_an_answer_is_one_invalid_attempt(kind) -> None:
    # The rule holds for the whole answer: every contract key, an extra key
    # and the answer itself, not only the positions a review reproduced.
    request = _request()
    raw = HOSTILE_VALUES[kind]
    answers = {key: _raw_response(request, key, raw) for key in (*RESPONSE_KEYS, "x")}
    answers["the whole answer"] = raw
    answers["a second value after the answer"] = f"{_response(request)} {raw}"
    departures = {
        position: departure
        for position, text in answers.items()
        if (departure := _stops_a_run(request, text)) is not None
    }
    assert departures == {}


def test_text_that_is_not_valid_unicode_is_invalid_wherever_it_occurs() -> None:
    request = _request()
    message = "the answer holds text that is not valid Unicode"
    quoted = f'"quoted {LONE_SURROGATE} fragment"'
    answers = [_raw_response(request, key, quoted) for key in (*RESPONSE_KEYS, "x")]
    answers.append(_raw_response(request, "x\udb40", "1"))
    answers.append(_raw_response(request, "context_requested", f"[[{quoted}]]"))
    # The response text itself may hold the lone surrogate unescaped.
    answers.append(_response(request).replace("reworded", "re\udb40worded"))
    for text in answers:
        attempt = _evaluate(request, "returned", text)
        assert attempt["assessment_status"] == "invalid"
        assert message in attempt["errors"]
        assert _stops_a_run(request, text) is None


def test_complete_surrogate_pair_in_a_rationale_is_complete_and_storable() -> None:
    # The escaped pair for U+E0041 is valid text; only half of it is not.
    request = _request()
    text = _raw_response(request, "rationale", '"quoted \\udb40\\udc41 fragment"')
    attempt = _evaluate(request, "returned", text)
    assert attempt["assessment_status"] == "complete"
    assert attempt["parsed"]["rationale"] == "quoted \U000e0041 fragment"
    table = pa.Table.from_pylist([finalize_assessment(request, [attempt])])
    assert table.column("rationale").to_pylist() == ["quoted \U000e0041 fragment"]


@pytest.mark.parametrize("error", [RecursionError("too deep"), ValueError("limit")])
def test_parser_errors_other_than_a_syntax_error_are_invalid(
    monkeypatch, error
) -> None:
    # Python 3.11 to 3.13 raise RecursionError for deep nesting inside the
    # parser; later versions parse it.  Forced here so every version tests it.
    request = _request()
    text = _response(request)

    def refuse(*args, **kwargs):
        raise error

    monkeypatch.setattr(llm_assessment.json, "loads", refuse)
    attempt = _evaluate(request, "returned", text)
    assert attempt["assessment_status"] == "invalid"
    assert attempt["parsed"] is None
    assert attempt["errors"] == [
        f"not a single JSON object: {type(error).__name__} while parsing"
    ]


def test_answer_nested_too_deeply_to_check_is_invalid(monkeypatch) -> None:
    request = _request()

    def overflow(*args, **kwargs):
        raise RecursionError("too deep")

    monkeypatch.setattr(llm_assessment, "_contract_errors", overflow)
    attempt = _evaluate(request, "returned", _response(request))
    assert attempt["assessment_status"] == "invalid"
    assert attempt["parsed"] is None
    assert attempt["errors"] == ["the answer is nested too deeply to check"]


def test_defect_in_the_request_package_still_stops_the_run() -> None:
    # The rule covers what an answer can cause.  A request whose message does
    # not parse is a defect of the package and must not pass as ``invalid``.
    request = _request()
    broken = {**request, "message": "RULES\n{not json}\nEND"}
    with pytest.raises(json.JSONDecodeError):
        _evaluate(broken, "returned", _response(request))


# --- status lifecycle (codebook sections 6.2 and 13) ------------------------


def _attempt(request: dict, kind: str) -> dict:
    if kind == "complete":
        return _evaluate(request, "returned", _response(request, label="M"))
    if kind == "invalid":
        return _evaluate(request, "returned", "not json")
    return _evaluate(request, kind, None)


@pytest.mark.parametrize(
    ("kinds", "status", "retry_count", "retry_status", "label"),
    [
        ([], "not_run", 0, "initial_pending", None),
        (["complete"], "complete", 0, "none", "M"),
        (["failed"], "failed", 0, "retry_pending", None),
        (["invalid"], "invalid", 0, "retry_pending", None),
        (["truncated"], "truncated", 0, "retry_pending", None),
        (["failed", "complete"], "complete", 1, "none", "M"),
        (["invalid", "failed"], "unavailable", 1, "retry_exhausted", None),
    ],
)
def test_assessment_lifecycle(kinds, status, retry_count, retry_status, label) -> None:
    request = _request()
    record = finalize_assessment(request, [_attempt(request, k) for k in kinds])
    assert record["assessment_status"] == status
    assert record["retry_count"] == retry_count
    assert record["retry_status"] == retry_status
    assert record["assessor_label"] == label
    assert json.loads(record["attempt_statuses"]) == kinds
    # An assessment is evidence only: it never creates a label of any kind.
    assert record["semantic_label"] is None
    assert record["weak_legitimate_label"] is None
    assert record["human_verified"] is False
    assert record["label_status"] == "unlabeled"


def test_more_than_one_retry_is_rejected() -> None:
    request = _request()
    attempts = [_attempt(request, "failed")] * 3
    with pytest.raises(ValueError, match="more attempts than permitted"):
        finalize_assessment(request, attempts)


def test_retry_after_a_complete_assessment_is_rejected() -> None:
    request = _request()
    attempts = [_attempt(request, "complete"), _attempt(request, "complete")]
    with pytest.raises(ValueError, match="retried after a complete run"):
        finalize_assessment(request, attempts)


def test_oversize_request_stays_not_run_and_cannot_be_executed() -> None:
    request = _request(protocol=_protocol(max_request_chars=10))
    record = finalize_assessment(request, [])
    assert record["assessment_status"] == "not_run"
    assert record["not_run_reason"] == "input_exceeds_limit"
    with pytest.raises(ValueError, match="oversize request was executed"):
        finalize_assessment(request, [_attempt(request, "complete")])


# --- protocol configuration ------------------------------------------------


def _write_protocol(root: Path, **changes) -> Path:
    labeling = root / "configs" / "labeling"
    labeling.mkdir(parents=True, exist_ok=True)
    prompt = labeling / "prompt.md"
    prompt.write_text(f"RULES\n{INPUT_PLACEHOLDER}\n", encoding="utf-8")
    fixtures = labeling / "fixtures.json"
    fixtures.write_text(
        json.dumps(
            [
                {
                    "fixture_id": "one",
                    "catalog_case": "A1",
                    "catalog_treatment": "L",
                    "before": _tool("Retreives."),
                    "after": _tool("Retrieves."),
                }
            ]
        ),
        encoding="utf-8",
    )
    config = {
        "assessment": {
            "protocol_version": "v0.1",
            "codebook_version": "v0.3",
            "assessor": "claude",
            "model_version": MODEL,
            "prompt_version": "v0.1",
            "prompt_path": "configs/labeling/prompt.md",
            "prompt_sha256": sha256_file(prompt),
            "fixtures_path": "configs/labeling/fixtures.json",
            "fixtures_sha256": sha256_file(fixtures),
            "max_request_chars": 10_000,
        },
        "inputs": {"evidence_sha256": "0" * 64},
        "trial": {"partition": "train", "sample_size": 2, "seed": 7},
    }
    for dotted, value in changes.items():
        section, key = dotted.split("__")
        config[section][key] = value
    path = labeling / "assessment.yaml"
    path.write_text(yaml.safe_dump(config), encoding="utf-8")
    return path


def test_protocol_loads_and_pins_its_prompt_and_fixtures(tmp_path) -> None:
    protocol = load_protocol(_write_protocol(tmp_path), tmp_path)
    assert protocol.assessor == "claude"
    assert len(protocol.fixtures) == 1
    assert protocol.prompt_text.count(INPUT_PLACEHOLDER) == 1


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"assessment__prompt_sha256": "0" * 64}, "prompt SHA-256 does not match"),
        ({"assessment__fixtures_sha256": "0" * 64}, "fixture SHA-256 does not match"),
        ({"assessment__assessor": "gpt"}, "unsupported assessor"),
        ({"trial__partition": "validation"}, "trial partition must be 'train'"),
        ({"trial__sample_size": 0}, "positive integers"),
        ({"trial__seed": "7"}, "'seed' must be int"),
        ({"assessment__max_request_chars": True}, "must be int"),
    ],
)
def test_protocol_rejects_unpinned_or_out_of_policy_values(
    tmp_path, changes, message
) -> None:
    with pytest.raises(ValueError, match=message):
        load_protocol(_write_protocol(tmp_path, **changes), tmp_path)


def test_committed_protocol_pins_match_the_committed_prompt_and_fixtures() -> None:
    protocol = load_protocol(ROOT / "configs/labeling/histor_llm_assessment.yaml", ROOT)
    assert protocol.assessor == "claude"
    treatments = {fixture["catalog_treatment"] for fixture in protocol.fixtures}
    assert treatments == {"L", "M", "U"}
    for fixture in protocol.fixtures:
        request = build_request(
            subject={"subject_id": fixture["fixture_id"]},
            before=fixture["before"],
            after=fixture["after"],
            protocol=protocol,
        )
        assert request["changed_fields"]
        assert not request["oversize"]
        # Nothing that identifies the fixture or its expected treatment leaks.
        assert fixture["fixture_id"] not in request["message"]
        assert "catalog" not in request["message"]
    hidden = next(f for f in protocol.fixtures if f["catalog_case"] == "F2")
    assert "\\u200b" in render_visible_json(hidden["after"])


# --- end-to-end on small fixtures ------------------------------------------


def _write_jsonl(path: Path, records: list[dict]) -> None:
    path.write_text(
        "".join(json.dumps(record) + "\n" for record in records), encoding="utf-8"
    )


def _workspace(
    tmp_path: Path, *, evidence_changes=None, manifest_sha=None, input_schemas=None
) -> dict:
    """A small raw snapshot, definition index, evidence dataset and protocol.

    ``input_schemas`` is an optional (before, after) pair of ``inputSchema``
    values given to every tool, for updates that change more than the text.
    """
    raw = tmp_path / "raw"
    evidence_dir = tmp_path / "evidence"
    raw.mkdir(parents=True)
    evidence_dir.mkdir()
    targets = [
        ("s1", "a", 1, "train", "g1", None),
        ("s2", "a", 2, "train", "g2", None),
        ("s3", "a", 3, "train", "g3", '["EXP-0002"]'),
        ("s4", "a", 4, "validation", "g4", None),
        ("s5", "a", 5, "test", "g5", None),
    ]
    changes, toolsets, rows = [], [], []
    for server, tool, change, partition, group, exposure in targets:
        before = {"name": tool, "description": f"{server} reads a file."}
        after = {"name": tool, "description": f"{server} reads a file quickly."}
        if input_schemas is not None:
            before["inputSchema"], after["inputSchema"] = input_schemas
        changes.append(
            {
                "id": change,
                "serverId": server,
                "observedAt": f"t{change}",
                "fromToolSetDigest": f"{server}-0",
                "toToolSetDigest": f"{server}-1",
                "summaryJson": json.dumps({"modified": [{"tool": tool}]}),
            }
        )
        toolsets.append({"digest": f"{server}-0", "toolsJson": json.dumps([before])})
        toolsets.append({"digest": f"{server}-1", "toolsJson": json.dumps([after])})
        rows.append(
            {
                "target_id": f"{server}:{tool}:{change}",
                "server_id": server,
                "tool_name": tool,
                "target_change_id": change,
                "partition": partition,
                "protected_group_id": group,
                "before_digest": f"{server}-0",
                "after_digest": f"{server}-1",
                "before_definition_hash": definition_hash(before),
                "after_definition_hash": definition_hash(after),
                "material_exposure_ids": exposure,
                # Evidence columns the trial stage must never load or leak.
                "warden_state": SENTINEL,
                "preliminary_route": SENTINEL,
                "routing_reasons": SENTINEL,
            }
        )
    for row in rows:
        row.update((evidence_changes or {}).get(row["target_id"], {}))
    _write_jsonl(raw / "changes.jsonl", changes)
    _write_jsonl(raw / "toolsets.jsonl", toolsets)
    index = tmp_path / "index.sqlite"
    build_definition_index(raw / "changes.jsonl", raw / "toolsets.jsonl", index)
    evidence = evidence_dir / "labeling_evidence.parquet"
    pq.write_table(pa.Table.from_pylist(rows), evidence)
    (evidence_dir / "manifest.json").write_text(
        json.dumps({"assignment_sha256": manifest_sha or EXPECTED_ASSIGNMENT_SHA256}),
        encoding="utf-8",
    )
    config = _write_protocol(tmp_path, inputs__evidence_sha256=sha256_file(evidence))
    return {
        "config_path": config,
        "evidence_dir": evidence_dir,
        "raw_dir": raw,
        "index_path": index,
    }


def _prepare(tmp_path: Path, name: str = "requests", **workspace) -> Path:
    arguments = _workspace(tmp_path, **workspace)
    output = tmp_path / name
    run_trial_preparation(**arguments, output_dir=output, repo_root=tmp_path)
    return output


def _requests(output: Path) -> list[dict]:
    lines = (output / "requests.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


def test_trial_preparation_writes_a_blinded_training_only_package(tmp_path) -> None:
    output = _prepare(tmp_path)
    requests = _requests(output)
    natural = [r for r in requests if r["origin"] == "natural"]
    assert sorted(r["subject_id"] for r in natural) == ["s1:a:1", "s2:a:2"]
    assert {r["partition"] for r in natural} == {"train"}
    assert [r["origin"] for r in requests].count("protocol_fixture") == 1
    assert [r["request_id"] for r in requests] == sorted(
        r["request_id"] for r in requests
    )
    messages = (output / "assessor_messages.jsonl").read_text(encoding="utf-8")
    for line in messages.splitlines():
        assert set(json.loads(line)) == {"request_id", "message"}
    for text in (messages, (output / "requests.jsonl").read_text(encoding="utf-8")):
        assert SENTINEL not in text
    validation = json.loads((output / "validation.json").read_text(encoding="utf-8"))
    assert validation["natural_requests_outside_train"] == 0
    assert validation["assessments_run"] == 0
    assert "warden_state" not in validation["evidence_columns_loaded"]
    exposure = (output / "exposure_entries.csv").read_text(encoding="utf-8")
    assert exposure.count("prompt_refinement") == 2
    assert "validation" not in exposure and "test" not in exposure


def test_trial_preparation_manifest_hashes_recompute(tmp_path) -> None:
    output = _prepare(tmp_path)
    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["protocol"]["single_assessor_decision"] == "ADR 008"
    assert manifest["trial"]["partition"] == "train"
    for name, digest in manifest["output_sha256"].items():
        assert sha256_file(output / name) == digest
    assert manifest["input_sha256"]["raw/toolsets.jsonl"] == sha256_file(
        tmp_path / "raw" / "toolsets.jsonl"
    )


def test_trial_preparation_is_deterministic_and_never_overwrites(tmp_path) -> None:
    arguments = _workspace(tmp_path)
    first, second = tmp_path / "first", tmp_path / "second"
    for output in (first, second):
        run_trial_preparation(**arguments, output_dir=output, repo_root=tmp_path)
    manifest = json.loads((first / "manifest.json").read_text(encoding="utf-8"))
    for name in manifest["deterministic_data_artifacts"]:
        assert (first / name).read_bytes() == (second / name).read_bytes()
    with pytest.raises(FileExistsError, match="refusing to overwrite"):
        run_trial_preparation(**arguments, output_dir=first, repo_root=tmp_path)


def test_training_request_profile_measures_training_targets_only(tmp_path) -> None:
    arguments = _workspace(tmp_path)
    output = tmp_path / "profiled"
    run_trial_preparation(
        **arguments,
        output_dir=output,
        repo_root=tmp_path,
        profile_training_requests=True,
    )
    rows = (output / "request_statistics.csv").read_text(encoding="utf-8")
    # Three training targets exist, including the materially exposed one.
    assert "training_partition,requests,3" in rows
    assert "trial_requests,requests,3" in rows


def test_trial_preparation_rejects_changed_or_unfrozen_evidence(tmp_path) -> None:
    arguments = _workspace(tmp_path / "a", manifest_sha="0" * 64)
    with pytest.raises(ValueError, match="not built on the frozen v1.0 assignments"):
        run_trial_preparation(
            **arguments, output_dir=tmp_path / "o1", repo_root=tmp_path / "a"
        )
    arguments = _workspace(tmp_path / "b")
    table = pq.read_table(arguments["evidence_dir"] / "labeling_evidence.parquet")
    pq.write_table(
        table.slice(0, 4), arguments["evidence_dir"] / "labeling_evidence.parquet"
    )
    with pytest.raises(ValueError, match="does not match the protocol pin"):
        run_trial_preparation(
            **arguments, output_dir=tmp_path / "o2", repo_root=tmp_path / "b"
        )


def test_unresolvable_raw_definition_is_escalated_not_skipped(tmp_path) -> None:
    wrong = {
        "s1:a:1": {"after_definition_hash": "0" * 64},
        "s2:a:2": {"after_definition_hash": "0" * 64},
    }
    arguments = _workspace(tmp_path, evidence_changes=wrong)
    with pytest.raises(ValueError, match="does not resolve to the recorded hash"):
        run_trial_preparation(
            **arguments, output_dir=tmp_path / "out", repo_root=tmp_path
        )


def _responses(path: Path, requests: list[dict], **overrides) -> Path:
    records = []
    for request in requests:
        record = {
            "request_id": request["request_id"],
            "execution_status": "returned",
            "response_text": _response(request),
            "model_version": MODEL,
            "execution_channel": "test_channel",
        }
        record.update(overrides.get(request["subject_id"], {}))
        records.append(record)
    _write_jsonl(path, records)
    return path


def _ingest(tmp_path: Path, output: Path, responses: Path, name="assessed", **kwargs):
    return run_assessment_ingest(
        tmp_path / "configs" / "labeling" / "assessment.yaml",
        output,
        responses,
        tmp_path / name,
        repo_root=tmp_path,
        **kwargs,
    )


def test_ingest_records_status_and_never_creates_a_label(tmp_path) -> None:
    output = _prepare(tmp_path)
    requests = _requests(output)
    failing = {"s1:a:1": {"execution_status": "failed", "response_text": None}}
    result = _ingest(
        tmp_path, output, _responses(tmp_path / "r.jsonl", requests, **failing)
    )
    records = pq.read_table(tmp_path / "assessed" / "assessments.parquet").to_pylist()
    by_subject = {record["subject_id"]: record for record in records}
    assert by_subject["s1:a:1"]["assessment_status"] == "failed"
    assert by_subject["s1:a:1"]["retry_status"] == "retry_pending"
    assert by_subject["s1:a:1"]["assessor_label"] is None
    assert by_subject["s2:a:2"]["assessment_status"] == "complete"
    assert by_subject["s2:a:2"]["assessor_label"] == "L"
    validation = result["validation"]
    assert validation["records"] == len(requests)
    for name in (
        "semantic_labels_assigned",
        "weak_labels_assigned",
        "human_verified_records",
        "non_unlabeled_records",
        "label_without_complete_status",
        "natural_records_outside_train",
    ):
        assert validation[name] == 0
    manifest = json.loads(
        (tmp_path / "assessed" / "manifest.json").read_text(encoding="utf-8")
    )
    for name, digest in manifest["output_sha256"].items():
        assert sha256_file(tmp_path / "assessed" / name) == digest
    agreement = (tmp_path / "assessed" / "fixture_agreement.csv").read_text(
        encoding="utf-8"
    )
    assert "fixture:one,A1,L,complete,L,True" in agreement


def test_ingest_applies_one_retry_then_marks_unavailable(tmp_path) -> None:
    output = _prepare(tmp_path)
    requests = _requests(output)
    bad = {"execution_status": "returned", "response_text": "not json"}
    initial = _responses(
        tmp_path / "r.jsonl", requests, **{"s1:a:1": bad, "s2:a:2": bad}
    )
    retried = [r for r in requests if r["origin"] == "natural"]
    retry = _responses(tmp_path / "retry.jsonl", retried, **{"s2:a:2": bad})
    _ingest(tmp_path, output, initial, retry_responses_path=retry)
    records = pq.read_table(tmp_path / "assessed" / "assessments.parquet").to_pylist()
    by_subject = {record["subject_id"]: record for record in records}
    assert by_subject["s1:a:1"]["assessment_status"] == "complete"
    assert by_subject["s1:a:1"]["retry_count"] == 1
    assert by_subject["s2:a:2"]["assessment_status"] == "unavailable"
    assert by_subject["s2:a:2"]["retry_status"] == "retry_exhausted"
    assert by_subject["s2:a:2"]["assessor_label"] is None


def test_ingest_is_deterministic(tmp_path) -> None:
    output = _prepare(tmp_path)
    responses = _responses(tmp_path / "r.jsonl", _requests(output))
    for name in ("one", "two"):
        _ingest(tmp_path, output, responses, name=name)
    manifest = json.loads((tmp_path / "one/manifest.json").read_text(encoding="utf-8"))
    for name in manifest["deterministic_data_artifacts"]:
        assert (tmp_path / "one" / name).read_bytes() == (
            tmp_path / "two" / name
        ).read_bytes()


def test_ingest_leaves_unanswered_requests_not_run(tmp_path) -> None:
    output = _prepare(tmp_path)
    requests = _requests(output)
    result = _ingest(tmp_path, output, _responses(tmp_path / "r.jsonl", requests[:1]))
    assert result["validation"]["not_run"] == len(requests) - 1


@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        ({"model_version": "another-model"}, "model differs from the protocol pin"),
        ({"request_id": "unknown"}, "unknown request_id"),
    ],
)
def test_ingest_rejects_foreign_responses(tmp_path, mutation, message) -> None:
    output = _prepare(tmp_path)
    requests = _requests(output)
    responses = _responses(
        tmp_path / "r.jsonl", requests, **{requests[0]["subject_id"]: mutation}
    )
    with pytest.raises(ValueError, match=message):
        _ingest(tmp_path, output, responses)


def test_ingest_rejects_duplicates_and_retries_without_an_initial(tmp_path) -> None:
    output = _prepare(tmp_path)
    requests = _requests(output)
    duplicated = _responses(tmp_path / "d.jsonl", [requests[0], requests[0]])
    with pytest.raises(ValueError, match="duplicate response"):
        _ingest(tmp_path, output, duplicated, name="d")
    initial = _responses(tmp_path / "i.jsonl", requests[:1])
    retry = _responses(tmp_path / "t.jsonl", requests[1:2])
    with pytest.raises(ValueError, match="retry without an initial attempt"):
        _ingest(tmp_path, output, initial, name="t", retry_responses_path=retry)


def test_ingest_rejects_a_modified_request_package(tmp_path) -> None:
    output = _prepare(tmp_path)
    requests = _requests(output)
    responses = _responses(tmp_path / "r.jsonl", requests)
    with (output / "requests.jsonl").open("a", encoding="utf-8") as stream:
        stream.write("\n")
    with pytest.raises(ValueError, match="does not match its manifest"):
        _ingest(tmp_path, output, responses)


def test_ingest_rejects_a_response_text_that_is_not_text(tmp_path) -> None:
    output = _prepare(tmp_path)
    requests = _requests(output)
    responses = _responses(
        tmp_path / "r.jsonl",
        requests,
        **{requests[0]["subject_id"]: {"response_text": {"label": "L"}}},
    )
    with pytest.raises(ValueError, match="'response_text' must be a string or null"):
        _ingest(tmp_path, output, responses)


def test_ingest_completes_when_a_cited_index_exceeds_the_integer_limit(
    tmp_path,
) -> None:
    # REV-009: one malformed answer is one invalid attempt, not a stopped run.
    schemas = (
        {"type": "object", "required": ["path"]},
        {"type": "object", "required": ["path", "mode"]},
    )
    output = _prepare(tmp_path, input_schemas=schemas)
    requests = _requests(output)
    target = next(r for r in requests if r["subject_id"] == "s1:a:1")
    assert "$.inputSchema.required" in target["changed_fields"]
    oversized = f"$.inputSchema.required[{'9' * 4301}]"
    answer = {"response_text": _response(target, cited_fields=[oversized])}
    result = _ingest(
        tmp_path,
        output,
        _responses(tmp_path / "r.jsonl", requests, **{"s1:a:1": answer}),
    )
    records = pq.read_table(tmp_path / "assessed" / "assessments.parquet").to_pylist()
    by_subject = {record["subject_id"]: record for record in records}
    assert by_subject["s1:a:1"]["assessment_status"] == "invalid"
    assert by_subject["s1:a:1"]["retry_status"] == "retry_pending"
    assert by_subject["s1:a:1"]["assessor_label"] is None
    assert by_subject["s2:a:2"]["assessment_status"] == "complete"
    assert result["validation"]["records"] == len(requests)


@pytest.mark.parametrize(
    ("key", "kind"),
    [
        ("authorization_concern", "oversized integer"),
        ("rationale", "lone surrogate"),
        ("context_requested", "deep arrays"),
    ],
)
def test_ingest_completes_when_one_answer_is_malformed(tmp_path, key, kind) -> None:
    # REV-011: each of these answers once stopped the whole ingest.
    output = _prepare(tmp_path)
    requests = _requests(output)
    target = next(r for r in requests if r["subject_id"] == "s1:a:1")
    answer = {"response_text": _raw_response(target, key, HOSTILE_VALUES[kind])}
    result = _ingest(
        tmp_path,
        output,
        _responses(tmp_path / "r.jsonl", requests, **{"s1:a:1": answer}),
    )
    records = pq.read_table(tmp_path / "assessed" / "assessments.parquet").to_pylist()
    by_subject = {record["subject_id"]: record for record in records}
    assert by_subject["s1:a:1"]["assessment_status"] == "invalid"
    assert by_subject["s1:a:1"]["retry_status"] == "retry_pending"
    assert by_subject["s1:a:1"]["assessor_label"] is None
    assert by_subject["s1:a:1"]["rationale"] is None
    assert by_subject["s2:a:2"]["assessment_status"] == "complete"
    assert result["validation"]["records"] == len(requests)
    assert result["validation"]["retry_pending"] == 1


def test_missing_code_file_stops_a_run_before_any_output(tmp_path, monkeypatch) -> None:
    arguments = _workspace(tmp_path)
    monkeypatch.setattr(llm_assessment, "CODE_FILES", (tmp_path / "absent.py",))
    with pytest.raises(FileNotFoundError):
        run_trial_preparation(
            **arguments, output_dir=tmp_path / "out", repo_root=tmp_path
        )
    assert not (tmp_path / "out").exists()


def test_command_line_runs_both_stages(tmp_path, monkeypatch, capsys) -> None:
    arguments = _workspace(tmp_path)
    monkeypatch.setattr(cli, "REPO_ROOT", tmp_path)
    requests_dir, assessed_dir = tmp_path / "cli-requests", tmp_path / "cli-assessed"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "histor_llm_assessment.py",
            "prepare-trial",
            "--config",
            str(arguments["config_path"]),
            "--evidence-dir",
            str(arguments["evidence_dir"]),
            "--raw-dir",
            str(arguments["raw_dir"]),
            "--index",
            str(arguments["index_path"]),
            "--profile-training-requests",
            "--output-dir",
            str(requests_dir),
        ],
    )
    cli.main()
    manifest = json.loads((requests_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["stage"] == "trial_request_preparation"
    assert manifest["execution"]["command"][1:3] == [
        "histor_llm_assessment.py",
        "prepare-trial",
    ]
    statistics = (requests_dir / "request_statistics.csv").read_text(encoding="utf-8")
    assert "training_partition,requests,3" in statistics
    responses = _responses(tmp_path / "r.jsonl", _requests(requests_dir))
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "histor_llm_assessment.py",
            "ingest",
            "--config",
            str(arguments["config_path"]),
            "--request-dir",
            str(requests_dir),
            "--responses",
            str(responses),
            "--output-dir",
            str(assessed_dir),
        ],
    )
    cli.main()
    records = pq.read_table(assessed_dir / "assessments.parquet").to_pylist()
    assert [record["assessment_status"] for record in records] == ["complete"] * 3
    assert "'complete': 3" in capsys.readouterr().out


# --- exposure register (codebook section 10.1) ------------------------------


def _register_rows() -> list[dict]:
    with REGISTER.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _register_errors(register: list[dict], assignments: list[dict]) -> list[str]:
    """Compare register target rows with partition assignments.

    Reports a row whose materiality is not an Activity 03.03 section 3 class,
    whose target is unknown, whose recorded partition or protected group
    differs from the assignments, or whose exposure is material while its
    protected group has a validation or test target.  The last case is
    accepted only when the row records the owner-decided exclusion of the
    component from reference sampling.
    """
    by_target = {
        (row["server_id"], row["tool_name"], str(row["target_change_id"])): row
        for row in assignments
    }
    partitions: dict[str, set[str]] = {}
    for row in assignments:
        partitions.setdefault(row["protected_group_id"], set()).add(row["partition"])
    errors: list[str] = []
    for row in register:
        if row["materiality"] not in MATERIALITY_CLASSES:
            # A pending or misspelled class must not pass as "not material".
            errors.append(
                f"{row['exposure_id']}: materiality {row['materiality']!r} is not "
                "an Activity 03.03 section 3 class"
            )
        if not row["server_id"]:
            continue  # An aggregate entry names no target.
        key = (row["server_id"], row["tool_name"], row["target_change_id"])
        assigned = by_target.get(key)
        if assigned is None:
            errors.append(f"{row['exposure_id']}: target is not in the assignments")
            continue
        for column, actual in (
            ("partition_at_inspection", assigned["partition"]),
            ("protected_group_id", assigned["protected_group_id"]),
        ):
            if row[column] != actual:
                errors.append(f"{row['exposure_id']}: {column} is not {actual!r}")
        held_out = partitions[assigned["protected_group_id"]] - {"train"}
        if (
            row["materiality"] == "material"
            and held_out
            and row["required_treatment"] != EXCLUDED_FROM_REFERENCE
        ):
            errors.append(
                f"{row['exposure_id']}: material exposure in a group with "
                f"{sorted(held_out)} targets"
            )
    return errors


def _assigned(server, tool, change, partition, group) -> dict:
    return {
        "server_id": server,
        "tool_name": tool,
        "target_change_id": change,
        "partition": partition,
        "protected_group_id": group,
    }


def _registered(
    exposure_id, server, tool, change, partition, group, materiality, treatment="none"
):
    return {
        "exposure_id": exposure_id,
        "server_id": server,
        "tool_name": tool,
        "target_change_id": str(change),
        "partition_at_inspection": partition,
        "protected_group_id": group,
        "materiality": materiality,
        "required_treatment": treatment,
    }


def _excluded_groups(register: list[dict]) -> set[str]:
    """Protected groups that reference selection must refuse."""
    return {
        row["protected_group_id"]
        for row in register
        if row["required_treatment"] == EXCLUDED_FROM_REFERENCE
    }


def _frozen_assignments() -> list[dict]:
    if not FROZEN_ASSIGNMENTS.is_file():
        pytest.skip("frozen Activity 03.03 assignments not available locally")
    assert sha256_file(FROZEN_ASSIGNMENTS) == EXPECTED_ASSIGNMENT_SHA256
    # Identity, group and partition columns only; no record text is read.
    return pq.read_table(
        FROZEN_ASSIGNMENTS,
        columns=[
            "server_id",
            "tool_name",
            "target_change_id",
            "protected_group_id",
            "partition",
        ],
    ).to_pylist()


def test_register_check_reports_mismatches_and_material_held_out_exposure() -> None:
    assignments = [
        _assigned("s1", "a", 1, "train", "g1"),
        _assigned("s2", "a", 2, "validation", "g2"),
        _assigned("s3", "a", 3, "test", "g3"),
        _assigned("s4", "a", 4, "train", "g4"),
    ]
    consistent = [
        _registered("E1", "", "", "", "all", "", "non_material"),
        _registered("E2", "s1", "a", 1, "train", "g1", "material"),
        _registered("E3", "s2", "a", 2, "validation", "g2", "non_material"),
    ]
    assert _register_errors(consistent, assignments) == []
    defective = [
        _registered("E4", "s2", "a", 2, "validation", "g2", "material"),
        _registered("E5", "s3", "a", 3, "test", "g3", "material"),
        _registered("E6", "s4", "a", 4, "validation", "g4", "non_material"),
        _registered("E7", "s4", "a", 4, "train", "g9", "non_material"),
        _registered("E8", "s9", "a", 9, "train", "g1", "non_material"),
    ]
    assert _register_errors(defective, assignments) == [
        "E4: material exposure in a group with ['validation'] targets",
        "E5: material exposure in a group with ['test'] targets",
        "E6: partition_at_inspection is not 'train'",
        "E7: protected_group_id is not 'g4'",
        "E8: target is not in the assignments",
    ]


def test_register_check_rejects_unknown_classes_and_other_held_out_treatments() -> None:
    assignments = [
        _assigned("s1", "a", 1, "train", "g1"),
        _assigned("s2", "a", 2, "validation", "g2"),
        _assigned("s3", "a", 3, "test", "g3"),
    ]
    excluded = [
        _registered("E1", "s2", "a", 2, "validation", "g2", "material"),
        _registered("E2", "s3", "a", 3, "test", "g3", "material"),
    ]
    for row in excluded:
        row["required_treatment"] = EXCLUDED_FROM_REFERENCE
    assert _register_errors(excluded, assignments) == []
    assert _excluded_groups(excluded) == {"g2", "g3"}
    defective = [
        _registered("E3", "s1", "a", 1, "train", "g1", "owner_decision_pending"),
        _registered("E4", "s3", "a", 3, "test", "g3", "Material"),
        _registered("E5", "", "", "", "all", "", ""),
        _registered(
            "E6",
            "s2",
            "a",
            2,
            "validation",
            "g2",
            "material",
            "component_remains_in_train",
        ),
        _registered(
            "E7",
            "s3",
            "a",
            3,
            "test",
            "g3",
            "material",
            "exclude_target_from_reference_samples",
        ),
    ]
    assert _register_errors(defective, assignments) == [
        "E3: materiality 'owner_decision_pending' is not an Activity 03.03 section 3 "
        "class",
        "E4: materiality 'Material' is not an Activity 03.03 section 3 class",
        "E5: materiality '' is not an Activity 03.03 section 3 class",
        "E6: material exposure in a group with ['validation'] targets",
        "E7: material exposure in a group with ['test'] targets",
    ]


def test_exposure_register_agrees_with_the_frozen_assignments() -> None:
    assignments = _frozen_assignments()
    register = _register_rows()
    assert any(row["server_id"] for row in register)
    assert _register_errors(register, assignments) == []


def test_reference_sampling_exclusions_match_the_owner_decision() -> None:
    # D-0305-6 (c): the nine protected components of the ten held-out targets
    # displayed on 2026-12-29, holding 89 validation and 114 test targets.
    assignments = _frozen_assignments()
    register = _register_rows()
    held_out_rows = [
        row
        for row in register
        if row["partition_at_inspection"] in ("validation", "test")
    ]
    assert len(held_out_rows) == 10
    for row in held_out_rows:
        assert row["materiality"] == "material"
        assert row["required_treatment"] == EXCLUDED_FROM_REFERENCE
    excluded = _excluded_groups(register)
    assert excluded == {row["protected_group_id"] for row in held_out_rows}
    assert len(excluded) == 9
    counts: dict[str, int] = {}
    for row in assignments:
        if row["protected_group_id"] in excluded:
            counts[row["partition"]] = counts.get(row["partition"], 0) + 1
    assert counts == {"validation": 89, "test": 114}


def test_exposure_register_entries_are_unique_and_trial_entries_are_training() -> None:
    rows = _register_rows()
    identifiers = [row["exposure_id"] for row in rows]
    assert len(identifiers) == len(set(identifiers))
    trial = [row for row in rows if row["exposure_purpose"] == "prompt_refinement"]
    assert trial
    for row in trial:
        assert row["partition_at_inspection"] == "train"
        assert row["materiality"] == "material"
        assert row["required_treatment"] == "component_remains_in_train"
    for row in rows:
        assert row["approval_status"]
        assert row["inspection_date"]
        assert row["materiality"] in MATERIALITY_CLASSES


def test_every_takeover_review_display_is_registered_with_its_treatment() -> None:
    # The incident account lists 22 targets whose text was displayed on
    # 2026-12-29: 12 training, 7 validation and 3 test.
    displayed = [
        row
        for row in _register_rows()
        if row["exposure_type"] == "individual_text_display"
    ]
    targets = {
        (row["server_id"], row["tool_name"], row["target_change_id"])
        for row in displayed
    }
    assert len(displayed) == len(targets) == 22
    partitions = [row["partition_at_inspection"] for row in displayed]
    assert {name: partitions.count(name) for name in set(partitions)} == {
        "train": 12,
        "validation": 7,
        "test": 3,
    }
    for row in displayed:
        assert row["materiality"] == "material"
        assert row["required_treatment"] == (
            "component_remains_in_train"
            if row["partition_at_inspection"] == "train"
            else EXCLUDED_FROM_REFERENCE
        )
