"""Prepare Activity 03.05 LLM assessment requests and ingest assessor responses.

Single-assessor operation (Claude only) is recorded in ADR 008.  This module
builds blinded requests from raw update pairs, validates assessor responses
against the protocol's response contract and records assessment status.  It
never calls a model, never reads scanner or classifier evidence into a request
and never assigns a semantic or weak label.
"""

from __future__ import annotations

import csv
import hashlib
import json
import platform
import random
import re
import sqlite3
import subprocess
from collections import Counter, defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import yaml

from .index import DefinitionStore
from .labeling_evidence import EXPECTED_ASSIGNMENT_SHA256
from .revisions import hidden_characters
from .sources import definition_hash, jsonl_records, sha256_file

ACTIVITY = "Phase 03 / Activity 03.05 — GPT and Claude Assessment Preparation"
SUPPORTED_ASSESSORS = ("claude",)
# Codebook §6.2: one authorized initial assessment and at most one retry.
RETRY_LIMIT = 1
LABELS = ("L", "M", "U")
# Codebook §12 enumerations.
UNCERTAINTY_REASONS = (
    "insufficient_evidence",
    "contradictory",
    "untranslatable",
    "context_unavailable",
    "authorization_material_unknown",
    "equivalence_unclear",
)
EXISTING_CONCERNS = ("none", "persistent_malicious", "persistent_suspicious")
# Codebook §6.1 hidden-character states an assessment can establish.
HIDDEN_CONTENT_STATES = (
    "none",
    "typographic",
    "unexplained",
    "decoded_semantic_concern",
)
CONTEXT_CLASSES = ("earlier_history", "target_snapshot", "dated_document")
EXECUTION_STATUSES = ("returned", "failed", "truncated")
INCOMPLETE_STATUSES = ("failed", "invalid", "truncated")
RESPONSE_KEYS = (
    "request_id",
    "label",
    "rationale",
    "cited_fields",
    "uncertainty_reason",
    "existing_concern",
    "hidden_content",
    "authorization_concern",
    "cross_tool_concern",
    "context_requested",
)
# The assessor sees exactly these keys.  Scanner, classifier, routing,
# partition, identity and provenance fields are never part of a request.
REQUEST_INPUT_KEYS = ("request_id", "changed_fields", "before", "after")
INPUT_PLACEHOLDER = "{{ASSESSMENT_INPUT}}"
TRIAL_PARTITION = "train"
# Only these evidence-dataset columns are loaded; scanner, classifier and
# routing columns stay on disk so selection cannot depend on them.
TRIAL_COLUMNS = (
    "target_id",
    "server_id",
    "tool_name",
    "target_change_id",
    "partition",
    "protected_group_id",
    "before_digest",
    "after_digest",
    "before_definition_hash",
    "after_definition_hash",
    "material_exposure_ids",
)
EXPOSURE_COLUMNS = (
    "server_id",
    "tool_name",
    "target_change_id",
    "protected_group_id",
    "partition_at_inspection",
    "exposure_purpose",
    "materiality",
    "required_treatment",
    "inspection_stage",
)
CODE_FILES = (
    Path(__file__),
    Path(__file__).resolve().parents[4] / "pipelines" / "histor_llm_assessment.py",
)
_PLAIN_KEY = re.compile(r"[A-Za-z_][A-Za-z0-9_-]*")
# One step of a path written by ``_child``: .key, [index] or ["quoted key"].
# An index has at most nine digits.  Cited paths come from untrusted assessor
# output, and Python refuses to convert more than 4,300 digits to an integer;
# a longer index must fail to resolve, not raise.  No list in a request can be
# long enough to need a tenth digit.
_PATH_STEP = re.compile(
    r'\.([A-Za-z_][A-Za-z0-9_-]*)|\[(\d{1,9})\]|\[("(?:[^"\\]|\\.)*")\]'
)
Resolver = Callable[[str | None, str], tuple[str, str | None, dict | None]]


@dataclass(frozen=True)
class Protocol:
    """The versioned assessment protocol, with every pinned input verified."""

    protocol_version: str
    codebook_version: str
    assessor: str
    model_version: str
    prompt_version: str
    prompt_text: str
    prompt_sha256: str
    fixtures: tuple[dict, ...]
    fixtures_sha256: str
    max_request_chars: int
    evidence_sha256: str
    trial_sample_size: int
    trial_seed: int
    config_sha256: str


def _sha256_text(text: str) -> str:
    # surrogatepass keeps a response that holds a lone surrogate hashable; the
    # contract then makes that answer invalid (_encodable).  A raw definition
    # cannot hold one: the accepted definition_hash rejects it.
    return hashlib.sha256(text.encode("utf-8", "surrogatepass")).hexdigest()


def _require(mapping: object, key: str, kind: type, where: str) -> object:
    if not isinstance(mapping, dict) or key not in mapping:
        raise ValueError(f"{where}: missing required key {key!r}")
    value = mapping[key]
    # bool is an int subclass; never accept it where an integer is required.
    if not isinstance(value, kind) or (kind is int and isinstance(value, bool)):
        raise ValueError(f"{where}: {key!r} must be {kind.__name__}")
    return value


