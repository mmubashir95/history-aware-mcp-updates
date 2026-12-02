"""Regression guards for the approved active-naming migration."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _text(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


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
    assert output_root.is_dir()
    historical_manifest = json.loads(
        (output_root / "r4-20261201/manifest.json").read_text(encoding="utf-8")
    )
    assert "step08_source" in historical_manifest
    assert "eligibility_source" not in historical_manifest
    assert (output_root / "r4-20261201/histor_labeling_feasibility_report.md").is_file()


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
    historical_implementation = subprocess.run(
        ["git", "show", "af03df9:reports/implementation/step09_0_implementation.md"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=True,
    ).stdout.rstrip()
    historical_progress = subprocess.run(
        ["git", "show", "0f76ec6:reports/implementation/step09_0_progress.md"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=True,
    ).stdout.rstrip()
    assert (
        implementation.split("\n## Migration annotation", 1)[0].rstrip()
        == historical_implementation
    )
    assert (
        progress.split("\n## Migration annotation", 1)[0].rstrip()
        == historical_progress
    )


def test_frozen_template_and_external_provenance_are_preserved() -> None:
    report = _text("src/mcp_history_security/data/histor/report.py")
    revisions = _text("src/mcp_history_security/data/histor/revisions.py")
    assert "Several Step 08 acceptance items require additional validation" in report
    assert (
        '05_revision_substance.py so that "trivial" means the same thing in both.'
        in revisions
    )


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
    ):
        assert required in mapping
    assert "frozen_scientific_template" in exceptions
    assert "historical_manifest" in exceptions


def test_prepare_pipeline_uses_neutral_selection_message() -> None:
    source = _text("pipelines/prepare_histor.py")
    assert "Select a stage with --help to choose a HISTOR preparation stage." in source
    assert "Phase 02 eligibility is not yet fully verified" not in source
