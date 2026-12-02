"""Guard the active repository against retired Phase 03 entry points."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_canonical_labeling_entry_points_exist_without_legacy_counterparts() -> None:
    assert (ROOT / "pipelines/histor_labeling_feasibility.py").is_file()
    module = ROOT / "src/mcp_history_security/data/histor/labeling_feasibility.py"
    assert module.is_file()
    assert not (ROOT / "pipelines/analyze_step09_0.py").exists()
    assert not (ROOT / "src/mcp_history_security/data/histor/step09.py").exists()


def test_active_phase_three_documents_use_canonical_paths() -> None:
    specification = ROOT / "docs/research/histor_labeling_feasibility_specification.md"
    assert specification.is_file()
    assert not (ROOT / "docs/research/step09_0_specification.md").exists()
    progress = (ROOT / "docs/research/research_progress.md").read_text(encoding="utf-8")
    assert "histor_labeling_feasibility_specification.md" in progress
    assert "step09_0_specification.md" not in progress
