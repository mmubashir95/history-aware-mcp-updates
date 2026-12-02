# Independent review — research phase naming migration

| Item | Value |
| --- | --- |
| Task ID | `research_phase_migration` |
| Implementation report | [research_phase_migration_verification_report.md](../implementation/research_phase_migration_verification_report.md) |
| Reviewed revision | `6ffb1bc0c20199b26932ca3d893da1ee6d364dac` (branch `migration`), clean working tree |
| Pre-migration baseline | `af03df96f4cd6a101b0246dc8122b75e501f012f` (`main`, "Document locked research roadmap") |
| Review date | 2026-12-02 |
| Reviewer role | Independent final reviewer (review-only; no production code, tests, data, or ADRs modified) |
| Research location | Repository maintenance under Phase 03 — HISTOR Data Labeling, Activity 03.01 — Labeling Feasibility Analysis. Not a research phase. |

## Verdict

**REQUIRES_CORRECTIONS** (CLAUDE.md vocabulary: **CHANGES REQUIRED**).

## 1. Executive summary

The migration commit is small: 14 files, 6 renames, 3 additions, 5 modifications. The core
engineering requirement is met. There are no compatibility wrappers, aliases, duplicate
implementations or obsolete entry points. The retired CLI path and module are absent. All
36 package modules import, and the canonical CLI runs. The scientific code is unchanged: the
renamed Activity 03.01 module is AST-identical to its predecessor once two documented renames
are normalized. Every other Phase 02 calculation module is byte-identical. All previously
reported Phase 02 results reproduce exactly from the accepted artifacts using independent
code. All 62 inventoried protected artifacts, and all 29 hashes recorded in the accepted
Phase 02 manifest, match.

Correction is still required, for these reasons:

1. **Historical evidence was rewritten with provenance that is not true (REV-001).** The
   Activity 03.01 implementation report now says the run produced
   `data/interim/histor/labeling_feasibility/r3-20261201/`, a directory that does not exist,
   using a command (`pipelines/histor_labeling_feasibility.py`) that did not exist when the
   run was made. The real outputs remain at `data/interim/histor/step09_0/`. The progress
   report preserved in commit `0f76ec6` was also rewritten.
2. **An out-of-scope change to the Phase 02 report generator (REV-003)** means a regenerated
   report will no longer match the accepted, hash-recorded `histor_eligibility_report.md`.
3. **The verification report misstates its own evidence (REV-002).** The integrity CSV is
   called "tracked", but it is git-ignored and was written about 23 hours before the
   migration commit. The two claimed canonical full-data runs went to `/private/tmp`
   directories that no longer exist. The golden-test skip was avoidable.
4. **There is a governance contradiction (REV-004).** The locked naming conventions, the
   roadmap and ADR 006 still say `step09_0_*` names are preserved and must not be renamed.
   No decision record captures the researcher's superseding complete-replacement directive.
5. **The migration is incomplete and its mapping does not cover everything changed
   (REV-005, REV-006).** The migration tests are too shallow to catch any of the above
   (REV-007).

## 2. Baseline identification

- `git log` shows one migration commit, `6ffb1bc`, directly on top of `af03df9`. The working
  tree was clean at the start, so nothing was uncommitted.
- The rejected compatibility-wrapper attempt was never committed. No commit on any branch
  contains both `analyze_step09_0.py` and `histor_labeling_feasibility.py`. `af03df9` still
  has only the legacy names, so it is the correct pre-migration baseline.
- The baseline and post-migration revisions were each cloned into an isolated scratch
  directory (`git clone --no-hardlinks` followed by a detached checkout). The researcher's
  working tree and Git refs were not changed. Read-only symlinks gave both clones the same
  `data/raw` and `data/interim`.

## 3. Change set under review (`git diff -M af03df9 6ffb1bc`)

