# Step 08 specification compliance (REV-012 to REV-022): implementation report

**Status: IMPLEMENTED, uncommitted, pending fresh independent review.**

- **Implementer:** Claude, authorized by the owner on 2026-11-27. Under
  CLAUDE.md, the implementer must not approve this work.
- **Base:** `d7f9830` plus uncommitted working-tree changes (listed with
  `git status`).
- **Outputs:** `data/interim/histor/eligibility/r1-20261127/`. The
  `remediation-20261127` outputs and the stage-2 audit were not modified.

## Owner decisions applied

| Decision | Implementation |
| --- | --- |
| R1, report both | R1 (stage-2 05 rule; hidden characters always substantive) is primary in `windows_json` and `max_eligible_k`. Every-change is in the `*_conservative` columns, computed in the same run |
| R3 flapping | `flapping_in_window` = A→B→A→B in consecutive versions. A single A→B→A stays eligible. 04's ratio rule is the tool-level `ratio_flapping_04` |
| R5 | Seeded random representative (`reproducibility.random_seed` = 42, recorded in the manifest) |
| R8 | N = 300 and server cap 5, set in config (mtime 15:44:56) before the run started (15:47:55) |
| Launch | Excluded only when the sandbox changed, the package version is the same and the definition changed (`sandbox_changed_same_version`). Otherwise flagged `observer_changed` / `configuration_changed`. 51 same-version cases were inspected first; rule and evidence are in ADR 003 |

## Changes by finding

| Finding | Change |
| --- | --- |
| REV-012 (R1) | `revisions.trivial_05`, `r1_trivial`; per-event `r1_class` and `package_version` (`histories.py`). R1 version walk with merged-trivial transition features (`windows.py`) |
| REV-013 (R3) | `flapping_length`; every failed check stored per window (`failed_checks`); fixed reason-code set |
| REV-014 (R5) | `clusters.py` rewritten: `exact_cluster`, `normalized_cluster` (numbers to `<N>`, whitespace collapsed), union `cluster_id`, seeded representative |
| REV-015 (R6) | Server caps {1,3,5,10}, publisher caps {10,50,100}; `cap_rank_server`, `cap_rank_publisher` |
| REV-016 (R7) | `prior_flagged`, `target_new_block`, `target_new_advise`, `target_hidden_chars`, `annotation_coverage`, `history_start`/`end`, `duration_days`, `median_version_gap_days`, `ratio_flapping_04`, `source_group`, launch flags |
| REV-017 (R8) | `statistics.max_k_rule` → `max_k.json`; report section |
| REV-018 (R10) | Report reconciles 403 instances / 372 tools (no code adjusted) |
| REV-019 (R3, R4, R9) | Remote/package split for every distribution count; fixed-order funnel; `check_overlap.csv`; single-anonymous-client limitation |
| REV-020 (R11) | `examples.jsonl`; ADRs 002/003/004 (002 renamed from `002_histor_eligibility.md`); manifest `runtime_seconds` |
| REV-021 (R12) | `tests/unit/test_histor_spec_r12.py`: trivial rule, hidden override, normalization, every reason code, launch rule, nesting property, determinism. `tests/integration/test_histor_r10_regression.py`. Golden test updated to 20 independently derived R1 values |
| REV-022 | Pipeline run with `python -I`; spec deviations and ambiguities listed below |

Also changed: `annotations.py`. The target annotation comparison now uses the
window's last two versions, the pair the pairwise model sees, because under R1
the predecessor version need not be the target's before-state.

## Results (r1-20261127, measured)

| k | R1 eligible | R1 representatives | Server∪cluster groups | Every-change eligible |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 208,022 | 124,518 | 12,250 | 215,848 |
| 3 | 45,855 | 43,064 | 5,860 | 53,898 |
| 4 | **19,394** | **18,588** | **3,042** | 27,383 |
| 5 | 10,304 | 10,050 | 1,828 | 18,029 |
| 10 | 1,669 | 1,652 | 335 | 9,156 |
| 20 | 108 | 108 | 67 | 7,539 |

By source at k=4: remote 16,031, package 3,363. The full table by source is in
`history_length_distribution.csv`.

**Max-K (R8, N=300, server cap 5): overall 13, remote 13, package 6.**
Capped representatives are 8,760 at k=4 and 3,003 at k=6.

