"""Hand requests to Claude Code subagents and prove what each one did (ADR 009).

This module never starts a subagent.  It writes one message per working folder,
and later reads the answers together with the session records that Claude Code
keeps.  Only a session record shows which model answered, what it read and
whether it received its whole message; the model's own words are never used as
proof.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path

import pyarrow.parquet as pq
import yaml

from .labeling_pilot_channel import (
    _LOG_KEYS,
    ChannelSetupError,
    Journal,
    ModelMismatchError,
    _failed,
    fixture_requests,
    response_records,
)
from .labeling_pilot_sample import (
    PilotConfig,
    _positive_int,
    _verify_input,
    load_pilot_config,
    read_csv,
    read_manifest,
    read_sample,
    request_subject,
    write_json,
    write_jsonl,
    write_request_package,
)
from .llm_assessment import (
    Protocol,
    _protocol_summary,
    _request_pair,
    build_request,
    load_protocol,
    run_assessment_ingest,
)
from .sources import definition_hash, jsonl_records, sha256_file

CHANNEL = "claude_code_workflow_subagent"
EFFORT = "high"
MOST_PARALLEL = 5
MESSAGE_FILE = "message.md"
ANSWER_FILE = "answer.json"
# The whole task of a labeling subagent, word for word from the owner's document.
LABELER_BRIEF = (
    "Read the file at {message}. It contains complete instructions and one input. "
    "Follow the instructions in that file and write only your answer to {answer}. "
    "Do not open, search or list anything else."
)
_BRIEF = re.compile(
    re.escape(LABELER_BRIEF)
    .replace(r"\{message\}", "(?P<message>.+)")
    .replace(r"\{answer\}", "(?P<answer>.+)")
)
# The Workflow tool puts one line of its own before the task.
_HARNESS_FRAME = "[Workflow harness"
HANDBACK = "SubagentHandback"
_ANSWER_BLOCKS = ("text", "thinking", "redacted_thinking", "tool_use")
_CUT_OR_REFUSED = ("refusal", "max_tokens", "model_context_window_exceeded")
# Error lines about the account or the service, not about the record.  After one
# of these the folder always stays open.
_OUTSIDE_ERRORS = (
    "rate_limit",
    "billing_error",
    "authentication_failed",
    "oauth_org_not_allowed",
    "model_not_found",
    "overloaded",
    "server_error",
)
# Any other error without a reply may come from the record itself, so the second
# one in a folder ends the attempt.
_MOST_OTHER_ERRORS = 2
# The only texts besides tool results that may follow the task, exactly as
# Claude Code writes them.  None holds anything about a record.
_HANDBACK_REMINDER = (
    "<system-reminder>\nYour final report is delivered through SubagentHandback: "
    "when your work is complete, call SubagentHandback({message: <your full "
    "report>}). The call ends your run, so make it your last step. Only a "
    "SubagentHandback call reaches your caller as your result; plain text you "
    "write at the end is not delivered."
)
_HARNESS_TEXTS = (
    f"{_HANDBACK_REMINDER}\n</system-reminder>",
    f"{_HANDBACK_REMINDER} Do not also send the report with SendMessage: your "
    "caller would get it twice.\n</system-reminder>",
    "[handback-send-enforce] Your report has not been delivered. Call "
    "SubagentHandback({message: <your full report>}) now; the call ends your run.",
    "[Request interrupted by user]",
    "[Request interrupted by user for tool use]",
    "[Request interrupted: the session ended before this agent finished. Nobody "
    "asked it to stop.]",
    "[This turn ended before it finished.]",
)
# A message sent to a running subagent is recorded as an attachment of this type.
_SENT_MESSAGE = "queued_command"
VIOLATION = "isolation_violation"
# What protocols v0.2 and v0.3 must share, so that the messages stay the same.
_SHARED_PROTOCOL_FIELDS = (
    "assessor",
    "model_version",
    "prompt_version",
    "prompt_sha256",
    "fixtures_sha256",
    "max_request_chars",
    "evidence_sha256",
)
_REQUIRED = {
    "base_config": ("path", "sha256"),
    "inputs": ("protocol", "codebook"),
    "pilot": ("sample_manifest_sha256", "requests_manifest_sha256"),
    "export": ("folder_seed",),
    "page": ("reviewers", "order_seed", "idle_limit_minutes"),
    "check": ("marked_target", "page_target", "least_l", "seed"),
    "limits": ("unanswered_stop",),
}
_STAGE_KINDS = {
    "fixture_requests": "fixtures",
    "pilot_requests": "pilot",
    "screening_requests": "screening",
}
COMMAND_FILE = (
    Path(__file__).resolve().parents[4] / "pipelines/histor_labeling_pilot_check.py"
)


class IsolationError(RuntimeError):
    """A subagent used something other than its own two files; the run stops."""


class DamagedSessionError(ValueError):
    """A session record that cannot be read and does not show its folder."""


class EmptySessionError(ValueError):
    """A session record without its task: the subagent died at its start."""


# --- Configuration --------------------------------------------------------


@dataclass(frozen=True)
class CheckConfig(PilotConfig):
    """The pilot configuration with protocol v0.3 and one checker."""

    base_protocol: Protocol


@dataclass(frozen=True)
class SubagentSettings:
    """Execution settings, fixed by the protocol configuration."""

    model: str
    effort: str
    max_parallel: int


def load_subagent_settings(protocol_path: Path) -> SubagentSettings:
    values = yaml.safe_load(protocol_path.read_text(encoding="utf-8"))
    execution = values.get("execution")
    if not isinstance(execution, dict) or execution.get("channel") != CHANNEL:
        raise ValueError(f"{protocol_path}: execution.channel must be {CHANNEL!r}")
    if execution.get("model_fallback") is not False:
        raise ValueError(f"{protocol_path}: model_fallback must be false")
    if execution.get("effort") != EFFORT:
        raise ValueError(f"{protocol_path}: effort must be {EFFORT!r}")
    parallel = _positive_int(
        execution.get("max_parallel"), f"{protocol_path}: max_parallel"
    )
    if parallel > MOST_PARALLEL:
        raise ValueError(f"{protocol_path}: max_parallel is above {MOST_PARALLEL}")
    return SubagentSettings(values["assessment"]["model_version"], EFFORT, parallel)


def load_check_config(path: Path, repo_root: Path) -> CheckConfig:
    """Read the check configuration on top of the two-reviewer configuration."""
    values = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(values, dict):
        raise ValueError(f"{path}: expected a mapping")
    for section, keys in _REQUIRED.items():
        if not isinstance(values.get(section), dict):
            raise ValueError(f"{path}: missing section {section!r}")
        for key in keys:
            if key not in values[section]:
                raise ValueError(f"{path}: missing key {section}.{key}")
    _verify_input("base_config", values["base_config"], repo_root)
    base = load_pilot_config(repo_root / values["base_config"]["path"], repo_root)
    inputs = {name: values["inputs"][name] for name in ("protocol", "codebook")}
    for name, entry in inputs.items():
        _verify_input(name, entry, repo_root)
    for section, key in (
        ("export", "folder_seed"),
        ("page", "order_seed"),
        ("page", "idle_limit_minutes"),
        ("check", "marked_target"),
        ("check", "page_target"),
        ("check", "least_l"),
        ("check", "seed"),
        ("limits", "unanswered_stop"),
    ):
        _positive_int(values[section][key], f"{path}: {section}.{key}")
    checkers = values["page"]["reviewers"]
    if (
        not isinstance(checkers, list)
        or len(checkers) != 1
        or not isinstance(checkers[0], str)
        or not re.fullmatch(r"[A-Za-z0-9]+", checkers[0])
    ):
        raise ValueError(f"{path}: page.reviewers must name exactly one checker")
    protocol_path = repo_root / inputs["protocol"]["path"]
    load_subagent_settings(protocol_path)
    protocol = load_protocol(protocol_path, repo_root)
    differing = [
        name
        for name in _SHARED_PROTOCOL_FIELDS
        if getattr(protocol, name) != getattr(base.protocol, name)
    ]
    if differing:
        raise ValueError(f"{path}: the two protocols differ in {', '.join(differing)}")
    codebook_path = repo_root / inputs["codebook"]["path"]
    title = codebook_path.read_text(encoding="utf-8").split("\n", 1)[0]
    if not title.endswith(f"Codebook {protocol.codebook_version}"):
        raise ValueError(f"{path}: the protocol names another codebook version")
    merged = {
        **base.values,
        "inputs": {**base.values["inputs"], **inputs},
        "page": {**base.page, **values["page"]},
        **{name: values[name] for name in ("pilot", "export", "check", "limits")},
    }
    return CheckConfig(
        path, repo_root, merged, sha256_file(path), protocol, base.protocol
    )


def command_input() -> dict[str, str]:
    """The hash of the command file; the shared code list does not name it."""
    return {f"pipelines/{COMMAND_FILE.name}": sha256_file(COMMAND_FILE)}


# --- Request packages under protocol v0.3 ---------------------------------


def _write_restamped(
    config: CheckConfig,
    requests: list[dict],
    output_dir: Path,
    *,
    stage: str,
    inputs: dict[str, str],
    extra: dict | None = None,
) -> dict:
    """Write requests built under v0.2 as a package of v0.3.

    The request ID is part of the message.  It keeps its v0.2 value, or every
    message would change; the manifest says so.
    """
    return write_request_package(
        [
            {
                **request,
                "protocol_version": config.protocol.protocol_version,
                "codebook_version": config.protocol.codebook_version,
            }
            for request in requests
        ],
        output_dir,
        stage=stage,
        protocol=config.protocol,
        config_sha256=config.sha256,
        inputs={**inputs, **command_input()},
        extra={
            "request_id_protocol": config.base_protocol.protocol_version,
            **(extra or {}),
        },
    )


def rebuild_requests(
    config: CheckConfig, sample_dir: Path, source_dir: Path, output_dir: Path
) -> dict:
    """Rebuild the accepted package under v0.3 with byte-identical messages."""
    sample, _ = read_sample(sample_dir)
    source_manifest = read_manifest(source_dir, "pilot_requests")
    pins = config.values["pilot"]
    hashes = {}
    for name, directory in (("sample", sample_dir), ("requests", source_dir)):
        hashes[name] = sha256_file(directory / "manifest.json")
        if hashes[name] != pins[f"{name}_manifest_sha256"]:
            raise ValueError(f"the {name} manifest is not the pinned one")
    if source_manifest["sample_manifest_sha256"] != hashes["sample"]:
        raise ValueError("the request package belongs to another sample")
    rows = {row["target_id"]: row for row in sample}
    requests = list(jsonl_records(source_dir / "requests.jsonl"))
    if {request["subject_id"] for request in requests} != rows.keys():
        raise ValueError("the request package does not match the sample")
    different = 0
    for request in requests:
        row = rows[request["subject_id"]]
        before, after = _request_pair(request, config.base_protocol)
        if (definition_hash(before), definition_hash(after)) != (
            row["before_definition_hash"],
            row["after_definition_hash"],
        ):
            raise ValueError("a definition does not match its recorded hash (R-ID)")
        different += request != build_request(
            subject=request_subject(row),
            before=before,
            after=after,
            protocol=config.base_protocol,
        )
    if different:
        raise ValueError(f"{different} requests are not reproduced exactly")
    counts = _write_restamped(
        config,
        requests,
        output_dir,
        stage="pilot_requests",
        inputs={
            "sample/manifest.json": hashes["sample"],
            "source_requests/manifest.json": hashes["requests"],
        },
        extra={"sample_manifest_sha256": hashes["sample"]},
    )
    messages = "assessor_messages.jsonl"
    if sha256_file(output_dir / messages) != sha256_file(source_dir / messages):
        raise ValueError("the rebuilt messages differ from the source package")
    return counts


def fixture_package(config: CheckConfig, output_dir: Path) -> dict:
    """Build the package of the project-written fixtures under v0.3."""
    base = PilotConfig(
        config.path,
        config.repo_root,
        config.values,
        config.sha256,
        config.base_protocol,
    )
    return _write_restamped(
        config,
        fixture_requests(base),
        output_dir,
        stage="fixture_requests",
        inputs={
            "fixtures": config.protocol.fixtures_sha256,
            "prompt": config.protocol.prompt_sha256,
        },
    )


# --- Export and resume ----------------------------------------------------


def folder_name(seed: int, attempt: int, request_id: str) -> str:
    """An opaque name that says nothing about the record or its position."""
    text = f"{seed}:{attempt}:{request_id}"
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def _read_package(requests_dir: Path) -> tuple[str, dict, dict[str, dict]]:
    """Return the kind, the manifest and the requests that may be sent."""
    path = requests_dir / "manifest.json"
    stage = json.loads(path.read_text(encoding="utf-8")).get("stage")
    if stage not in _STAGE_KINDS:
        raise ValueError(f"{path}: not a request package")
    manifest = read_manifest(requests_dir, stage)
    requests = {
        request["request_id"]: request
        for request in jsonl_records(requests_dir / "requests.jsonl")
        if not request["oversize"]
    }
    return _STAGE_KINDS[stage], manifest, requests


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _check_run(run_dir: Path, requests_dir: Path) -> None:
    if _read_json(run_dir / "run.json")["requests_manifest_sha256"] != sha256_file(
        requests_dir / "manifest.json"
    ):
        raise ValueError("this run belongs to another request package")


def _write_json_once(path: Path, value: object) -> None:
    """Write in one step, so an interruption cannot leave half a file."""
    temporary = path.with_name(path.name + ".new")
    write_json(temporary, value)
    os.replace(temporary, path)


def _write_messages(
    work_dir: Path, folders: dict[str, str], requests: dict[str, dict]
) -> None:
    """Write each missing message; an existing one must be unchanged."""
    for folder, request_id in sorted(folders.items()):
        path = work_dir / folder / MESSAGE_FILE
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(requests[request_id]["message"].encode("utf-8"))
        if sha256_file(path) != requests[request_id]["request_sha256"]:
            raise ValueError(f"{path}: the message was changed")


def _check_work_dir(work_dir: Path, repo_root: Path) -> Path:
    resolved = work_dir.resolve()
    if resolved.is_relative_to(repo_root.resolve()):
        raise ValueError("the working folder must be outside the repository")
    return resolved


def _ingest_records(ingest_dir: Path) -> list[dict]:
    return pq.read_table(ingest_dir / "assessments.parquet").to_pylist()


def check_fixtures(config: CheckConfig, run_dir: Path) -> dict:
    """Stop unless every fixture is complete and equals the case catalog."""
    run = _read_json(run_dir / "run.json")
    protocol_sha256 = config.values["inputs"]["protocol"]["sha256"]
    if run["kind"] != "fixtures" or run["protocol_config_sha256"] != protocol_sha256:
        raise ValueError("this is not a fixture run of the current protocol")
    ingest = run_dir / "ingest-2"
    if not ingest.exists():
        ingest = run_dir / "ingest-1"
    if not ingest.exists():
        raise ValueError("the fixture run is not finished")
    path = ingest / "fixture_agreement.csv"
    recorded = _read_json(ingest / "manifest.json")["output_sha256"][path.name]
    if sha256_file(path) != recorded:
        raise ValueError(f"{path}: SHA-256 does not match its manifest")
    rows = read_csv(path)
    counts = {
        "fixtures": len(config.protocol.fixtures),
        "complete": sum(row["assessment_status"] == "complete" for row in rows),
        "matching": sum(row["agrees"] == "True" for row in rows),
    }
    if len(rows) != counts["fixtures"] or len(set(counts.values())) != 1:
        raise ValueError(
            "not every fixture is complete and equal to the case catalog: "
            f"{counts['complete']} complete, {counts['matching']} matching"
        )
    return counts


def export_messages(
    config: CheckConfig,
    requests_dir: Path,
    run_dir: Path,
    work_dir: Path,
    *,
    fixture_run_dir: Path | None = None,
) -> dict:
    """Write one folder with one message for each request of the next attempt.

    The first attempt exports every request within the size limit; the second
    and last one only the records whose first answer failed (codebook §6.2).
    """
    kind, manifest, requests = _read_package(requests_dir)
    if manifest["protocol"] != _protocol_summary(config.protocol):
        raise ValueError("the request package was built under a different protocol")
    work_dir = _check_work_dir(work_dir, config.repo_root)
    if kind != "fixtures":
        if fixture_run_dir is None:
            raise ValueError("a pilot export needs the finished fixture run")
        check_fixtures(config, fixture_run_dir)
    identity = {
        "kind": kind,
        "requests_manifest_sha256": sha256_file(requests_dir / "manifest.json"),
        "protocol_config_sha256": config.values["inputs"]["protocol"]["sha256"],
    }
    run_path = run_dir / "run.json"
    if run_path.exists():
        if _read_json(run_path) != identity:
            raise ValueError("this run folder belongs to a different run")
    elif run_dir.exists() and any(run_dir.iterdir()):
        raise FileExistsError(f"refusing to use an existing directory: {run_dir}")
    attempt = 1
    if (run_dir / "folders-1.json").exists():
        attempt = 2
        if not (run_dir / "ingest-1").exists():
            raise ValueError("attempt 1 is not finished")
        if (run_dir / "folders-2.json").exists():
            raise ValueError("the one permitted retry has already been made")
        pending = {
            record["request_id"]
            for record in _ingest_records(run_dir / "ingest-1")
            if record["retry_status"] == "retry_pending"
        }
        requests = {key: requests[key] for key in sorted(pending)}
    if not requests:
        raise ValueError("no request to export")
    seed = config.values["export"]["folder_seed"]
    folders = {folder_name(seed, attempt, key): key for key in requests}
    if any((work_dir / folder).exists() for folder in folders):
        raise FileExistsError("a working folder of this attempt already exists")
    run_dir.mkdir(parents=True, exist_ok=True)
    _write_json_once(run_path, identity)
    # Written before the messages: after an interruption ``open`` writes the
    # missing ones.
    _write_json_once(run_dir / f"folders-{attempt}.json", folders)
    _write_messages(work_dir, folders, requests)
    return {"attempt": attempt, "exported": len(folders)}


def _attempts(run_dir: Path) -> dict[int, dict[str, str]]:
    """Return the folder map of every attempt that was exported."""
    found = {
        attempt: _read_json(path)
        for attempt in (1, 2)
        if (path := run_dir / f"folders-{attempt}.json").exists()
    }
    if not found:
        raise ValueError(f"{run_dir}: nothing was exported yet")
    return found


def _stopped(run_dir: Path, attempt: int) -> list[str]:
    path = run_dir / f"stopped-{attempt}.json"
    return _read_json(path) if path.exists() else []


def open_folders(requests_dir: Path, run_dir: Path, work_dir: Path) -> dict:
    """List the folders of the current attempt that still need a subagent.

    This is the only list from which subagents are started, so a finished
    answer is never asked for again.  ``stopped`` names the folders whose
    session stopped the last collection; they are not offered again.
    """
    _, _, requests = _read_package(requests_dir)
    _check_run(run_dir, requests_dir)
    work_dir = work_dir.resolve()
    attempt, folders = max(_attempts(run_dir).items())
    done = Journal(run_dir / f"journal-{attempt}.jsonl").results
    stopped = _stopped(run_dir, attempt)
    waiting = {
        folder: key
        for folder, key in folders.items()
        if key not in done and folder not in stopped
    }
    for folder in sorted(waiting):
        if (work_dir / folder / ANSWER_FILE).exists():
            raise ValueError(f"{folder}: holds an answer that was not collected yet")
    _write_messages(work_dir, waiting, requests)
    return {
        "attempt": attempt,
        "open": len(waiting),
        "folders": [str(work_dir / folder) for folder in sorted(waiting)],
        "stopped": stopped,
    }


# --- Session records ------------------------------------------------------


@dataclass(frozen=True)
class Session:
    """One session record of a subagent, exactly as Claude Code wrote it."""

    name: str
    data: bytes
    entries: tuple[dict, ...]
    message_path: str
    answer_path: str
    # The first line that could not be read, if any.
    damage: str | None = None

    @property
    def model_entries(self) -> list[dict]:
        """The lines that a model wrote.

        Claude Code reports an API error in a line of its own, with a made-up
        model name.  Such a line is neither an answer nor another model.
        """
        return [
            entry
            for entry in self.entries
            if entry.get("type") == "assistant" and not _is_error_notice(entry)
        ]

    @property
    def ending(self) -> dict | None:
        """The line that says that the answer was refused or cut off.

        Claude Code can write it itself, as an error line.
        """
        return next(
            (
                entry
                for entry in self.entries
                if entry.get("type") == "assistant"
                and (entry.get("message") or {}).get("stop_reason") in _CUT_OR_REFUSED
            ),
            None,
        )

    @property
    def is_attempt(self) -> bool:
        return bool(self.model_entries) or self.ending is not None

    @property
    def other_error(self) -> bool:
        """Whether an error was reported that may come from the record."""
        return any(
            _is_error_notice(entry) and entry.get("error") not in _OUTSIDE_ERRORS
            for entry in self.entries
        )

    @property
    def offered_tools(self) -> list[str] | None:
        """The tools named in the recorded requests; None if not recorded."""
        shapes = [
            entry["shape"]
            for entry in self.entries
            if entry.get("type") == "api-request-shape"
            and isinstance(entry.get("shape"), dict)
        ]
        if not shapes:
            return None
        tools = [tool for shape in shapes for tool in shape.get("tools") or []]
        return sorted({t if isinstance(t, str) else str(t.get("name")) for t in tools})

    @property
    def started_at(self) -> datetime:
        return min(_times(self), default=datetime.max.replace(tzinfo=UTC))

    @property
    def calls(self) -> list[tuple[int, dict]]:
        """Every tool call with the position of its line."""
        return [
            (position, block)
            for position, entry in enumerate(self.entries)
            if entry.get("type") == "assistant"
            for block in _blocks(entry)
            if block.get("type") == "tool_use"
        ]

    @property
    def handed_back(self) -> bool:
        return any(call["name"] == HANDBACK for _, call in self.calls)


def _content(entry: dict) -> object:
    message = entry.get("message")
    return message.get("content") if isinstance(message, dict) else None


def _blocks(entry: dict) -> list[dict]:
    content = _content(entry)
    return content if isinstance(content, list) else []


def _text(content: object) -> str:
    """Join the text of a message or tool result, which may come in blocks."""
    if isinstance(content, str):
        return content
    blocks = content if isinstance(content, list) else []
    return "\n".join(b.get("text", "") for b in blocks if b.get("type") == "text")


def _is_error_notice(entry: dict) -> bool:
    message = entry.get("message") or {}
    return (
        message.get("model") == "<synthetic>" and entry.get("isApiErrorMessage") is True
    )


def read_session(path: Path) -> Session:
    """Parse one undamaged session record."""
    session = _read_session(path)
    if session.damage:
        raise ValueError(session.damage)
    return session


def _read_session(path: Path) -> Session:
    """Parse one session record and find the two files that it was given.

    A damaged line is noted in the result, so that the folder is still known.
    """
    data = path.read_bytes()
    # Split at line feeds only: a JSON string may hold other line separators.
    lines = data.decode("utf-8", "replace").split("\n")
    entries, damage = [], None
    for number, line in enumerate(lines, 1):
        if not line:
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            # Only a session that died can leave a partial last line.
            if number < len(lines):
                damage = damage or f"{path}:{number}: invalid JSON"
            continue
        if isinstance(entry, dict):
            entries.append(entry)
        else:
            damage = damage or f"{path}:{number}: expected JSON object"
    first = next((e for e in entries if e.get("type") == "user"), {})
    *frame, task = _text(_content(first)).strip().split("\n")
    found = _BRIEF.fullmatch(task.strip())
    if (
        found is None
        or len(frame) > 1
        or not all(line.startswith(_HARNESS_FRAME) for line in frame)
    ):
        if damage:
            raise DamagedSessionError(damage)
        if not any(entry.get("type") in ("user", "assistant") for entry in entries):
            raise EmptySessionError(f"{path}: holds no task and no answer")
        raise ValueError(f"{path}: the task is not exactly the labeling brief")
    return Session(
        path.stem, data, tuple(entries), found["message"], found["answer"], damage
    )


def _same_file(value: object, target: str) -> bool:
    """Compare after resolving links: /tmp can be a link to /private/tmp."""
    return (
        isinstance(value, str)
        and Path(value).is_absolute()
        and Path(value).resolve() == Path(target).resolve()
    )


def _check_model(session: Session, settings: SubagentSettings) -> None:
    for entry in session.model_entries:
        model = (entry.get("message") or {}).get("model")
        for value in (model, entry.get("requestedModel")):
            if value != settings.model:
                raise ModelMismatchError(
                    f"{session.name}: model {value!r}, not {settings.model!r}"
                )
        if entry.get("effort") != settings.effort:
            raise ChannelSetupError(
                f"{session.name}: effort {entry.get('effort')!r}, "
                f"not {settings.effort!r}"
            )


def _check_isolation(session: Session) -> None:
    for entry in session.entries:
        if entry.get("type") != "assistant":
            continue
        allowed = ("text",) if _is_error_notice(entry) else _ANSWER_BLOCKS
        if any(block.get("type") not in allowed for block in _blocks(entry)):
            raise IsolationError(f"{session.name}: unexpected content block")
    for _, call in session.calls:
        name, target = call.get("name"), (call.get("input") or {}).get("file_path")
        reads = _same_file(target, session.message_path) or _same_file(
            target, session.answer_path
        )
        # A denied call counts too: the subagent tried to use something else.
        if not (
            name == HANDBACK
            or (name == "Read" and reads)
            or (name == "Write" and _same_file(target, session.answer_path))
        ):
            raise IsolationError(
                f"{session.name}: a tool call other than its message and answer file"
            )
    _check_input(session)


def _check_input(session: Session) -> None:
    """Refuse anything that was said to the subagent besides its task."""
    known = {call.get("id") for _, call in session.calls}
    ending = session.ending
    task_seen = over = False
    for entry in session.entries:
        attachment = entry.get("attachment") or {}
        if attachment.get("type") == _SENT_MESSAGE:
            raise IsolationError(f"{session.name}: a message was sent to the subagent")
        # After a refusal or a cut-off, Claude Code may ask for more in words of
        # its own.  ``classify_session`` never uses an answer of such a session.
        over = over or entry is ending
        if over or entry.get("type") != "user":
            continue
        if not task_seen:
            # ``read_session`` has compared this line with the brief.
            task_seen = True
            continue
        content = _content(entry)
        if isinstance(content, str):
            content = [{"type": "text", "text": content}]
        if not content or not all(
            block.get("tool_use_id") in known
            if block.get("type") == "tool_result"
            else block.get("type") == "text"
            and block.get("text", "").strip() in _HARNESS_TEXTS
            for block in content
        ):
            raise IsolationError(f"{session.name}: a second instruction")


def check_session(session: Session, settings: SubagentSettings) -> None:
    """Stop the run unless the pinned model used only its own two files."""
    _check_model(session, settings)
    _check_isolation(session)


def _last_write(session: Session) -> tuple[int, object] | None:
    writes = [
        (position, call["input"].get("content"))
        for position, call in session.calls
        if call["name"] == "Write"
    ]
    return writes[-1] if writes else None


def message_delivered(session: Session, message: str) -> bool:
    """Whether the whole message was shown before the answer was written.

    The Read tool shows ``number<TAB>text`` lines and pages a long file, so the
    message is rebuilt from the results.  Three display effects are harmless
    and allowed for: the tool drops a byte order mark at the start of the file
    and the carriage return before a line feed, and a page that ends at the
    last text line leaves out the empty line after the final line feed.  Lines
    without a number are notices of the tool, never message text.
    """
    write = _last_write(session)
    end = len(session.entries) if write is None else write[0]
    reads = {
        call["id"]
        for _, call in session.calls
        if call["name"] == "Read"
        and _same_file(call["input"].get("file_path"), session.message_path)
    }
    shown: set[tuple[int, str]] = set()
    for entry in session.entries[:end]:
        if entry.get("type") != "user":
            continue
        for block in _blocks(entry):
            if block.get("tool_use_id") in reads and not block.get("is_error"):
                for line in _text(block.get("content")).split("\n"):
                    number, tab, text = line.partition("\t")
                    if tab and re.fullmatch(r"[0-9]{1,9}", number):
                        shown.add((int(number), text))
    lines = message.removeprefix("\ufeff").replace("\r\n", "\n").split("\n")
    expected = set(enumerate(lines, 1))
    optional = {(len(lines), "")} if len(lines) > 1 else set()
    return expected - optional <= shown <= expected


# --- Collection -----------------------------------------------------------


def _times(session: Session) -> list[datetime]:
    return [
        datetime.fromisoformat(entry["timestamp"])
        for entry in session.entries
        if isinstance(entry.get("timestamp"), str)
    ]


def _seconds(session: Session) -> float | None:
    times = _times(session)
    return (max(times) - min(times)).total_seconds() if times else None


def _tokens(session: Session) -> dict[str, int | None]:
    # One reply is spread over several lines that repeat its usage.
    usage = {
        entry["message"].get("id"): entry["message"].get("usage") or {}
        for entry in session.model_entries
    }
    if not any(usage.values()):
        return {"input_tokens": None, "output_tokens": None}
    fields = {
        "input_tokens": (
            "input_tokens",
            "cache_creation_input_tokens",
            "cache_read_input_tokens",
        ),
        "output_tokens": ("output_tokens",),
    }
    return {
        name: sum(part.get(key) or 0 for part in usage.values() for key in keys)
        for name, keys in fields.items()
    }


def _answer_failure(session: Session, answer: bytes | None) -> str | None:
    if not session.handed_back:
        return "interrupted_before_result"
    if answer is None:
        return "no_answer_file"
    if not answer.strip():
        return "empty_answer_file"
    write = _last_write(session)
    content = write[1] if write else None
    # This ties the file to the lines that name the model.
    if (
        not isinstance(content, str)
        or content.encode("utf-8", "surrogatepass") != answer
    ):
        return "answer_differs_from_last_write"
    return None


def _session_result(
    session: Session, failure: str | None, settings: SubagentSettings
) -> dict:
    """The channel facts of one session, as a failed result."""
    replies = session.model_entries
    ending = session.ending
    last = ending or (replies[-1] if replies else {})
    message = last.get("message") or {}
    stop_reason = message.get("stop_reason")
    details = message.get("stop_details") or {}
    return {
        **_failed(failure),
        # Every reply was compared with the pin; an error line names no model.
        "reported_model": settings.model if replies else None,
        "stop_reason": stop_reason,
        "refusal_category": (
            details.get("category") if stop_reason == "refusal" else None
        ),
        "api_request_id": last.get("requestId"),
        "transport_retries": None,
        **_tokens(session),
        "seconds": _seconds(session),
        "session": session.name,
        "session_sha256": hashlib.sha256(session.data).hexdigest(),
        "offered_tools": session.offered_tools,
    }


def classify_session(
    session: Session, message: str, answer: bytes | None, settings: SubagentSettings
) -> dict:
    """Turn one checked session that was an attempt into a channel result."""
    if session.ending is not None:
        reason = session.ending["message"]["stop_reason"]
        return _session_result(session, f"stop_reason_{reason}", settings)
    failure = _answer_failure(session, answer)
    result = _session_result(session, failure, settings)
    if failure is not None:
        return result
    if not message_delivered(session, message):
        return {
            **result,
            "execution_status": "truncated",
            "failure": "message_not_completely_delivered",
        }
    try:
        text = answer.decode("utf-8")
    except UnicodeDecodeError:
        return {**result, "failure": "answer_is_not_utf_8"}
    return {**result, "execution_status": "returned", "response_text": text}


def _sessions_by_folder(
    session_dirs: list[Path], work_dir: Path, known: set[str]
) -> tuple[dict[str, list[Session]], dict[str, Exception], int]:
    """Return the sessions by folder, the unreadable files and the empty ones.

    A session of another task stops here: the wrong directory was given.
    """
    found: dict[str, list[Session]] = defaultdict(list)
    unreadable: dict[str, Exception] = {}
    empty = 0
    for directory in session_dirs:
        if not directory.is_dir():
            raise FileNotFoundError(f"session folder not found: {directory}")
        for path in sorted(directory.glob("agent-*.jsonl")):
            try:
                session = _read_session(path)
            except EmptySessionError:
                empty += 1
                continue
            except DamagedSessionError as error:
                unreadable[path.name] = error
                continue
            folder = Path(session.message_path).parent.name
            if (
                folder not in known
                or not _same_file(
                    session.message_path, str(work_dir / folder / MESSAGE_FILE)
                )
                or not _same_file(
                    session.answer_path, str(work_dir / folder / ANSWER_FILE)
                )
            ):
                raise ValueError(f"{path}: the task names an unknown working folder")
            found[folder].append(session)
    return found, unreadable, empty


def _keep_stopped(directory: Path, folder: str, sessions: list[Session]) -> None:
    """Copy the sessions of a stopped folder, so that no later call can omit them."""
    directory.mkdir(exist_ok=True)
    for session in sessions:
        _copy(directory, folder, session.name).write_bytes(session.data)


def _add_stopped(
    directory: Path, folder: str, sessions: list[Session]
) -> list[Session]:
    """Add the kept sessions that the call did not give; a given one is newer."""
    names = {session.name for session in sessions}
    kept = [
        replace(_read_session(path), name=path.stem.partition(".")[2])
        for path in sorted(directory.glob(f"{folder}.*.jsonl"))
    ]
    return [*sessions, *(session for session in kept if session.name not in names)]


def _finish_attempt(
    config: CheckConfig,
    settings: SubagentSettings,
    requests_dir: Path,
    run_dir: Path,
    attempt: int,
    results: dict[str, dict],
) -> None:
    """Write the responses of one attempt and run the accepted ingest."""
    responses_path = run_dir / f"responses-{attempt}.jsonl"
    write_jsonl(
        responses_path,
        (
            {**record, "execution_channel": CHANNEL}
            for record in response_records(results, settings)
        ),
    )
    keys = (*_LOG_KEYS, "seconds", "session", "offered_tools")
    write_jsonl(
        run_dir / f"channel_log-{attempt}.jsonl",
        (
            {"request_id": request_id, **{key: result[key] for key in keys}}
            for request_id, result in sorted(results.items())
        ),
    )
    # Ingested beside its final place and then renamed, so an interruption
    # cannot leave a folder that looks finished.
    temporary = Path(tempfile.mkdtemp(prefix="unfinished-ingest-", dir=run_dir))
    run_assessment_ingest(
        config.input_path("protocol"),
        requests_dir,
        run_dir / "responses-1.jsonl",
        temporary,
        repo_root=config.repo_root,
        retry_responses_path=responses_path if attempt == 2 else None,
    )
    os.replace(temporary, run_dir / f"ingest-{attempt}")


@dataclass(frozen=True)
class _Folder:
    """What the sessions of one working folder come to."""

    result: dict | None = None
    # The session behind the result comes first.
    sessions: tuple[Session, ...] = ()
    unfinished: int = 0


def _examine_folder(
    folder: str,
    sessions: list[Session],
    stored: dict | None,
    copies: Path,
    settings: SubagentSettings,
    *,
    message: str,
    answer_path: Path,
    ended: bool,
    fail_violations: bool,
) -> _Folder:
    """Check the sessions of one folder and decide its result; store nothing.

    The earliest attempt counts (a labeler can be restarted after a stall), and
    a later one is only kept.  Two finished sessions are two answers for one
    record, which no rule can choose between.
    """
    for session in sessions:
        _check_model(session, settings)
    for session in sessions:
        if session.damage:
            # What the lost line said is unknown, so nothing is proven.
            raise ValueError(session.damage)
    handled = set()
    finished = sum(session.handed_back for session in sessions)
    if stored is not None:
        handled = {s.name for s in sessions if _copy(copies, folder, s.name).exists()}
        if stored["failure"] == VIOLATION:
            handled.add(stored["session"])
        if stored["session"] not in {session.name for session in sessions}:
            finished += read_session(copies / f"{folder}.jsonl").handed_back
    if finished > 1:
        raise ValueError(f"{folder}: two sessions answered for one record")
    violating = []
    for session in sessions:
        if session.name in handled:
            continue
        try:
            _check_isolation(session)
        except IsolationError:
            if not fail_violations:
                raise
            violating.append(session)
    tried = sorted(
        (s for s in sessions if s.is_attempt), key=lambda s: (s.started_at, s.name)
    )
    unfinished = [s for s in tried if not (s.handed_back or s.ending or ended)]
    if unfinished:
        return _Folder(unfinished=len(unfinished))
    kept = [*tried, *(s for s in violating if s not in tried)]
    if stored is not None:
        handled.add(stored["session"])
        return _Folder(sessions=tuple(s for s in kept if s.name not in handled))
    if violating:
        first, result = violating[0], _session_result(violating[0], VIOLATION, settings)
    elif tried:
        first = tried[0]
        answer = answer_path.read_bytes() if answer_path.is_file() else None
        result = classify_session(first, message, answer, settings)
    else:
        kept = [session for session in sessions if ended and session.other_error]
        if len(kept) < _MOST_OTHER_ERRORS:
            if answer_path.exists():
                raise ValueError(f"{folder}: an answer without a session record")
            return _Folder()
        first = kept[0]
        result = _session_result(first, "error_without_reply", settings)
    return _Folder(result, (first, *(s for s in kept if s is not first)))


def _copy(copies: Path, folder: str, session: str) -> Path:
    """The copy of a session that did not give the result of its folder."""
    return copies / f"{folder}.{session}.jsonl"


def collect_answers(
    config: CheckConfig,
    requests_dir: Path,
    run_dir: Path,
    work_dir: Path,
    session_dirs: list[Path],
    *,
    ended: bool,
    fail_violations: bool = False,
) -> dict:
    """Store the answer of every clean new session; return counts only.

    ``ended`` says that no subagent is running, so a session without its final
    call has died.  Without it such a session is left alone.

    A session of another model, a broken isolation or two answers for one
    record stop the run.  The clean sessions are stored first, so that a stop
    loses nothing, and the error names the working folders.  Only with
    ``fail_violations``, which needs the owner's decision, a broken isolation
    becomes a failed attempt instead.  Its answer is never used.  The sessions
    of a stopped folder are kept, so that the stop lasts until its record has a
    result, whatever ``session_dirs`` a later call names.
    """
    settings = load_subagent_settings(config.input_path("protocol"))
    _, _, requests = _read_package(requests_dir)
    _check_run(run_dir, requests_dir)
    work_dir = work_dir.resolve()
    attempts = _attempts(run_dir)
    attempt = max(attempts)
    journals = {n: Journal(run_dir / f"journal-{n}.jsonl") for n in attempts}
    owner = {folder: n for n, part in attempts.items() for folder in part}
    found, problems, empty = _sessions_by_folder(session_dirs, work_dir, set(owner))
    stopped: list[str] = []
    collected = unfinished = 0
    for folder, number in sorted(owner.items()):
        request_id = attempts[number][folder]
        stored = journals[number].results.get(request_id)
        kept = run_dir / f"stopped-{number}"
        if stored is None:
            sessions = _add_stopped(kept, folder, found.get(folder, []))
        elif folder in found:
            sessions = found[folder]
        else:
            continue
        copies = run_dir / f"sessions-{number}"
        try:
            outcome = _examine_folder(
                folder,
                sessions,
                stored,
                copies,
                settings,
                message=requests[request_id]["message"],
                answer_path=work_dir / folder / ANSWER_FILE,
                ended=ended,
                fail_violations=fail_violations,
            )
        except (
            ModelMismatchError,
            ChannelSetupError,
            IsolationError,
            ValueError,
        ) as error:
            problems[folder] = error
            # Without any session, its record may only be missing from this call.
            if sessions and stored is None:
                _keep_stopped(kept, folder, sessions)
                stopped.append(folder)
            continue
        unfinished += outcome.unfinished
        others = outcome.sessions
        if others:
            copies.mkdir(exist_ok=True)
        if outcome.result is not None:
            first, *others = others
            (copies / f"{folder}.jsonl").write_bytes(first.data)
            journals[number].finish(request_id, outcome.result)
            collected += 1
        # Written after the result: a copy says that the session was dealt with.
        for session in others:
            _copy(copies, folder, session.name).write_bytes(session.data)
    _report_problems(run_dir / f"stopped-{attempt}.json", stopped, problems)
    folders, results = attempts[attempt], journals[attempt].results
    counts = {
        "attempt": attempt,
        "collected": collected,
        "open": len(folders) - len(results),
        "unfinished": unfinished,
        **({"empty_session_files": empty} if empty else {}),
    }
    if counts["open"]:
        return counts
    ingest = run_dir / f"ingest-{attempt}"
    if not ingest.exists():
        _finish_attempt(config, settings, requests_dir, run_dir, attempt, results)
    records = _ingest_records(ingest)
    status = Counter(record["assessment_status"] for record in records)
    return {
        **counts,
        "complete": status["complete"],
        "retry_pending": sum(r["retry_status"] == "retry_pending" for r in records),
        "unavailable": status["unavailable"],
        "not_run": status["not_run"],
    }


def _report_problems(
    path: Path, stopped: list[str], problems: dict[str, Exception]
) -> None:
    """Record the stopped folders for ``open``, then raise the gravest problem."""
    if stopped or path.exists():
        _write_json_once(path, stopped)
    for kind in (ModelMismatchError, ChannelSetupError, IsolationError, ValueError):
        same = {f: e for f, e in problems.items() if isinstance(e, kind)}
        if same:
            raise kind(
                f"the run stopped at {len(problems)} working folders or files; clean "
                f"sessions are stored. {len(same)} of this kind: "
                + "; ".join(f"{folder} ({same[folder]})" for folder in sorted(same))
            )