| Status | Path | In migration mapping? |
| --- | --- | --- |
| R | `pipelines/analyze_step09_0.py` → `pipelines/histor_labeling_feasibility.py` | Yes |
| R | `src/.../histor/step09.py` → `src/.../histor/labeling_feasibility.py` | Yes |
| R | `tests/unit/test_step09.py` → `tests/unit/test_histor_labeling_feasibility.py` | Yes |
| R | `docs/research/step09_0_specification.md` → `histor_labeling_feasibility_specification.md` | Yes |
| R | `reports/implementation/step09_0_implementation.md` → `histor_labeling_feasibility_implementation.md` | Yes |
| R | `reports/implementation/step09_0_progress.md` → `histor_labeling_feasibility_progress.md` | Yes |
| M | `docs/research/research_progress.md` (two link updates) | No (mentioned in report) |
| M | `src/.../histor/report.py` (Phase 02 report text) | **No** |
| M | `src/.../histor/revisions.py` (comment only) | **No** |
| M | `pipelines/prepare_histor.py` (runtime print string) | **No** |
| A | `docs/research/research_phase_migration_mapping.csv`, `..._specification.md` | n/a |
| A | `reports/implementation/research_phase_migration_verification_report.md` | n/a |
| A | `tests/unit/test_research_phase_migration.py` | n/a |

The following are unchanged between baseline and reviewed revision: `configs/`,
`pyproject.toml`, `uv.lock`, `Makefile`, CI, the roadmap, the naming conventions, all ADRs,
`AGENTS.md`, `CLAUDE.md`, `README.md` and `data/manifests/`. No directories were renamed.
Phase association is correct: the renamed items map to Phase 03 / Activity 03.01 (legacy
Step 09.0), not Phase 09. Step 08 material is described as Phase 02, not Phase 08.

## 4. Commands executed (independent)

| # | Command (abbreviated) | Result |
| --- | --- | --- |
| 1 | `git diff -M --name-status af03df9 6ffb1bc`; full diff read | 14 files; see §3 |
| 2 | `.venv/bin/python -m pytest -q` (repo working tree) | **102 passed, 6 skipped** (all skips: `set HISTOR_GOLDEN=1`) |
| 3 | Same, baseline clone at `af03df9` (`PYTHONPATH=<clone>/src`) | **100 passed, 6 skipped** |
| 4 | Same, post clone at `6ffb1bc` | **102 passed, 6 skipped** |
| 5 | `HISTOR_GOLDEN=1 HISTOR_AUDIT_OUT=<stage2_histor_audit/out> python -I -m pytest -rA`, baseline clone | **106 passed, 0 skipped** |
| 6 | Same, post clone | **108 passed, 0 skipped**. Golden 20/20, R10 05/04 counts, block-tier 403/372, report-text, R1 identity and end-to-end all pass |
| 7 | `ruff check --no-cache .` (baseline, post, working tree) | All checks passed (×3) |
| 8 | `ruff format --check --no-cache .` (baseline / post / working tree) | 111 / 114 / 114 files already formatted |
| 9 | Coverage | **Not measured.** `coverage` and `pytest-cov` are absent from the environment and not configured in `pyproject.toml` or CI; an offline install failed (not cached), and a scratch-venv network install stalled and was stopped |
| 10 | `python -I pipelines/histor_labeling_feasibility.py --help`; run with no args | Help exits 0 and lists the 4 required arguments, unchanged from baseline; missing args give an argparse error |
| 11 | `python -I pipelines/analyze_step09_0.py`; `import ...histor.step09` | File not found; `ModuleNotFoundError` (correct) |
| 12 | `pkgutil.walk_packages` import of every module | 36 modules, 0 failures; only `run_labeling_feasibility` exposed |
| 13 | AST structural comparison, old vs new (scratch tool, docstrings stripped, explicit rename map) | Module, CLI and unit test: **STRUCTURALLY_IDENTICAL**. `revisions.py`: identical. `report.py` and `prepare_histor.py`: one string literal differs in each |
| 14 | SHA-256 of all 62 rows in the integrity CSV vs. current files | 62/62 match |
| 15 | Baseline blob hashes (`git show af03df9:<path>`) for the 23 tracked inventory rows | 23/23 match the CSV's pre-migration values |
| 16 | Accepted Phase 02 manifest `data/manifests/histor_step08_r1-review-fixes-20261127.json` (written at `166e55c`) vs. current files | 19/19 outputs and 10/10 raw sources match |
| 17 | Independent recomputation from `tool_eligibility.parquet`, with my own union-find over `server_id` and `cluster_id` | See §8; every reference value matches |
| 18 | Recorded pre-migration 03.01 runs `r3`, `r4`, `r5-determinism` | 10/10 analytical files byte-identical across all three runs |
| 19 | Relative-link check of all tracked `*.md` files | 28 links, 0 broken |
| 20 | Repository-wide legacy-pattern scan (§5) | 136 lines / 38 files, classified |
| 21 | Full-data before/after run of the feasibility workflow into scratch directories | **Not executed.** The session's permission classifier denied it (see §10) |

