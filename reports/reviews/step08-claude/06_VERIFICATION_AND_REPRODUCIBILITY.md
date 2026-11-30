# 06 — Verification and Reproducibility Evidence

## Environment

- macOS (Darwin 27.2.0, arm64).
- uv 0.13.10. Python 3.14.6 in the project venv and 3.x system Python for the
  stdlib audit scripts.
- Reviewed commit `835908d`.

## Commands executed

| Command | Result |
| --- | --- |
| `UV_CACHE_DIR="$TMPDIR/histor-uv-cache" uv run --locked pytest -q` | **59 passed** (0.14 s) |
| `uv run --locked ruff check .` | All checks passed |
| `uv run --locked ruff format --check .` | 69 files already formatted |
| `git diff --check 9150ab0 835908d` | clean |
| Change-set and manifest code hashes vs. commit | 10 stale, comment-only (REV-006) |
| Manifest artifact hashes vs. disk | 9/9 match |

## Independent stages

| Stage | Method | Result |
| --- | --- | --- |
| Source validation | Codex `--validate-source` into a new baseline | All 10 source hashes and the manifest hash equal Codex's baseline. Raw data is unchanged |
| Definition index | **Rebuilt from raw** (`--build-definition-index`, new path) | 133,652 digests found, 0 missing, 1,809,885 rows (= Codex) |
| Histories | rerun on the rebuilt index | Row-identical to Codex `histories.parquet` (215,945) |
| Assessment | rerun (uses the external rescan) | Row-identical (215,945) |
| Clusters | rerun | Row-identical to `duplicate_clusters.parquet` |
| Summary CSVs and scenarios | rerun | `eligibility_funnel.csv`, `exclusion_reasons.csv` and `selection_scenarios.json` are byte-identical. The raw distribution is byte-identical to Codex's raw distribution |
| Independent reimplementation | stdlib scripts p1–p10, no project code | Exact agreement on all targets, k values and states (04) |
| Adversarial sequences | `adv_windows.py` against production `assess_windows` | 10/10 behave as specified |

Total rerun time from validation to scenarios: about 10 minutes (20:30–20:40).

## Cached or not regenerated

- **WARDEN rescan** (`…/stage2_histor_audit/out/06_rescan`): reused. It is not
  regenerated and lives outside the repository. Its ruleset is `sha256-s6KT…`.
- Not rerun by me: the annotation, field, classification, scanner-coverage,
  assemble, enrich and report stages. Their inputs are now proven
  identical. The annotation denominators (5,929 + 40,033 + 162,635 = 208,597)
  were checked.

## Reproducibility verdict

The core pipeline reproduces **from raw data with the index rebuilt**
(category 3 of 4 in the brief): deterministic and byte- or row-identical.
Full end-to-end reproduction (category 4) is incomplete only because the
scanner rescan and its tool version are external and unrecorded (REV-004).
