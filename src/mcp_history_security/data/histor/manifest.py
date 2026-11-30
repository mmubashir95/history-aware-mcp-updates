"""Write auditable processing manifests without claiming unverified completion.

Every path in a manifest is written relative to a named root, as
``${ROOT}/relative/path``. The root names are declared in configuration
(``manifest.path_roots``); their locations come from the environment or a
local, gitignored ``.env`` file, never from committed files. ``REPO_ROOT``
defaults to the git work tree and ``HISTOR_ROOT`` to ``dataset.raw_path``.
"""

from __future__ import annotations

import copy
import importlib.metadata
import json
import os
import re
import subprocess
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path

import yaml

from .sources import sha256_file

ROOT_NAME = re.compile(r"^[A-Z][A-Z0-9_]*$")
PORTABLE = re.compile(r"^\$\{([A-Z][A-Z0-9_]*)\}(?:/(.*))?$")
# Strings that reveal a machine-specific location.
_ABSOLUTE = re.compile(r"^(?:/|~|[A-Za-z]:[\\/])|/Users/|/home/|\\Users\\")


def repository_root() -> Path:
    """The git work tree containing the current directory."""
    return Path(
        subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
    ).resolve()


def read_env_file(path: Path) -> dict[str, str]:
    """Read KEY=VALUE lines from a local .env file (comments and blanks skipped)."""
    if not path.is_file():
        return {}
    values = {}
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if "=" not in stripped:
            raise ValueError(f"{path}:{number}: expected KEY=VALUE")
        key, value = stripped.split("=", 1)
        values[key.strip()] = value.strip().strip("\"'")
    return values


def path_roots(
    configuration: Mapping,
    repo_root: Path,
    environment: Mapping[str, str] | None = None,
) -> dict[str, Path]:
    """Resolve the configured root names to local directories.

    A value in ``environment`` (default: ``os.environ`` over the repository's
    ``.env``) wins. ``REPO_ROOT`` falls back to ``repo_root`` and
    ``HISTOR_ROOT`` to ``dataset.raw_path``. A root without a location is left
    out; a path under it then cannot be written and raises an error.
    """
    names = (configuration.get("manifest") or {}).get("path_roots")
    if not isinstance(names, list) or not names:
        raise ValueError("configuration must declare manifest.path_roots")
    if environment is None:
        environment = {**read_env_file(repo_root / ".env"), **os.environ}
    fallbacks = {"REPO_ROOT": str(repo_root)}
    raw_path = (configuration.get("dataset") or {}).get("raw_path")
    if raw_path:
        fallbacks["HISTOR_ROOT"] = raw_path
    roots = {}
    for name in names:
        if not isinstance(name, str) or not ROOT_NAME.match(name):
            raise ValueError(f"invalid path root name {name!r}")
        value = environment.get(name, fallbacks.get(name))
        if not value:
            continue
        location = Path(value).expanduser()
        if not location.is_absolute():
            location = repo_root / location
        roots[name] = location.resolve()
    return roots


def portable_path(path: str | Path, roots: Mapping[str, Path]) -> str:
    """Write ``path`` as ``${ROOT}/relative`` using the most specific root.

    Relative paths are resolved against the current directory. An already
    portable string is returned unchanged. A path under no root raises rather
    than leaking a machine-specific location.
    """
    text = str(path)
    if PORTABLE.match(text):
        return text
    resolved = Path(text).expanduser().resolve()
    best = None
    for name, root in roots.items():
        if resolved.is_relative_to(root) and (
            best is None or len(root.parts) > len(roots[best].parts)
        ):
            best = name
    if best is None:
        raise ValueError(f"path is outside every configured root: {text}")
    relative = resolved.relative_to(roots[best]).as_posix()
    return f"${{{best}}}" if relative == "." else f"${{{best}}}/{relative}"


def relativize_manifest(manifest: Mapping, roots: Mapping[str, Path]) -> dict:
    """Rewrite only the path strings of an existing manifest to named roots.

    Source keys (snapshot file names) become ``${HISTOR_ROOT}/<name>``; input,
    output and code keys, ``config_path`` and ``uncommitted_code_paths`` are
    rewritten with ``portable_path``. Every other value, including all hashes
    and counts, is copied unchanged.
    """
    result = copy.deepcopy(dict(manifest))
    if "HISTOR_ROOT" not in roots:
        raise ValueError("HISTOR_ROOT is required to rewrite source names")
    result["sources"] = {
        (
            name
            if PORTABLE.match(name)
            else portable_path(roots["HISTOR_ROOT"] / name, roots)
        ): value
        for name, value in manifest.get("sources", {}).items()
    }
    for section in ("auxiliary_inputs", "outputs", "working_code_sha256"):
        if section in manifest:
            result[section] = {
                portable_path(key, roots): value
                for key, value in manifest[section].items()
            }
    if "config_path" in manifest:
        result["config_path"] = portable_path(manifest["config_path"], roots)
    if "uncommitted_code_paths" in manifest:
        result["uncommitted_code_paths"] = [
            _portable_with_suffix(entry, roots)
            for entry in manifest["uncommitted_code_paths"]
        ]
    return result