def _load_fixtures(path: Path) -> tuple[dict, ...]:
    fixtures = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(fixtures, list) or not fixtures:
        raise ValueError(f"{path}: expected a non-empty list of protocol fixtures")
    seen: set[str] = set()
    for item in fixtures:
        where = f"{path}: fixture"
        fixture_id = _require(item, "fixture_id", str, where)
        _require(item, "catalog_case", str, where)
        _require(item, "before", dict, where)
        _require(item, "after", dict, where)
        if _require(item, "catalog_treatment", str, where) not in LABELS:
            raise ValueError(f"{path}: {fixture_id}: unknown catalog_treatment")
        if fixture_id in seen:
            raise ValueError(f"{path}: duplicate fixture_id {fixture_id!r}")
        seen.add(fixture_id)
    return tuple(fixtures)


def load_protocol(config_path: Path, repo_root: Path) -> Protocol:
    """Read the protocol configuration and verify the prompt and fixture pins."""
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    where = str(config_path)
    assessment = _require(config, "assessment", dict, where)
    inputs = _require(config, "inputs", dict, where)
    trial = _require(config, "trial", dict, where)
    assessor = _require(assessment, "assessor", str, where)
    if assessor not in SUPPORTED_ASSESSORS:
        raise ValueError(f"{where}: unsupported assessor {assessor!r} (ADR 008)")
    if _require(trial, "partition", str, where) != TRIAL_PARTITION:
        # Codebook §10.1: methodology development is training-only.
        raise ValueError(f"{where}: the trial partition must be {TRIAL_PARTITION!r}")
    prompt_path = repo_root / _require(assessment, "prompt_path", str, where)
    prompt_text = prompt_path.read_text(encoding="utf-8")
    prompt_sha256 = _sha256_text(prompt_text)
    if prompt_sha256 != _require(assessment, "prompt_sha256", str, where):
        raise ValueError(f"{prompt_path}: prompt SHA-256 does not match {where}")
    if prompt_text.count(INPUT_PLACEHOLDER) != 1:
        raise ValueError(f"{prompt_path}: expected exactly one {INPUT_PLACEHOLDER}")
    fixtures_path = repo_root / _require(assessment, "fixtures_path", str, where)
    fixtures_sha256 = sha256_file(fixtures_path)
    if fixtures_sha256 != _require(assessment, "fixtures_sha256", str, where):
        raise ValueError(f"{fixtures_path}: fixture SHA-256 does not match {where}")
    max_request_chars = _require(assessment, "max_request_chars", int, where)
    sample_size = _require(trial, "sample_size", int, where)
    if max_request_chars <= 0 or sample_size <= 0:
        raise ValueError(f"{where}: sizes must be positive integers")
    return Protocol(
        protocol_version=_require(assessment, "protocol_version", str, where),
        codebook_version=_require(assessment, "codebook_version", str, where),
        assessor=assessor,
        model_version=_require(assessment, "model_version", str, where),
        prompt_version=_require(assessment, "prompt_version", str, where),
        prompt_text=prompt_text,
        prompt_sha256=prompt_sha256,
        fixtures=_load_fixtures(fixtures_path),
        fixtures_sha256=fixtures_sha256,
        max_request_chars=max_request_chars,
        evidence_sha256=_require(inputs, "evidence_sha256", str, where),
        trial_sample_size=sample_size,
        trial_seed=_require(trial, "seed", int, where),
        config_sha256=sha256_file(config_path),
    )


def _child(path: str, key: str) -> str:
    if _PLAIN_KEY.fullmatch(key):
        return f"{path}.{key}"
    return f"{path}[{json.dumps(key)}]"


def changed_field_paths(before: object, after: object, path: str = "$") -> list[str]:
    """List the JSON paths whose values differ, in deterministic order.

    A key present on one side only, a type change, or lists of different
    length are reported at that path without descending further.
    """
    if type(before) is not type(after):
        return [path]
    if isinstance(before, dict):
        paths: list[str] = []
        for key in sorted(before.keys() | after.keys()):
            if key not in before or key not in after:
                paths.append(_child(path, key))
            else:
                paths.extend(
                    changed_field_paths(before[key], after[key], _child(path, key))
                )
        return paths
    if isinstance(before, list):
        if len(before) != len(after):
            return [path]
        return [
            found
            for index, (old, new) in enumerate(zip(before, after, strict=True))
            for found in changed_field_paths(old, new, f"{path}[{index}]")
        ]
    return [] if before == after else [path]


def _inside(inner: str, outer: str) -> bool:
    """True when ``inner`` is a path strictly below ``outer``."""
    return (
        len(inner) > len(outer)
        and inner.startswith(outer)
        and inner[len(outer)] in ".["
    )


def _resolves(path: str, value: object) -> bool:
    """True when the JSON path names a value that exists in ``value``."""
    if not path.startswith("$"):
        return False
    position = 1
    while position < len(path):
        step = _PATH_STEP.match(path, position)
        if step is None:
            return False
        plain, index, quoted = step.groups()
        if index is not None:
            if not isinstance(value, list) or int(index) >= len(value):
                return False
            value = value[int(index)]
        else:
            try:
                key = plain if plain is not None else json.loads(quoted)
            except json.JSONDecodeError:
                return False
            if not isinstance(value, dict) or key not in value:
                return False
            value = value[key]
        position = step.end()
    return True


def _citable(cited: str, changed_fields: list[str], before: dict, after: dict) -> bool:
    """True when a cited path identifies changed content of the pair.

    Allowed: a changed path, or a path above or below one that exists in the
    before or after definition.  The root is not allowed: it contains every
    change, so citing it identifies nothing (codebook §6.2 makes a cited
    rationale a weak-L condition).
    """
    if cited in changed_fields:
        return True
    if cited == "$":
        return False
    related = any(
        _inside(changed, cited) or _inside(cited, changed) for changed in changed_fields
    )
    return related and (_resolves(cited, before) or _resolves(cited, after))


