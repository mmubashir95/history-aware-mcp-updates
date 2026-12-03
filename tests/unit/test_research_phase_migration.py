"""Regression guards for the approved active-naming migration."""

from __future__ import annotations

import csv
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
ACCEPTED_PHASE_02_MANIFEST = (
    ROOT / "data/manifests/histor_step08_r1-review-fixes-20261127.json"
)
EXCEPTIONS_CSV = (
    ROOT / "docs/research/research_phase_migration_historical_exceptions.csv"
)
LEGACY_PATTERN = re.compile(
    r"[Ss]tep[ _.-]?0?[0-9]+(\.[0-9]+)?|STEP_?0?[0-9]+|step09|run_step|analyze_step"
)
ACTIVE_SCAN_ROOTS = ("src", "pipelines", "configs", "tests", "docs/methodology")
ACTIVE_SCAN_SUFFIXES = {".py", ".md", ".yaml", ".yml", ".toml", ".json", ".cfg"}


def _text(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git_show(revision_path: str) -> str:
    result = subprocess.run(
        ["git", "show", revision_path],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        pytest.skip(
            f"historical Git object unavailable (shallow clone?): {revision_path}"
        )
    return result.stdout.rstrip()


def test_active_entry_points_are_canonical_without_compatibility_counterparts() -> None:
    assert (ROOT / "pipelines/histor_labeling_feasibility.py").is_file()
    assert (
        ROOT / "src/mcp_history_security/data/histor/labeling_feasibility.py"
    ).is_file()
    for retired in (
        "pipelines/analyze_step09_0.py",
        "src/mcp_history_security/data/histor/step09.py",
        "docs/research/step09_0_specification.md",
        "data/interim/histor/step09_0",
    ):
        assert not (ROOT / retired).exists()


def test_canonical_cli_help_and_missing_arguments_contract() -> None:
    command = [sys.executable, "pipelines/histor_labeling_feasibility.py"]
    help_result = subprocess.run(
        [*command, "--help"], cwd=ROOT, text=True, capture_output=True, check=False
    )
    assert help_result.returncode == 0
    for argument in ("--eligibility-dir", "--raw-dir", "--index", "--output-dir"):
        assert argument in help_result.stdout
    missing_result = subprocess.run(
        command, cwd=ROOT, text=True, capture_output=True, check=False
    )
    assert missing_result.returncode == 2
    assert "required" in missing_result.stderr


def test_active_code_uses_current_metadata_key_only() -> None:
    source = _text("src/mcp_history_security/data/histor/labeling_feasibility.py")
    assert '"eligibility_source": str(eligibility_dir)' in source
    assert '"step08_source": str(eligibility_dir)' not in source


def test_relocated_artifacts_and_historical_manifests_preserve_provenance() -> None:
    output_root = ROOT / "data/interim/histor/labeling_feasibility"
    if not output_root.is_dir():
        pytest.skip("ignored Activity 03.01 outputs not available locally")
    historical_manifest = json.loads(
        (output_root / "r4-20261201/manifest.json").read_text(encoding="utf-8")
    )
    assert "step08_source" in historical_manifest
    assert "eligibility_source" not in historical_manifest
    assert (output_root / "r4-20261201/histor_labeling_feasibility_report.md").is_file()
    # Relocated outputs must still match the hashes recorded at execution time.
    for run in ("r4-20261201", "r5-determinism-20261201"):
        manifest = json.loads(
            (output_root / run / "manifest.json").read_text(encoding="utf-8")
        )
        recorded = manifest["outputs_sha256"]
        assert len(recorded) == 10
        for recorded_path, expected in recorded.items():
            relocated = output_root / run / Path(recorded_path).name
            assert _sha256(relocated) == expected, relocated


def test_historical_reports_retain_truthful_legacy_execution_evidence() -> None:
    implementation = _text(
        "reports/implementation/histor_labeling_feasibility_implementation.md"
    )
    progress = _text("reports/implementation/histor_labeling_feasibility_progress.md")
    assert "pipelines/analyze_step09_0.py" in implementation
    assert "data/interim/histor/step09_0/r3-20261201/" in implementation
    assert "preserved verbatim from pre-migration revision `af03df9`" in implementation
    assert "existing Step 08 fields" in progress
    assert "preserved verbatim from commit `0f76ec6`" in progress


def test_historical_report_prefixes_match_recorded_git_blobs() -> None:
    implementation = _text(
        "reports/implementation/histor_labeling_feasibility_implementation.md"
    )
    progress = _text("reports/implementation/histor_labeling_feasibility_progress.md")
    historical_implementation = _git_show(
        "af03df9:reports/implementation/step09_0_implementation.md"
    )
    historical_progress = _git_show(
        "0f76ec6:reports/implementation/step09_0_progress.md"
    )
    assert (
        implementation.split("\n## Migration annotation", 1)[0].rstrip()
        == historical_implementation
    )
    assert (
        progress.split("\n## Migration annotation", 1)[0].rstrip()
        == historical_progress
    )


def test_frozen_template_and_external_provenance_are_preserved() -> None:
    """Exact pin: the report generator and R1 rule source must byte-match the
    code recorded in the accepted Phase 02 manifest, so the accepted report
    remains reproducible (any template wording change fails here)."""
    accepted = json.loads(ACCEPTED_PHASE_02_MANIFEST.read_text(encoding="utf-8"))
    recorded = accepted["working_code_sha256"]
    for relative in (
        "src/mcp_history_security/data/histor/report.py",
        "src/mcp_history_security/data/histor/revisions.py",
    ):
        assert _sha256(ROOT / relative) == recorded["${REPO_ROOT}/" + relative], (
            relative
        )


def _approved_exceptions() -> list[tuple[str, str]]:
    with EXCEPTIONS_CSV.open(encoding="utf-8", newline="") as stream:
        return [
            (row["path"], row["identifier_or_content"])
            for row in csv.DictReader(stream)
        ]


def test_active_surfaces_have_no_unapproved_legacy_naming() -> None:
    """Every legacy-pattern hit on an active surface must be an approved,
    explicitly listed historical exception (path plus identifier)."""
    exceptions = _approved_exceptions()
    this_file = Path(__file__).resolve()
    unapproved = []
    for scan_root in ACTIVE_SCAN_ROOTS:
        for path in sorted((ROOT / scan_root).rglob("*")):
            if (
                not path.is_file()
                or path.suffix not in ACTIVE_SCAN_SUFFIXES
                or "__pycache__" in path.parts
                or path.resolve() == this_file
            ):
                continue
            relative = path.relative_to(ROOT).as_posix()
            for number, line in enumerate(
                path.read_text(encoding="utf-8").splitlines(), 1
            ):
                if not LEGACY_PATTERN.search(line):
                    continue
                if not any(
                    relative == allowed_path and identifier in line
                    for allowed_path, identifier in exceptions
                ):
                    unapproved.append(f"{relative}:{number}: {line.strip()}")
    assert unapproved == []


def test_governance_preserves_roadmap_and_records_limited_supersession() -> None:
    roadmap = _text("docs/research/research_roadmap.md")
    naming = _text("docs/research/research_naming_conventions.md")
    adr = _text("docs/decisions/007_active_naming_and_historical_provenance.md")
    assert all(f"### Phase {number:02d}" in roadmap for number in range(1, 11))
    assert "| 03.01 | Labeling Feasibility Analysis |" in roadmap
    assert "Step 08 — Eligibility Assessment | Phase 02" in roadmap
    assert "Step 09.0 | Activity 03.01" in roadmap
    assert "ADR 007" in roadmap and "ADR 007" in naming
    assert "Compatibility wrappers" in adr
    assert "Historical manifests remain unchanged" in adr


def test_mapping_and_exceptions_cover_corrections() -> None:
    mapping = _text("docs/research/research_phase_migration_mapping.csv")
    exceptions = _text(
        "docs/research/research_phase_migration_historical_exceptions.csv"
    )
    for required in (
        "data/interim/histor/step09_0/",
        "eligibility_source",
        "src/mcp_history_security/data/histor/report.py",
        "src/mcp_history_security/data/histor/revisions.py",
        "pipelines/prepare_histor.py",
        "research_progress.md",
        "docs/research/research_phase_migration_specification.md",
    ):
        assert required in mapping
    assert "frozen_scientific_template" in exceptions
    assert "historical_manifest" in exceptions


def test_prepare_pipeline_uses_neutral_selection_message() -> None:
    source = _text("pipelines/prepare_histor.py")
    assert "Select a stage with --help to choose a HISTOR preparation stage." in source
    assert "Phase 02 eligibility is not yet fully verified" not in source
