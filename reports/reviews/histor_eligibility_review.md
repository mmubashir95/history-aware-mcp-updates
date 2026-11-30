# HISTOR eligibility (Step 08): review against specification R1–R12

**Verdict: NOT READY** (CLAUDE.md: CHANGES REQUIRED)

| Item | Value |
| --- | --- |
| Reviewed revision | `d7f9830` on `feat/histor-step-08-eligibility` (clean tree apart from `.DS_Store`) |
| Codex implementation | `835908d` |
| Reviewer remediation | `d7f9830`, diagnostics only |
| Specification | `docs/research/step08_specification.md` (owner copy, archived unchanged) |
| Implementation reports | `reports/implementation/histor_eligibility_implementation.md`; `reports/implementation/histor_step08_remediation.md` |
| Outputs reviewed | `data/interim/histor/eligibility/remediation-20261127/` (produced at `d7f9830`; core files identical to Codex's originals) |
| Review evidence | (session scratchpad, temporary, not retained) (`r1_spec.py`, `c2_hand.py`, `spec.json`, `c2_rows.json`) |

> **Independence note.** The delta from `835908d` to `d7f9830` was written by
> this reviewer at the owner's request. Every judgement about that delta here
> is a **self-review** and needs a separate reviewer. All checks on Codex's
> logic (R1–R12) are independent.

## 1. Summary

The pipeline is internally consistent and reproducible:
- target, k and state agreement on all 215,945 tools, confirmed in the earlier
  independent rebuild;
- the R10 counts reproduce exactly;
- funnel arithmetic, nesting and manifest hashes are correct.

It is not ready because it **does not implement the specification's version
definition (R1)**. That changes every headline count:

| Count | Specification R1, recomputed by the reviewer | Pipeline |
| --- | ---: | ---: |
| Tools with k≥4 versions | 17,612 (flap-free per window) | 26,101 |
| Tools with k≥20 versions | 116 | 7,589 |

It also misses or contradicts these requirements:
- R3: window flapping is not an exclusion;
- R5: representatives are not seeded random, which breaks a hard constraint;
- R6: cap scenarios and `cap_rank` are incomplete;
- R7: the context fields are missing;
- R8: Max-K was never computed and N was never set;
- R11: outputs and decision records are missing;
- R12: the regression, determinism and reason-code fixture tests are missing.

## 2. Checks C1–C12

| Check | Result | Evidence |
| --- | --- | --- |
| C1 Spec coverage | **FAIL** | R1, R3 (flapping), R5, R6, R7, R8 and R12 fail; R2, R4, R9, R10 and R11 are partial. Table in §2.1 |
| C2 Version definition, by hand | **FAIL** | 10 of 20 seeded tools mismatch R1 on target and/or k (§5) |
| C3 Window checks | **PARTIAL** | Window-level: 17,395 k≥2-eligible tools have a chain break elsewhere in their history. Nesting: 0 violations over k=2…20. Real reason-code examples exist for names-only, unresolved state, chain break and launch. **No flapping code**, and "missing digest" is folded into `unresolved_state` |
| C4 Source type | **PARTIAL** | 10/10 spot-checks match `servers.endpoint`, for example `56ebb95820550584` → `npm:pptx-viewer-mcp` → npm. The spec wants remote vs **package**; the pipeline reports npm/pypi/remote, and not every count is split |
| C5 Duplicates | **FAIL** | Rows 215,945 = funnel start (nothing deleted). pipeworx: 12,542 tools in 342 clusters. **Representative is the lexicographic minimum in every one of 122,777 clusters**, not seeded random; `random_seed` is unused. The R5 "normalized_cluster" (number and whitespace normalization of the whole sequence) is not implemented as specified |
| C6 No label leakage | **PASS** (one P3 note) | `windows.py` uses only event issues. No WARDEN or LLM field in any eligibility, exclusion or representative path. `labeling/` and `construction/` are empty stubs. P3: `clusters.py:82` skips template linking when a description has hidden characters, which slightly affects cluster membership |
| C7 Max-K (R8) | **FAIL** | `configs/data/histor.yaml:16` `minimum_independent_clusters: null` in every commit (`f701fb9`, `835908d`, `d7f9830`); manifest `N = None`; no Max-K reported |
| C8 Funnel (R9) | **PARTIAL** | Recomputed window rows match the table exactly; start is 215,945; percentages are correct. **No overlap table** |
| C9 Reconciliation (R10) | **PARTIAL** | Reproduced from raw: 208,115 / 46,206 / 20,112 / 10,869 / 1,806 and 228,627 trivial (exact); 27,228 / 27,106 per the report. 403 block instances reconcile to 372 tools only via added tools (234) plus modifications (169), and the report doesn't show that split. The 04-vs-05 relationship is unexplained because R1 is absent |
| C10 Outputs and provenance | **PARTIAL** | The 10 manifest output hashes match. `git_revision` `d7f9830` matches HEAD; code hashes equal the commit blobs. `runtime_seconds: null`. **Missing:** `examples.jsonl`, ADRs 003 and 004 (002 exists under a different name). Limitations: short and left-censored ✔, renames ✔; "53-day window" and "single anonymous client" are **not stated** |
| C11 Tests | **FAIL** | 68 passed, 1 skipped; golden test 1 passed with `HISTOR_GOLDEN=1`. **No** R10 regression test, **no** automated determinism test, **no** fixture covering every reason code. Determinism was shown manually: two independent full runs (2026-11-26 and 2026-11-27) gave row-identical histories, assessment and clusters, and byte-identical funnel and exclusion files |
| C12 Performance and safety | **PASS** | `toolsets.jsonl` is streamed (`index.py`, offset store). Raw mtimes are unchanged (2026-11-17/23). `ensure_output_outside_raw` is enforced (`pipelines/prepare_histor.py:36,143`). Full run about 16 min. Peak memory was not measured (UNVERIFIED) |

### 2.1 R1–R12

| Req. | Status | Evidence |
| --- | --- | --- |
| R1 | **FAIL** | `revisions.py:24-57` recognizes only "Offers N tools." as trivial, so 0 changes are trivial. Under the 05 rule, 228,627 of 544,244 changes are trivial. No version merging; no trivial count or timestamp features |
| R2 | PARTIAL | The target is the last recorded modification, not the last *substantive* change. k ranges up to 1,007, not 2..10. No secondary all-windows table (optional) |
| R3 | PARTIAL | Names-only, digest, chain-break and unknown checks are window-level and correct. No flapping exclusion. One reason code per window, not one per failed check |
| R4 | PARTIAL | See C4 |
| R5 | **FAIL** | See C5 |
| R6 | **FAIL** | Caps are 5/10 and 50 only; the spec asks for {1,3,5,10} and {10,50,100}. No `cap_rank` column |
| R7 | **FAIL** | None of `prior_flagged`, `target_new_block`, `target_new_advise`, `target_hidden_chars`, `annotation_coverage` (share), `history_start`/`end`, `duration_days` or median gap exist as columns |
| R8 | **FAIL** | See C7 |
| R9 | PARTIAL | See C8 |
| R10 | PARTIAL | See C9 |
| R11 | PARTIAL | See C10 |
| R12 | **FAIL** | See C11. Unit tests cover the window checker and reversions; there are no tests for version collapsing or for the 05 trivial rule |

## 3. Blocking issues

1. **B1 — Version definition is not R1** (REV-012). Evidence: §5 (10/20
   mismatches) and §6, which shows k≥4 at 17,612 versus 26,101 and k≥20 at 116
   versus 7,589. Examples:
   - `10b5537ffaa66f95/ask_pipeworx_beta`: R1 target 5158, k=2. Pipeline
     target 125514, k=29, over 36 trivial counter edits.
   - `be1bd7ac4c87b7be/options_expiration_check`: R1 has no substantive
     target. Pipeline k=2.

   **Fix:** implement R1 as the primary definition, using the 05 trivial rule
   with a hidden-character override, version merging and trivial-state
   features. Keep the current definition as the sensitivity arm (owner
   decision D-03).
2. **B2 — No window flapping exclusion** (R3, REV-013). 474 k≥4 windows flap
   under the 04 definition (18,086 → 17,612 under R1). **Fix:** add a reason
   code and the check. The owner must also resolve a spec ambiguity: the 04
   ratio definition is not monotone across k, so per-window flapping can break
   nesting.
3. **B3 — Representatives not seeded random** (R5 hard constraint, REV-014).
   Evidence: C5. **Fix:** a seeded random choice from
   `reproducibility.random_seed`, plus separate exact and normalized cluster
   columns, and the pipeworx share after representatives.
4. **B4 — Max-K absent** (R8, REV-017). **Fix:** the owner sets N and the
   server cap before the run; then report Max-K overall and per source.
5. **B5 — R7 fields and R12 tests missing** (REV-016, REV-021).

## 4. Non-blocking issues

- R6 cap sets and `cap_rank` (REV-015).
- R9 overlap table; a reason code for every failed check; remote/package
  splits (REV-019).
- R11 outputs (REV-020):
  - `examples.jsonl`;
  - ADRs 002/003/004;
  - manifest runtime;
  - limitations "53-day window" and "single anonymous client".
- R10: show the 372 = 234 added + 169 modification-instance reconciliation
  (REV-018).
- The pipeline is not run with `python -I` (REV-022).
- P3: hidden-character handling influences template clustering
  (`clusters.py:82`).
- Launch exclusions: 7,320 of 7,348 are observer-runtime-only (REV-003);
  policy pending D-04.

## 5. The 20 hand-checked tools

Seed **20261127**, 4 tools per stratum. Each was rebuilt from raw
`changes.jsonl` and `toolsets.jsonl` using the 05 rule with a hidden-character
override. "R1" is the reviewer's result; my second method (`r1_spec.py`)
agreed on all 20.

| # | Stratum | Server / tool | Trivial / substantive | R1 target, k | Pipeline target, k | Match |
| ---: | --- | --- | --- | --- | --- | --- |
| 1 | remote_trivial | `10b5537ffaa66f95/ask_pipeworx_beta` | 36 / 1 | 5158, 2 | 125514, 29 | ✗ |
| 2 | remote_trivial | `77b78a082ef4a14a/ask_pipeworx` | 36 / 1 | 495, 2 | 125428, 28 | ✗ |
| 3 | remote_trivial | `82057620a56db2bf/get_token_verdict` | 1 / 4 | 64767, 5 | 64767, 6 | ✗ (k) |
| 4 | remote_trivial | `ed360c1626141634/ask_pipeworx_grounded` | 38 / 1 | 660, 2 | 125550, 30 | ✗ |
| 5 | remote_reversion | `e2c9554b74ae374c/yes_no` | 0 / 5 | 33056, 6 | 33056, 6 | ✓ |
| 6 | remote_reversion | `33ba0b38c35a9975/health_blood_center_accreditation` | 0 / 3 | 62430, 4 | 62430, 4 | ✓ |
| 7 | remote_reversion | `395f8e541577185c/list_sars_trips` | 0 / 2 | 41787, 3 | 41787, 3 | ✓ |
| 8 | remote_reversion | `536400e6e86b7e73/b2b_google_maps` | 0 / 2 | 62438, 3 | 62438, 3 | ✓ |
| 9 | package_no_reversion | `966d83516054954b/system_set_show_hidden_files` | 0 / 2 | 25671, 3 | 25671, 3 | ✓ |
| 10 | package_no_reversion | `5d8460dc83c8761b/ynab_list_accounts` | 0 / 1 | 42572, 2 | 42572, 2 | ✓ |
| 11 | package_no_reversion | `68eff42438682fb1/remove_character` | 0 / 1 | 42532, 2 | 42532, 2 | ✓ |
| 12 | package_no_reversion | `1ba1a2f520e3319a/list_feeders` | 0 / 1 | 30385, 2 | 30385, 2 | ✓ |
| 13 | package_trivial_or_reversion | `be1bd7ac4c87b7be/options_expiration_check` | 1 / 0 | none, 0 | 46591, 2 | ✗ |
| 14 | package_trivial_or_reversion | `398fdb5dcc417748/update_whatsapp_sender_profile` | 1 / 0 | none, 0 | 22235, 2 | ✗ |
| 15 | package_trivial_or_reversion | `8591015c6baa44bf/extract_document` | 1 / 0 | none, 0 | 120200, 2 | ✗ |
| 16 | package_trivial_or_reversion | `13039424b3d753d6/g8_tool_search` | 2 / 0 | none, 0 | 99500, 3 | ✗ |
| 17 | ten_plus_versions | `4cf9b8d82b62de92/ask_pipeworx_beta` | 27 / 0 | none, 0 | 124903, 28 | ✗ |
| 18 | ten_plus_versions | `60b2b874f3d06554/deep_research` | 27 / 0 | none, 0 | 125031, 28 | ✗ |
| 19 | ten_plus_versions | `138042fa6aaf4328/ask_pipeworx_beta` | 29 / 0 | none, 0 | 125604, 30 | ✗ |
| 20 | ten_plus_versions | `d993c8e22c28e0a2/ask_pipeworx` | 29 / 0 | none, 0 | 124460, 30 | ✗ |

All 10 tools without trivial edits match exactly, including reversions (rows
5–8, where the pipeline correctly keeps A→B→A states). Every tool with a
trivial edit mismatches. The cause is solely the missing R1 trivial rule.

Pipeline trivial counts are 0 for all 20; R1 gives 1–38.

## 6. Recomputed counts next to the pipeline

The reviewer's R1 counts use the 05 rule over the verified event chains, with
launch mismatches re-derived from raw `package_observations.jsonl`. The
hidden-character override is applied only in the 20 hand checks, not
population-wide. The pipeline found 251 hidden-character states, so the
population numbers below are approximate on that point (UNVERIFIED there).

| Count | Reviewer | Pipeline | Note |
| --- | ---: | ---: | --- |
| Tools ever modified | 215,945 | 215,945 | match |
| Recorded modifications | 544,244 | 544,244 | match |
| Trivial (05 rule) | 228,627 | 0 | R1 deviation |
| ≥1 / ≥2 / ≥3 / ≥4 / ≥9 substantive revisions | 208,115 / 46,206 / 20,112 / 10,869 / 1,806 | same, in the reconciliation table | match (R10) |
| R1 k≥2 (all / remote / package) | 200,766 / 158,396 / 42,370 | 208,597 / 166,018 / 42,579 | |
| R1 k≥3 window flap-free | 39,204 | 49,870 | |
| R1 k≥4 structural / window flap-free | 18,086 / 17,612 | 26,101 | primary population |
| R1 k≥4 remote / package (flap-free) | 16,029 / 1,583 | 24,493 / 1,608 | |
| R1 k≥5 flap-free | 9,371 | 17,618 | |
| R1 k≥10 flap-free | 1,650 | 9,269 | |
| R1 k≥20 flap-free | 116 | 7,589 | pipeworx churn removed |
| Rows in table vs. funnel start | 215,945 | 215,945 | match |
| Nested-window violations | 0 | — | |

## 7. Residual risks

- The reviewer's R1 population counts are a reference for the scale of the
  deviation, not a replacement implementation.
- The 04 flapping ratio is not monotone in k, which is a spec ambiguity.
- The scanner rescan is external and was not regenerated.
- Peak memory was not measured.
- Self-review of `d7f9830` is not independent.

## Re-review log

| Date | Revision | Verdict |
| --- | --- | --- |
| 2026-11-26 | `835908d` | FAIL, remediation required (`step08-claude/`) |
| 2026-11-27 | `835908d` vs. specification | FAIL (`step08-claude/10_SPEC_COMPLIANCE_ADDENDUM.md`) |
| 2026-11-27 | `d7f9830` (C1–C12) | **NOT READY**; blocking B1–B5. Owner acceptance required |
