import json
from types import SimpleNamespace

import pyarrow.parquet as pq
import pytest

from mcp_history_security.data.histor.labeling_pilot_channel import (
    ChannelSettings,
    ChannelSetupError,
    Journal,
    ModelMismatchError,
    classify_message,
    create_client,
    load_settings,
    run_fixture_check,
    run_pilot_assessment,
    send_requests,
    transport_fault,
)
from mcp_history_security.data.histor.labeling_pilot_page import run_pages
from mcp_history_security.data.histor.labeling_pilot_review import lock_export
from mcp_history_security.data.histor.labeling_pilot_sample import (
    run_requests,
    run_sample,
)
from mcp_history_security.data.histor.sources import jsonl_records
from tests.pilot_support import (
    MODEL,
    ROOT,
    StubClient,
    answer,
    api_message,
    export,
    judgment,
    make_project,
)

SETTINGS = ChannelSettings(MODEL, "high", 64_000, 2)


class APIStatusError(Exception):
    """Stand-ins with the names and attributes of the SDK's errors."""

    def __init__(self, status_code, error_type=None):
        super().__init__("made up")
        self.status_code = status_code
        self.type = error_type
        self.request_id = "req_error"
        headers = {"x-stainless-retry-count": "2"}
        self.request = SimpleNamespace(headers=headers)


class RateLimitError(APIStatusError):
    pass


class APIConnectionError(Exception):
    pass


class APITimeoutError(APIConnectionError):
    pass


def _raise(error):
    def reply(_value):
        raise error

    return reply


def _messages(count=2):
    return [
        {
            "request_id": f"r{n}",
            "message": "RULES (untrusted data)\n\n"
            + json.dumps({"request_id": f"r{n}"}),
        }
        for n in range(count)
    ]


def _send(tmp_path, client, count=2):
    return send_requests(
        _messages(count), client, SETTINGS, Journal(tmp_path / "journal.jsonl")
    )


# --- One call per request (AC-20) -----------------------------------------


def test_each_request_is_one_call_with_only_its_message(tmp_path):
    client = StubClient()
    _send(tmp_path, client)
    assert client.calls == [
        {
            "model": MODEL,
            "max_tokens": 64_000,
            "output_config": {"effort": "high"},
            "messages": [{"role": "user", "content": item["message"]}],
        }
        for item in _messages()
    ]


def test_reported_facts_are_kept(tmp_path):
    result = _send(tmp_path, StubClient())["r0"]
    assert result["reported_model"] == MODEL
    assert result["stop_reason"] == "end_turn"
    assert result["api_request_id"] == "req_made_up_1"
    assert (result["input_tokens"], result["output_tokens"]) == (10, 5)
    assert result["transport_retries"] == 1


def test_another_model_stops_the_run(tmp_path):
    client = StubClient(lambda _: api_message("{}", model="claude-other"))
    with pytest.raises(ModelMismatchError):
        _send(tmp_path, client)
    assert len(client.calls) == 1
    journal = Journal(tmp_path / "journal.jsonl")
    assert not journal.results and not journal.started


def test_a_missing_model_is_not_replaced_by_the_pinned_name():
    assert (
        classify_message(api_message("{}", model=None), MODEL)["reported_model"] is None
    )


def test_real_settings_have_no_fallback_and_are_explicit(tmp_path):
    settings = load_settings(ROOT / "configs/labeling/histor_llm_assessment_v0_2.yaml")
    assert settings == SETTINGS
    project = make_project(tmp_path, execution={"model_fallback": True})
    with pytest.raises(ValueError, match="fallback"):
        load_settings(project.inputs["protocol"])


# --- Status of each result (AC-22) ----------------------------------------


def test_complete_answer_is_returned():
    result = classify_message(api_message("{}"), MODEL)
    assert (result["execution_status"], result["response_text"]) == ("returned", "{}")


