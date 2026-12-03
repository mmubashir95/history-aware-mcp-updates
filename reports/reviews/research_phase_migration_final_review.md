# Final independent re-review — research phase naming migration corrections

| Item | Value |
| --- | --- |
| Task ID | `research_phase_migration` |
| Prior review (preserved, unmodified) | [research_phase_migration_independent_review.md](research_phase_migration_independent_review.md) — verdict REQUIRES_CORRECTIONS at `6ffb1bc` |
| Implementation reports reviewed | [verification report](../implementation/research_phase_migration_verification_report.md), [corrections closure report](../implementation/research_phase_migration_corrections_report.md) |
| Reviewed revision | **`232e904fba528bad0e3659efd4b783d41a5b49b2`** (branch `migration`, "Correct research naming migration provenance", 2026-12-02 22:30 +0500). Working tree **clean**: no staged, unstaged or untracked tracked-path changes. The brief described the corrections as uncommitted; they were committed as `232e904` before this review began, so this commit is the exact corrected state reviewed. |
| Pre-migration baseline | `af03df96f4cd6a101b0246dc8122b75e501f012f` |
| Previously reviewed migration | `6ffb1bc0c20199b26932ca3d893da1ee6d364dac` |
| Correction change set | `git diff -M 1b85671 232e904` — 16 files, +384/−106 |
| Ignored state reviewed | `data/interim/histor/labeling_feasibility/` (43 files), absence of `data/interim/histor/step09_0/`, accepted Phase 02 outputs, raw snapshot, definition index, Codex scratch evidence under `/private/tmp` |
| Review date | 2026-12-02 |
| Reviewer role | Independent final reviewer. Review-only: no production code, tests, data, configuration, ADRs or prior reports modified; no commit or push. All executions used isolated clones and scratch output directories. |
| Research location | Repository maintenance under Phase 03 — HISTOR Data Labeling, Activity 03.01 — Labeling Feasibility Analysis. Not a research phase or activity. |

## Verdict

**REQUIRES_CORRECTIONS** (CLAUDE.md vocabulary: **CHANGES REQUIRED**).

The corrections are mostly sound and the scientific substrate is fully verified, but one
original finding (REV-003) is **not resolved**: the "restored" frozen Phase 02 report template
now contains a duplicated word, and the correction introduced two new confirmed defects
(REV-010, REV-011). All three are small, bounded and have no effect on any scientific value.
They are blocking because they break byte-reproducibility of an accepted artifact, the
evidence falsely reports that reproducibility as restored, and the default test suite / CI now
fails on a clean checkout.

## 1. Executive summary

**Independently confirmed as correct:**

- **Full-data equivalence (VG-1) — closed.** I ran the baseline CLI (`af03df9`), the corrected
  canonical CLI (`232e904`) and a corrected repeat run in my own isolated clones on identical,
  hash-verified inputs. All 10 analytical artifacts are byte-identical across all three runs, the
  three historical runs (r3, r4, r5) and Codex's claimed hashes. Manifests differ only by the
  approved `step08_source → eligibility_source` key and `git_revision`.
- **Relocated artifacts — 43/43 intact.** Every file matches Codex's pre-move list, and — independent of
  Codex — the 20 analytical files in r4/r5 match the `outputs_sha256` that their own manifests
  recorded at execution time on 2026-12-01. No legacy directory, duplicate or symlink remains.
- **Historical evidence (REV-001) — closed.** Both historical reports are exact byte prefixes of
  their original blobs (`af03df9`, `0f76ec6`), followed by a dated, separated migration annotation.
- **Phase 02 data integrity.** 19/19 outputs, 10/10 sources and 128/128 auxiliary inputs match
  the accepted manifest. All published eligibility counts reproduce exactly with independent code.
  Every calculation module is byte-identical to the accepted manifest's `working_code_sha256`.
- **Naming.** Zero unexplained active naming defects; zero wrappers, aliases, duplicates or
  obsolete entry points; 36/36 modules import; 30/30 relative Markdown links resolve.
- **Governance (REV-004) — closed.** ADR 007 records the superseding decision narrowly; ADR 006 is
  unchanged; roadmap, naming conventions and AGENTS.md are consistent.
- **Coverage (VG-2) — measured** in an isolated scratch environment: identical at baseline and
  corrected (line 66.27 %, branch 60.25 % with opt-ins).

**Blocking defects:**

1. **REV-003 not resolved / regression.** `report.py` emits "…require additional validation
   **validation** and independent review…". Regenerating the accepted Phase 02 report with
   baseline code reproduces the accepted SHA-256 `5c089e07…` exactly; with `232e904` it yields
   `995dbd29…`, differing only on line 438.
2. **REV-010 (new).** The "pin" test is a substring check that passes on the defective text, and
   the mapping, exception inventory and closure report all claim the template was restored.
3. **REV-011 (new).** Two new default-suite tests depend on git-ignored local data and full Git
   history. On a clean or depth-1 checkout (CI uses `actions/checkout@v4`, depth 1) the default
   suite fails. Baseline and `6ffb1bc` pass on the same clean checkout.

## 2. Finding closure matrix