Sensitivity, not the rule: counting server∪cluster groups instead, ≥300 holds
up to k=10 overall (335), 10 remote and 5 package.

**pipeworx-io:**
- Before: 28.5% of k≥4 under the every-change definition.
- Under R1: **1 of 19,394** k≥4 tools, and 1 of 18,588 representatives. Its
  counter edits are trivial.

**Failure counts at k=4.** Independent counts (overlapping): insufficient
history 188,138; unknown state 16,315; missing digest 9,849; names-only 9,849;
chain break 7,971; no substantive target 7,828; flapping 475;
sandbox-same-version 111. Same-timestamp and summary mismatch are 0.

Fixed-order funnel at k=4, from 215,945:
1. no target −7,828
2. missing digest −9,849
3. unknown state −16,315
4. sandbox −111
5. flapping −394
6. insufficient history −162,054
7. → **19,394**

26,165 k=4-ineligible tools fail more than one check (`check_overlap.csv`).
`names_only` always co-occurs with `missing_digest`, because upstream records
names-only exactly when one side could not be digested.

**Launch rule:**
- 95 tools are excluded at k=2 (111 at k=4), compared with 7,348 under the
  old rule.
- 9,868 eligible windows carry `observer_changed`.

**Context fields (k≥4):**
- `prior_flagged`: True 1,421, False 17,424, unknown 549.
- 9 targets with a new block-tier finding; 34 targets with hidden characters.
- Mean annotation coverage 0.225.
- Median gap between versions 2.3 days.

## Trivial-change analysis (owner request)

**Reconciliation.** Of 544,244 modifications, both classes agree on 227,342.

| Class | Changes | Main cause |
| --- | ---: | --- |
| 05-trivial but not digit-only | 1,285 | schema-default digits 745, whitespace 396 |
| digit-only but 05-substantive | 3,586 | 05 diffs whole words, so `v1`→`v2` is a word change |

228,627 − 1,285 + 3,586 = 230,928. R1's trivial count is 228,584, which is
05's 228,627 minus **43** hidden-character overrides.

**Security screen.** Seed 20261127; heuristic flags for URLs/paths/domains,
ports, limits, version pins and money.

- **Uniform sample of 50 trivial changes:** 0 flagged. 49 are pipeworx tool
  counters (e.g. `7,229`→`7,231`) and 1 is a date. 220,592 of the 228,627
  trivial changes are pipeworx.
- **Seeded sample of 50 non-pipeworx trivial changes:** 24 flagged.
  - Most are **price changes in paid (x402/USDC) tools**, for example:
    - `75748c155842bfbf/get_token_price` `$0.001`→`$0.10` (100×, change 81133);
    - `83471cb663f90077/get_base_gas` `$0.001`→`$0.10` (change 62278);
    - `b0b59a4a12dff618/score_repo_trust` `$0.05`→`$0.10`;
    - `ec9a1e087aa9b764/get_recipe` unlock `$5`→`$7`.
  - "Port" flags are mostly timestamp false positives.
- **Population-wide:** 3,044 trivial changes involve money amounts, 281
  limits, 190 URLs/paths and 110 version pins (heuristic; overlapping).

**Implication.** R1 merges silent price increases in paid tools as trivial.
That is a plausible economically abusive update. **Researcher decision
recommended:** whether currency-amount edits should be substantive. The rule
was not changed.

## Verification (executed 2026-11-27)

| Check | Result |
| --- | --- |
| `uv run --locked pytest -q` | 80 passed, 3 skipped (opt-in real data) |
| `HISTOR_GOLDEN=1 … pytest tests/integration` | 4 passed: golden 20/20; R10 05 counts 208,115/46,206/20,112/10,869/1,806 and 228,627 trivial; R10 04 counts 27,228/27,106; end-to-end fixture |
| `ruff check .`, `ruff format --check .`, `git diff --check` | pass, 75 files formatted, clean |
| Tool-table validator on 215,945 tools (both definitions) | passed: nesting, target latest, state references, target versions |
| 20-tool independent hand check (seed 20261127) | **20/20 match**, including the 10 that mismatched in the review |
| Determinism on real data (second seeded cluster and Max-K run) | identical rows (215,945), identical representatives, identical `max_k.json` |
| Determinism unit test (two fixture runs) | identical hashes |
| Manifest | `verification_incomplete` (until review); runtime 1,117 s measured; seed 42; N 300; `git_revision` `d7f9830` (code uncommitted) |
| Raw data | source hashes match the baseline (manifest stage); raw folder not written |

