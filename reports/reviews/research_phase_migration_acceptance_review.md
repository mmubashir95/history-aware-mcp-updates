# Final targeted acceptance review — research phase naming migration corrections

| Item | Value |
| --- | --- |
| Task ID | `research_phase_migration` |
| Review type | Fresh, narrow, independent acceptance review of the corrections applied by the previous reviewer (CLAUDE.md: the implementer of a fix may not approve it) |
| Reviewed revision | **`c41967d014c5a4ce7ffa0dd336ac69e83a40d0a9`** (branch `migration`, "Fix migration re-review findings and add final review"). Working tree **clean**: no staged, unstaged or untracked tracked-path changes. The brief described the corrections as uncommitted; they had already been committed as `c41967d`, so that commit is the exact state reviewed. All isolated clones were verified at `c41967d`, not at `232e904`. |
| Reviewed correction diff | `git diff 232e904 c41967d` — 7 files, +741/−66 (560 lines are the new final-review record) |
| Previously reviewed revision | `232e904fba528bad0e3659efd4b783d41a5b49b2` (verdict REQUIRES_CORRECTIONS) |
| Pre-migration baseline | `af03df96f4cd6a101b0246dc8122b75e501f012f` |
| Reports reviewed | [final review](research_phase_migration_final_review.md) (incl. §17 re-review log), [verification report](../implementation/research_phase_migration_verification_report.md), [corrections report](../implementation/research_phase_migration_corrections_report.md), [mapping](../../docs/research/research_phase_migration_mapping.csv), [exception inventory](../../docs/research/research_phase_migration_historical_exceptions.csv), `tests/unit/test_research_phase_migration.py` |
| Review date | 2026-12-03 |
| Reviewer role | Independent reviewer, fresh session. Review-only: no production code, tests, data, configuration, ADRs or prior review records modified; no commit or push. Negative cases were run only in scratch clones. |
| Prior records | Preserved unmodified: `research_phase_migration_independent_review.md`, `research_phase_migration_final_review.md` |

## Verdict

**APPROVED_WITH_NON_BLOCKING_LIMITATIONS** (CLAUDE.md vocabulary: **APPROVED**, with the
limitations listed in §7).

All seven targeted items are closed and independently verified. The accepted Phase 02 report
regenerates byte-for-byte, the new regression tests detect every previously identified defect, and
the default suite passes in the local environment, a clean full clone and a clean depth-1 clone. One
new P3 documentation inaccuracy (REV-012) was found; it is non-blocking.

## 1. Finding closure matrix

| Finding | Status | Independent evidence |
| --- | --- | --- |
| REV-002 | CLOSED_AND_INDEPENDENTLY_VERIFIED | Verification report: counts dated "at `232e904`" (110/116) match the prior review's measured values; status changed to "ready for independent re-review; not self-approved"; 03.01 hashes labelled "recorded (not accepted)"; Appendix A cited as the durable relocation table and the `/private/tmp` list labelled non-durable; the false REV-003 restoration claim is explicitly retracted. Historical execution evidence is unchanged. Residual stale wording is recorded as REV-012 (P3). |
| REV-003 | CLOSED_AND_INDEPENDENTLY_VERIFIED | `git diff af03df9 c41967d -- …/histor/report.py` is empty; lines 1128–1130 read "…require additional validation " / "and independent review before this report can be treated as " / "final."; SHA-256 equals the accepted manifest's `working_code_sha256`. The only change to `report.py` in the correction diff is that one literal. Regeneration: §3. |
| REV-006 | CLOSED_AND_INDEPENDENTLY_VERIFIED | Every path in `git diff --name-status -M af03df9 c41967d` is mapped, including `research_phase_migration_specification.md`. The one unmapped path is the earlier review record, which is not a migration artifact. All 20 mapping and 13 exception `verification_method` values name an existing test or recorded evidence (§5). The inventory lists the frozen `processing_version`, the definition index, the Phase 02 intermediates, the historical review files, the frozen template and the external audit identifier. All 6 allowlisted active hits are genuine historical identifiers (§5). |
| REV-007 | CLOSED_AND_INDEPENDENTLY_VERIFIED | The allowlist-driven scan covers `src/`, `pipelines/`, `configs/` (scanned) and `tests/` (scanned, except the migration test file itself) plus `docs/methodology/`. Every tracked file suffix in those roots is scanned. 13 injected-identifier mutations all fail (§4). The relocation test checks every r4 and r5 `outputs_sha256` entry (10 + 10); 4 corruption/removal mutations fail (§4). |
| REV-010 | CLOSED_AND_INDEPENDENTLY_VERIFIED | The test pins `report.py` and `revisions.py` by exact SHA-256 to `working_code_sha256` in the **tracked** accepted manifest. It needs no ignored data or Git history and runs and passes in the depth-1 clone. Negative cases: `232e904` `report.py` → **fails**; the old `232e904` substring test with the same defective file → **passed** (confirming the original defect); a one-line change to `revisions.py` → **fails**; corrected file → passes. |
| REV-011 | CLOSED_AND_INDEPENDENTLY_VERIFIED | Default suite: local 111 passed / 6 skipped; clean full clone 110 / 7; clean depth-1 clone 109 / 8; **0 failed everywhere** (§2). Each extra skip is the intended one, with its reason recorded. Relocation test skips only when `labeling_feasibility/` is absent: an empty root, a missing r5 directory or a corrupted file each **fail**. The blob-prefix test runs with full history and fails on a tampered prefix (M8). |
| VG-3 | CLOSED_AND_INDEPENDENTLY_VERIFIED | Regenerated report SHA-256 `5c089e07857cac9665aa6b8f6552c4be062e51ef3e616d320d18e9b4db11fda5`, `cmp` byte-identical to the accepted artifact. 23/24 `working_code_sha256` entries match; the only exception is the previously accepted REV-009 message change in `prepare_histor.py`. No tracked file under `data/` changed since `af03df9`. Activity 03.01 relocated outputs pass the execution-time hash test with the real local data. |