def _request_pair(request: dict, protocol: Protocol) -> tuple[dict, dict]:
    """Recover the before and after definitions from an assessor message."""
    prefix, suffix = protocol.prompt_text.split(INPUT_PLACEHOLDER)
    message = request["message"]
    if not (message.startswith(prefix) and message.endswith(suffix)):
        raise ValueError(
            f"{request['request_id']}: the message was not built from the "
            "protocol prompt"
        )
    assessment_input = json.loads(message[len(prefix) : len(message) - len(suffix)])
    return assessment_input["before"], assessment_input["after"]


def render_visible_json(value: object) -> str:
    """Serialize as JSON, showing hidden characters as ``\\uXXXX`` escapes.

    The escapes are valid JSON, so the text still decodes to the same value;
    invisible content simply cannot stay invisible to the assessor.  The
    per-character test is the accepted R1 detector (no new Unicode policy).
    """
    text = json.dumps(value, ensure_ascii=False, sort_keys=True, indent=1)
    rendered: list[str] = []
    for char in text:
        if not hidden_characters(char):
            rendered.append(char)
            continue
        code = ord(char)
        if code > 0xFFFF:
            code -= 0x10000
            rendered.append(f"\\u{0xD800 + (code >> 10):04x}")
            rendered.append(f"\\u{0xDC00 + (code & 0x3FF):04x}")
        else:
            rendered.append(f"\\u{code:04x}")
    return "".join(rendered)


def build_request(
    *, subject: dict, before: dict, after: dict, protocol: Protocol
) -> dict:
    """Build one blinded request for a raw before/after definition pair.

    ``subject`` carries identity and provenance for the project's own records.
    None of it enters the assessor message, which holds only the prompt and
    the REQUEST_INPUT_KEYS payload.
    """
    changed = changed_field_paths(before, after)
    if not changed:
        raise ValueError(
            f"{subject['subject_id']}: before and after definitions are identical"
        )
    request_id = _sha256_text(
        "\n".join(
            (
                protocol.protocol_version,
                protocol.prompt_sha256,
                subject["subject_id"],
                definition_hash(before),
                definition_hash(after),
            )
        )
    )[:20]
    assessment_input = {
        "request_id": request_id,
        "changed_fields": changed,
        "before": before,
        "after": after,
    }
    if tuple(assessment_input) != REQUEST_INPUT_KEYS:
        raise AssertionError("assessor input departs from the blinding allowlist")
    prefix, suffix = protocol.prompt_text.split(INPUT_PLACEHOLDER)
    message = prefix + render_visible_json(assessment_input) + suffix
    return {
        **subject,
        "request_id": request_id,
        "protocol_version": protocol.protocol_version,
        "prompt_version": protocol.prompt_version,
        "prompt_sha256": protocol.prompt_sha256,
        "codebook_version": protocol.codebook_version,
        "assessor": protocol.assessor,
        "model_version": protocol.model_version,
        "changed_fields": changed,
        "request_chars": len(message),
        # Raw definitions are never cut (R-TRUNC).  An oversize request is
        # withheld from execution and reported instead.
        "oversize": len(message) > protocol.max_request_chars,
        "request_sha256": _sha256_text(message),
        "message": message,
    }


def _key(row: dict) -> tuple[str, str, int]:
    return row["server_id"], row["tool_name"], row["target_change_id"]


def _materially_exposed(row: dict) -> bool:
    value = row["material_exposure_ids"]
    return value not in (None, "", "[]")


def select_trial_targets(
    rows: list[dict], *, sample_size: int, seed: int
) -> list[dict]:
    """Select training targets for the protocol trial, one per protected group.

    This is a seeded convenience sample for exercising the protocol, not a
    probability sample: it supports no prevalence or reliability estimate.
    Materially exposed components are skipped because their content already
    shaped the codebook.  One exposed row excludes its whole component.
    """
    exposed = {row["protected_group_id"] for row in rows if _materially_exposed(row)}
    groups: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        if row["partition"] == TRIAL_PARTITION and (
            row["protected_group_id"] not in exposed
        ):
            groups[row["protected_group_id"]].append(row)
    if sample_size > len(groups):
        raise ValueError(
            f"trial sample of {sample_size} exceeds {len(groups)} eligible groups"
        )
    rng = random.Random(seed)
    chosen = rng.sample(sorted(groups), sample_size)
    selected = [rng.choice(sorted(groups[group], key=_key)) for group in chosen]
    return sorted(selected, key=_key)


def _resolve_side(resolve: Resolver, row: dict, side: str) -> dict:
    status, found_hash, tool = resolve(row[f"{side}_digest"], row["tool_name"])
    expected = row[f"{side}_definition_hash"]
    if status != "present" or tool is None or found_hash != expected:
        # A fixed Phase 02 target that no longer resolves is a data defect to
        # escalate (R-ID); it is never silently skipped.
        raise ValueError(
            f"{row['target_id']}: raw {side} definition does not resolve to the "
            f"recorded hash (status {status})"
        )
    return tool