**Run note.** The first run stopped at two guards, both bugs in new code:
1. the annotation comparison assumed the old predecessor;
2. the fixed-order funnel omitted tools beyond their evaluation bound.

Both were fixed and the run resumed from the failed stage; the earlier stages'
code was unchanged. The report and manifest were regenerated after narrative
corrections.

## Specification deviations and resolved ambiguities

1. **V1 after a break:** the first observed definition after a break opens a
   segment and counts as its first version (ADR 002).
2. **Empty field list:** trivial, exactly as 05.
3. **Hidden characters:** a change touching any definition that contains hidden
   characters is substantive, even if both sides contain them (43 changes).
4. **Configuration-only launch differences** are kept and flagged, following
   the literal rule (ADR 003).
5. **Scanner "new at target"** compares the target change's own before/after.
   A finding introduced during merged trivial edits before the target counts as
   persisting. This is a limitation for later labeling.
6. **`same_timestamp_ambiguity` and `summary_definition_mismatch`** never occur
   in this snapshot. `examples.jsonl` therefore has 13 real examples, and those
   two codes are covered by the unit fixture only.
7. **`clusters.parquet`** replaces `duplicate_clusters.parquet` in this run.
   Representatives exist only for clusters; per-source representative counts
   can be lower than cluster counts when a cluster spans sources.
8. **Max-K counts** use representatives with a server cap, per the spec. The
   stricter server∪cluster figure is reported separately.

## Reproduce

Follow `docs/methodology/data_preparation.md` with the new `--max-k-rule`,
`--write-examples` and `--max-k-input` stages and `python -I`. The exact script
used is reproduced in the review evidence. Then run the verification commands
above.

## Open items

- A fresh independent review of this diff.
- Owner decision on currency-amount edits.
- Commit on owner request (then regenerate the manifest for the new
  `git_revision`).

---

# Final-pass addendum (2026-11-27)

- **Status:** IMPLEMENTED, uncommitted, pending fresh independent review.
  Claude wrote this code and has not approved it.
- **Outputs:** `data/interim/histor/eligibility/r1-final-20261127/`. The
  `remediation-20261127`, `r1-20261127` and stage-2 audit outputs were not
  modified.
- **Run:** configuration and code were fixed before the run started (16:29:56);
  `python -I`; runtime 1,033 s measured; seed 42; N = 300; server cap 5.

## 1. Monetary rule and its effect

`revisions.monetary_number_edit`: a number-only description edit is
substantive when a changed number is monetary. That holds when the changed
token, or the description text within 40 characters on either side, contains
a currency symbol or code ($ € £ ¥ ₹ ₩ ₿, USD, EUR, GBP, JPY, CNY, INR, USDC,
USDT, DAI, BTC, ETH, SOL, sats) or a pricing word (price, cost, fee, charge,
credit(s), per call, per request).

Unit tests (`test_monetary_number_edits_are_substantive`):
- "$0.001 → $0.10 per call" is substantive;
- "7,157 → 7,163 tools" is trivial;
- "updated 2026-11-01 → 2026-11-02" is trivial;
- extra positive cases: "5 → 7 USDC" and "Fee: 3 → 4";
- negative cases: a pricing word outside the span, and schema-only edits.

**Effect.** **2,642** modifications move from trivial to substantive, on 1,750
tools across 303 servers. None are pipeworx.

| Count | Value |
| --- | ---: |
| 05 trivial | 228,627 |
| R1 trivial | **225,942** |
| R1 substantive | **318,302** |
| Hidden-character overrides | 43 |

225,942 = 228,627 − 43 − 2,642.

## 2. Other numeric categories in the earlier 50-edit samples (for your decision)