## 5. Independent naming audit

Pattern: `[Ss]tep[ _.-]?0?[0-9]+(\.[0-9]+)?|STEP_?0?[0-9]+`, plus a second pass for
`step_`, `0N_*.py`, `stage-N` and retired path names. Line-level evidence is in
`reports/reviews/research_phase_migration_legacy_naming_audit.csv`. That CSV is git-ignored
by the existing `reports/reviews/**` rule, and is regenerable with the same pattern.

| Classification | Lines | Notes |
| --- | --- | --- |
| 1. Confirmed active naming defect | 3 | `labeling_feasibility.py:536` (`step08_source`); `docs/methodology/data_preparation.md:25,166` (active headings "Step 08 reproduction" and "Step 08 remediation") |
| 2. Intentionally preserved historical evidence | 96 | Historical reviews and implementation reports, the accepted manifest, ADRs 004/005, `step08_specification.md` (cited by three historical reviews), the frozen `processing_version: "step08-r1-v1"`, and the `definitions-step08-offset.sqlite` artifact path |
| 3. Migration traceability | 37 | Roadmap legacy mapping, naming conventions, ADR 006, "(formerly Step 09.0)", mapping CSV, migration spec and report, absence assertions, test docstrings citing Step 08 review findings |
| 4. Unrelated identifier | — | Stage-2 audit script identifiers (`05`, `04`, `stage-2`, `AUDIT_ROOT`, `trivial_05`) are external audit provenance, not research numbering; the step regex does not match them |
| 5. Ambiguous | 0 | |

**Filenames.** 20 tracked filenames contain `step`, and all of them are historical evidence:
`histor_step08_*` reports, `reports/reviews/step08-claude/*`, the Phase 02 manifest and
`step08_specification.md`. Ignored files present on disk include `*-step08.parquet`
intermediates and `definitions-step08-offset.sqlite`, which are historical and
hash-recorded. They also include the active Activity 03.01 output directory
**`data/interim/histor/step09_0/`** and its generated `step09_0_feasibility_report.md`. That
directory is neither migrated nor mapped (REV-005).

**Retired-path references.** Tracked references to retired paths appear only in the mapping
CSV and in the migration test's absence assertions, which is legitimate. No README, Makefile,
config, CI, AI-instruction or notebook reference was found. The `notebooks/` directory holds
only `.gitkeep` files.

## 6. Compatibility wrapper and duplicate audit

| Check | Result |
| --- | --- |
| Old and new entry points coexisting | None. `analyze_step09_0.py` and `step09.py` are absent from the tree and history-tip |
| Forwarding functions / aliases (`run_step09`, `sys.modules` aliasing, `__getattr__`, re-exports) | None (`git grep` and module `dir()`) |
| Symlinks preserving old names (tracked) | None (`git ls-files -s` mode 120000: none) |
| Duplicate implementations | None. Exactly one feasibility module and one CLI |
| Duplicate data directories for compatibility | None |

**Result: zero wrappers, aliases, duplicates or obsolete entry points.** This is
independently confirmed.

## 7. Scientific methodology preservation