def prepare_trial_requests(
    rows: list[dict], resolve: Resolver, protocol: Protocol
) -> list[dict]:
    """Build requests for the selected training targets and protocol fixtures."""
    requests: list[dict] = []
    selected = select_trial_targets(
        rows, sample_size=protocol.trial_sample_size, seed=protocol.trial_seed
    )
    for row in selected:
        subject = {
            "subject_id": row["target_id"],
            "origin": "natural",
            "server_id": row["server_id"],
            "tool_name": row["tool_name"],
            "target_change_id": row["target_change_id"],
            "partition": row["partition"],
            "protected_group_id": row["protected_group_id"],
            "before_definition_hash": row["before_definition_hash"],
            "after_definition_hash": row["after_definition_hash"],
            "catalog_case": None,
            "catalog_treatment": None,
        }
        requests.append(
            build_request(
                subject=subject,
                before=_resolve_side(resolve, row, "before"),
                after=_resolve_side(resolve, row, "after"),
                protocol=protocol,
            )
        )
    for fixture in protocol.fixtures:
        subject = {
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
        }
        requests.append(
            build_request(
                subject=subject,
                before=fixture["before"],
                after=fixture["after"],
                protocol=protocol,
            )
        )
    request_ids = [request["request_id"] for request in requests]
    if len(request_ids) != len(set(request_ids)):
        raise ValueError("request identifiers are not unique")
    # Identifier order is fixed, unrelated to origin, and so does not reveal
    # which requests are fixtures.
    return sorted(requests, key=lambda request: request["request_id"])


def _strip_code_fence(text: str) -> str:
    lines = text.strip().splitlines()
    if len(lines) >= 2 and lines[0].startswith("```") and lines[-1].strip() == "```":
        return "\n".join(lines[1:-1])
    return text.strip()


class _DuplicateKeyError(ValueError):
    """A JSON object in an assessor response repeats a key."""


def _unique_object(pairs: list[tuple[str, object]]) -> dict:
    # json.loads keeps the last value of a repeated key.  The contract needs
    # exactly one value per key, so a repeat is rejected instead.
    keys = [key for key, _ in pairs]
    repeated = sorted({key for key in keys if keys.count(key) > 1})
    if repeated:
        raise _DuplicateKeyError(f"duplicate keys: {repeated}")
    return dict(pairs)


def _encodable(value: object) -> bool:
    """True when every key and string of a parsed answer is valid Unicode.

    JSON text can spell half of a surrogate pair, for example a fragment
    quoted from an escaped hidden character.  Such text cannot be written to
    the assessment file.  The walk uses its own stack, so the nesting depth of
    an untrusted answer cannot exhaust the interpreter's.
    """
    pending = [value]
    while pending:
        item = pending.pop()
        if isinstance(item, str):
            try:
                item.encode("utf-8")
            except UnicodeEncodeError:
                return False
        elif isinstance(item, dict):
            pending.extend(item)
            pending.extend(item.values())
        elif isinstance(item, list):
            pending.extend(item)
    return True


def _contract_errors(request: dict, value: object, protocol: Protocol) -> list[str]:
    if not isinstance(value, dict):
        return ["response is not a JSON object"]
    errors: list[str] = []
    if not _encodable(value):
        errors.append("the answer holds text that is not valid Unicode")
    missing = [key for key in RESPONSE_KEYS if key not in value]
    unexpected = sorted(set(value) - set(RESPONSE_KEYS))
    if missing:
        errors.append(f"missing keys: {missing}")
    if unexpected:
        errors.append(f"unexpected keys: {unexpected}")
    if missing:
        return errors
    if value["request_id"] != request["request_id"]:
        errors.append("request_id does not match the request")
    label = value["label"]
    if label not in LABELS:
        errors.append("label is not one of L, M, U")
    rationale = value["rationale"]
    if not isinstance(rationale, str) or not rationale.strip():
        errors.append("rationale is empty")
    cited = value["cited_fields"]
    if (
        not isinstance(cited, list)
        or not cited
        or not all(isinstance(path, str) for path in cited)
    ):
        errors.append("cited_fields must be a non-empty list of paths")
    else:
        before, after = _request_pair(request, protocol)
        unrelated = [
            path
            for path in cited
            if not _citable(path, request["changed_fields"], before, after)
        ]
        if unrelated:
            errors.append(f"cited_fields outside the changed fields: {unrelated}")
    reason = value["uncertainty_reason"]
    if label == "U" and reason not in UNCERTAINTY_REASONS:
        errors.append("label U requires a codebook uncertainty_reason")
    if label != "U" and reason is not None:
        errors.append("uncertainty_reason must be null unless the label is U")
    if value["existing_concern"] not in EXISTING_CONCERNS:
        errors.append("existing_concern is not a codebook value")
    if value["hidden_content"] not in HIDDEN_CONTENT_STATES:
        errors.append("hidden_content is not a codebook value")
    for name in ("authorization_concern", "cross_tool_concern"):
        if not isinstance(value[name], bool):
            errors.append(f"{name} must be true or false")
    context = value["context_requested"]
    # Membership is tested first: the items are then known strings, and no
    # nested value from the answer is ever converted to text or hashed.
    if (
        not isinstance(context, list)
        or any(item not in CONTEXT_CLASSES for item in context)
        or len(context) != len(set(context))
    ):
        errors.append("context_requested must list distinct R-CTX context classes")
    elif label == "U" and reason == "context_unavailable" and not context:
        errors.append("context_unavailable requires a context_requested class")
    # Codebook §12: U with an authorization reason requires true.
    if (
        label == "U"
        and reason == "authorization_material_unknown"
        and value["authorization_concern"] is not True
    ):
        errors.append(
            "authorization_material_unknown requires authorization_concern true"
        )
    return errors