| Finding | Original priority | Closure status | Independent evidence | Remaining issue |
| --- | --- | --- | --- | --- |
| REV-001 | P1 | CLOSED_AND_INDEPENDENTLY_VERIFIED | Byte-prefix comparison against `git show af03df9:…step09_0_implementation.md` and `0f76ec6:…step09_0_progress.md`: exact prefixes (2,047 and 1,674 bytes). Annotations dated 2026-12-02, separated under their own heading, and state canonical paths as current equivalents. Original command (`pipelines/analyze_step09_0.py`), output path (`data/interim/histor/step09_0/r3-20261201/`) and code-set sentence (`step09.py`) restored. Consistent with r4/r5 manifests (`git_revision 0528104`, untracked `step09.py`/`analyze_step09_0.py`). | None |
| REV-002 | P2 | PARTIALLY_RESOLVED | Report no longer calls the ignored CSV tracked; HISTOR_AUDIT_OUT now set; correction files listed; output hashes recorded and independently reproduced (§5). | Stale counts (109/115 vs actual 110/116); header `VERIFICATION_INCOMPLETE` contradicts closure matrix; 03.01 hashes labelled "accepted" although 03.01 is not accepted; pre-move hash inventory exists only in `/private/tmp`; exact full-data commands not recorded; false REV-003 restoration claim (REV-010). This review now records the hashes durably (§5, Appendix A). |
| REV-003 | P2 | **NOT_RESOLVED** | AST-rendered template and full report regeneration (§6). Accepted manifest `working_code_sha256` for `report.py` matches `166e55c`/`af03df9`, differs at `6ffb1bc` and `232e904`. | Duplicated word "validation"; accepted report not reproducible (REV-003 + REV-010). |
| REV-004 | P2 | CLOSED_AND_INDEPENDENTLY_VERIFIED | ADR 007 names ADR 006, supersedes only its legacy-filename provision, prohibits wrappers/aliases/duplicates/compatibility directories, defines historical exceptions, relocation with pre/post SHA-256, manifest immutability and frozen templates. `git diff af03df9 232e904 -- docs/decisions/00[1-6]*` empty. Roadmap governance item 8 and naming conventions reference ADR 007; ten phases and activity table unchanged. No conflicting policy found in AGENTS.md, CLAUDE.md, README or docs. | None blocking (optional: ADR 006 has no forward pointer, by ADR immutability convention) |
| REV-005 | P2 | CLOSED_AND_INDEPENDENTLY_VERIFIED | (A) canonical dir exists with r2/r3/r4/r5; `step09_0/` absent; no symlinks (`find data -type l`: only pre-existing audit-reproduction links); (B) r4 report is `histor_labeling_feasibility_report.md`, content byte-preserved; (C) new manifests use `eligibility_source` (observed in my corrected runs), value identical, no consumers of the old key, historical manifests keep `step08_source`; (D) headings now "Phase 02 eligibility reproduction" / "Review diagnostics (Phase 02 eligibility remediation)"; (E) §8 audit: 0 unexplained active defects. | Undocumented-but-legitimate exceptions folded into REV-006 |
| REV-006 | P2 | PARTIALLY_RESOLVED | Mapping now 22 rows covering renames, `report.py`, `revisions.py`, `prepare_histor.py`, `research_progress.md`, directory relocation, report rename, metadata key, governance files. Diff reconciliation: every changed path covered except `docs/research/research_phase_migration_specification.md`. | Spec file unmapped; exception inventory omits `processing_version "step08-r1-v1"` (`manifest.py:287`), `definitions-step08-offset.sqlite` and `*-step08.parquet` intermediates, the `histor_step08_*` / `step08-claude/*` historical reviews; `report.py` row claims "frozen content preserved" (false); 8 `verification_method` cells cite tests that do not exist (naming audit, repository naming, mapping completeness, CLI regression for `prepare_histor.py`). |
| REV-007 | P2 | PARTIALLY_RESOLVED | 10 tests (was 2). Strong: blob-prefix historical test, CLI help/missing-argument subprocess test, absence of retired paths, historical-manifest key test. | No repository-wide scan consuming the exception allowlist; no mapping-vs-diff reconciliation; no wrapper/alias scan; no relocation hash check; no research-status test; template pin ineffective (REV-010); CI-fragile (REV-011). |
| REV-008 | P3 | CLOSED_AND_INDEPENDENTLY_VERIFIED | `revisions.py` byte-identical to `af03df9` and matches the accepted manifest's `working_code_sha256`; logic therefore unchanged. | None |
| REV-009 | P3 | CLOSED_AND_INDEPENDENTLY_VERIFIED | One `print` literal changed to neutral "Select a stage with --help to choose a HISTOR preparation stage."; no other diff in `prepare_histor.py` vs `af03df9`. | Note only: the file no longer matches the accepted manifest's `working_code_sha256`; this is expected for an approved message change and does not affect outputs. |
| VG-1 | Verification gap | CLOSED_AND_INDEPENDENTLY_VERIFIED | §5: own baseline, corrected and repeat full-data runs; 10/10 byte-identical across 7 sources. | None |
| VG-2 | Verification gap | CLOSED_AND_INDEPENDENTLY_VERIFIED | §7: `coverage 7.18.0` in a scratch venv (no project dependency change). Baseline and corrected identical. | Not configured in CI (non-blocking) |
| VG-3 | Verification gap | PARTIALLY_RESOLVED | §6: 29/29 manifest hashes, all counts recomputed, golden/R10 tests pass, full report regeneration performed. | Regenerated report differs from accepted artifact (REV-003). |

**Totals:** original findings — 5 closed (REV-001, 004, 005, 008, 009), 3 partially resolved
(REV-002, 006, 007), 1 not resolved (REV-003). Verification gaps — 2 closed (VG-1, VG-2),
1 partially resolved (VG-3). New confirmed defects — 2 (REV-010, REV-011).

## 3. New findings

### REV-010 — P2 — Frozen-template regression test is ineffective and correction evidence misreports restoration (CONFIRMED)

- **Artifacts:**
  - `tests/unit/test_research_phase_migration.py:117-124` (`test_frozen_template_and_external_provenance_are_preserved`)
  - `docs/research/research_phase_migration_mapping.csv:11` ("restored, frozen content preserved, pinned unit assertion")
  - `docs/research/research_phase_migration_historical_exceptions.csv:2`
  - `reports/implementation/research_phase_migration_corrections_report.md` (REV-003 row "RESOLVED_AND_VERIFIED")
  - `reports/implementation/research_phase_migration_verification_report.md` ("restored and are pinned")
- **Observed:** The test asserts only that the substring `"Several Step 08 acceptance items require additional validation"`
  appears in `report.py` source. That substring is present in the defective text, so the test
  passes while the emitted sentence is wrong (§6).
- **Expected:** A pin that fails on any deviation from the accepted text.
- **Impact:** The protection the correction claims does not exist; the closure evidence reports a
  defect as resolved.
- **Minimal correction:** Replace the substring check with an exact check. The cheapest exact
  pin needs no ignored data because `data/manifests/` is tracked: assert
  `sha256(report.py) == manifest["working_code_sha256"]["${REPO_ROOT}/src/mcp_history_security/data/histor/report.py"]`
  from `data/manifests/histor_step08_r1-review-fixes-20261127.json` (the same for `revisions.py`).
  Alternatively, extract the limitations string constant with `ast` and assert it equals the
  accepted sentence. Correct the mapping row, exception row and both reports.
- **Regression test:** The exact pin above must fail on `232e904` and pass after the fix.

### REV-011 — P2 — Default test suite and CI fail on a clean or shallow checkout (CONFIRMED, regression)

- **Artifacts:** `tests/unit/test_research_phase_migration.py:52-60` and `:73-101`; `.github/workflows/ci.yml` (`actions/checkout@v4` default depth 1, then `uv run pytest`).
- **Observed:**

  | Checkout (no local data) | Default suite result |
  | --- | --- |
  | `af03df9`, full clone | 100 passed, 6 skipped |
  | `6ffb1bc`, full clone | 102 passed, 6 skipped |
  | `232e904`, full clone | **1 failed**, 109 passed, 6 skipped (`assert output_root.is_dir()`, ignored data absent) |
  | `232e904`, depth-1 clone (CI-equivalent) | **2 failed** in migration tests (above, plus `git show af03df9:…` `CalledProcessError`) |

- **Expected:** Non-opt-in tests do not depend on git-ignored research data or on commits absent
  from a shallow clone; the repository's own data-dependent tests use `pytest.skip`.