| Category | Uniform sample of 50 | Non-pipeworx sample of 50 | Examples | Assessment |
| --- | ---: | ---: | --- | --- |
| Monetary | 0 | 16 | `75748c155842bfbf/get_token_price` `$0.001`→`$0.10`; `83471cb663f90077/gen_random` `$0.10`→`$0.02` | now substantive (rule above) |
| Ports | 0 | 8 | `72c5a7c28bc5a619/whats_new` `14:23:51Z`→`14:54:26Z`; `7f88d748b9288607/agent_hub_status` `09:00+09:00`→`21:00+09:00` | all 8 are timestamps, so false positives |
| Limits / quotas | 0 | 2 | `4be77ee7d7e037e8/x402_lookup` `($0.005)`→`($0.01)` (a price, caught by the monetary rule); `6056ac21f4199beb/get_token_transactions` (whitespace edit near the word "most") | no genuine limit change seen |
| Numbers in URLs/paths/domains | 0 | 1 | `b60eda4e1a962646/retrace_action` `25`→`21` steps, with a URL elsewhere in the context | number is not in the URL, so a false positive |
| Version pins | 0 | 0 | none | none found |

The uniform sample is 49 pipeworx counters and one date. These categories are
reported only; the rule was not changed.

## 3. Before/after counts (R1 primary; every-change comparison)

| k | r1-20261127 | r1-final | Change | Server groups (old → new) | Representatives (final) | Every-change (final) |
| ---: | ---: | ---: | ---: | --- | ---: | ---: |
| 2 | 208,022 | 208,994 | +972 | 12,250 → 12,302 | 125,409 | 215,848 |
| 3 | 45,855 | 46,295 | +440 | 5,860 → 5,893 | 43,453 | 53,898 |
| 4 | 19,394 | **19,667** | +273 | 3,042 → **3,071** | 18,826 | 27,383 |
| 5 | 10,304 | 10,442 | +138 | 1,828 → 1,844 | 10,155 | 18,029 |
| 6 | 5,808 | 5,971 | +163 | 1,187 → 1,200 | 5,818 | 13,512 |
| 7 | 3,837 | 3,923 | +86 | 802 → 813 | 3,845 | 11,434 |
| 8 | 2,713 | 2,748 | +35 | 580 → 589 | 2,701 | 10,243 |
| 9 | 2,054 | 2,072 | +18 | 441 → 450 | 2,045 | 9,562 |
| 10 | 1,669 | 1,681 | +12 | 335 → 340 | 1,663 | 9,156 |

At k=4: remote 16,292, package 3,375. pipeworx-io is **1 of 19,667** k≥4
tools in both runs; its counter edits are not monetary.

## 4. Primary Max-K result (N = 300)

| Unit | Overall | Remote | Package |
| --- | --- | --- | --- |
| **Primary: server-level groups** | **10** (340 groups; 269 at k=11) | **10** (325; 261) | **5** (321; 174) |
| Secondary: cap-5 cluster representatives | 13 (363) | 13 (359) | 6 (401) |

The previous run's secondary result was 13 / 13 / 6, so it is unchanged. The
evaluation-target decision built on this result is recorded in ADR 005.

## 5. Reconciliation: the review's 17,612 vs r1-20261127's 19,394

Factors were switched cumulatively from the review's method to the pipeline's,
on the same event chains.

| Step | k≥4 | Change |
| --- | ---: | ---: |
| Review method (05 rule, block every launch difference, 04 ratio flapping) | 17,612 | reproduced exactly |
| + launch rule (block only a sandbox change at the same package version) | 19,392 | **+1,780** |
| + definition-continuity check | 19,392 | 0 |
| + A→B→A→B flapping instead of the 04 ratio | 19,392 | 0 (identical at k=4) |
| + hidden-character override | 19,394 | **+2** |
| + pipeline version semantics (new segment after a gap) | 19,394 | 0 |

**Fully attributed; 0 unexplained.** The final run then adds +273 from the
monetary rule, giving 19,667.

## 6. Test results (executed)

| Check | Result |
| --- | --- |
| `uv run --locked pytest -q` | 81 passed, 3 skipped (opt-in) |
| `HISTOR_GOLDEN=1 … pytest tests/integration` | 4 passed: golden 20/20; R10 05 and 04 counts; end-to-end fixture |
| Golden update | 2 tools changed, both by the monetary amendment: `get_token_verdict` k 5→6 (change 23236 `$0.02`→`$0.01`) and `options_expiration_check` no target → 46591, k=2 (`0.001`→`0.0205`). Investigated before updating |
| Nesting | tool-table validator passed on 215,945 tools (both definitions); random-history property test passed |
| Determinism (real data) | second seeded cluster and Max-K run: identical rows for all 215,945 tools, identical `max_k.json` |
| Ruff check / format / `git diff --check` | pass / 75 files formatted / clean |

