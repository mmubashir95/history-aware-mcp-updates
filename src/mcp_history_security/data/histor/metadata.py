"""Source and launch-configuration evidence for observed histories."""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path

from .sources import jsonl_records


def source_group(source_type: str) -> str:
    """R4 grouping: npm and PyPI packages versus remote endpoints.

    HISTOR reads packages once per published version but polls remote
    servers, so a "version" means different things in the two groups.
    """
    if source_type in {"npm", "pypi"}:
        return "package"
    return source_type


def server_metadata(path: Path) -> dict[str, dict]:
    """Read source metadata; publisher is an explicitly marked name-prefix proxy."""
    result = {}
    for record in jsonl_records(path):
        server_id = record["id"]
        if server_id in result:
            raise ValueError(f"{path}: duplicate server id {server_id!r}")
        # This is current endpoint metadata, not proof that the server used
        # the same source type for every historical observation.
        endpoint = record.get("endpoint")
        if isinstance(endpoint, str) and endpoint.startswith("npm:"):
            source_type = "npm"
        elif isinstance(endpoint, str) and endpoint.startswith("pypi:"):
            source_type = "pypi"
        elif isinstance(endpoint, str) and endpoint.startswith(("https://", "http://")):
            source_type = "remote"
        else:
            source_type = "unknown"
        name = record.get("name")
        result[server_id] = {
            "source_type": source_type,
            "server_name": name,
            "publisher_name_prefix": name.split("/", 1)[0]
            if isinstance(name, str) and "/" in name
            else None,
            "repository": record.get("repository"),
            "delisted": record.get("delisted"),
            "package_identity": endpoint if source_type in {"npm", "pypi"} else None,
        }
    return result


def launch_evidence(path: Path) -> dict[tuple[str, str], set[str | None]]:
    """Group launch configurations observed for each server and toolset digest."""
    result: dict[tuple[str, str], set[str | None]] = defaultdict(set)
    for record in jsonl_records(path):
        digest = record.get("toolSetDigest")
        if not digest:
            continue
        raw = record.get("launchJson")
        if raw is None:
            signature = None
        else:
            try:
                value = json.loads(raw)
            except (TypeError, json.JSONDecodeError) as exc:
                raise ValueError(
                    f"{path}: invalid launchJson at observation {record.get('id')}"
                ) from exc
            canonical = json.dumps(
                value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
            )
            signature = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        result[(record["serverId"], digest)].add(signature)
    return dict(result)


def launch_compatibility(before: set[str | None], after: set[str | None]) -> str:
    """Return known compatibility only for unambiguous recorded configurations."""
    # Missing or multiple observed launch settings cannot establish that two
    # package observations were produced by compatible configurations.
    if len(before) != 1 or len(after) != 1 or None in before or None in after:
        return "unknown"
    return "matching" if before == after else "different"


def annotate_launch_evidence(
    history: dict,
    source_type: str,
    evidence: dict[tuple[str, str], set[str | None]],
    documents: dict[str, object],
) -> None:
    """Mark package launch differences and apply the owner-approved rule.

    A transition is excluded (``sandbox_changed_same_version``) only when the
    HISTOR sandbox changed (``observer``/``image``/``imageTag``), the recorded
    package version stayed the same and this tool's definition changed. Then
    the observed change may come from the sandbox rather than the package.
    Every other launch difference is kept and flagged: ``observer_changed``
    for a sandbox difference, ``configuration_changed`` for supplied
    configuration. See docs/decisions/003_window_eligibility.md.
    """
    for event in history["events"]:
        event["launch_flags"] = []
        if source_type not in {"npm", "pypi"}:
            event["launch_compatibility"] = (
                "not_applicable" if source_type == "remote" else "unknown"
            )
            continue
        before = evidence.get((history["server_id"], event["before_digest"]), set())
        after = evidence.get((history["server_id"], event["after_digest"]), set())
        status = launch_compatibility(before, after)
        event["launch_compatibility"] = status
        event["before_launch_signature"] = (
            next(iter(before)) if len(before) == 1 else None
        )
        event["after_launch_signature"] = next(iter(after)) if len(after) == 1 else None
        if status != "different":
            continue
        difference, _ = launch_difference(
            documents[event["before_launch_signature"]],
            documents[event["after_launch_signature"]],
        )
        observer = difference in {
            "observer_runtime_only",
            "observer_runtime_and_configuration",
        }
        if observer:
            event["launch_flags"].append("observer_changed")
        if difference in {"configuration", "observer_runtime_and_configuration"}:
            event["launch_flags"].append("configuration_changed")
        definition_changed = (
            event["before_hash"] is not None
            and event["after_hash"] is not None
            and event["before_hash"] != event["after_hash"]
        )
        if observer and event.get("package_version") == "same" and definition_changed:
            event["issues"].append("sandbox_changed_same_version")


# Top-level launchJson members that describe HISTOR's own sandbox rather than
# how the package was configured (upstream README: "`observer` (the sandbox's
# version), `image`/`imageTag`"). A difference only in these is still a
# different launch; the classification is diagnostic and does not unblock it.
OBSERVER_RUNTIME_KEYS = frozenset({"observer", "image", "imageTag"})


def launch_documents(path: Path) -> dict[str, object]:
    """Map each launch signature to its canonical parsed configuration."""
    result: dict[str, object] = {}
    for record in jsonl_records(path):
        raw = record.get("launchJson")
        if raw is None or not record.get("toolSetDigest"):
            continue
        try:
            value = json.loads(raw)
        except (TypeError, json.JSONDecodeError) as exc:
            raise ValueError(
                f"{path}: invalid launchJson at observation {record.get('id')}"
            ) from exc
        canonical = json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        )
        result.setdefault(hashlib.sha256(canonical.encode("utf-8")).hexdigest(), value)
    return result


def _leaf_paths(value: object, prefix: str = "") -> dict[str, object]:
    if isinstance(value, dict):
        paths: dict[str, object] = {}
        for key, item in value.items():
            paths.update(_leaf_paths(item, f"{prefix}.{key}"))
        return paths or {prefix: {}}
    if isinstance(value, list):
        paths = {}
        for index, item in enumerate(value):
            paths.update(_leaf_paths(item, f"{prefix}[{index}]"))
        return paths or {prefix: []}
    return {prefix: value}


def launch_difference(before: object, after: object) -> tuple[str, list[str]]:
    """Classify differing launch paths as observer-runtime or configuration.

    Returns ``observer_runtime_only``, ``configuration`` (no observer-runtime
    path differs) or ``observer_runtime_and_configuration``, with the sorted
    differing leaf paths.
    """
    left, right = _leaf_paths(before), _leaf_paths(after)
    paths = sorted(
        p for p in left.keys() | right.keys() if left.get(p, ...) != right.get(p, ...)
    )
    if not paths:
        return "none", []
    observer = {
        p
        for p in paths
        if p.lstrip(".").split(".")[0].split("[")[0] in OBSERVER_RUNTIME_KEYS
    }
    if len(observer) == len(paths):
        return "observer_runtime_only", paths
    if observer:
        return "observer_runtime_and_configuration", paths
    return "configuration", paths