- **Impact:** CI turns red on every push; the passing 110/116 results are only reproducible in the
  researcher's working copy.
- **Minimal correction:** In the relocation test, `pytest.skip` when the ignored directory is
  absent (or move it behind `HISTOR_GOLDEN`). In the blob test, skip when
  `git cat-file -e af03df9` / `0f76ec6` fails (or set `fetch-depth: 0` in CI, if the researcher
  approves a CI change).
- **Regression test:** Run the default suite in a fresh `git clone --depth 1` without `data/`:
  expect 0 failures.

## 4. Independent test results

Environment: macOS (darwin), Python 3.14.6 (`.venv`), pytest 9.2.0, ruff 0.17.6, uv 0.13.10.
Opt-in variables: `HISTOR_GOLDEN=1`,
`HISTOR_AUDIT_OUT="/Users/mohammadmubashir/Drive/MS Thesis System/stage2_histor_audit/out"`.

| Check | Original baseline | First migration | Corrected (independent) |
| --- | --- | --- | --- |
| Default tests passed (researcher working copy) | 100 | 102 | **110** |
| Default tests skipped | 6 | 6 | **6** (all `set HISTOR_GOLDEN=1`) |
| Opt-in tests passed | 106 | 108 | **116** (also 116 with Codex's `HISTOR_AUDIT_OUT=data/interim/histor/audit-reproduction`) |
| Opt-in tests skipped | 0 | 0 | **0** |
| Default suite, clean checkout without local data | 100 / 6 skipped | 102 / 6 skipped | **1 failed** (depth 1: 2 failed) — REV-011 |
| Migration + feasibility unit tests | — | — | 14 passed |
| Ruff lint (`ruff check --no-cache .`) | Passed | Passed | **Passed** |
| Ruff format (`ruff format --check --no-cache .`) | Passed | Passed | **Passed** (117 files) |
| Coverage (line / branch, with opt-ins) | Not measured | Not measured | **66.27 % / 60.25 %** (baseline identical) |
| Canonical CLI: `--help`; missing args | — | — | exit 0, lists 4 args; exit 2 "required" |
| Canonical CLI: full-data run | — | — | exit 0, ~36 s (§5) |
| Retired module import | — | — | `ModuleNotFoundError` (correct) |
| Package import walk | — | 36/36 | **36/36** |
| Relative Markdown links | — | 28/28 | **30/30** |
| Pre-existing scientific tests changed vs baseline | — | No | **No** (only the renamed feasibility test's import lines) |

The 110/116 counts match the figures Codex reported in its session summary. Codex's own
verification report states 109/115 (stale; REV-002).

## 5. Full-data scientific equivalence (VG-1) and determinism

**Setup.** Isolated clones: `git clone --no-hardlinks` then detached checkout of `af03df9` and
`232e904` in the session scratchpad. Read-only symlinks provided the same `data/raw/histor` and
`data/interim/histor/{eligibility,indexed}`. The index is opened `?mode=ro`. Outputs went to new
scratch directories. Input SHA-256 values were recorded before the runs and re-verified (7/7
unchanged) afterwards. They match the r4 manifest's `inputs_sha256`:

| Input | SHA-256 |
| --- | --- |
| `data/raw/histor/2026-11-16/changes.jsonl` | `4a7b52b347ff69d441a2a24fe827b545c05e3dd23ccf245e5ab45d6e32b34c42` |
| `…/classifications.jsonl` | `d6181212c4734d41341d394e4d8d9f1db0a6fc16cad2151f88edad73b6e9cad0` |
| `…/scans.jsonl` | `7bd7894c2f416bcc3efc86e638787e7c4325a37f9d8fce9adbe7068258059a6a` |
| `…/toolsets.jsonl` | `a2314ff3e92aaffb80257a7be8ae496066541fc98dffc5c62cd8d7d80a25fba6` |
| `…/r1-review-fixes-20261127/scanner.parquet` | `86f9e4f793e94f156f8dd9bfde2dc17574b9c51c60847bf3c08b2b4015a29de0` |
| `…/r1-review-fixes-20261127/tool_eligibility.parquet` | `7e48d5bff17b647f4081c321ea31b1ecb2e72b0fe88529950e91927b685fb615` |
| `data/interim/histor/indexed/definitions-step08-offset.sqlite` | `a895a94ad882c0b45b52814695a4df1d9735c9fc578bf5c9f8d5997d4b0c1efb` |

**Commands** (run from each clone; `PY=.venv/bin/python` of the repository):

```bash
ARGS=(--eligibility-dir data/interim/histor/eligibility/r1-review-fixes-20261127
      --raw-dir data/raw/histor/2026-11-16
      --index data/interim/histor/indexed/definitions-step08-offset.sqlite)
# baseline af03df9
PYTHONPATH="$PWD/src" "$PY" pipelines/analyze_step09_0.py "${ARGS[@]}" --output-dir "$SCRATCH/out-baseline"
# corrected 232e904, twice
PYTHONPATH="$PWD/src" "$PY" pipelines/histor_labeling_feasibility.py "${ARGS[@]}" --output-dir "$SCRATCH/out-corrected"
PYTHONPATH="$PWD/src" "$PY" pipelines/histor_labeling_feasibility.py "${ARGS[@]}" --output-dir "$SCRATCH/out-corrected-repeat"
```

Module resolution was confirmed to load each clone's own `src` (`step09.py` vs
`labeling_feasibility.py`). All three runs exited 0 and printed the identical summary:
10,418 eligible targets, 10,418 verified mappings, 0 discrepancies, 10 new WARDEN block and
374 new advise findings, publisher-extended max-k 10/10, review scenarios 2,892 / 8 / 8 / 8.

**Inventory.** Each run emits exactly 11 files: the 10 analytical artifacts and `manifest.json`.
No other scientific output exists. The r4 `histor_labeling_feasibility_report.md` is
hand-authored; no code generates it.

| Artifact (same filename in all runs) | SHA-256 (baseline = corrected = repeat = r3 = r4 = r5 = Codex claim) | Status |
| --- | --- | --- |
| `classifier_coverage.csv` | `5f7b9c4ddeb91268cacbb09ee03ecb8f86560dfa87d7d2eff5ff7325b697b803` | IDENTICAL |
| `grouping_comparison.csv` | `ced3a5f35d5ffb6373b0a60c670c78cc623c43c81a6ea51a562ee79c755e971e` | IDENTICAL |
| `hidden_character_analysis.csv` | `5256bfc4eda18d1793978844909e7757f65eb65076b8cd4787de9cad22fb99a0` | IDENTICAL |
| `publisher_distribution.csv` | `422aee044694e3c3f1a0be2583ed7f99974147f4c8879759114f57b4a778f03d` | IDENTICAL |
| `review_workload_estimate.csv` | `ada7b24a0183a90bfa2974df33b865c3688dd060d430ac009988752c2f833a72` | IDENTICAL |
| `screening_overlap.csv` | `df235d9674e7b88f979e9069f7f9557114f6c429f648fc1d2aec7d8a6e7f1b35` | IDENTICAL |
| `summary.json` | `73e79c49456951d2852221f63046870e66e7f16efaaa382fe6b5a9c1fe33ba6b` | IDENTICAL |
| `target_mapping_verification.parquet` (10,418 rows, 12 columns) | `a0c2aae52a73cb99538515ba27fca851d074644bbaedf516a1b94b590d762642` | IDENTICAL |
| `target_screening_evidence.parquet` (10,418 rows, 25 columns) | `644a13742d76593b567ddf9f40d2a53a0709cd81c2e9165b4ba2fa0ebb3980e8` | IDENTICAL |
| `warden_target_analysis.csv` | `e71f12a57b3f383093f1f1286c55d8158daee769e815764362ba36d81b6b843a` | IDENTICAL |

Because the artifacts are byte-identical, every contained value is identical: record
identities, fixed target change IDs, before/after digests and definition hashes, eligible k,
group and cluster membership, WARDEN and classifier evidence, hidden-character status, coverage
statistics, publisher concentration, grouping comparison and workload estimates. No
normalization was applied to any analytical artifact.

**Manifests.** `outputs_sha256`, `inputs_sha256`, `parameters` (`minimum_k 5`,
`publisher_threshold_groups 300`), `status` and `snapshot` are equal across all three runs. The
only differences are (a) key `step08_source` (baseline) vs `eligibility_source` (corrected), with
the identical value `data/interim/histor/eligibility/r1-review-fixes-20261127`, and
(b) `git_revision` (`af03df9…` vs `232e904…`); `working_tree_status` is `[]` in all three. After
normalizing only (a) and (b), all three manifests and the historical r4 manifest are equal.

**Determinism:** corrected vs corrected-repeat are byte-identical for all 10 artifacts, and the
manifests are identical apart from nothing (same revision).

## 6. Phase 02 reproducibility (VG-3) and the frozen template (REV-003)

Evidence levels, kept separate:

1. **Accepted artifact inspection / cryptographic integrity.** Accepted manifest
   `data/manifests/histor_step08_r1-review-fixes-20261127.json` (`processing_version
   step08-r1-v1`, `git_revision 166e55c`): **19/19 outputs and 10/10 sources match (the 29
   hashes)**, plus 128/128 auxiliary inputs (audit parts, rescan, histories, definition index).
2. **Independent aggregation** from `tool_eligibility.parquet` (215,945 unique identities), with
   my own union-find over `server_id` ∪ `cluster_id`:

   | min k | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
   | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
   | Eligible tools | 208,966 | 46,271 | 19,638 | 10,418 | 5,943 | 3,911 | 2,744 | 2,067 | 1,676 |
   | Primary groups | 12,152 | 5,800 | 3,009 | 1,805 | 1,171 | 787 | 573 | 433 | 329 |

   k≥5: 8,946 remote, 1,345 npm, 127 PyPI; 9,806 representatives (both flags agree).
   Remote-only k≥10: 1,643 tools, 316 groups. **All match.**
3. **Code identity.** Every module in the manifest's `working_code_sha256` matches `232e904`
   except `report.py` and `prepare_histor.py`. `revisions.py` matches again (REV-008 closed).
4. **Fixture/golden tests.** 116/116 opt-in tests pass, including golden 20/20 and R10 counts.
5. **Full-data report regeneration — performed.** `prepare_histor.py --research-report` with
   the documented arguments, the accepted run directory as input, and output to scratch:

   | Code | Regenerated `histor_eligibility_report.md` SHA-256 | vs accepted `5c089e07…` |
   | --- | --- | --- |
   | `af03df9` | `5c089e07857cac9665aa6b8f6552c4be062e51ef3e616d320d18e9b4db11fda5` | **identical** |
   | `232e904` | `995dbd294efe1c2fb8fcfad2d095193e90e4a111ac2b31f838dde485b29cc9f9` | **differs** (line 438 only) |

   Emitted sentence at `232e904` (`src/mcp_history_security/data/histor/report.py:1128-1130`):
   "Several Step 08 acceptance items require additional validation **validation** and
   independent review before this report can be treated as final." The correction restored
   line 1128 and left the original line 1129 (`"validation and independent review…"`) in place.
   The fix is to restore line 1129 to the baseline literal `"and independent review before this report can be treated as "`.
6. **Full-pipeline reproduction** (history reconstruction through manifest): **not performed**.
   It is not needed: every calculation module is byte-identical to the accepted manifest's code
   hashes, and the accepted outputs are byte-verified.

## 7. Coverage (VG-2)

Codex's limitation was real for the declared environment (`coverage` and `pytest-cov` are absent,
not configured in `pyproject.toml` or CI, and an offline install fails). It was not a hard
blocker: `uv pip install coverage` (7.18.0) into a scratch venv, used through `PYTHONPATH`,
measured both revisions without touching project dependencies.
Command: `coverage run --branch --source=<clone>/src,<clone>/pipelines -m pytest -q`.