- The only edits to `src/` and `pipelines/` are in five files. Every other module is
  byte-identical, including `changes`, `histories`, `revisions` (logic), `windows`,
  `eligibility`, `clusters`, `statistics`, `fields`, `scanner`, `classifications`, `metadata`,
  `assessment`, `output` and `manifest`.
- That covers tool identity (`serverId` + tool name), history reconstruction, the R1 version
  definition, substantive/trivial classification, hidden-character and monetary overrides,
  fixed target selection, window eligibility, duplicate clustering, primary grouping,
  distributions, max-K, WARDEN evidence and HISTOR classifier analysis. None of their code
  changed (ADRs 002–005 are unchanged too).
- `labeling_feasibility.py` is AST-identical to `step09.py` after normalizing
  `run_step09`→`run_labeling_feasibility` and one `ValueError` message. Parameters
  (`minimum_k=5`, `publisher_threshold_groups=300`), output filenames and the manifest
  schema are unchanged.
- **Non-calculation behavior changes:** the generated Phase 02 report sentence (REV-003) and
  the `prepare_histor.py` no-stage message (REV-009).

**Conclusion:** no scientific calculation changed.

## 8. Previously verified research results

These values were recomputed independently from
`data/interim/histor/eligibility/r1-review-fixes-20261127/tool_eligibility.parquet`
(215,945 unique identities, no duplicate keys):

| min k | Eligible tools (recorded / recomputed) | Primary groups (recorded / recomputed) |
| --- | --- | --- |
| 2 | 208,966 / 208,966 | 12,152 / 12,152 |
| 3 | 46,271 / 46,271 | 5,800 / 5,800 |
| 4 | 19,638 / 19,638 | 3,009 / 3,009 |
| 5 | 10,418 / 10,418 | 1,805 / 1,805 |
| 6 | 5,943 / 5,943 | 1,171 / 1,171 |
| 7 | 3,911 / 3,911 | 787 / 787 |
| 8 | 2,744 / 2,744 | 573 / 573 |
| 9 | 2,067 / 2,067 | 433 / 433 |
| 10 | 1,676 / 1,676 | 329 / 329 |

The k≥5 population is 8,946 remote, 1,345 npm and 127 PyPI tools, with 9,806 representatives
(`is_representative` and `representative` agree). Remote-only k≥10 is 1,643 tools in 316
groups. Every value matches.

Evidence levels, kept separate:

1. **Recorded artifact inspection:** done. The values above were recomputed by independent
   code from the accepted tables.
2. **Cryptographic content verification:** done. The tables themselves are byte-identical to
   the hashes in the accepted manifest written at `166e55c`, so record identity, target change
   IDs, digests, clusters, representatives and groups are all unchanged, not just the counts.
3. **Fixture-based execution equivalence:** done. The full test suite, including golden 20/20
   real identities and R10 count reproductions, passes identically on baseline and post.
4. **Full-data execution equivalence:** **not performed** for Phase 02 or Activity 03.01
   (§10). For Phase 02 this is low risk, because no calculation source changed. For 03.01,
   AST identity plus three byte-identical pre-migration runs is strong but indirect evidence.

## 9. Artifact integrity

| Measure | Result |
| --- | --- |
| Artifacts independently checked | 62 (integrity CSV) + 29 (accepted manifest; overlapping) + 1 (definition index, hash recorded before and after the session) |
| Unchanged | All |
| Relocated artifacts | None. No data artifact was relocated, so there was no hash reconciliation to do |
| Unexpected modifications | None to protected data. Two historical implementation reports were rewritten (REV-001); they were outside the inventory |
| Missing artifacts | None |

Inventory limitations:

- The CSV is git-ignored, untracked and dated 2026-12-01 23:00. That is about 23 hours before
  `6ffb1bc`, so its "post-migration" column was not computed on the reviewed revision. My own
  recomputation closes that gap for the files it lists.
- The inventory omits the Activity 03.01 outputs (`data/interim/histor/step09_0/**`), the
  definition index, `reports/data_quality/*`, the historical implementation reports (two of
  which the migration changed) and `docs/research/step08_specification.md`.
