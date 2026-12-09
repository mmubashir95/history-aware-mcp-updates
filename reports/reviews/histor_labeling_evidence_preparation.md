# Independent Review — Activity 03.04 WARDEN and HISTOR Classifier Evidence Preparation

**Reviewed revision:** `d7915fe` ("Implement HISTOR labeling evidence preparation"), clean working tree. The change set was uncommitted when the review began and was committed by the owner during it. All checks below were re-run against `d7915fe`.
**Implementation report:** [reports/implementation/histor_labeling_evidence_preparation.md](../implementation/histor_labeling_evidence_preparation.md)
**Artifacts:** `data/interim/histor/labeling_evidence/r1-20261209/` and `-repeat/` (git-ignored)
**Governing documents:** codebook v0.3 §6.1–6.2, §12–14; Activity 03.03 v1.0 freeze record
**Date:** 2026-12-09

## Verdict: CHANGES REQUIRED

The reconciliation, integrity, determinism and no-label invariants all hold, and I verified them independently. The blocking finding is one routing defect: 19 records with unassessed persistent hidden characters are routed `none`. That contradicts §6.2 and the codebook's conservative rule for unknown evidence. The fix is small. Once it is made and re-reviewed, the activity should be ready for researcher acceptance.

## Findings

### REV-001 — P1 — Open — Records with persistent hidden characters are routed `none` (blocking)