def _portable_with_suffix(entry: str, roots: Mapping[str, Path]) -> str:
    suffix = " (outside repository)"
    if entry.endswith(suffix):
        return portable_path(entry[: -len(suffix)], roots) + suffix
    return portable_path(entry, roots)


def absolute_path_strings(value: object) -> list[str]:
    """Every key or string value in a JSON structure that looks machine-specific."""
    found = []
    if isinstance(value, Mapping):
        for key, item in value.items():
            if isinstance(key, str) and _ABSOLUTE.search(key):
                found.append(key)
            found.extend(absolute_path_strings(item))
    elif isinstance(value, list):
        for item in value:
            found.extend(absolute_path_strings(item))
    elif isinstance(value, str) and _ABSOLUTE.search(value):
        found.append(value)
    return found


def write_manifest(
    path: Path,
    snapshot_dir: Path,
    baseline_path: Path,
    config_path: Path,
    outputs: list[Path],
    counts: dict,
    limitations: list[str],
    auxiliary_inputs: list[Path] | None = None,
    scanner_provenance: dict | None = None,
    runtime_seconds: float | None = None,
    roots: Mapping[str, Path] | None = None,
) -> dict:
    """Verify raw hashes and write a manifest marked verification-incomplete.

    ``roots`` maps root names to local directories; by default they are
    resolved from the configuration's ``manifest.path_roots`` (see
    ``path_roots``).
    """
    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
    # Verify the raw inputs before anything else, as before path roots.
    if sha256_file(snapshot_dir / "manifest.json") != baseline["manifest_sha256"]:
        raise ValueError("raw source manifest changed since baseline")
    verified = {}
    for name, expected in sorted(baseline["sha256"].items()):
        if Path(name).name != name:
            raise ValueError("invalid baseline input name")
        actual = sha256_file(snapshot_dir / name)
        if actual != expected:
            raise ValueError(f"raw source changed since baseline: {name}")
        verified[name] = actual
    configuration = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    repo_root = repository_root()
    if roots is None:
        roots = path_roots(configuration, repo_root)
    sources = {
        portable_path(snapshot_dir / name, roots): {
            "sha256": actual,
            "representation": "local uncompressed bytes",
        }
        for name, actual in verified.items()
    }
    artifacts = {}
    for output in outputs:
        if not output.is_file():
            raise FileNotFoundError(f"missing expected output: {output}")
        artifacts[portable_path(output, roots)] = {
            "sha256": sha256_file(output),
            "bytes": output.stat().st_size,
        }
    inputs = {}
    for auxiliary in auxiliary_inputs or []:
        if not auxiliary.is_file():
            raise FileNotFoundError(f"missing auxiliary input: {auxiliary}")
        inputs[portable_path(auxiliary, roots)] = {
            "sha256": sha256_file(auxiliary),
            "bytes": auxiliary.stat().st_size,
        }
    revision = subprocess.run(
        ["git", "rev-parse", "HEAD"], check=True, capture_output=True, text=True
    ).stdout.strip()
    code_paths = sorted(Path("src/mcp_history_security/data/histor").glob("*.py")) + [
        Path("pipelines/prepare_histor.py"),
        config_path,
    ]
    # A run on uncommitted code must not look as if it ran at git_revision:
    # record which hashed code paths differ from that commit (REV-028).
    tracked = [p for p in code_paths if p.resolve().is_relative_to(repo_root)]
    # Code outside the repository is not under version control at all.
    uncommitted = [
        f"{portable_path(p, roots)} (outside repository)"
        for p in code_paths
        if p not in tracked
    ]
    status = subprocess.run(
        ["git", "status", "--porcelain", "--", *map(str, tracked)],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    uncommitted = sorted(
        uncommitted
        + [
            portable_path(repo_root / line[3:], roots)
            for line in status.splitlines()
            if line.strip()
        ]
    )
    manifest = {
        "status": "verification_incomplete",
        "snapshot": baseline["snapshot"],
        "generated_at": datetime.now(UTC).isoformat(),
        "source_manifest_sha256": baseline["manifest_sha256"],
        "sources": sources,
        "auxiliary_inputs": inputs,
        "outputs": artifacts,
        "config_path": portable_path(config_path, roots),
        "configuration": configuration,
        "git_revision": revision,
        "code_matches_git_revision": not uncommitted,
        "uncommitted_code_paths": uncommitted,
        "working_code_sha256": {
            portable_path(code, roots): sha256_file(code) for code in code_paths
        },
        "dependency_versions": {
            name: importlib.metadata.version(name)
            for name in ("pyarrow", "PyYAML", "pytest", "ruff")
        },
        "counts": counts,
        "scanner_provenance": scanner_provenance,
        "random_seed": configuration.get("reproducibility", {}).get("random_seed"),
        "processing_version": "step08-r1-v1",
        # Measured by the caller around the full run; None when not measured.
        "runtime_seconds": runtime_seconds,
        "limitations": limitations,
        "checksum_note": "Gzip checksums do not verify decompressed JSONL files.",
    }
    leaked = absolute_path_strings(manifest)
    if leaked:
        raise ValueError(f"manifest would contain machine-specific paths: {leaked[:3]}")
    with path.open("x", encoding="utf-8") as stream:
        json.dump(manifest, stream, indent=2, sort_keys=True)
        stream.write("\n")
    return manifest