- It also includes `reports/reviews/.DS_Store`, which is not a research artifact.

**Manifest reconciliation:** the accepted Phase 02 manifest references only unrelocated
paths, and 29/29 hashes match. The 03.01 `r4` and `r5` manifests record the pre-migration
working tree (`step09.py`, `analyze_step09_0.py` untracked at `0528104`). That is consistent
with history, but the rewritten implementation report contradicts it (REV-001).

## 10. Verification limitations

- **VG-1. Full-data before/after execution of the feasibility workflow was not run.** I tried
  to run the baseline CLI (`analyze_step09_0.py`) and the canonical CLI twice, writing only to
  scratch directories. The session's permission classifier denied this. That matches the
  brief's caution against running unfinished Activity 03.01 functionality, so I did not work
  around it. Codex's claimed runs cannot be checked, because its `/private/tmp` outputs no
  longer exist. Substitute evidence is AST identity (§7) plus three byte-identical recorded
  pre-migration runs. If the researcher authorizes it, the comparison is a single command
  pair writing to scratch directories.
- **VG-2. Line and branch coverage were not measured** (command 9).
- **VG-3. The Phase 02 pipeline was not re-executed in full.** No calculation source
  changed. Report regeneration would differ by one sentence (REV-003).

## 11. Migration test quality

`tests/unit/test_research_phase_migration.py` has two tests. They check that hardcoded
filenames exist or are absent, and look for one substring in `research_progress.md`.

| Required test area | Covered? |
| --- | --- |
| Old active filenames removed | Partial: 3 hardcoded paths |
| Canonical filenames exist | Partial |
| No wrappers or aliases | No. No scan for `step09` imports, re-exports or forwarding |
| No duplicate entry points | No |
| Imports resolve | Indirectly, via the renamed unit test |
| Canonical CLI execution | No |
| Scientific parameters unchanged | No |
| Reference integrity | No. Would have caught REV-001 |
| Output equivalence | No |
| Protected artifact integrity | No |
| Manifest reconciliation | No |
| Roadmap / status preservation | No |
| End-to-end | No |

No existing test was weakened, and no golden expectation was modified (the
`test_histor_labeling_feasibility.py` assertions are AST-identical).

## 12. Acceptance criteria matrix

The same matrix is in `research_phase_migration_acceptance_review.csv`.

| Criterion | Status | Evidence |
| --- | --- | --- |
| Complete repository naming audit | PASS | §5; 136 lines classified, 0 ambiguous |
| Approved roadmap preserved | PASS | Roadmap, naming conventions and ADR 006 unchanged (`git diff --quiet`) |
| Obsolete active filenames removed | PARTIAL | Code and docs done; active 03.01 output dir and its report keep `step09_0` (REV-005) |
| Obsolete active directories removed | PARTIAL | `data/interim/histor/step09_0/` not migrated or mapped (REV-005) |
| Python identifiers migrated correctly | PARTIAL | Functions and modules done; `step08_source` key remains (REV-005) |
| Imports resolve | PASS | 36/36 modules |
| Canonical commands execute | PASS (help / arg validation) | Command 10; full run not executed (VG-1) |
| No legacy compatibility wrappers | PASS | §6 |
| No duplicate active implementations | PASS | §6 |
| Active documentation migrated | PARTIAL | `data_preparation.md` headings (REV-005); implementation report rewritten incorrectly (REV-001) |
| Configuration references valid | PASS | Configs unchanged; 0 broken links |
| Historical evidence preserved | FAIL | REV-001 |
| Protected artifact contents unchanged | PASS | §9 |
| Pre-migration test baseline established | PASS | Commands 3 and 5 |
| Post-migration tests executed | PASS | Commands 2, 4 and 6 |
| Migration regression tests adequate | FAIL | §11 |
| Golden scientific tests pass | PASS | 108/108 with all opt-ins, 0 skipped |
| Fixture execution equivalence verified | PASS | Identical pass sets baseline vs post (+2 new tests) |
| Applicable full-data equivalence verified | NOT_VERIFIED | VG-1 |
| Coverage measured where supported | NOT_VERIFIED | VG-2; not configured in the project |
| Historical manifests reconciled | PARTIAL | Phase 02 PASS; 03.01 report contradicts its manifests (REV-001) |
| Migration mapping complete | FAIL | REV-006 |
| Research progress accurate | PASS | 03.01 remains VERIFICATION_INCOMPLETE; Phase 02 COMPLETED with evidence |
| No out-of-scope scientific changes | PARTIAL | No calculation changes; Phase 02 report template changed (REV-003) |
| Final legacy naming audit complete | PASS | §5 |