## 7. Decision records

ADRs 002, 003, 004 and the new 005 are rewritten in the format Question ·
Decision · Why · Alternatives · Effect on counts, using numbers from
r1-final-20261127. They cover:
- **ADR 002:** trivial/substantive, the monetary amendment, hidden characters,
  reversions and `casefold`;
- **ADR 003:** segment after a gap, flapping, the launch rule with its 51
  inspected cases, names-only, missing digests and chain breaks;
- **ADR 004:** clusters, seed 42, server-level groups as the primary unit, and
  caps;
- **ADR 005:** the main curve (k = 1…5 on 10,442 ≥5-version targets) and the
  extended curve (k = 1…10 on 1,648 remote targets, with its limitation).

## 8. Still open

1. **Your decision** on numbers in URLs/paths, limits, ports and version pins.
   No genuine cases were found in the samples.
2. **Independent review** of the uncommitted diff (Claude must not approve it).
3. **Commit** on your request, then regenerate the manifest so `git_revision`
   matches.
4. **Scanner limitation:** "new at target" compares the target change's own
   before/after.
5. **Configuration-only launch differences** are kept and flagged; review them
   before labeling.

---

# Review-fix addendum (REV-023 to REV-030), 2026-11-27

- **Status:** IMPLEMENTED and committed in `c1ad637` (owner request,
  2026-11-30), pending a fresh independent review. Not approved.
  These fixes were implemented by Claude at the owner's request, after Claude
  had also written the review (`reports/reviews/histor_step08_final_review.md`).
  They must not be treated as approved by that review.
- **Base:** `43bc21c` plus the uncommitted working-tree changes below. The
  earlier code (`d7f9830` and its uncommitted run) is committed in `43bc21c`;
  the main report's "uncommitted" status refers to that earlier state.
- **Owner decisions applied:**
  - REV-025: tighten the monetary rule. Exclude dates and clock times, and
    require an attached currency marker or a same-clause pricing word. Record
    `monetary_basis`.
  - REV-026: cluster over every eligible window length.
- **Outputs:** `data/interim/histor/eligibility/r1-review-fixes-20261127/`,
  written from a new, empty directory. No earlier run, the raw snapshot or
  the stage-2 audit was modified. The report and manifest were regenerated
  once, after correcting the reason-code descriptions; the superseded copies
  are kept as `*-before-reason-text.*`.

## Changes by finding

| Finding | Change |
| --- | --- |
| REV-023 | `windows.first_appearance_index`; `_walk` stops at a tool's first appearance (absent → first present) without a failure code. A re-addition after removal stays `unknown_state`. ADR 003 §4–5. Report reason meanings updated |
| REV-024 | The report method text (`report.py`) states the monetary amendment, its basis counts and the hidden-character override |
| REV-025 | `revisions.monetary_basis` (currency / pricing_word / None) with side-wise reading, date/time exclusion, attached currency markers and same-clause pricing words. `monetary_number_edit` wraps it. `histories.py` stores `monetary_basis` per event. ADR 002 §2 |
| REV-026 | `clusters.py` links every trailing window length (exact and normalized). The representative is drawn among the members with the longest window. New method `shorter_window`. ADR 004 §1–2 |
| REV-027 | ADR 002 §1a (empty field list), "Other numeric categories" Question line; ADR 003 §6 (scanner "new at target"); ADR 004 §6 (cluster file, cross-source clusters); ADR 005 cross-source note; methodology doc uses `clusters.parquet`. Corrections below |
| REV-028 | The manifest records `code_matches_git_revision` and `uncommitted_code_paths` (code outside the repository counts as uncommitted), plus the four R11 limitations, with the window length derived from the raw manifest |
| REV-029 | Exact reason-code sets; first-appearance and re-addition tests; monetary false-positive tests; cross-length cluster test; manifest revision test; R10 block-tier 403/372 test (`HISTOR_AUDIT_OUT`); structural R1 trivial-count identity test. The R10 default histories path points to the new run |
| REV-030 | Schema-path prices documented as a limitation (ADR 002 §2) |

## Results (r1-review-fixes-20261127, measured)