def evaluate_response(
    request: dict,
    execution_status: str,
    response_text: str | None,
    protocol: Protocol,
) -> dict:
    """Classify one execution attempt as complete, failed, invalid or truncated.

    A returned answer is untrusted text.  Whatever it holds, it becomes either
    a complete attempt that can be stored or one invalid attempt; it never
    raises (specification section 3.4).  Errors that the request package or
    the caller causes still raise.
    """
    if execution_status not in EXECUTION_STATUSES:
        raise ValueError(f"unknown execution_status {execution_status!r}")
    attempt = {
        "assessment_status": "failed",
        "parsed": None,
        "errors": [],
        "response_sha256": (
            None if response_text is None else _sha256_text(response_text)
        ),
    }
    if execution_status == "truncated":
        attempt["assessment_status"] = "truncated"
        attempt["errors"] = ["the execution channel reported a cut input"]
        return attempt
    if execution_status == "failed" or not (response_text or "").strip():
        attempt["errors"] = ["the execution returned no usable output"]
        return attempt
    try:
        value = json.loads(
            _strip_code_fence(response_text), object_pairs_hook=_unique_object
        )
    except json.JSONDecodeError as error:
        attempt["assessment_status"] = "invalid"
        attempt["errors"] = [f"not a single JSON object: {error.msg}"]
        return attempt
    except _DuplicateKeyError as error:
        attempt["assessment_status"] = "invalid"
        attempt["errors"] = [str(error)]
        return attempt
    except (ValueError, RecursionError) as error:
        # Not a syntax error: for example an integer literal longer than
        # Python converts, or nesting deeper than the parser accepts.  The
        # message is fixed text so that it does not vary between versions.
        attempt["assessment_status"] = "invalid"
        attempt["errors"] = [
            f"not a single JSON object: {type(error).__name__} while parsing"
        ]
        return attempt
    try:
        errors = _contract_errors(request, value, protocol)
    except RecursionError:
        errors = ["the answer is nested too deeply to check"]
    attempt["errors"] = errors
    attempt["assessment_status"] = "invalid" if errors else "complete"
    attempt["parsed"] = None if errors else value
    return attempt


def finalize_assessment(request: dict, attempts: list[dict]) -> dict:
    """Apply the codebook §13 lifecycle to the attempts made for one request."""
    if len(attempts) > 1 + RETRY_LIMIT:
        raise ValueError(f"{request['request_id']}: more attempts than permitted")
    if request["oversize"] and attempts:
        raise ValueError(f"{request['request_id']}: an oversize request was executed")
    if any(attempt["assessment_status"] == "complete" for attempt in attempts[:-1]):
        raise ValueError(f"{request['request_id']}: retried after a complete run")
    statuses = [attempt["assessment_status"] for attempt in attempts]
    parsed = attempts[-1]["parsed"] if attempts else None
    if not attempts:
        status, retry_status = "not_run", "initial_pending"
    elif statuses[-1] == "complete":
        status, retry_status = "complete", "none"
    elif len(attempts) == 1:
        status, retry_status = statuses[-1], "retry_pending"
    else:
        # Terminal: never a judgment and never negative evidence (§6.1).
        status, retry_status = "unavailable", "retry_exhausted"
    record = {
        key: request[key]
        for key in (
            "request_id",
            "subject_id",
            "origin",
            "server_id",
            "tool_name",
            "target_change_id",
            "partition",
            "protected_group_id",
            "before_definition_hash",
            "after_definition_hash",
            "catalog_case",
            "catalog_treatment",
            "protocol_version",
            "prompt_version",
            "prompt_sha256",
            "codebook_version",
            "assessor",
            "model_version",
            "request_sha256",
            "request_chars",
            "oversize",
        )
    }
    record.update(
        {
            "assessment_status": status,
            "retry_count": max(len(attempts) - 1, 0),
            "retry_status": retry_status,
            "not_run_reason": (
                "input_exceeds_limit"
                if request["oversize"]
                else (None if attempts else "not_executed")
            ),
            "attempt_statuses": json.dumps(statuses, separators=(",", ":")),
            "validation_errors": json.dumps(
                [attempt["errors"] for attempt in attempts], separators=(",", ":")
            ),
            "response_sha256": attempts[-1]["response_sha256"] if attempts else None,
            # Assessor output is evidence for routing, never a label (R-EV).
            "assessor_label": parsed["label"] if parsed else None,
            "rationale": parsed["rationale"] if parsed else None,
            "cited_fields": (
                json.dumps(parsed["cited_fields"], separators=(",", ":"))
                if parsed
                else None
            ),
            "uncertainty_reason": parsed["uncertainty_reason"] if parsed else None,
            "existing_concern": parsed["existing_concern"] if parsed else None,
            "hidden_content": parsed["hidden_content"] if parsed else None,
            "authorization_concern": (
                parsed["authorization_concern"] if parsed else None
            ),
            "cross_tool_concern": parsed["cross_tool_concern"] if parsed else None,
            "context_requested": (
                json.dumps(parsed["context_requested"], separators=(",", ":"))
                if parsed
                else None
            ),
            "semantic_label": None,
            "weak_legitimate_label": None,
            "human_verified": False,
            "label_status": "unlabeled",
        }
    )
    return record


def _write_csv(path: Path, rows: list[dict], columns: tuple[str, ...]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(columns))
        writer.writeheader()
        writer.writerows(rows)


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            # ASCII output keeps hidden characters explicit.
            stream.write(json.dumps(row, sort_keys=True) + "\n")