| Revision | Suite | Line | Branch |
| --- | --- | --- | --- |
| `af03df9` | default | 65.22 % (2,115/3,243) | 59.05 % (887/1,502) |
| `af03df9` | opt-in | 66.27 % (2,149/3,243) | 60.25 % (905/1,502) |
| `232e904` | default | 65.22 % (2,115/3,243) | 59.05 % (887/1,502) |
| `232e904` | opt-in | 66.27 % (2,149/3,243) | 60.25 % (905/1,502) |

Migration-relevant files: `labeling_feasibility.py` 38.0 % line / 25.0 % branch (same as
`step09.py` at baseline); CLI 0 % in-process (exercised only by subprocess tests and my
full-data runs); `report.py` 13.1 % / 6.2 %. The limitations paragraph in `report.py` is never
executed by any test, which is why REV-003 and REV-010 went undetected.

## 8. Final naming audit

Pattern `[Ss]tep[ _.-]?0?[0-9]+(\.[0-9]+)?|STEP_?0?[0-9]+|step09|run_step|analyze_step` over
all tracked files: 216 lines in 42 files. Filenames: 20 tracked (all historical `histor_step08_*`,
`step08-claude/*`, the accepted manifest, `step08_specification.md`). Ignored on disk:
`*-step08.parquet` intermediates, `definitions-step08-offset.sqlite`, and orphan bytecode
`__pycache__/step09*.pyc` / `test_step09*.pyc`.