## 13. Prioritized findings

The same findings are in `research_phase_migration_review_findings.csv`.

### REV-001 — P1 — Historical Activity 03.01 evidence rewritten with provenance that is not true (CONFIRMED)

- **Artifacts:**
  - `reports/implementation/histor_labeling_feasibility_implementation.md:9-16, 36-39`
  - `reports/implementation/histor_labeling_feasibility_progress.md:1, 14, 22`
- **Observed:**
  - The report says the runner `pipelines/histor_labeling_feasibility.py` "produced
    `data/interim/histor/labeling_feasibility/r3-20261201/`", and gives that as the
    execution command and output directory.
  - `ls` shows the directory does not exist. The actual outputs are in
    `data/interim/histor/step09_0/r3-20261201/`.
  - The r3/r4/r5 runs were made at `0528104` with the code untracked as `step09.py` and
    `analyze_step09_0.py`; the `r4` manifest `working_tree_status` confirms this. The
    canonical script did not exist then.
  - The "exact code change set" sentence was rewritten to name files that did not exist
    when the report was written.
  - The progress report was preserved deliberately in `0f76ec6` ("Preserve Step 09.0
    progress report"), but its title and text were rewritten.
- **Expected:** Historical records keep the commands and paths that were actually executed.
  A clearly marked annotation can give the canonical equivalent.
- **Impact:**
  - The evidence record for the current activity points to non-existent outputs and an
    unexecuted command.
  - It conceals previous naming and would mislead the pending independent review of
    Activity 03.01.
  - It violates the "historical records not silently rewritten" requirement.
- **Correction:** Restore the original command, output paths and code-set sentence verbatim,
  or annotate them as "historical command (pre-migration revision `0528104`/`db02f26`):
  … — canonical equivalent: …". Restore the progress report body (the filename may stay
  migrated if the researcher wants), or add a dated migration note instead of editing the
  text.
- **Regression test:** For every repository-relative path in backticks under
  `reports/implementation/*.md` that starts with `data/`, `pipelines/`, `src/` or `docs/`,
  assert that it exists, or that it is listed as historical in the migration mapping.

### REV-002 — P2 — Verification report misstates its evidence (CONFIRMED)

- **Artifact:** `reports/implementation/research_phase_migration_verification_report.md:10-12, 19-25, 35-38`
- **Observed:**
  - The integrity CSV is called "existing tracked". It is git-ignored (`.gitignore:233`),
    untracked, and timestamped 23 hours before the migration commit.
  - "Canonical run completed twice; 11 artifacts per run and all SHA-256 values matched"
    cannot be checked: the `/private/tmp` outputs are gone and no hashes are recorded.
  - Golden "5 passed, 1 skipped (missing `HISTOR_AUDIT_OUT`)": the audit directory exists
    locally, and all 6 pass when it is set.
  - "Updates the one active progress link" leaves out the edits to `report.py`,
    `revisions.py` and `prepare_histor.py`.
- **Impact:** The report presents unreproducible verification as evidence.
- **Correction:** Record the output hashes of the canonical runs in the report or a tracked
  file. Re-run with `HISTOR_AUDIT_OUT` set. Describe the CSV accurately and recompute it on
  the final revision. List every modified file.
- **Regression test:** None (documentation). Re-review against the corrected report.

### REV-003 — P2 — Out-of-scope change to Phase 02 report generator breaks byte reproducibility of an accepted artifact (CONFIRMED)