## 2. Independent test execution

| Environment | Exact state | Result | Skips (reason) |
| --- | --- | --- | --- |
| Local research env, default | `c41967d`, clean tree, local ignored data present | **111 passed, 6 skipped, 0 failed** | 6 × `set HISTOR_GOLDEN=1` |
| Local, opt-in real data (`HISTOR_GOLDEN=1`, `HISTOR_AUDIT_OUT=data/interim/histor/audit-reproduction`) | same | **117 passed, 0 skipped** (20.7 s) | — |
| Clean full-history clone, no ignored data (`uv sync --frozen --group dev`) | `c41967d`, 15 commits, `af03df9` reachable | **110 passed, 7 skipped, 0 failed** | 6 × golden; 1 × `ignored Activity 03.01 outputs not available locally` |
| Clean depth-1 clone (`git clone --depth 1 file://…`), no ignored data | `c41967d`, shallow, 1 commit, `af03df9` absent | **109 passed, 8 skipped, 0 failed** | as above + 1 × `historical Git object unavailable (shallow clone?)` |
| Ruff lint / format | local and both clones | All checks passed / 118 files already formatted | — |

The implementer's reported counts are confirmed exactly. These are **CI-equivalent**
clean-checkout runs on macOS; the actual GitHub Actions workflow (`ubuntu-latest`,
`actions/checkout@v4` depth 1, `uv run pytest`) has **not** been observed to run on this revision.

## 3. Accepted Phase 02 report regeneration (REV-003 / VG-3)

Command (documented in `docs/methodology/data_preparation.md`), run from the clean `c41967d`
tree. Output went to scratch only:

```bash
RUN_DIR=data/interim/histor/eligibility/r1-review-fixes-20261127
AUDIT_OUT="<AUDIT_ROOT>/out"   # stage2_histor_audit/out, as recorded in the accepted manifest
INDEX=data/interim/histor/indexed/definitions-step08-offset.sqlite
uv run --frozen python pipelines/prepare_histor.py --config configs/data/histor.yaml \
  --research-report --tool-table "$RUN_DIR/tool_eligibility.parquet" \
  --history-input "$RUN_DIR/histories.parquet" --distribution-input "$RUN_DIR/history_length_distribution.csv" \
  --scenario-input "$RUN_DIR/selection_scenarios.json" --audit-dir "$AUDIT_OUT" \
  --definition-index "$INDEX" --annotation-change-input "$RUN_DIR/annotation_change_summary.json" \
  --revision-pattern-input "$RUN_DIR/revision_pattern_summary.json" \
  --concentration-input "$RUN_DIR/concentration_summary.json" \
  --rescan-dir "$AUDIT_OUT/06_rescan" --max-k-input "$RUN_DIR/max_k.json" \
  --report-output <scratch>/histor_eligibility_report.md
```