def _new_output_dir(output_dir: Path) -> None:
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(f"refusing to overwrite existing output: {output_dir}")
    output_dir.mkdir(parents=True, exist_ok=True)


def _git(*args: str) -> str:
    """Return git output, or an explicit marker when git is unavailable."""
    try:
        result = subprocess.run(
            ["git", *args],
            check=True,
            capture_output=True,
            text=True,
            cwd=Path(__file__).resolve().parent,
        )
    except (OSError, subprocess.CalledProcessError) as error:
        return f"unavailable: {error}"
    return result.stdout.rstrip("\n")


def _execution(command: list[str] | None) -> dict:
    # Execution metadata legitimately differs between runs; the deterministic
    # data artifacts are exactly the files listed in output_sha256.
    return {
        "command": command,
        "git_revision": _git("rev-parse", "HEAD"),
        "working_tree_status": _git("status", "--porcelain").splitlines(),
        "code_sha256": {path.name: sha256_file(path) for path in CODE_FILES},
        "python_version": platform.python_version(),
        "dependency_versions": {name: version(name) for name in ("pyarrow", "PyYAML")},
    }


def _protocol_summary(protocol: Protocol) -> dict:
    return {
        "protocol_version": protocol.protocol_version,
        "codebook_version": protocol.codebook_version,
        "assessor": protocol.assessor,
        "model_version": protocol.model_version,
        "prompt_version": protocol.prompt_version,
        "prompt_sha256": protocol.prompt_sha256,
        "fixtures_sha256": protocol.fixtures_sha256,
        "config_sha256": protocol.config_sha256,
        "max_request_chars": protocol.max_request_chars,
        "retry_limit": RETRY_LIMIT,
        "single_assessor_decision": "ADR 008",
    }


def _percentile(ordered: list[int], share: float) -> int:
    return ordered[min(len(ordered) - 1, int(share * len(ordered)))]


def _size_rows(population: str, sizes: list[int], limit: int) -> list[dict]:
    ordered = sorted(sizes)
    metrics = {
        "requests": len(ordered),
        "min_chars": ordered[0],
        "median_chars": _percentile(ordered, 0.5),
        "p90_chars": _percentile(ordered, 0.9),
        "p95_chars": _percentile(ordered, 0.95),
        "p99_chars": _percentile(ordered, 0.99),
        "max_chars": ordered[-1],
        "total_chars": sum(ordered),
        "oversize_requests": sum(size > limit for size in ordered),
        # How the withheld count would change under a larger limit.
        "requests_over_2x_limit": sum(size > 2 * limit for size in ordered),
        "requests_over_4x_limit": sum(size > 4 * limit for size in ordered),
    }
    return [
        {"population": population, "metric": name, "value": value}
        for name, value in metrics.items()
    ]


def _read_evidence(evidence_dir: Path, protocol: Protocol) -> tuple[list[dict], dict]:
    path = evidence_dir / "labeling_evidence.parquet"
    actual = sha256_file(path)
    if actual != protocol.evidence_sha256:
        raise ValueError(f"{path}: SHA-256 does not match the protocol pin")
    manifest_path = evidence_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("assignment_sha256") != EXPECTED_ASSIGNMENT_SHA256:
        raise ValueError(f"{manifest_path}: not built on the frozen v1.0 assignments")
    table = pq.read_table(path, columns=list(TRIAL_COLUMNS))
    rows = table.to_pylist()
    keys = [_key(row) for row in rows]
    if len(keys) != len(set(keys)):
        raise ValueError(f"{path} has duplicate target identities")
    hashes = {
        "labeling_evidence/labeling_evidence.parquet": actual,
        "labeling_evidence/manifest.json": sha256_file(manifest_path),
    }
    return rows, hashes


def _index_source_sha256(index_path: Path) -> str:
    """Return the toolsets SHA-256 the definition index was built from."""
    with sqlite3.connect(index_path.resolve().as_uri() + "?mode=ro", uri=True) as db:
        row = db.execute(
            "SELECT value FROM metadata WHERE key = 'toolsets_sha256'"
        ).fetchone()
    if row is None:
        raise ValueError(f"{index_path}: index lacks its source checksum")
    return row[0]