- **Artifact:** `src/mcp_history_security/data/histor/report.py:1128-1130`
- **Observed:** The generated sentence changed from "Several Step 08 acceptance items…" to
  "Several Phase 02 eligibility acceptance items…". The accepted
  `r1-review-fixes-20261127/histor_eligibility_report.md:438` (manifest SHA-256
  `5c089e07…`) contains the original text. The change is not in the migration mapping.
- **Expected:** Frozen Phase 02 output templates stay unchanged. A naming migration does not
  change generated research outputs.
- **Impact:** Regenerating the reviewed report no longer reproduces its recorded hash. No
  scientific value is affected.
- **Correction:** Revert the string. A wording change would need researcher approval and a
  new `processing_version`.
- **Regression test:** A unit test that renders the limitations paragraph and asserts it
  equals the accepted text, or an opt-in test that regenerates the report and compares its
  hash to the manifest.

### REV-004 — P2 — Locked governance documents contradict the implemented migration (CONFIRMED)

- **Artifacts:**
  - `docs/research/research_naming_conventions.md:36-40`
  - `docs/research/research_roadmap.md:227-229`
  - `docs/decisions/006_phase_wise_research_roadmap.md:36-41`
- **Observed:** These documents state that existing `step08_*` and `step09_0_*` names "are
  preserved … and are not renamed", and that scripts "must not be renamed solely for this
  migration". The migration renamed six `step09_0` and `step09` files. No ADR or amendment
  records the researcher's later complete-replacement directive.
- **Impact:** Two authoritative policies now conflict. Future sessions following the locked
  documents could reintroduce legacy names or challenge the migration.
- **Correction (researcher decision required):** Record the complete-replacement decision in
  a new ADR, or a researcher-approved amendment to ADR 006 and the naming conventions. It
  should name the historical exceptions. The reviewer does not edit locked documents.
- **Regression test:** Once the decision exists, a migration test asserting that the naming
  conventions list exactly the approved historical exceptions.

### REV-005 — P2 — Remaining active legacy naming (CONFIRMED)

- **Artifacts:**
  - `data/interim/histor/step09_0/` (ignored, active 03.01 outputs, including
    `step09_0_feasibility_report.md`)
  - `src/mcp_history_security/data/histor/labeling_feasibility.py:536` (`"step08_source"`)
  - `docs/methodology/data_preparation.md:25, 166`
- **Observed:**
  - The migration specification calls `step08_source` a "frozen historical output schema".
    But Activity 03.01 outputs are unaccepted (`executed_not_independently_approved`), so
    nothing about their schema is frozen.
  - The active methodology guide still uses "Step 08" headings.
- **Correction:**
  - Either migrate the 03.01 output directory (hash-reconciled, with mapping rows) or list it
    explicitly as a historical exception and keep its original paths in the reports.
  - Rename the key (for example `eligibility_source`) or document the exception with
    researcher approval.
  - Retitle the headings as "Phase 02 eligibility reproduction (legacy Step 08)".
- **Regression test:** A repository scan over `src/`, `pipelines/`, `configs/`, `tests/` and
  active docs for the legacy pattern, with an explicit allowlist file of approved historical
  exceptions.

### REV-006 — P2 — Migration mapping incomplete (CONFIRMED)

- **Artifact:** `docs/research/research_phase_migration_mapping.csv`
- **Observed:** The mapping has six rows, which is all the renames. It leaves out:
  - the modified `report.py`, `revisions.py`, `prepare_histor.py` and `research_progress.md`;
  - the 03.01 data directory and its report;
  - the explicit historical exceptions: `step08_specification.md`, the `histor_step08_*`
    and `step08-claude/*` reviews, the Phase 02 manifest, `definitions-step08-offset.sqlite`
    and `processing_version`.
- Some `integrity_status` values are inaccurate. "Assertions preserved" is true; "active
  references updated" hides the historical rewrite (REV-001).