| Check | Result |
| --- | --- |
| Regenerated SHA-256 | `5c089e07857cac9665aa6b8f6552c4be062e51ef3e616d320d18e9b4db11fda5` |
| Accepted artifact (manifest output entry and on-disk file) | `5c089e07857cac9665aa6b8f6552c4be062e51ef3e616d320d18e9b4db11fda5` |
| `cmp` | byte-identical |
| Accepted run directory, all files SHA-256 before vs after | identical (not written) |
| Summary emitted | 215,945 candidate tools; 544,244 recorded modifications |

## 4. Negative-case verification (isolated scratch clone of `c41967d`)

| # | Mutation | Target test | Result |
| --- | --- | --- | --- |
| M1 | `report.py` replaced by the `232e904` version | frozen SHA-256 pin | **failed** (detected) |
| M1b | `232e904` test file plus `232e904` `report.py` | old substring pin | passed (confirms the original REV-010 defect) |
| M2 | `revisions.py` + one comment line | frozen SHA-256 pin | **failed** |
| M3 | `# see Step 09.0 output` appended to `pipelines/histor_labeling_feasibility.py`, `src/…/labeling_feasibility.py`, `configs/data/histor.yaml`, `tests/unit/test_histor_labeling_feasibility.py`, `docs/methodology/data_preparation.md` | naming scan | **failed** ×5 |
| M4 | tokens `step09`, `analyze_step09_0`, `run_step`, `STEP_08`, `step-8` in `pipelines/prepare_histor.py` | naming scan | **failed** ×5 |
| M5 | allowlisted identifier `step08-r1-v1` in a non-listed file | naming scan | **failed** (path-exact allowlist) |
| M6 | new `# Step 10 follow-up` line in an exception-listed file (`manifest.py`) | naming scan | **failed** (identifier-exact allowlist) |
| M7 | new file `pipelines/run_step10.py` | naming scan | **failed** |
| M8 | historical implementation report prefix altered (full history) | blob-prefix test | **failed** |
| R0 | `labeling_feasibility/` absent | relocation test | skipped |
| R1 | real 43-file directory copied in | relocation test | passed |
| R2 | 1 byte changed in r5 `target_screening_evidence.parquet` | relocation test | **failed** |
| R3 | r4 `screening_overlap.csv` appended | relocation test | **failed** |
| R4 | r5 run directory removed (root present) | relocation test | **failed** |
| R5 | empty `labeling_feasibility/` root | relocation test | **failed** |

The conditional skips therefore do not hide genuine integrity failures.

## 5. Mapping, exceptions and allowlist (REV-006)

- Diff reconciliation `af03df9..c41967d` (20 paths): 19 mapped. The unmapped path is
  `reports/reviews/research_phase_migration_independent_review.md`, a review record, not a migrated
  artifact.
- Verification methods cited exist. Named tests are present in
  `test_research_phase_migration.py`: CLI help/missing-argument, blob-prefix, SHA-256 pin, naming
  scan, governance, mapping coverage, source/message assertions and execution-time
  `outputs_sha256`. Evidence-based methods are recorded in the prior reviews: Appendix A, the
  full-data run, link check and Git diff review.
- Active-surface hits allowed by the inventory (complete list at `c41967d`):

  | Location | Allowlisted identifier | Assessment |
  | --- | --- | --- |
  | `src/…/histor/manifest.py:287` | `step08-r1-v1` | Frozen accepted `processing_version`; file hash matches the accepted manifest. Legitimate. |
  | `src/…/histor/report.py:1128` | `Step 08 acceptance items` | Frozen, hash-pinned template. Legitimate. |
  | `tests/integration/test_histor_golden_sample.py:4` | `Step 08 review` | Provenance docstring naming a historical review. Legitimate. |
  | `tests/unit/test_histor_remediation.py:1` | `Step 08 review findings` | Same. Legitimate. |
  | `docs/methodology/data_preparation.md:36` | `definitions-step08-offset.sqlite` | Hash-recorded historical artifact path. Legitimate. |
  | `docs/methodology/data_preparation.md:170` | `step08-claude/` | Link to the historical decision register. Legitimate. |

  None of these is an active naming defect misclassified as historical.

## 6. Scope control