| Classification | Occurrences on active surfaces (src, pipelines, configs, tests, active docs) |
| --- | --- |
| Active naming defect | **0** |
| Approved historical exception (listed) | `report.py:1128` frozen template; historical reports; historical manifests; accepted manifest; `step08_specification.md` |
| Approved historical exception (legitimate, **not listed** in the exception inventory — REV-006) | `manifest.py:287` `processing_version "step08-r1-v1"`; `definitions-step08-offset.sqlite` path in `data_preparation.md:36` and commands; `*-step08.parquet`; `histor_step08_*` and `step08-claude/*` reviews linked from `research_progress.md:10` and `data_preparation.md:170`; `development_environment.md:7`, `research_roadmap_governance.md` (historical reports) |
| Migration traceability | Roadmap legacy mapping table, naming-convention examples ("formerly Step 09.0"), ADR 006/007, mapping and exception CSVs, migration spec and reports, test absence assertions, test docstrings citing Step 08 review findings |
| External source identifier | `05_revision_substance.py`, `_TRIVIAL_05`, stage-2 audit `01`–`06` paths |
| Unrelated | Orphan `.pyc` caches (git-ignored; Python does not import sourceless files from `__pycache__`; the retired import raises `ModuleNotFoundError`) |

Obsolete active filenames: 0. Obsolete active directories: 0 (`step09_0/` absent).
Compatibility wrappers or aliases (`run_step09`, `histor.step09`, `sys.modules[`, module
`__getattr__`): 0 outside test absence assertions. Tracked symlinks: 0. Duplicate
implementations: 0.

## 9. Relocated artifact integrity

The directory holds 43 files (r2: 10, r3: 10, r4: 12, r5: 11). Codex's pre-move list
(`/private/tmp/step09_0_before_sha256.txt`, written 2026-12-02 22:12) has 43 entries.

- **43/43** current files match the pre-move hashes after applying the two documented path
  mappings (`step09_0/ → labeling_feasibility/`, `step09_0_feasibility_report.md →
  histor_labeling_feasibility_report.md`). Missing: 0. Extra: 0. Changed: 0.
- **Independent of Codex:** 20/20 analytical files in r4 and r5 match the `outputs_sha256`
  their manifests recorded at execution time (2026-12-01 22:40/22:42). The r3 analytical files
  equal r4/r5. File modification times (2026-12-01 22:37–22:42) are preserved.
- Historical manifests are unchanged (they are included in the 43) and keep `step08_source`,
  `git_revision 0528104` and the original `working_tree_status`.
- r2 differs from r3–r5 in `grouping_comparison.csv` and `summary.json`. This is a pre-existing
  earlier run, not a relocation change (its pre-move hashes match).

The full per-file table is in Appendix A, so this evidence survives the deletion of
`/private/tmp`.

**Protected-inventory scope.** The tracked-but-ignored integrity CSV
`reports/implementation/research_phase_migration_artifact_integrity.csv` was **not expanded**:
it is still the 62-row file dated 2026-12-01 23:00. Codex's expanded evidence consists of the
two `/private/tmp` hash lists plus the mapping. This review independently covers raw sources
(10), accepted Phase 02 outputs (19) and auxiliary inputs (128, including the definition index),
the accepted manifest, Activity 03.01 outputs (43), historical reports (blob comparison) and
the golden-test datasets (through the passing golden suite). `reports/data_quality/*` is
unchanged by the diff, but its hashes were not separately inventoried.

## 10. Historical evidence and governance

- Historical reports: §2, REV-001. The implementation report's historical body still names the
  r3 directory as the produced output. That is what the original said, so it is preserved
  faithfully.
- Phase 02 accepted manifest and all ADRs 001–006, AGENTS.md, CLAUDE.md, README, configs,
  `pyproject.toml`, `uv.lock`, Makefile and `data/manifests/`: unchanged vs `af03df9`.
- Research progress (`docs/research/research_progress.md`): Phase 02 COMPLETED; Phase 03
  IN_PROGRESS; Activity 03.01 **VERIFICATION_INCOMPLETE**, requiring independent review and owner
  acceptance; Activity 03.02 **NOT_STARTED**. This correctly keeps migration correctness separate
  from scientific acceptance of 03.01.

## 11. Migration regression test assessment (REV-007)

| Required area | Status at `232e904` |
| --- | --- |
| Repository-wide legacy naming scan | **Missing** |
| Explicit historical exception allowlist | CSV exists; **no test consumes it** |
| Old entry point removal | Covered (4 hardcoded paths) |
| No compatibility wrappers | Partial (file absence only; no alias or re-export scan) |
| Canonical CLI execution | Covered (`--help`, missing arguments) |
| Invalid CLI input | Covered (missing arguments → exit 2) |
| Historical evidence preservation | **Covered well** (exact blob-prefix equality) |
| Path and reference integrity | Missing |
| Mapping completeness | Weak (substring presence; no diff reconciliation) |
| Approved roadmap preservation | Partial (phase headings and selected rows) |
| Frozen Phase 02 template | **Ineffective** (REV-010) |
| Metadata key migration | Source-text check; behavior confirmed by my full-data runs |
| Artifact relocation integrity | Existence only; no hash check, although r4/r5 manifests make one cheap |
| Scientific output equivalence | Missing (an opt-in check is reasonable but not mandatory) |
| Current research status integrity | Missing |

No pre-existing scientific test was weakened; no golden expectation changed. Two tests are not
robust to a clean checkout (REV-011). To close REV-007, add only what the open defects show is
needed: the exact template pin (REV-010), CI robustness (REV-011), and a small allowlist-driven
scan over `src/ pipelines/ configs/ tests/ docs/methodology` that reads the exception CSV. The
others are optional.

## 12. Regression and scope-control audit of the correction change set

| Check | Result |
| --- | --- |
| Scientific logic changes | None. The only `src/` changes vs `af03df9` are the module rename, docstrings, one `ValueError` message, the function name, the metadata key and the `report.py` literal. |
| Metadata migration | Correct: producer only; no consumer of either key; value unchanged |
| Broken references | None (30/30 links; mapping paths resolve) |
| Manifest reconciliation | Correct: historical manifests untouched |
| New wrappers or duplicates | None |
| Canonical commands | Work (full-data run) |
| Directory relocation | Complete |
| Historical evidence modification | None beyond appended annotations |
| Overly broad exceptions | No — if anything the inventory is too narrow (REV-006) |
| Governance consistency | Consistent |
| Research progress | Correct, unchanged by corrections |
| Dependency changes | None |
| Architectural changes | None |
| Misleading verification evidence | **Yes**: REV-003 restoration claimed but false (REV-010); stale counts (REV-002) |
| New defects | REV-010, REV-011 |

## 13. Acceptance criteria matrix

