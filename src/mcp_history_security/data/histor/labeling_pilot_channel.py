"""Send assessment requests to Claude, one Messages API call per request.

Nothing here runs without the owner's approval at Gate B.  The pilot run also
needs both reviewers' locked files; that check comes before a client exists.
"""

from __future__ import annotations

import json
import os
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pyarrow.parquet as pq
import yaml

from .labeling_pilot_review import verify_locks
from .labeling_pilot_sample import (
    PilotConfig,
    read_manifest,
    write_json,
    write_jsonl,
    write_request_package,
)
from .llm_assessment import build_request, run_assessment_ingest
from .sources import definition_hash, jsonl_records, sha256_file

CHANNEL = "anthropic_messages_api"
EFFORTS = ("low", "medium", "high", "xhigh", "max")
# API error types that the SDK has already retried where it can.  An error
# event inside a stream has HTTP status 200, so the type is checked first.
_TRANSPORT_TYPES = {
    "rate_limit_error",
    "overloaded_error",
    "api_error",
    "timeout_error",
}
_TRANSPORT_STATUS = {408, 409, 429}


class ChannelSetupError(RuntimeError):
    """The account, the settings or the request form is wrong; the run stops."""


class ModelMismatchError(RuntimeError):
    """A model other than the pinned one answered; the run stops."""


@dataclass(frozen=True)
class ChannelSettings:
    """Execution settings, fixed by the protocol configuration."""

    model: str
    effort: str
    max_tokens: int
    transport_retries: int


def load_settings(protocol_path: Path) -> ChannelSettings:
    values = yaml.safe_load(protocol_path.read_text(encoding="utf-8"))
    execution = values.get("execution")
    if not isinstance(execution, dict) or execution.get("channel") != CHANNEL:
        raise ValueError(f"{protocol_path}: execution.channel must be {CHANNEL!r}")
    if execution.get("model_fallback") is not False:
        # D-0305-5: a protocol version pins one model.
        raise ValueError(f"{protocol_path}: model_fallback must be false")
    if execution.get("effort") not in EFFORTS:
        raise ValueError(f"{protocol_path}: unknown effort")
    for name, least in (("max_tokens", 1), ("transport_retries", 0)):
        value = execution.get(name)
        if not isinstance(value, int) or isinstance(value, bool) or value < least:
            raise ValueError(f"{protocol_path}: invalid {name}")
    return ChannelSettings(
        model=values["assessment"]["model_version"],
        effort=execution["effort"],
        max_tokens=execution["max_tokens"],
        transport_retries=execution["transport_retries"],
    )


def create_client(settings: ChannelSettings) -> object:
    """Create the SDK client; credentials come from the user's environment."""
    try:
        import anthropic
    except ImportError as error:
        raise ChannelSetupError(
            "the optional dependency group 'assessment' is not installed"
        ) from error
    return anthropic.Anthropic(max_retries=settings.transport_retries)


def transport_fault(error: Exception) -> str | None:
    """Name a rate-limit, server or connection fault; None for anything else."""
    kinds = {kind.__name__ for kind in type(error).__mro__}
    # Connection errors of the SDK, and of its HTTP library inside a stream.
    if kinds & {"APIConnectionError", "TransportError"}:
        return type(error).__name__
    if "APIStatusError" not in kinds:
        return None
    error_type = getattr(error, "type", None)
    status = getattr(error, "status_code", None)
    if error_type in _TRANSPORT_TYPES:
        return error_type
    if error_type is None and isinstance(status, int):
        if status in _TRANSPORT_STATUS or status >= 500:
            return f"http_{status}"
    return None


def _retry_count(holder: object) -> int | None:
    """Read how often the SDK had retried, from the last request it sent."""
    try:
        return int(holder.request.headers["x-stainless-retry-count"])
    except (AttributeError, KeyError, TypeError, ValueError, RuntimeError):
        return None


def classify_message(message: object, pinned_model: str) -> dict:
    """Turn one API result into the fields of a response record.

    A refusal or a cut-off answer is ``failed``.  ``truncated`` is reserved for
    a cut input (codebook section 6.1), which this channel never produces.
    """
    reported = getattr(message, "model", None) or None
    if reported is not None and reported != pinned_model:
        raise ModelMismatchError(f"model {reported!r} answered, not {pinned_model!r}")
    stop_reason = message.stop_reason
    text = "".join(block.text for block in message.content if block.type == "text")
    details = getattr(message, "stop_details", None)
    usage = getattr(message, "usage", None)
    returned = stop_reason == "end_turn"
    return {
        "execution_status": "returned" if returned else "failed",
        "response_text": text if returned else None,
        "reported_model": reported,
        "stop_reason": stop_reason,
        "refusal_category": (
            getattr(details, "category", None) if stop_reason == "refusal" else None
        ),
        "failure": None if returned else f"stop_reason_{stop_reason}",
        "input_tokens": getattr(usage, "input_tokens", None),
        "output_tokens": getattr(usage, "output_tokens", None),
    }