- **Artifact:** [labeling_evidence.py:105](../../src/mcp_history_security/data/histor/labeling_evidence.py#L105)
- **Observed:** Routing fires on `hidden_change ∈ {introduced, modified}` only. r8 contains 19 targets with `hidden_change = persistent_unchanged`: hidden characters are present before and after the update. All 19 are in train, all 19 receive `preliminary_route = none` and `review_obligation = none`, and `hidden_modified_subtype` is null for each.
- **Expected:** §6.2 routes on the hidden-character *state* (`unexplained` → standard), not on whether it changed. §6.2 also says "unknown evidence combinations go to protocol review: priority = standard". r8 makes no semantic Unicode determination, so these 19 records are effectively `not_checked`/unexplained. The implementation already reasons this way for the 9 `modified` records, which get `hidden_character_evidence_pending_semantic_assessment`. Treating persistent characters differently is inconsistent. It also hides a condition that the r8 summary itself reports as residual evidence (`hidden_persistent_unchanged: 19`).
- **Impact:** These records get no review obligation and fall outside the standard sampling population. Weak-L eligibility would still exclude them later (it requires hidden = none or typographic), but routing should not depend on that later step.
- **Fix:** Route every `hidden_change` other than `none` as standard, with the same pending-assessment reason. `persistent_unchanged`, `removed` and `indeterminate` should all be covered, and unknown future values should fail closed. The expected r2 result is priority 76, standard 3,187 and none 7,155, pending re-execution.
- **Regression test:** One `_route` case for `persistent_unchanged` and one for an unknown hidden value.

### REV-002 — P2 — Open — No integration test covers the pipeline's rejection and I/O contracts (non-blocking, but due with REV-001)

[tests/unit/test_histor_labeling_evidence.py](../../tests/unit/test_histor_labeling_evidence.py) tests only `_route` and `_read`. Nothing exercises `run_labeling_evidence_preparation` on fixtures. That leaves untested: r8 hash mismatch, assignment-SHA mismatch, unequal identity sets, an unverified mapping, an invalid partition, deterministic output, and the no-label invariants in the written Parquet. AGENTS.md requires tests for I/O contracts and joins in every pipeline stage. Add one small fixture-based test that covers the happy path and each rejection branch. The SHA constant will need to be injectable or monkeypatched.

### REV-003 — P2 — Open — The output manifest lacks reproducibility provenance (non-blocking)

The r1 `manifest.json` records input and output hashes. It does not record the code revision, the command, the input directory paths, or the Python/PyArrow versions, all of which AGENTS.md requires. `source_reference` names a file without its path, so per-record traceability depends on the manifest. Add these fields to the manifest.

### REV-004 — P2 — Open — Detail needed for later annotation is not carried and is traceable only by join (non-blocking)

The output omits several fields:

- **r8:** `hidden_added_code_points`, `hidden_modified_subtype`, `warden_before_findings`, `warden_after_findings`, `warden_state`, `classifier_before_findings`.
- **Mapping:** `target_timestamp`, `before_definition_status`, `after_definition_status`.
- **Frozen assignments:** `material_exposure_ids` (79 targets have them), `primary_cohort`, `source_identity`.

Each can be recovered losslessly by joining on `(server_id, tool_name, target_change_id)` against hash-pinned inputs, so traceability holds. However, `material_exposure_ids` and the hidden-character details bear directly on 03.05 sampling and assessment. Either carry them or state the join explicitly in the specification.

### REV-005 — P3 — Open — Minor robustness issues

- `warden_state` is read at [labeling_evidence.py:251](../../src/mcp_history_security/data/histor/labeling_evidence.py#L251) but is missing from `REQUIRED_EVIDENCE_COLUMNS`, so a missing column would raise an uncontextual `KeyError`.
- `validation.json` writes literal `True`/`0` values instead of recomputing them from the output. The literals are currently correct, because the earlier checks raise on failure.
- `classifier_after_findings > 0` adds a record to the candidate queue but does not route it. No r8 record has that value, so there is no current effect.

## Acceptance-criteria matrix

| # | Criterion | Result | Evidence |
|---|---|---|---|
| 1 | All 10,418 records reconcile with r8 (mapping, coverage, transitions) | **Met** | Identity sets of evidence, mapping, assignments and output are equal (10,418 each). Zero field mismatches across every carried r8, mapping and assignment field. All mappings are `verified`. The report's counts (258/8/213/471/2,782/404/76/9/267/3) match r8 `summary.json`. |
| 2 | Frozen v1.0 assignments and SHA unchanged | **Met** | Assignment SHA is `16772f55…47f9`; the freeze `manifest.json` SHA is `864e55fe…5c58`. A full SHA-256 inventory of the r8 and frozen directories is identical before and after a re-run. Partition counts are 7,292/1,563/1,563. |
| 3 | Routing follows §6.2, keeps all reasons, does not suppress priority | **Partly met** | An independent re-implementation gives 0 route differences. Priority records keep their concurrent standard reasons, there is no first-match suppression, and failure states cannot lower priority. **REV-001** is the exception. |
| 4 | Missing or incomplete evidence handled; detail traceable | **Mostly met** | 10,415 records have classifier state `insufficient_coverage`, which is never read as negative. WARDEN coverage is `both_scanned` for all records. Hidden-character handling fails per REV-001. Traceability holds by hash-pinned join (REV-004). |
| 5 | No labels, weak labels, scans, assessments or held-out exposure | **Met** | All 10,418 records are `(semantic_label=None, weak=None, human_verified=False, unlabeled, not_run, not_run)`. The code makes no scanner, LLM or network calls. Processing is mechanical over all partitions, and no content text is read or emitted. |
| 6 | Integrity, determinism, tests, provenance | **Partly met** | Hash gates and determinism hold. Test coverage is thin (REV-002), and provenance is incomplete (REV-003). |

## Independent verification (executed at `d7915fe`)

| Check | Result |
|---|---|
| r8 manifest hashes (12 outputs) recomputed | 0 mismatches |
| Frozen assignment SHA and freeze manifest SHA | Both match the freeze record |
| Inventory of input directories before and after a re-run | Identical (inputs unchanged) |
| Fresh re-run into scratchpad vs `r1-20261209` (`diff -r`) | Byte-identical; `r1` is also identical to `r1-…-repeat` |
| Independent join and field-fidelity script (scratchpad) | 10,418 records; sets equal; sorted; 0 mismatches |
| Independent routing re-derivation | 0 differences; train 52/2,132/5,108, val 21/428/1,114, test 3/608/952 (priority/standard/none) |
| Scan for signals in records routed `none` | Only the 19 `persistent_unchanged` hidden-character records (REV-001) |
| `uv run pytest tests/unit/test_histor_labeling_evidence.py -q` | 7 passed |
| `uv run pytest -q` | 191 passed, 6 skipped (golden-gated; not passes) |
| `uv run ruff check .` | Passed |
| `uv run ruff format --check .` | 1 pre-existing Markdown hit in `histor_labeling_methodology_codebook_corrections.md`; not introduced by this activity |
| Artifacts are git-ignored | Yes (`.gitignore:217`) |

The verification scripts live outside the repository, in the session scratchpad. No production code, artifacts or configuration were modified.

## Out of scope / future-phase (not defects)

The following belong to 03.05 or later: GPT/Claude assessments, `retry_status` progression, weak-L eligibility, sampling, exposure registration for future inspection, and model-feature exclusion (§14). Leaving them unimplemented is correct. The report's figure of "189 passed" against 191 observed is a minor documentation discrepancy, most likely a count taken at a different time.

## Residual risks

- Only 3 classifier pairs are comparable, so the classifier contributes almost no routing signal. This is inherited from 03.01 and correctly not treated as negative.
- The `hidden_character` route reason is an occurrence signal, not a semantic concern. 03.05 assessment must resolve it.

## Readiness

The activity is **not ready for researcher acceptance** until REV-001 is fixed, with its regression test, and r2 is re-executed. REV-002 and REV-003 should be addressed in the same pass. After that, a focused re-review of the new diff is required. Owner acceptance remains the researcher's decision.

## Re-review log

| Date | Revision | Verdict |
|---|---|---|
| 2026-12-09 | `d7915fe` | CHANGES REQUIRED (REV-001) |
| 2026-12-09 | `0222e86` (r2) | APPROVED (focused re-review; REV-001 to REV-005 resolved) |

## Focused re-review at `0222e86` (r2)

**Scope:** the correction diff `d7915fe..0222e86` and the r2 artifacts `data/interim/histor/labeling_evidence/r2-20261209/` and `-repeat/`. The comprehensive original audit was not repeated.

### Final verdict: APPROVED

All five findings are resolved. No blocking defect remains. Activity 03.04 is ready for researcher acceptance.

### Finding disposition

| ID | Status | Evidence |
|---|---|---|
| REV-001 | **Resolved** | `_route` now routes every `hidden_change != none` to standard, and unknown values are rejected at input. In an r1→r2 record diff, exactly 19 targets change, all `persistent_unchanged`, all train, all `none → standard` with `review_obligation = sampled_population`. Only the route, reason and obligation fields change. No other record or field changes. Regression tests cover each unresolved state and an unknown value. |
| REV-002 | **Resolved** | Fixture-based pipeline tests cover the happy path, determinism, the written no-label invariants, and the rejection of r8 hash mismatch, assignment-hash mismatch, identity-set mismatch, unverified mapping, invalid partition and unknown hidden state. The SHA gate is injectable; the default remains the frozen v1.0 value. |
| REV-003 | **Resolved** | The manifest records the command, git revision, working-tree status, code SHA-256, Python and dependency versions, and input paths. |
| REV-004 | **Resolved** | The 12 requested fields are carried verbatim (0 mismatches against inputs), and the join rule is stated in the manifest and specification. |
| REV-005 | **Resolved** | `warden_state` is a required column; `validation.json` is computed from the output; positive `classifier_after_findings` routes standard (no r8 record is affected). |

### Independent verification (executed at `0222e86`)

| Check | Result |
|---|---|
| Final routing (r2) | priority 76, standard 3,187, none 7,155; train 52/2,151/5,089, validation 21/428/1,114, test 3/608/952 |
| r1 → r2 record diff | 19 route changes, all `persistent_unchanged` `none → standard`, all train; 0 other changes on shared fields; 12 new carried columns; none dropped |
| Reconciliation against r8 evidence, r8 mapping and frozen assignments | Identity sets equal (10,418); output sorted; 0 field mismatches on every carried field |
| Frozen assignments | SHA-256 `16772f55…d547f9` and freeze manifest `864e55fe…5c58` unchanged; per-target partitions identical; 7,292/1,563/1,563 |
| Materially exposed targets | 79, all in train (input and output) |
| Labels and assessments | All 10,418 are `(None, None, False, unlabeled, not_run, not_run)` |
| Manifest hashes (13 inputs, 4 outputs) recomputed | 0 mismatches |
| Manifest code SHA-256 vs committed `0222e86` sources | Match (r2 ran on the uncommitted form of exactly this code) |
| Fresh re-run into scratchpad vs `r2` and `r2-repeat` | All 4 data artifacts byte-identical across the three runs |
| `uv run pytest tests/unit/test_histor_labeling_evidence.py -q` | 26 passed |
| `uv run pytest -q` | 210 passed, 6 skipped (golden-gated; not passes) |
| `uv run ruff check .` | Passed |
| `uv run ruff format --check .` | The same single pre-existing Markdown hit; nothing new |

### Non-blocking limitations (disclosed, not defects)

- The r2 manifest's `git_revision` is `d7915fe` with a dirty tree, because r2 ran before the corrections were committed. The recorded code SHA-256 values identify the committed `0222e86` sources exactly.
- The residual risks above stand: classifier evidence is nearly absent (3 comparable pairs), and routing is a non-semantic occurrence signal.

The r2 dataset is suitable to be established as the canonical Activity 03.04 evidence dataset. Researcher acceptance was recorded on 2026-12-09 in the [acceptance record](../../docs/research/phase03_activity_0304_acceptance_record.md).