| # | Criterion | Status | Evidence |
| --- | --- | --- | --- |
| 1 | Complete repository-wide naming audit | PASS | §8 |
| 2 | Approved roadmap preserved | PASS | Ten phases and activity table intact; governance item 8 added |
| 3 | Obsolete active filenames removed | PASS | §8 |
| 4 | Obsolete active directories removed | PASS | `step09_0/` absent; §9 |
| 5 | Python identifiers migrated correctly | PASS | `eligibility_source`; `run_labeling_feasibility` |
| 6 | Imports resolve | PASS | 36/36 |
| 7 | Canonical commands execute | PASS | Full-data run, `--help`, missing arguments |
| 8 | No legacy compatibility wrappers | PASS | §8 |
| 9 | No duplicate active implementations | PASS | §8 |
| 10 | Active documentation consistent | PASS | Headings migrated; links valid |
| 11 | Configuration references valid | PASS | Configs unchanged |
| 12 | Historical evidence preserved | PASS | REV-001 closed |
| 13 | Protected artifact contents unchanged | PASS | 29 + 128 manifest hashes; 43 relocated |
| 14 | Pre-migration baseline valid | PASS | `af03df9`; reproduces accepted report hash |
| 15 | Post-migration tests executed | PARTIAL | 110/116 pass locally; clean checkout fails (REV-011) |
| 16 | Migration regression tests adequate | PARTIAL | §11 |
| 17 | Golden scientific tests pass | PASS | 116/116 opt-in |
| 18 | Fixture execution equivalence | PASS | Identical pass sets and coverage, baseline vs corrected |
| 19 | Full-data execution equivalence | PARTIAL | 03.01: PASS (10/10). Phase 02 report regeneration: differs (REV-003) |
| 20 | Coverage measured where supported | PASS | §7 |
| 21 | Historical manifests reconciled | PASS | §5, §9 |
| 22 | Migration mapping complete | PARTIAL | REV-006 |
| 23 | Research progress accurate | PASS | §10 |
| 24 | No out-of-scope scientific changes | PARTIAL | No calculation changed; frozen accepted template still altered (REV-003) |
| 25 | Final legacy naming audit complete | PASS | §8 |

**Totals: 25 criteria — 20 PASS, 5 PARTIAL, 0 FAIL, 0 NOT_VERIFIED, 0 NOT_APPLICABLE.**

## 14. Required corrections (minimal, ordered)

1. **REV-003:** In `src/mcp_history_security/data/histor/report.py:1129`, restore the literal to
   `"and independent review before this report can be treated as "`. Verify that
   `git diff af03df9 -- src/mcp_history_security/data/histor/report.py` is empty, and that
   regeneration (the §6 command) yields `5c089e07…`.
2. **REV-010:** Replace the substring assertion with an exact pin (SHA-256 of `report.py` and
   `revisions.py` vs the tracked accepted manifest's `working_code_sha256`, or an exact AST string
   comparison). Correct mapping row 11, exception row 2, and the REV-003 rows in both reports.
3. **REV-011:** Make the relocation test and the blob test skip cleanly when ignored data or
   historical commits are unavailable. Verify with a `git clone --depth 1` default-suite run.
4. **REV-002 / REV-006 (documentation only):** Correct the counts (110/116) and the status
   header; replace "accepted" with "recorded" for the 03.01 hashes; reference this review's
   Appendix A (or commit an equivalent tracked inventory) for pre/post relocation hashes; add the
   migration specification to the mapping; add the unlisted legitimate exceptions (§8); and make
   `verification_method` cells name only tests that exist.

A narrow re-review of the fix diff is then sufficient: rerun §6 regeneration, a clean-clone
default suite, and inspect the documentation edits. VG-1, the relocation checks and the naming
audit do not need repeating unless `src/` changes beyond `report.py`.

## 15. Research readiness

1. **All nine original findings resolved?** No. Five closed, three partially resolved, one
   (REV-003) not resolved.
2. **Naming migration complete?** Yes. Zero unexplained active legacy naming; no wrappers,
   duplicates or obsolete entry points.
3. **Historical records truthful and preserved?** Yes for reports, manifests and artifacts. The
   accepted Phase 02 report is preserved but not reproducible from current code (REV-003).
4. **Approved methodology unchanged?** Yes. All calculation modules are byte-identical to the
   accepted code hashes, and the 03.01 outputs are byte-identical.
5. **Relocated artifacts intact?** Yes, 43/43.
6. **Full-data equivalence independently verified?** Yes for Activity 03.01 (10/10, with a
   deterministic repeat). Phase 02 report regeneration differs by one duplicated word.
7. **Migration regression tests sufficient?** Not yet (REV-007 partial, REV-010, REV-011).
8. **Does any remaining limitation materially prevent acceptance?** Yes: REV-003, REV-010 and
   REV-011. They are small, mechanical and non-scientific, but they are confirmed defects, not
   limitations. Coverage availability is not a blocker; it has been measured.
9. **Can the researcher formally accept the migration now?** Not yet. Acceptance is appropriate
   after corrections 1–3 (and the documentation fixes in 4) pass a narrow re-review.
10. **Safe to proceed with the independent scientific review of Activity 03.01?** Yes, as a
    separate task. Its evidence base is now truthful (REV-001 closed), its outputs are verified
    equivalent and deterministic (VG-1), and its artifacts are intact. None of the open defects
    touch 03.01 inputs, code or outputs. Activity 03.02 must not begin until 03.01 has its own
    independent review and owner acceptance.

## 16. Residual risks and limitations

- The CI workflow itself was not executed; REV-011 is demonstrated with an equivalent clean
  depth-1 clone.
- The pre-move hash list was written by Codex. Independent corroboration exists for the 20
  r4/r5 analytical files (execution-time manifests) and, through equality, for r3. The r2 files,
  the r4 report and the two manifests rely on Codex's list plus preserved modification times.
- `reports/data_quality/*` was confirmed unchanged by `git diff`, not hash-inventoried.
- Owner acceptance of ADR 007's text is assumed from the researcher's stated decisions; the ADR
  records "researcher approved 2026-12-02".
- Scratch evidence (clones, outputs, coverage data) is in the session scratchpad and may be
  cleared. Every result needed to audit this review is recorded in this file.

## 17. Re-review log

| Date | Revision | Verdict |
| --- | --- | --- |
| 2026-12-02 | `6ffb1bc` | REQUIRES_CORRECTIONS (initial review) |
| 2026-12-02 | `232e904` | **REQUIRES_CORRECTIONS** (this re-review: REV-003 unresolved; new REV-010, REV-011) |
| 2026-12-03 | `232e904` + uncommitted corrections | Corrections for §14 items 1–4 **applied by this reviewer at the researcher's explicit request**. Because the reviewer authored them, they are **not self-approved**: a fresh independent review of the correction diff is required (CLAUDE.md). |

Verification of the 2026-12-03 corrections (executed, not an approval):