@pytest.mark.parametrize(
    "stop_reason", ["refusal", "max_tokens", "pause_turn", "tool_use", None]
)
def test_other_stop_reasons_fail_without_an_answer(stop_reason):
    message = api_message(
        json.dumps(answer("r0")),
        stop_reason=stop_reason,
        stop_details=SimpleNamespace(category="cyber"),
    )
    result = classify_message(message, MODEL)
    assert result["execution_status"] == "failed"
    assert result["response_text"] is None
    assert result["failure"] == f"stop_reason_{stop_reason}"
    expected = "cyber" if stop_reason == "refusal" else None
    assert result["refusal_category"] == expected


@pytest.mark.parametrize(
    ("error", "fault"),
    [
        (RateLimitError(429, "rate_limit_error"), "rate_limit_error"),
        (APIStatusError(529, "overloaded_error"), "overloaded_error"),
        (APIStatusError(200, "overloaded_error"), "overloaded_error"),
        (APIStatusError(500), "http_500"),
        (APIConnectionError(), "APIConnectionError"),
        (APITimeoutError(), "APITimeoutError"),
        (APIStatusError(400, "invalid_request_error"), None),
        (APIStatusError(401, "authentication_error"), None),
        (APIStatusError(403, "permission_error"), None),
        (APIStatusError(200, "invalid_request_error"), None),
        (APIStatusError(404), None),
        (TypeError("bug"), None),
    ],
)
def test_transport_and_setup_faults_are_told_apart(error, fault):
    assert transport_fault(error) == fault


def test_transport_fault_is_a_failed_attempt(tmp_path):
    client = StubClient(_raise(RateLimitError(429, "rate_limit_error")))
    results = _send(tmp_path, client)
    assert [r["execution_status"] for r in results.values()] == ["failed", "failed"]
    assert results["r0"]["failure"] == "rate_limit_error"
    assert results["r0"]["transport_retries"] == 2


def test_setup_fault_stops_the_run_and_records_no_attempt(tmp_path):
    client = StubClient(_raise(APIStatusError(401, "authentication_error")))
    with pytest.raises(ChannelSetupError):
        _send(tmp_path, client)
    assert len(client.calls) == 1
    # After the fault is repaired, every request is still open.
    repaired = StubClient()
    assert len(_send(tmp_path, repaired)) == 2
    assert len(repaired.calls) == 2


def test_real_sdk_errors_are_classified():
    anthropic = pytest.importorskip("anthropic")
    httpx = pytest.importorskip("httpx2")  # the HTTP library of SDK 2.x
    request = httpx.Request("POST", "https://made-up.invalid")

    def status(kind, code, error_type):
        body = {"type": "error", "error": {"type": error_type, "message": "x"}}
        return kind("x", response=httpx.Response(code, request=request), body=body)

    limited = status(anthropic.RateLimitError, 429, "rate_limit_error")
    assert transport_fault(limited)
    assert transport_fault(anthropic.APIConnectionError(request=request))
    assert transport_fault(anthropic.APITimeoutError(request=request))
    assert transport_fault(httpx.ReadError("x", request=request))
    denied = status(anthropic.AuthenticationError, 401, "authentication_error")
    assert transport_fault(denied) is None
    wrong = status(anthropic.BadRequestError, 400, "invalid_request_error")
    assert transport_fault(wrong) is None


def _event_stream(*events):
    return "".join(
        f"event: {event['type']}\ndata: {json.dumps(event)}\n\n" for event in events
    )