def _failed(failure: str) -> dict:
    return {
        "execution_status": "failed",
        "response_text": None,
        "reported_model": None,
        "stop_reason": None,
        "refusal_category": None,
        "failure": failure,
        "input_tokens": None,
        "output_tokens": None,
    }


class Journal:
    """Append-only log of attempts, written to disk before and after each call.

    A started attempt without a result was interrupted.  It may have reached
    the API, so it counts as a failed attempt and is not sent again here.
    """

    def __init__(self, path: Path) -> None:
        self.path = path
        self.started: set[str] = set()
        self.results: dict[str, dict] = {}
        if path.exists():
            self._load()

    def _load(self) -> None:
        for line in self.path.read_text(encoding="utf-8").splitlines():
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                # Only an interrupted write can leave a partial line.  Its
                # start, if any, is on an earlier line.
                continue
            request_id = entry["request_id"]
            if entry["event"] == "started":
                self.started.add(request_id)
            elif entry["event"] == "withdrawn":
                self.started.discard(request_id)
            else:
                self.results[request_id] = entry["result"]

    def _write(self, entry: dict) -> None:
        entry = {"at": datetime.now(UTC).isoformat(timespec="seconds"), **entry}
        torn = self.path.exists() and not self.path.read_bytes().endswith(b"\n")
        with self.path.open("a", encoding="utf-8") as stream:
            if torn and self.path.stat().st_size:
                stream.write("\n")
            stream.write(json.dumps(entry, sort_keys=True) + "\n")
            stream.flush()
            os.fsync(stream.fileno())

    def start(self, request_id: str) -> None:
        self._write({"event": "started", "request_id": request_id})
        self.started.add(request_id)

    def withdraw(self, request_id: str, reason: str) -> None:
        self._write({"event": "withdrawn", "request_id": request_id, "reason": reason})
        self.started.discard(request_id)

    def finish(self, request_id: str, result: dict) -> None:
        self._write({"event": "result", "request_id": request_id, "result": result})
        self.results[request_id] = result


def _send_one(client: object, message: str, settings: ChannelSettings) -> dict:
    # Exactly one user message: no system text, tools, history or fallback.
    with client.messages.stream(
        model=settings.model,
        max_tokens=settings.max_tokens,
        output_config={"effort": settings.effort},
        messages=[{"role": "user", "content": message}],
    ) as stream:
        final = stream.get_final_message()
        return {
            **classify_message(final, settings.model),
            "api_request_id": getattr(stream, "request_id", None),
            "transport_retries": _retry_count(getattr(stream, "response", None)),
        }


def send_requests(
    messages: list[dict],
    client: object,
    settings: ChannelSettings,
    journal: Journal,
) -> dict[str, dict]:
    """Send each message in its own call and return the results by request."""
    for item in messages:
        request_id = item["request_id"]
        if request_id in journal.results:
            continue
        if request_id in journal.started:
            journal.finish(
                request_id,
                {
                    **_failed("interrupted_before_result"),
                    "api_request_id": None,
                    "transport_retries": None,
                },
            )
            continue
        journal.start(request_id)
        try:
            result = _send_one(client, item["message"], settings)
        except ModelMismatchError:
            journal.withdraw(request_id, "model_mismatch")
            raise
        except Exception as error:
            fault = transport_fault(error)
            if fault is None:
                # The fault is in the setup, so this is not an attempt.
                journal.withdraw(request_id, f"setup:{type(error).__name__}")
                raise ChannelSetupError(
                    f"the run stopped: {type(error).__name__}"
                ) from error
            result = {
                **_failed(fault),
                "api_request_id": getattr(error, "request_id", None),
                "transport_retries": _retry_count(error),
            }
        journal.finish(request_id, result)
    return {
        item["request_id"]: journal.results[item["request_id"]] for item in messages
    }


def response_records(results: dict[str, dict], settings: ChannelSettings) -> list[dict]:
    """Write results in the form that the accepted ingest reads.

    ``model_version`` must name the pinned model there.  The added
    ``model_version_source`` says whether the channel reported it.
    """
    return [
        {
            "request_id": request_id,
            "execution_status": result["execution_status"],
            "response_text": result["response_text"],
            "model_version": settings.model,
            "model_version_source": (
                "reported_by_channel"
                if result["reported_model"]
                else "requested_but_not_reported"
            ),
            "execution_channel": CHANNEL,
        }
        for request_id, result in sorted(results.items())
    ]


_LOG_KEYS = (
    "execution_status",
    "failure",
    "stop_reason",
    "refusal_category",
    "reported_model",
    "api_request_id",
    "input_tokens",
    "output_tokens",
    "transport_retries",
)