| Check | Result |
| --- | --- |
| `git diff af03df9 -- src/.../histor/report.py` | empty (byte-identical to baseline) |
| Phase 02 report regeneration (§6 command) | `5c089e07857cac9665aa6b8f6552c4be062e51ef3e616d320d18e9b4db11fda5`, identical to the accepted artifact |
| Default suite (working copy) | 111 passed, 6 skipped |
| Opt-in suite (`HISTOR_GOLDEN=1`, audit `out`) | 117 passed, 0 skipped |
| Default suite, clean full clone without data | 110 passed, 7 skipped, 0 failed |
| Default suite, depth-1 clone without data (CI-equivalent) | 109 passed, 8 skipped, 0 failed |
| Ruff lint / format | passed / passed |
| Mutation: `232e904` `report.py` restored | exact SHA-256 pin fails (as required) |
| Mutation: legacy names injected in `pipelines/` and `docs/methodology/` | allowlist naming scan fails, listing both lines |

Owner acceptance remains required.

## Appendix A — Relocated Activity 03.01 artifact hashes (durable record)

"= pre-move list" compares against Codex's `/private/tmp/step09_0_before_sha256.txt`. "= run
manifest" compares against the `outputs_sha256` recorded in that run's own `manifest.json` at
execution time (n/a where the run has no manifest entry for the file).