`git diff --stat 232e904 c41967d -- src pipelines configs data` shows only `report.py`
(1 line, restored to baseline bytes). No tracked file under `data/` (including the accepted
manifest) and no ADR 001–006 changed since `af03df9`. No roadmap change occurred in the correction
diff; the roadmap's ADR 007 reference was verified in the earlier review. Scientific calculation,
eligibility, target selection, clustering, grouping and the Activity 03.01 implementation are
untouched: 23/24 module hashes equal the accepted manifest, and `labeling_feasibility.py` did not
change in the correction diff. The earlier full-data, relocation and naming verifications are
therefore not invalidated, and were not repeated beyond the checks above.

## 7. New findings and limitations

### REV-012 — P3 — Stale "uncommitted" and cross-reference wording (CONFIRMED, non-blocking)

- **Observed:** `research_phase_migration_corrections_report.md` ends with "The working tree with
  these corrections is uncommitted." The final review's §17 log row reads "`232e904` + uncommitted
  corrections". Both are false at `c41967d`, which contains them. The verification report states
  "Counts after the 2026-12-03 re-review corrections are in the closure report", but the closure
  report contains no counts; they are in the final review §17.
- **Impact:** Provenance wording only; no effect on code, data or results.
- **Minimal correction (optional):** At acceptance or commit time, record that the corrections
  were committed as `c41967d` and point the count reference to the final review §17. No
  regression test is required for prose.

### Non-blocking limitations

1. **GitHub Actions** has not been observed on this revision. A CI-equivalent depth-1 clone passed
   on macOS. The workflow lints with `ruff check` but does not run `ruff format --check`.
2. The relocation-integrity and blob-prefix tests necessarily **skip** in CI (ignored data and
   shallow history). Their protection is local and opt-in, which was verified here.
3. `_git_show` skips on **any** `git show` failure, not only a missing object. A typo in its
   hard-coded revision path would skip rather than fail. The paths are fixed and were verified to
   resolve with full history, so this is low risk.
4. The corrections report closure matrix keeps its 2026-12-02 implementer labels
   (`RESOLVED_AND_VERIFIED`). These are implementer claims; the header marks them "not
   self-approved", and this review is the independent determination.
5. The relocated r2/r3 files and the r4/r5 manifests and report rely on the earlier review's
   evidence (pre-move list and Appendix A), as before. They were not re-inventoried here.

## 8. Answers to the brief

1. **All remaining migration findings closed?** Yes. REV-002, REV-003, REV-006, REV-007,
   REV-010, REV-011 and VG-3 are closed and independently verified. Only the P3 REV-012 is new.
2. **Accepted Phase 02 report reproduces exactly?** Yes, with SHA-256 `5c089e07…11fda5` and
   byte-identical output.
3. **New regression tests detect the previous defects?** Yes. The `232e904` template is rejected
   (the old test accepted it), and injected legacy names and corrupted relocated outputs fail.
4. **Default suite passes in a clean shallow checkout?** Yes: 109 passed, 8 skipped, 0 failed
   (CI-equivalent, not the actual Actions run).
5. **Scientific behaviour unchanged?** Yes. Calculation modules are hash-identical to the
   accepted manifest, the only `src/` change restores baseline bytes, and the accepted report
   reproduces.
6. **Can the researcher formally accept and commit the migration?** Yes. It is already committed
   as `c41967d` on `migration`; owner acceptance and any merge to `main` remain the researcher's
   decision. REV-012 can be fixed then or left as recorded.
7. **Can repository migration maintenance be permanently closed?** Yes, on owner acceptance. The
   allowlist scan now prevents silent reintroduction of legacy naming. Activity 03.01 scientific
   review may proceed as a separate task; Activity 03.02 must not begin until 03.01 is
   independently reviewed and accepted.

## 9. Re-review log

| Date | Revision | Reviewer | Verdict |
| --- | --- | --- | --- |
| 2026-12-02 | `6ffb1bc` | independent (session 1) | REQUIRES_CORRECTIONS |
| 2026-12-02 | `232e904` | independent (session 2) | REQUIRES_CORRECTIONS (REV-003; new REV-010, REV-011) |
| 2026-12-03 | `c41967d` (corrections authored by session 2) | **fresh independent session 3** | **APPROVED_WITH_NON_BLOCKING_LIMITATIONS** (new P3 REV-012) |

Owner acceptance remains required.