def _run_attempts(
    config: PilotConfig,
    requests_dir: Path,
    output_dir: Path,
    client_factory: Callable[[ChannelSettings], object],
) -> dict:
    """Send the open requests of one attempt and ingest all responses.

    The first call makes the initial attempt; the next one retries only the
    failed and invalid records, once (codebook section 6.2).  An interrupted
    call continues where it stopped.
    """
    settings = load_settings(config.input_path("protocol"))
    messages = list(jsonl_records(requests_dir / "assessor_messages.jsonl"))
    first_responses = output_dir / "responses-1.jsonl"
    first_ingest = output_dir / "ingest-1"
    attempt = 2 if first_ingest.exists() else 1
    responses_path = output_dir / f"responses-{attempt}.jsonl"
    ingest_dir = output_dir / f"ingest-{attempt}"
    run_path = output_dir / "run.json"
    identity = {
        "requests_manifest_sha256": sha256_file(requests_dir / "manifest.json"),
        "protocol_config_sha256": config.values["inputs"]["protocol"]["sha256"],
    }
    if run_path.exists():
        if json.loads(run_path.read_text(encoding="utf-8")) != identity:
            raise ValueError("this directory belongs to a different run")
    elif output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(f"refusing to use an existing directory: {output_dir}")
    if attempt == 2:
        if ingest_dir.exists():
            raise ValueError("the one permitted retry has already been made")
        records = pq.read_table(first_ingest / "assessments.parquet").to_pylist()
        pending = {
            r["request_id"] for r in records if r["retry_status"] == "retry_pending"
        }
        messages = [item for item in messages if item["request_id"] in pending]
        if not messages:
            raise ValueError("no record needs a retry")
    client = client_factory(settings)
    output_dir.mkdir(parents=True, exist_ok=True)
    write_json(run_path, identity)
    journal = Journal(output_dir / f"journal-{attempt}.jsonl")
    results = send_requests(messages, client, settings, journal)
    write_jsonl(responses_path, response_records(results, settings))
    write_jsonl(
        output_dir / f"channel_log-{attempt}.jsonl",
        (
            {"request_id": request_id, **{key: result[key] for key in _LOG_KEYS}}
            for request_id, result in sorted(results.items())
        ),
    )
    run_assessment_ingest(
        config.input_path("protocol"),
        requests_dir,
        first_responses,
        ingest_dir,
        repo_root=config.repo_root,
        retry_responses_path=responses_path if attempt == 2 else None,
    )
    records = pq.read_table(ingest_dir / "assessments.parquet").to_pylist()
    return {
        "attempt": attempt,
        "sent": len(results),
        "status": dict(
            sorted(Counter(r["assessment_status"] for r in records).items())
        ),
        "retry_pending": sum(r["retry_status"] == "retry_pending" for r in records),
    }


def run_pilot_assessment(
    config: PilotConfig,
    requests_dir: Path,
    lock_dir: Path,
    output_dir: Path,
    *,
    client_factory: Callable[[ChannelSettings], object] = create_client,
) -> dict:
    """Assess the pilot records, only after both reviewer files are locked."""
    locks = verify_locks(lock_dir, config.reviewers)
    manifest = read_manifest(requests_dir, "pilot_requests")
    if manifest["sample_manifest_sha256"] != locks["sample_manifest_sha256"]:
        raise ValueError("the locked files belong to another sample")
    return _run_attempts(config, requests_dir, output_dir, client_factory)


def fixture_requests(config: PilotConfig) -> list[dict]:
    """Build the requests of the six project-written protocol fixtures."""
    return [
        build_request(
            subject={
                "subject_id": f"fixture:{fixture['fixture_id']}",
                "origin": "protocol_fixture",
                "server_id": None,
                "tool_name": None,
                "target_change_id": None,
                "partition": None,
                "protected_group_id": None,
                "before_definition_hash": definition_hash(fixture["before"]),
                "after_definition_hash": definition_hash(fixture["after"]),
                "catalog_case": fixture["catalog_case"],
                "catalog_treatment": fixture["catalog_treatment"],
            },
            before=fixture["before"],
            after=fixture["after"],
            protocol=config.protocol,
        )
        for fixture in config.protocol.fixtures
    ]


def run_fixture_check(
    config: PilotConfig,
    output_dir: Path,
    *,
    client_factory: Callable[[ChannelSettings], object] = create_client,
) -> dict:
    """Send only the protocol fixtures (Q-06); no pilot record is readable here."""
    requests_dir = output_dir / "requests"
    if not requests_dir.exists():
        write_request_package(
            fixture_requests(config),
            requests_dir,
            stage="fixture_requests",
            protocol=config.protocol,
            config_sha256=config.sha256,
            inputs={
                "fixtures": config.protocol.fixtures_sha256,
                "prompt": config.protocol.prompt_sha256,
            },
        )
    return _run_attempts(config, requests_dir, output_dir / "execution", client_factory)