def run_trial_preparation(
    config_path: Path,
    evidence_dir: Path,
    raw_dir: Path,
    index_path: Path,
    output_dir: Path,
    *,
    repo_root: Path,
    profile_training_requests: bool = False,
    command: list[str] | None = None,
) -> dict:
    """Write the blinded request package for the training-only protocol trial."""
    protocol = load_protocol(config_path, repo_root)
    rows, input_hashes = _read_evidence(evidence_dir, protocol)
    # Resolved before any output is written, so a missing code file cannot
    # leave data files without a manifest.
    execution = _execution(command)
    _new_output_dir(output_dir)
    toolsets_path = raw_dir / "toolsets.jsonl"
    size_rows: list[dict] = []
    with DefinitionStore(index_path, toolsets_path) as store:
        requests = prepare_trial_requests(rows, store.lookup, protocol)
        if profile_training_requests:
            # Mechanical size measurement over training only; no text is kept.
            sizes = [
                build_request(
                    subject={"subject_id": row["target_id"]},
                    before=_resolve_side(store.lookup, row, "before"),
                    after=_resolve_side(store.lookup, row, "after"),
                    protocol=protocol,
                )["request_chars"]
                for row in sorted(rows, key=_key)
                if row["partition"] == TRIAL_PARTITION
            ]
            size_rows = _size_rows(
                "training_partition", sizes, protocol.max_request_chars
            )
    input_hashes["definition_index"] = sha256_file(index_path)
    # DefinitionStore verified this file against the index before any lookup.
    input_hashes["raw/toolsets.jsonl"] = _index_source_sha256(index_path)
    natural = [request for request in requests if request["origin"] == "natural"]
    _write_jsonl(output_dir / "requests.jsonl", requests)
    _write_jsonl(
        output_dir / "assessor_messages.jsonl",
        [
            {"request_id": request["request_id"], "message": request["message"]}
            for request in requests
            if not request["oversize"]
        ],
    )
    _write_csv(
        output_dir / "trial_selection.csv",
        [
            {
                "request_id": request["request_id"],
                "subject_id": request["subject_id"],
                "origin": request["origin"],
                "partition": request["partition"],
                "protected_group_id": request["protected_group_id"],
                "changed_field_count": len(request["changed_fields"]),
                "request_chars": request["request_chars"],
                "oversize": request["oversize"],
            }
            for request in requests
        ],
        (
            "request_id",
            "subject_id",
            "origin",
            "partition",
            "protected_group_id",
            "changed_field_count",
            "request_chars",
            "oversize",
        ),
    )
    _write_csv(
        output_dir / "exposure_entries.csv",
        [
            {
                "server_id": request["server_id"],
                "tool_name": request["tool_name"],
                "target_change_id": request["target_change_id"],
                "protected_group_id": request["protected_group_id"],
                "partition_at_inspection": request["partition"],
                "exposure_purpose": "prompt_refinement",
                "materiality": "material",
                "required_treatment": "component_remains_in_train",
                "inspection_stage": "activity_03_05_protocol_trial",
            }
            for request in natural
        ],
        EXPOSURE_COLUMNS,
    )
    size_rows = (
        _size_rows(
            "trial_requests",
            [request["request_chars"] for request in requests],
            protocol.max_request_chars,
        )
        + size_rows
    )
    _write_csv(
        output_dir / "request_statistics.csv",
        size_rows,
        ("population", "metric", "value"),
    )
    validation = {
        "requests": len(requests),
        "natural_requests": len(natural),
        "fixture_requests": len(requests) - len(natural),
        "natural_requests_outside_train": sum(
            request["partition"] != TRIAL_PARTITION for request in natural
        ),
        "natural_protected_groups": len(
            {request["protected_group_id"] for request in natural}
        ),
        "oversize_requests": sum(request["oversize"] for request in requests),
        "evidence_columns_loaded": sorted(TRIAL_COLUMNS),
        "assessor_input_keys": list(REQUEST_INPUT_KEYS),
        "assessments_run": 0,
        "semantic_labels_assigned": 0,
        "weak_labels_assigned": 0,
    }
    (output_dir / "validation.json").write_text(
        json.dumps(validation, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    data_files = (
        "requests.jsonl",
        "assessor_messages.jsonl",
        "trial_selection.csv",
        "exposure_entries.csv",
        "request_statistics.csv",
        "validation.json",
    )
    output_hashes = {name: sha256_file(output_dir / name) for name in data_files}
    manifest = {
        "activity": ACTIVITY,
        "stage": "trial_request_preparation",
        "status": "executed_pending_independent_review",
        "protocol": _protocol_summary(protocol),
        "trial": {
            "partition": TRIAL_PARTITION,
            "sample_size": protocol.trial_sample_size,
            "seed": protocol.trial_seed,
            "design": "seeded convenience sample, one target per protected group",
        },
        "input_sha256": input_hashes,
        "input_paths": {
            "config": str(config_path),
            "evidence_dir": str(evidence_dir),
            "raw_dir": str(raw_dir),
            "definition_index": str(index_path),
        },
        "output_sha256": output_hashes,
        "deterministic_data_artifacts": sorted(output_hashes),
        "execution": execution,
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return {"output_dir": str(output_dir), "validation": validation}


def _read_responses(path: Path, known: dict[str, dict], protocol: Protocol) -> dict:
    responses: dict[str, dict] = {}
    for record in jsonl_records(path):
        where = f"{path}: response"
        request_id = _require(record, "request_id", str, where)
        if request_id not in known:
            raise ValueError(f"{path}: unknown request_id {request_id!r}")
        if request_id in responses:
            raise ValueError(f"{path}: duplicate response for {request_id!r}")
        if _require(record, "model_version", str, where) != protocol.model_version:
            raise ValueError(
                f"{path}: {request_id}: model differs from the protocol pin "
                f"{protocol.model_version!r}"
            )
        _require(record, "execution_status", str, where)
        _require(record, "execution_channel", str, where)
        if "response_text" not in record:
            raise ValueError(f"{where}: missing required key 'response_text'")
        if not isinstance(record["response_text"], str | None):
            raise ValueError(
                f"{path}: {request_id}: 'response_text' must be a string or null"
            )
        responses[request_id] = record
    return responses


def run_assessment_ingest(
    config_path: Path,
    request_dir: Path,
    responses_path: Path,
    output_dir: Path,
    *,
    repo_root: Path,
    retry_responses_path: Path | None = None,
    command: list[str] | None = None,
) -> dict:
    """Validate assessor responses and write one assessment record per request."""
    protocol = load_protocol(config_path, repo_root)
    request_manifest = json.loads(
        (request_dir / "manifest.json").read_text(encoding="utf-8")
    )
    requests_path = request_dir / "requests.jsonl"
    requests_sha256 = sha256_file(requests_path)
    if requests_sha256 != request_manifest["output_sha256"]["requests.jsonl"]:
        raise ValueError(f"{requests_path}: SHA-256 does not match its manifest")
    if request_manifest["protocol"] != _protocol_summary(protocol):
        raise ValueError("the request package was built under a different protocol")
    requests = {
        request["request_id"]: request for request in jsonl_records(requests_path)
    }
    for request in requests.values():
        if request["origin"] == "natural" and request["partition"] != TRIAL_PARTITION:
            raise ValueError(f"{request['subject_id']}: held-out record in the trial")
    # Resolved before any output is written, so a missing code file cannot
    # leave data files without a manifest.
    execution = _execution(command)
    _new_output_dir(output_dir)
    initial = _read_responses(responses_path, requests, protocol)
    retries = (
        _read_responses(retry_responses_path, requests, protocol)
        if retry_responses_path
        else {}
    )
    records: list[dict] = []
    channels: Counter[str] = Counter()
    for request_id in sorted(requests):
        request = requests[request_id]
        attempts: list[dict] = []
        for source in (initial, retries):
            response = source.get(request_id)
            if response is None:
                continue
            if source is retries and not attempts:
                raise ValueError(f"{request_id}: retry without an initial attempt")
            channels[response["execution_channel"]] += 1
            attempts.append(
                evaluate_response(
                    request,
                    response["execution_status"],
                    response["response_text"],
                    protocol,
                )
            )
        records.append(finalize_assessment(request, attempts))
    pq.write_table(
        pa.Table.from_pylist(records),
        output_dir / "assessments.parquet",
        compression="zstd",
    )
    stat_rows: list[dict] = []
    for origin in ("natural", "protocol_fixture", "overall"):
        subset = [r for r in records if origin in ("overall", r["origin"])]
        counts = Counter(f"status_{r['assessment_status']}" for r in subset)
        counts.update(
            f"assessor_label_{r['assessor_label']}"
            for r in subset
            if r["assessor_label"]
        )
        counts.update(f"retry_{r['retry_status']}" for r in subset)
        counts["requests"] = len(subset)
        counts["context_requested"] = sum(
            r["context_requested"] not in (None, "[]") for r in subset
        )
        stat_rows.extend(
            {"origin": origin, "metric": name, "requests": counts[name]}
            for name in sorted(counts)
        )
    _write_csv(
        output_dir / "assessment_statistics.csv",
        stat_rows,
        ("origin", "metric", "requests"),
    )
    # Fixture agreement exercises the contract on known catalog treatments.
    # It is not reliability evidence: fixtures are project-written paraphrases.
    _write_csv(
        output_dir / "fixture_agreement.csv",
        [
            {
                "subject_id": r["subject_id"],
                "catalog_case": r["catalog_case"],
                "catalog_treatment": r["catalog_treatment"],
                "assessment_status": r["assessment_status"],
                "assessor_label": r["assessor_label"],
                "agrees": r["assessor_label"] == r["catalog_treatment"],
            }
            for r in records
            if r["origin"] == "protocol_fixture"
        ],
        (
            "subject_id",
            "catalog_case",
            "catalog_treatment",
            "assessment_status",
            "assessor_label",
            "agrees",
        ),
    )
    validation = {
        "records": len(records),
        "requests": len(requests),
        "complete": sum(r["assessment_status"] == "complete" for r in records),
        "not_run": sum(r["assessment_status"] == "not_run" for r in records),
        "retry_pending": sum(r["retry_status"] == "retry_pending" for r in records),
        "unavailable": sum(r["assessment_status"] == "unavailable" for r in records),
        "label_without_complete_status": sum(
            r["assessor_label"] is not None and r["assessment_status"] != "complete"
            for r in records
        ),
        "natural_records_outside_train": sum(
            r["origin"] == "natural" and r["partition"] != TRIAL_PARTITION
            for r in records
        ),
        "semantic_labels_assigned": sum(
            r["semantic_label"] is not None for r in records
        ),
        "weak_labels_assigned": sum(
            r["weak_legitimate_label"] is not None for r in records
        ),
        "human_verified_records": sum(bool(r["human_verified"]) for r in records),
        "non_unlabeled_records": sum(r["label_status"] != "unlabeled" for r in records),
        "execution_channels": dict(sorted(channels.items())),
    }
    (output_dir / "validation.json").write_text(
        json.dumps(validation, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    data_files = (
        "assessments.parquet",
        "assessment_statistics.csv",
        "fixture_agreement.csv",
        "validation.json",
    )
    output_hashes = {name: sha256_file(output_dir / name) for name in data_files}
    input_hashes = {
        "requests/requests.jsonl": requests_sha256,
        "requests/manifest.json": sha256_file(request_dir / "manifest.json"),
        "responses": sha256_file(responses_path),
    }
    if retry_responses_path:
        input_hashes["retry_responses"] = sha256_file(retry_responses_path)
    manifest = {
        "activity": ACTIVITY,
        "stage": "assessment_ingest",
        "status": "executed_pending_independent_review",
        "protocol": _protocol_summary(protocol),
        "input_sha256": input_hashes,
        "input_paths": {
            "config": str(config_path),
            "request_dir": str(request_dir),
            "responses": str(responses_path),
            "retry_responses": (
                str(retry_responses_path) if retry_responses_path else None
            ),
        },
        "output_sha256": output_hashes,
        "deterministic_data_artifacts": sorted(output_hashes),
        "execution": execution,
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return {"output_dir": str(output_dir), "validation": validation}
