"""Manifests must not contain machine-specific absolute paths."""

import json
import subprocess
from pathlib import Path

import pytest

from mcp_history_security.data.histor.manifest import (
    absolute_path_strings,
    path_roots,
    portable_path,
    relativize_manifest,
)


def _committed_manifests() -> list[Path]:
    listed = subprocess.run(
        ["git", "ls-files", "*.json"], check=True, capture_output=True, text=True
    ).stdout.split()
    return [
        Path(name)
        for name in listed
        if name.startswith("data/manifests/") or "manifest" in Path(name).name
    ]


def test_committed_manifests_contain_no_absolute_paths() -> None:
    manifests = _committed_manifests()
    assert manifests, "expected at least one committed manifest"
    for path in manifests:
        leaked = absolute_path_strings(json.loads(path.read_text(encoding="utf-8")))
        assert not leaked, f"{path}: {leaked[:3]}"


def test_portable_path_uses_most_specific_root(tmp_path) -> None:
    repo = tmp_path / "repo"
    raw = repo / "data" / "raw"
    raw.mkdir(parents=True)
    roots = {"REPO_ROOT": repo.resolve(), "HISTOR_ROOT": raw.resolve()}
    assert portable_path(raw / "changes.jsonl", roots) == "${HISTOR_ROOT}/changes.jsonl"
    assert portable_path(repo / "src" / "a.py", roots) == "${REPO_ROOT}/src/a.py"
    assert portable_path("${AUDIT_ROOT}/out/x", roots) == "${AUDIT_ROOT}/out/x"
    with pytest.raises(ValueError, match="outside every configured root"):
        portable_path(tmp_path / "elsewhere.txt", roots)


def test_roots_come_from_environment_and_config(tmp_path) -> None:
    configuration = {
        "dataset": {"raw_path": "data/raw"},
        "manifest": {"path_roots": ["HISTOR_ROOT", "AUDIT_ROOT", "REPO_ROOT"]},
    }
    roots = path_roots(configuration, tmp_path, {"AUDIT_ROOT": str(tmp_path / "a")})
    assert roots == {
        "HISTOR_ROOT": (tmp_path / "data" / "raw").resolve(),
        "AUDIT_ROOT": (tmp_path / "a").resolve(),
        "REPO_ROOT": tmp_path.resolve(),
    }
    # An unset root is omitted, so paths under it cannot be written.
    assert "AUDIT_ROOT" not in path_roots(configuration, tmp_path, {})
    with pytest.raises(ValueError, match="manifest.path_roots"):
        path_roots({"dataset": {}}, tmp_path, {})


def test_relativize_manifest_changes_only_paths(tmp_path) -> None:
    audit = tmp_path / "audit"
    raw = tmp_path / "raw"
    roots = {
        "AUDIT_ROOT": audit.resolve(),
        "HISTOR_ROOT": raw.resolve(),
        "REPO_ROOT": tmp_path.resolve(),
    }
    original = {
        "sources": {"changes.jsonl": {"sha256": "a" * 64}},
        "auxiliary_inputs": {str(audit / "out" / "part00.jsonl"): {"sha256": "b" * 64}},
        "outputs": {str(tmp_path / "out" / "t.parquet"): {"sha256": "c", "bytes": 3}},
        "working_code_sha256": {str(tmp_path / "src" / "m.py"): "d" * 64},
        "config_path": str(tmp_path / "c.yaml"),
        "uncommitted_code_paths": [],
        "counts": {"candidate_tools": 5},
        "git_revision": "abc",
    }
    rewritten = relativize_manifest(original, roots)
    assert not absolute_path_strings(rewritten)
    assert rewritten["auxiliary_inputs"] == {
        "${AUDIT_ROOT}/out/part00.jsonl": {"sha256": "b" * 64}
    }
    assert list(rewritten["sources"]) == ["${HISTOR_ROOT}/changes.jsonl"]
    assert rewritten["config_path"] == "${REPO_ROOT}/c.yaml"
    for section in ("sources", "auxiliary_inputs", "outputs", "working_code_sha256"):
        assert list(rewritten[section].values()) == list(original[section].values())
    for key in ("counts", "git_revision", "uncommitted_code_paths"):
        assert rewritten[key] == original[key]


def test_absolute_path_detection() -> None:
    assert absolute_path_strings({"/Users/x/file": 1, "k": ["C:\\data", "~/a"]}) == [
        "/Users/x/file",
        "C:\\data",
        "~/a",
    ]
    assert not absolute_path_strings(
        {"${REPO_ROOT}/a": "sha256-/3cW", "note": "a/b relative", "n": 3}
    )