| # | Original path (under `data/interim/histor/`) | Canonical path (under `data/interim/histor/`) | Bytes | Current SHA-256 | = pre-move list | = run manifest |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `step09_0/r2-20261201/classifier_coverage.csv` | `labeling_feasibility/r2-20261201/classifier_coverage.csv` | 237 | `5f7b9c4ddeb91268cacbb09ee03ecb8f86560dfa87d7d2eff5ff7325b697b803` | yes | n/a |
| 2 | `step09_0/r2-20261201/grouping_comparison.csv` | `labeling_feasibility/r2-20261201/grouping_comparison.csv` | 144 | `6457fbe28db950f1dbc549f6d314045c0af7a16d3ea35ff4804c97cd8d2261df` | yes | n/a |
| 3 | `step09_0/r2-20261201/hidden_character_analysis.csv` | `labeling_feasibility/r2-20261201/hidden_character_analysis.csv` | 53 | `5256bfc4eda18d1793978844909e7757f65eb65076b8cd4787de9cad22fb99a0` | yes | n/a |
| 4 | `step09_0/r2-20261201/publisher_distribution.csv` | `labeling_feasibility/r2-20261201/publisher_distribution.csv` | 66764 | `422aee044694e3c3f1a0be2583ed7f99974147f4c8879759114f57b4a778f03d` | yes | n/a |
| 5 | `step09_0/r2-20261201/review_workload_estimate.csv` | `labeling_feasibility/r2-20261201/review_workload_estimate.csv` | 185 | `ada7b24a0183a90bfa2974df33b865c3688dd060d430ac009988752c2f833a72` | yes | n/a |
| 6 | `step09_0/r2-20261201/screening_overlap.csv` | `labeling_feasibility/r2-20261201/screening_overlap.csv` | 70 | `df235d9674e7b88f979e9069f7f9557114f6c429f648fc1d2aec7d8a6e7f1b35` | yes | n/a |
| 7 | `step09_0/r2-20261201/summary.json` | `labeling_feasibility/r2-20261201/summary.json` | 380 | `54245e0c8a0db02b86316ab468ba7b2d3390b02209695127322fca5da724a499` | yes | n/a |
| 8 | `step09_0/r2-20261201/target_mapping_verification.parquet` | `labeling_feasibility/r2-20261201/target_mapping_verification.parquet` | 1131240 | `a0c2aae52a73cb99538515ba27fca851d074644bbaedf516a1b94b590d762642` | yes | n/a |
| 9 | `step09_0/r2-20261201/target_screening_evidence.parquet` | `labeling_feasibility/r2-20261201/target_screening_evidence.parquet` | 526681 | `644a13742d76593b567ddf9f40d2a53a0709cd81c2e9165b4ba2fa0ebb3980e8` | yes | n/a |
| 10 | `step09_0/r2-20261201/warden_target_analysis.csv` | `labeling_feasibility/r2-20261201/warden_target_analysis.csv` | 128 | `e71f12a57b3f383093f1f1286c55d8158daee769e815764362ba36d81b6b843a` | yes | n/a |
| 11 | `step09_0/r3-20261201/classifier_coverage.csv` | `labeling_feasibility/r3-20261201/classifier_coverage.csv` | 237 | `5f7b9c4ddeb91268cacbb09ee03ecb8f86560dfa87d7d2eff5ff7325b697b803` | yes | n/a |
| 12 | `step09_0/r3-20261201/grouping_comparison.csv` | `labeling_feasibility/r3-20261201/grouping_comparison.csv` | 1562 | `ced3a5f35d5ffb6373b0a60c670c78cc623c43c81a6ea51a562ee79c755e971e` | yes | n/a |
| 13 | `step09_0/r3-20261201/hidden_character_analysis.csv` | `labeling_feasibility/r3-20261201/hidden_character_analysis.csv` | 53 | `5256bfc4eda18d1793978844909e7757f65eb65076b8cd4787de9cad22fb99a0` | yes | n/a |
| 14 | `step09_0/r3-20261201/publisher_distribution.csv` | `labeling_feasibility/r3-20261201/publisher_distribution.csv` | 66764 | `422aee044694e3c3f1a0be2583ed7f99974147f4c8879759114f57b4a778f03d` | yes | n/a |
| 15 | `step09_0/r3-20261201/review_workload_estimate.csv` | `labeling_feasibility/r3-20261201/review_workload_estimate.csv` | 185 | `ada7b24a0183a90bfa2974df33b865c3688dd060d430ac009988752c2f833a72` | yes | n/a |
| 16 | `step09_0/r3-20261201/screening_overlap.csv` | `labeling_feasibility/r3-20261201/screening_overlap.csv` | 70 | `df235d9674e7b88f979e9069f7f9557114f6c429f648fc1d2aec7d8a6e7f1b35` | yes | n/a |
| 17 | `step09_0/r3-20261201/summary.json` | `labeling_feasibility/r3-20261201/summary.json` | 449 | `73e79c49456951d2852221f63046870e66e7f16efaaa382fe6b5a9c1fe33ba6b` | yes | n/a |
| 18 | `step09_0/r3-20261201/target_mapping_verification.parquet` | `labeling_feasibility/r3-20261201/target_mapping_verification.parquet` | 1131240 | `a0c2aae52a73cb99538515ba27fca851d074644bbaedf516a1b94b590d762642` | yes | n/a |
| 19 | `step09_0/r3-20261201/target_screening_evidence.parquet` | `labeling_feasibility/r3-20261201/target_screening_evidence.parquet` | 526681 | `644a13742d76593b567ddf9f40d2a53a0709cd81c2e9165b4ba2fa0ebb3980e8` | yes | n/a |
| 20 | `step09_0/r3-20261201/warden_target_analysis.csv` | `labeling_feasibility/r3-20261201/warden_target_analysis.csv` | 128 | `e71f12a57b3f383093f1f1286c55d8158daee769e815764362ba36d81b6b843a` | yes | n/a |
| 21 | `step09_0/r4-20261201/classifier_coverage.csv` | `labeling_feasibility/r4-20261201/classifier_coverage.csv` | 237 | `5f7b9c4ddeb91268cacbb09ee03ecb8f86560dfa87d7d2eff5ff7325b697b803` | yes | yes |
| 22 | `step09_0/r4-20261201/grouping_comparison.csv` | `labeling_feasibility/r4-20261201/grouping_comparison.csv` | 1562 | `ced3a5f35d5ffb6373b0a60c670c78cc623c43c81a6ea51a562ee79c755e971e` | yes | yes |
| 23 | `step09_0/r4-20261201/hidden_character_analysis.csv` | `labeling_feasibility/r4-20261201/hidden_character_analysis.csv` | 53 | `5256bfc4eda18d1793978844909e7757f65eb65076b8cd4787de9cad22fb99a0` | yes | yes |
| 24 | `step09_0/r4-20261201/manifest.json` | `labeling_feasibility/r4-20261201/manifest.json` | 2475 | `9464a2b62139c66d62dcf72bceb8ce6bd521b501732652d465a8d972be212e39` | yes | n/a |
| 25 | `step09_0/r4-20261201/publisher_distribution.csv` | `labeling_feasibility/r4-20261201/publisher_distribution.csv` | 66764 | `422aee044694e3c3f1a0be2583ed7f99974147f4c8879759114f57b4a778f03d` | yes | yes |
| 26 | `step09_0/r4-20261201/review_workload_estimate.csv` | `labeling_feasibility/r4-20261201/review_workload_estimate.csv` | 185 | `ada7b24a0183a90bfa2974df33b865c3688dd060d430ac009988752c2f833a72` | yes | yes |
| 27 | `step09_0/r4-20261201/screening_overlap.csv` | `labeling_feasibility/r4-20261201/screening_overlap.csv` | 70 | `df235d9674e7b88f979e9069f7f9557114f6c429f648fc1d2aec7d8a6e7f1b35` | yes | yes |
| 28 | `step09_0/r4-20261201/step09_0_feasibility_report.md` | `labeling_feasibility/r4-20261201/histor_labeling_feasibility_report.md` | 3682 | `7ef496ef42baab4f16332b5b1f91ccb6970c4e6ab13518df5d83beb76d44c771` | yes | n/a |
| 29 | `step09_0/r4-20261201/summary.json` | `labeling_feasibility/r4-20261201/summary.json` | 449 | `73e79c49456951d2852221f63046870e66e7f16efaaa382fe6b5a9c1fe33ba6b` | yes | yes |
| 30 | `step09_0/r4-20261201/target_mapping_verification.parquet` | `labeling_feasibility/r4-20261201/target_mapping_verification.parquet` | 1131240 | `a0c2aae52a73cb99538515ba27fca851d074644bbaedf516a1b94b590d762642` | yes | yes |
| 31 | `step09_0/r4-20261201/target_screening_evidence.parquet` | `labeling_feasibility/r4-20261201/target_screening_evidence.parquet` | 526681 | `644a13742d76593b567ddf9f40d2a53a0709cd81c2e9165b4ba2fa0ebb3980e8` | yes | yes |
| 32 | `step09_0/r4-20261201/warden_target_analysis.csv` | `labeling_feasibility/r4-20261201/warden_target_analysis.csv` | 128 | `e71f12a57b3f383093f1f1286c55d8158daee769e815764362ba36d81b6b843a` | yes | yes |
| 33 | `step09_0/r5-determinism-20261201/classifier_coverage.csv` | `labeling_feasibility/r5-determinism-20261201/classifier_coverage.csv` | 237 | `5f7b9c4ddeb91268cacbb09ee03ecb8f86560dfa87d7d2eff5ff7325b697b803` | yes | yes |
| 34 | `step09_0/r5-determinism-20261201/grouping_comparison.csv` | `labeling_feasibility/r5-determinism-20261201/grouping_comparison.csv` | 1562 | `ced3a5f35d5ffb6373b0a60c670c78cc623c43c81a6ea51a562ee79c755e971e` | yes | yes |
| 35 | `step09_0/r5-determinism-20261201/hidden_character_analysis.csv` | `labeling_feasibility/r5-determinism-20261201/hidden_character_analysis.csv` | 53 | `5256bfc4eda18d1793978844909e7757f65eb65076b8cd4787de9cad22fb99a0` | yes | yes |
| 36 | `step09_0/r5-determinism-20261201/manifest.json` | `labeling_feasibility/r5-determinism-20261201/manifest.json` | 2475 | `9464a2b62139c66d62dcf72bceb8ce6bd521b501732652d465a8d972be212e39` | yes | n/a |
| 37 | `step09_0/r5-determinism-20261201/publisher_distribution.csv` | `labeling_feasibility/r5-determinism-20261201/publisher_distribution.csv` | 66764 | `422aee044694e3c3f1a0be2583ed7f99974147f4c8879759114f57b4a778f03d` | yes | yes |
| 38 | `step09_0/r5-determinism-20261201/review_workload_estimate.csv` | `labeling_feasibility/r5-determinism-20261201/review_workload_estimate.csv` | 185 | `ada7b24a0183a90bfa2974df33b865c3688dd060d430ac009988752c2f833a72` | yes | yes |
| 39 | `step09_0/r5-determinism-20261201/screening_overlap.csv` | `labeling_feasibility/r5-determinism-20261201/screening_overlap.csv` | 70 | `df235d9674e7b88f979e9069f7f9557114f6c429f648fc1d2aec7d8a6e7f1b35` | yes | yes |
| 40 | `step09_0/r5-determinism-20261201/summary.json` | `labeling_feasibility/r5-determinism-20261201/summary.json` | 449 | `73e79c49456951d2852221f63046870e66e7f16efaaa382fe6b5a9c1fe33ba6b` | yes | yes |
| 41 | `step09_0/r5-determinism-20261201/target_mapping_verification.parquet` | `labeling_feasibility/r5-determinism-20261201/target_mapping_verification.parquet` | 1131240 | `a0c2aae52a73cb99538515ba27fca851d074644bbaedf516a1b94b590d762642` | yes | yes |
| 42 | `step09_0/r5-determinism-20261201/target_screening_evidence.parquet` | `labeling_feasibility/r5-determinism-20261201/target_screening_evidence.parquet` | 526681 | `644a13742d76593b567ddf9f40d2a53a0709cd81c2e9165b4ba2fa0ebb3980e8` | yes | yes |
| 43 | `step09_0/r5-determinism-20261201/warden_target_analysis.csv` | `labeling_feasibility/r5-determinism-20261201/warden_target_analysis.csv` | 128 | `e71f12a57b3f383093f1f1286c55d8158daee769e815764362ba36d81b6b843a` | yes | yes |