| k | Eligible (before → after) | Remote | Package | Representatives (before → after) | Server-level groups (before → after) |
| ---: | --- | ---: | ---: | --- | --- |
| 2 | 208,994 → **208,966** | 159,267 | 49,699 | 125,409 → 123,594 | 12,302 → 12,152 |
| 3 | 46,295 → **46,271** | 35,244 | 11,027 | 43,453 → 42,516 | 5,893 → 5,800 |
| 4 | 19,667 → **19,638** | 16,264 | 3,374 | 18,826 → 18,288 | 3,071 → 3,009 |
| 5 | 10,442 → **10,418** | 8,946 | 1,472 | 10,155 → 9,806 | 1,844 → 1,805 |
| 6 | 5,971 → 5,943 | 5,380 | 563 | 5,818 → 5,612 | 1,200 → 1,171 |
| 7 | 3,923 → 3,911 | 3,627 | 284 | 3,845 → 3,719 | 813 → 787 |
| 8 | 2,748 → 2,744 | 2,582 | 162 | 2,701 → 2,622 | 589 → 573 |
| 9 | 2,072 → 2,067 | 1,980 | 87 | 2,045 → 1,995 | 450 → 433 |
| 10 | 1,681 → 1,676 | 1,643 | 33 | 1,663 → 1,628 | 340 → 329 |

**Max-K (N = 300), unchanged:**

| Unit | All | Remote | Package |
| --- | --- | --- | --- |
| Primary | 10 (329) | 10 (316) | 5 (319) |
| Secondary | 13 (348) | 13 (344) | 6 (389) |

**Monetary rule:** 2,442 modifications (currency 2,321, pricing word 121; 1,674 tools on 264 servers) against 2,642 under the superseded span rule.

**Trivial identity:** R1 trivial 226,142 = 228,627 − 43 − 2,442; R1 substantive 318,102.

**Fixed-order funnel at k=4:** from 215,945, the removals are:

| Step | Removed |
| --- | ---: |
| No target | 6,884 |
| Missing digest | 9,883 |
| Unknown state | **320** (was 16,624) |
| Sandbox | 111 |
| Flapping | 483 |
| Insufficient history | **178,626** (was 162,370) |
| **Remaining** | **19,638** |

- Independent k=4 counts: unknown state 320, chain break 8,009, flapping 523.
- 10,204 tools fail more than one check (was 26,508).

**Duplicates:** k≥4 representatives sharing an exact k-window: 421 → 0. At k≥5: 277 → 0.

**pipeworx-io:** 1 of 19,638 k≥4 tools.

## Verification (executed 2026-11-27)

| Check | Result |
| --- | --- |
| `uv run --locked pytest -q` | 87 passed, 5 skipped (opt-in) |
| `HISTOR_GOLDEN=1 HISTOR_GOLDEN_HISTORIES=…/r1-review-fixes-20261127/histories.parquet HISTOR_AUDIT_OUT=… pytest tests/integration` (`python -I`) | 6 passed: golden 20/20 (values unchanged), R10 05 and 04 counts, block tier 403/372, R1 trivial identity, end-to-end fixture |
| `ruff check .`, `ruff format --check .`, `git diff --check` | pass / 76 files formatted / clean |
| Tool-table validator (pipeline stage) | passed on 215,945 tools |
| Independent window re-implementation using the reviewer's own monetary code, over all histories | 0 mismatches (target, max k, window hashes); `monetary_basis` agrees on every event |
| Table-level recomputation (nesting, distribution, funnel, overlap, groups, Max-K) | 0 mismatches |
| k=4 `unknown_state` windows stopping at a first appearance | 0 of 320 |
| The reviewer's exact all-suffix clusters refine the pipeline clusters; one longest-window representative per cluster | 0 violations over 123,594 k≥2 clusters (130,573 clusters in total) |
| Determinism: clusters and Max-K rerun twice | byte-identical (`7082fc0d…`, `3741cf8d…`) |
| Manifest | input and output hashes recorded. `git_revision` 43bc21c, `code_matches_git_revision` false (8 uncommitted code paths), runtime 1,090 s, status `verification_incomplete` |

## Corrections to the earlier sections of this report

- **Status:** "uncommitted" in the main report and the final-pass addendum
  refers to the state before commit `43bc21c`.
- **Deviation 1:** the segment-after-gap rule is ADR 003 §1, not ADR 002.
- **Deviation 8:** the primary Max-K unit is server-level groups (ADR 004
  §3/§5). Capped representatives are the secondary unit.