- **Correction:** Add modification rows and an exceptions section with rationale.
- **Regression test:** Assert that the set of `original_path` values equals
  `git diff -M --name-status <baseline> HEAD` renames, and that every modified file is listed.

### REV-007 — P2 — Migration regression tests materially insufficient (CONFIRMED)

- **Artifact:** `tests/unit/test_research_phase_migration.py`
- **Observed:** See §11. Only hardcoded filename checks.
- **Correction:** Add these tests:
  - legacy-pattern scan with an allowlist (REV-005);
  - alias and wrapper scan (`step09`, `run_step09`, `sys.modules`);
  - CLI `--help` subprocess test;
  - path-reference integrity (REV-001);
  - mapping/diff reconciliation (REV-006);
  - roadmap phase/activity table equality;
  - the progress row for 03.01 being `VERIFICATION_INCOMPLETE`;
  - Phase 02 report-template pin (REV-003).

### REV-008 — P3 — Provenance removed from `revisions.py` comment (CONFIRMED)

- **Artifact:** `src/mcp_history_security/data/histor/revisions.py:61-63`
- **Observed:** "taken verbatim from the frozen stage-2 audit script
  `05_revision_substance.py`" became an ungrammatical sentence without the script name.
  `trivial_05` and "stage-2 audit 05's rule" were kept.
- **Impact:** Weakens traceability of the R1 rule to its frozen source. That script is an
  external audit artifact, not a legacy research step.
- **Correction:** Revert the comment. **Regression test:** None.

### REV-009 — P3 — `prepare_histor.py` no-stage message changed and inaccurate (CONFIRMED)

- **Artifact:** `pipelines/prepare_histor.py:738`
- **Observed:** The message now says "Phase 02 eligibility is not yet fully verified".
  Phase 02 is COMPLETED with owner acceptance (`0528104`). The sentence was stale before the
  migration, and the migration rewrote it without correcting it.
- **Correction:** Revert, or state the accurate status. **Regression test:** None.

## 14. Required corrections (ordered)

1. REV-001: restore the historical commands, paths and progress-report text, with annotations.
2. REV-003: revert the `report.py` sentence.
3. REV-004: researcher records the complete-replacement decision and its exceptions
   (ADR or amendment).
4. REV-005 and REV-006: resolve the active residue and complete the mapping, including the
   historical-exception list.
5. REV-007: strengthen the migration tests as listed.
6. REV-002: correct the verification report and record reproducible evidence, including the
   output hashes of canonical full-data runs if the researcher authorizes them (VG-1).
7. REV-008 and REV-009: revert the comment and fix the message.

## 15. Research readiness

1. **One canonical active naming convention?** Mostly. Code, CLI and active Activity 03.01
   docs are migrated. The 03.01 output directory, one output key and two methodology
   headings remain.
2. **Obsolete scripts and wrappers removed?** Yes. Zero remain.
3. **Canonical commands operational?** Yes for import, help and argument validation. A
   full-data run was not independently executed (VG-1).
4. **Methodology unchanged?** Yes. No calculation code changed.
5. **Completed results preserved and reproducible?** The artifacts are preserved and verified.
   Byte-level regeneration of the Phase 02 report is broken by REV-003.
6. **Migration tests sufficient?** No (REV-007).
7. **Further correction or verification required?** Yes: the items in §14, and VG-1 if the
   researcher authorizes it.
8. **Safe to resume Activity 03.01?** Not yet. REV-001 corrupts the evidence record that the
   03.01 review depends on. Once REV-001 and REV-003 are fixed and REV-004 is decided, the
   scientific basis is sound to resume. Nothing in the computational substrate blocks it.

## 16. Residual risks

- Codex's post-migration full-data runs cannot be reproduced from the available evidence.
- Coverage is unknown.
- CSV evidence under `reports/` is git-ignored by design, so tabular review evidence is not
  version-controlled.

## 17. Re-review log

| Date | Revision | Verdict |
| --- | --- | --- |
| 2026-12-02 | `6ffb1bc` | REQUIRES_CORRECTIONS (initial) |

Owner acceptance remains required.