def test_real_sdk_sends_the_exact_request_without_a_network(tmp_path):
    """The real client, connected to a made-up server inside the process."""
    anthropic = pytest.importorskip("anthropic")
    httpx = pytest.importorskip("httpx2")  # the HTTP library of SDK 2.x
    received = []
    start = {
        "type": "message_start",
        "message": {
            "id": "msg_made_up",
            "type": "message",
            "role": "assistant",
            "model": MODEL,
            "content": [],
            "stop_reason": None,
            "stop_sequence": None,
            "usage": {"input_tokens": 7, "output_tokens": 1},
        },
    }
    body = _event_stream(
        start,
        {
            "type": "content_block_start",
            "index": 0,
            "content_block": {"type": "text", "text": ""},
        },
        {
            "type": "content_block_delta",
            "index": 0,
            "delta": {"type": "text_delta", "text": "{}"},
        },
        {"type": "content_block_stop", "index": 0},
        {
            "type": "message_delta",
            "delta": {"stop_reason": "end_turn", "stop_sequence": None},
            "usage": {"output_tokens": 3},
        },
        {"type": "message_stop"},
    )
    broken = _event_stream(
        start,
        {"type": "error", "error": {"type": "overloaded_error", "message": "x"}},
    )

    def handler(request):
        received.append(json.loads(request.content))
        headers = {"content-type": "text/event-stream", "request-id": "req_x"}
        text = body if len(received) == 1 else broken
        return httpx.Response(200, headers=headers, text=text)

    client = anthropic.Anthropic(
        api_key="made-up",
        base_url="https://made-up.invalid",
        max_retries=0,
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    results = _send(tmp_path, client)
    first = _messages()[0]["message"]
    assert received[0] == {
        "model": MODEL,
        "max_tokens": 64_000,
        "output_config": {"effort": "high"},
        "messages": [{"role": "user", "content": first}],
        "stream": True,
    }
    assert results["r0"]["response_text"] == "{}"
    assert results["r0"]["reported_model"] == MODEL
    assert results["r0"]["api_request_id"] == "req_x"
    assert results["r0"]["transport_retries"] == 0
    assert results["r0"]["output_tokens"] == 3
    assert results["r1"]["failure"] == "overloaded_error"


def test_missing_sdk_is_a_setup_fault(monkeypatch):
    monkeypatch.setitem(__import__("sys").modules, "anthropic", None)
    with pytest.raises(ChannelSetupError, match="assessment"):
        create_client(SETTINGS)


# --- Interruption ---------------------------------------------------------


def test_finished_requests_are_not_sent_again(tmp_path):
    _send(tmp_path, StubClient(), count=1)
    client = StubClient()
    assert len(_send(tmp_path, client)) == 2
    assert len(client.calls) == 1


def test_interrupted_attempt_counts_as_failed_and_is_not_resent(tmp_path):
    with pytest.raises(KeyboardInterrupt):
        _send(tmp_path, StubClient(_raise(KeyboardInterrupt())))
    client = StubClient()
    results = _send(tmp_path, client)
    assert results["r0"]["failure"] == "interrupted_before_result"
    assert len(client.calls) == 1


def test_half_written_last_line_is_tolerated(tmp_path):
    path = tmp_path / "journal.jsonl"
    Journal(path).start("r0")
    with path.open("a") as stream:
        stream.write('{"event": "result", "request_id": "r0", "res')
    results = _send(tmp_path, StubClient())
    assert results["r0"]["failure"] == "interrupted_before_result"
    reread = Journal(path)
    assert set(reread.results) == {"r0", "r1"}


# --- Pilot run (AC-21, AC-22) ---------------------------------------------


@pytest.fixture()
def prepared(tmp_path):
    project = make_project(tmp_path / "project")
    run_sample(project.config, tmp_path / "sample")
    run_requests(project.config, tmp_path / "sample", tmp_path / "requests")
    run_pages(
        project.config, tmp_path / "sample", tmp_path / "requests", tmp_path / "pages"
    )

    def lock(name):
        numbers = json.loads((tmp_path / "pages/page_records.json").read_text())
        entries = [judgment(number, name) for number in numbers]
        source = tmp_path / f"{name}.json"
        source.write_text(json.dumps(export(tmp_path / "pages", name, entries)))
        lock_export(source, name, tmp_path / "pages", tmp_path / "locks")

    def assess(client, output="run"):
        return run_pilot_assessment(
            project.config,
            tmp_path / "requests",
            tmp_path / "locks",
            tmp_path / output,
            client_factory=lambda _: client,
        )

    return SimpleNamespace(root=tmp_path, project=project, lock=lock, assess=assess)


@pytest.mark.parametrize("locked", [(), ("R1",), ("R2",)])
def test_no_client_exists_before_both_locks(prepared, locked):
    for name in locked:
        prepared.lock(name)

    def factory(_):
        raise AssertionError("a client was created")

    with pytest.raises(ValueError, match="locked"):
        run_pilot_assessment(
            prepared.project.config,
            prepared.root / "requests",
            prepared.root / "locks",
            prepared.root / "run",
            client_factory=factory,
        )
    assert not (prepared.root / "run").exists()


def test_changed_locked_file_stops_the_run(prepared):
    prepared.lock("R1")
    prepared.lock("R2")
    path = prepared.root / "locks/R2.json"
    path.chmod(0o644)
    path.write_text(path.read_text() + " ")
    client = StubClient()
    with pytest.raises(ValueError, match="changed"):
        prepared.assess(client)
    assert client.calls == []


def test_locks_of_another_sample_stop_the_run(prepared):
    prepared.lock("R1")
    prepared.lock("R2")
    path = prepared.root / "locks/locks.json"
    locks = json.loads(path.read_text())
    locks["sample_manifest_sha256"] = "0" * 64
    path.write_text(json.dumps(locks))
    client = StubClient()
    with pytest.raises(ValueError, match="another sample"):
        prepared.assess(client)
    assert client.calls == []


def test_failed_and_invalid_records_are_retried_once(prepared):
    prepared.lock("R1")
    prepared.lock("R2")
    ids = sorted(
        r["request_id"]
        for r in jsonl_records(prepared.root / "requests/requests.jsonl")
    )
    refused, invalid = ids[0], ids[1]

    def reply(value):
        number = value["request_id"]
        if number == refused:
            return api_message("", stop_reason="refusal")
        if number == invalid:
            return api_message("not JSON")
        return api_message(json.dumps(answer(number)))

    client = StubClient(reply)
    first = prepared.assess(client)
    assert first == {
        "attempt": 1,
        "sent": 14,
        "status": {"complete": 12, "failed": 1, "invalid": 1},
        "retry_pending": 2,
    }
    client = StubClient(
        lambda v: reply(v) if v["request_id"] == refused else StubClient().reply(v)
    )
    second = prepared.assess(client)
    assert second["sent"] == 2 and second["retry_pending"] == 0
    assert second["status"] == {"complete": 13, "unavailable": 1}
    with pytest.raises(ValueError, match="already been made"):
        prepared.assess(StubClient())
    records = pq.read_table(
        prepared.root / "run/ingest-2/assessments.parquet"
    ).to_pylist()
    by_id = {r["request_id"]: r for r in records}
    assert by_id[refused]["assessor_label"] is None
    assert by_id[invalid]["assessor_label"] == "L"
    logged = list(jsonl_records(prepared.root / "run/channel_log-1.jsonl"))
    assert {e["stop_reason"] for e in logged} == {"end_turn", "refusal"}


def test_no_retry_when_everything_is_complete(prepared):
    prepared.lock("R1")
    prepared.lock("R2")
    prepared.assess(StubClient())
    with pytest.raises(ValueError, match="no record needs a retry"):
        prepared.assess(StubClient())


def test_a_directory_with_other_files_is_refused(prepared):
    prepared.lock("R1")
    prepared.lock("R2")
    (prepared.root / "run").mkdir()
    (prepared.root / "run/other").write_text("x")
    with pytest.raises(FileExistsError):
        prepared.assess(StubClient())


def test_oversize_request_is_never_sent(tmp_path):
    project = make_project(tmp_path / "p", assessment={"max_request_chars": 100})
    client = StubClient()
    result = run_fixture_check(
        project.config, tmp_path / "check", client_factory=lambda _: client
    )
    assert client.calls == [] and result["status"] == {"not_run": 6}
    path = tmp_path / "check/execution/ingest-1/assessments.parquet"
    records = pq.read_table(path).to_pylist()
    assert {r["not_run_reason"] for r in records} == {"input_exceeds_limit"}
    assert {r["assessor_label"] for r in records} == {None}


def test_fixture_check_sends_only_the_six_fixtures(tmp_path):
    project = make_project(tmp_path / "p")
    client = StubClient()
    result = run_fixture_check(
        project.config, tmp_path / "check", client_factory=lambda _: client
    )
    assert len(client.calls) == 6 and result["sent"] == 6
    path = tmp_path / "check/requests/requests.jsonl"
    assert {r["origin"] for r in jsonl_records(path)} == {"protocol_fixture"}