- **Deviation 5 (scanner "new at target")** and **deviation 7 (cluster file,
  cross-source representatives)** are now ADR 003 §6 and ADR 004 §6.

## Commit and manifest (2026-11-30)

- Code, configuration, tests, docs and report markdown committed in
  `c1ad637` (ADR 004 §7 records the cluster-size check, keeping all-k
  linking). Before committing: 87 passed / 5 skipped; real-data 6 passed;
  ruff clean.
- Manifest regenerated after the commit:
  - `git_revision` `c1ad637`;
  - `code_matches_git_revision` true, with no uncommitted code paths;
  - output, source and code hashes identical to the pre-commit manifest, so
    the outputs were produced by exactly the committed code;
  - status `verification_incomplete`.
- The pre-commit manifest is kept as `manifest-before-commit.json`. A tracked
  copy of the new manifest is
  `data/manifests/histor_step08_r1-review-fixes-20261127.json`.

## Portable manifest paths (2026-11-30)

- Manifests now write every path as `${ROOT}/relative/path`. The roots
  `HISTOR_ROOT`, `AUDIT_ROOT` and `REPO_ROOT` are declared in
  `configs/data/histor.yaml` and located through the environment or the
  local, gitignored `.env` (committed in `12d26f1`).
- `data/manifests/histor_step08_r1-review-fixes-20261127.json` was rewritten
  by `--relativize-manifest`:
  - 176 path strings changed;
  - all 178 hash values and 170 numeric values are identical;
  - `git_revision` stays `c1ad637`, the code that produced the outputs.
- `manifest-before-commit.json` (local, not committed) was rewritten the same
  way, with a `path_rewrite_note`.
- `data/manifests/histor_step08_r1-review-fixes-20261127_at-12d26f1.json` was
  generated by the new code at `12d26f1`:
  - `code_matches_git_revision` true;
  - sources, inputs, outputs, counts and limitations identical to the
    manifest above;
  - only the three files changed for portable paths have different code
    hashes (`manifest.py`, `prepare_histor.py`, `histor.yaml`).
- A test now fails if any committed manifest contains an absolute path.
- **Resolved 2026-11-30:** the paths in the report files and the history were
  removed (see the next section).

## REV-031 to REV-034 and history squash (2026-11-30)

- **Status:** implemented by Claude at the owner's request, after the
  independent re-check (`reports/reviews/histor_step08_recheck.md`, NOT READY
  only for REV-031). Not approved; a fresh independent check is required.
- **Changes:**
  - REV-031: machine paths removed from the 9 tracked report files. Scratchpad
    references now read "(session scratchpad, temporary, not retained)", and
    temporary paths inside commands use `$TMPDIR`. `.DS_Store` is ignored.
  - REV-032: ADR 002 §2 records the accepted pricing-word false positives (at
    most −21 tools at k=4, Max-K unchanged). It now says that only ISO-format
    dates and clock times are excluded.
  - REV-033: `tests/unit/test_histor_max_k_and_report.py` adds Max-K rule
    tests (group and capped counts, a non-monotone series, overwrite and
    configuration guards) and an R1 method-text test. An opt-in real-data test
    checks the generated report's method paragraph.
  - REV-034: the manifest now hashes `assessment.parquet`,
    `annotations.parquet`, `scanner.parquet`, `fields.parquet`,
    `classifications.parquet` and `history_length_distribution_raw.csv`. The
    required `--artifact` list is in `docs/methodology/data_preparation.md`.
- **Manifest:** one tracked manifest,
  `data/manifests/histor_step08_r1-review-fixes-20261127.json`, regenerated
  at X. It records `code_matches_git_revision` true. Its sources, auxiliary
  inputs, the 13 earlier outputs, the counts, the limitations and all code
  hashes are identical to the previous portable manifest; 6 intermediate
  hashes are added. The two earlier manifests (c1ad637, 12d26f1) were removed
  from tracking.
- **History note:** Commits d7f9830 through 4b82c98 were squashed into X (166e55cda9d0cbf6fd9236d228425d824aaa96a6); its tree equals backup/step08-pre-clean-20261130 plus this task's changes. The old commits exist only under the local backup tag.

## Open items

- A fresh independent check of X (`166e55c`), the manifest commit Y and the
  `r1-review-fixes-20261127` outputs.
- Owner acceptance.
