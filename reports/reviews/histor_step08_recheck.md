# Independent re-check: HISTOR Step 08 review fixes (REV-023 to REV-030)

- **Reviewed revision:** `16c52373f865c451594cd4610f6dd9993df2b8f9` (HEAD of
  `feat/histor-step-08-eligibility`). The task named `<FINAL_HASH>`, a
  placeholder that was never filled in, so I reviewed HEAD. The working tree is
  clean apart from an untracked `.DS_Store`. The branch is 6 commits ahead of
  `origin` and not pushed.
- **Diff under review:** `43bc21c..16c5237`, which is `c1ad637` (fixes), `999175f`
  and `16c5237` (manifests) and `12d26f1` (portable manifest paths). It covers
  41 files, +5,268 / −146 lines.
- **Outputs reviewed:** `data/interim/histor/eligibility/r1-review-fixes-20261127/`
  and the tracked manifests in `data/manifests/`.
- **Implementation evidence checked:** the review-fix addendum in
  `reports/implementation/histor_step08_spec_compliance.md`, the cluster-size
  check in `reports/reviews/histor_step08_cluster_size_check.md` and ADRs
  002–005.
- **Previous record:** `reports/reviews/histor_step08_final_review.md`, verdict
  READY WITH FIXES at `43bc21c`.
- **Reviewer and mode:** Claude, acting as independent reviewer under `CLAUDE.md`.
  - The review was read-only. No code, data, configuration or test was changed;
    this report is the only file written to the repository.
  - All Python ran with `-I`. Tool text was read only as data and never
    executed.
  - My verification scripts were written from scratch for this re-check. They
    did not reuse the implementer's scripts or the earlier review's scripts,
    which no longer exist.
- **Date:** 2026-11-30.

Note on independence: the fixes, the cluster-size check and ADR 004 §7 were
written by an earlier Claude session acting as implementer. This re-check
treats them as unreviewed claims.

## 1. Verdict

**NOT READY**, for one reason only: check 4's hygiene requirement fails.
Absolute scratchpad paths that contain the local username are still in three
tracked review reports at HEAD. They are also in the unpushed commit `999175f`
(the manifest before the path rewrite). See REV-031.

**The research content is verified.** Every count, eligibility decision,
cluster, representative and Max-K value I recomputed independently equals
the pipeline's:

- all 215,945 tools;
- all 544,244 modifications;
- all 297 fixed-order funnel rows.

REV-023, REV-025, REV-026, REV-027, REV-028 and REV-030 are fixed or resolved.
REV-024 and REV-029 are fixed apart from two missing low-priority tests.
No P0 or P1 issue was found.

Once REV-031 is fixed, the outputs meet the bar for **READY**:

1. Remove the paths from the three reports.
2. Decide whether to rewrite the unpushed `999175f` before the first push. This
   rewrites history, so it needs the owner's explicit authorization.

Owner acceptance is still required.

## 2. Per-check table

| # | Check | Result | Evidence (summary; details in §4–§6) |
| --- | --- | --- | --- |
| 1 | REV-023 to REV-030 | 6 FIXED, 2 PARTIAL (test gaps only) | §3 |
| 2 | Independent recomputation (k = 2…10, representatives, groups, Max-K, identity) | **PASS** | §4. 0 mismatches. Max-K is 10 / 10 / 5 primary and 13 / 13 / 6 secondary. 226,142 = 228,627 − 43 − 2,442 holds per event. |
| 3 | Cluster-size check | **PASS** | §5. The size distribution reproduces exactly. The 3 largest clusters are single shared windows, not chains. Max-K is unchanged under k ≥ 3 linking. |
| 4 | Manifests: portability and the path rewrite | **FAIL** (manifests PASS, tracked docs FAIL) | §6. Manifests at HEAD have no absolute paths, and the rewrite changed 0 of 177 hash values and 0 of 170 numbers. However, 3 tracked reports contain the username, and 5 more contain `/private/tmp` paths (REV-031). |
| 5 | Tests, golden tests, ruff, determinism | **PASS** | 92 passed / 5 skipped. `HISTOR_GOLDEN=1` gives 6 passed. Ruff is clean. Clusters and Max-K rerun twice and the assessment rerun once at HEAD are byte-identical to the committed outputs. |
| 6 | ADRs 002–005 match the code; reports tracked | **PASS** (one P3 wording gap) | §7. `reports/implementation/*.md` and `reports/reviews/**/*.md` are tracked (20 files). ADR 002 §2 says "dates" in general, but the code excludes only ISO dates and clock times (REV-032; 0 real cases). |

## 3. REV-023 to REV-030

| Finding | Status | Evidence |
| --- | --- | --- |
| REV-023: tool additions labelled `unknown_state` | **FIXED** | See below. |
| REV-024: report method text missing the monetary amendment | **PARTIAL** (text fixed, test missing) | See below. |
| REV-025: monetary false positives | **FIXED** (residual risk bounded, REV-032) | See below. |
| REV-026: clusters keyed on the maximum window | **FIXED** | See below. |
| REV-027: decision-record gaps | **FIXED** | See below. |
| REV-028: manifest revision | **FIXED** | See below. |
| REV-029: test gaps | **PARTIAL** | See below. |
| REV-030: schema-path prices | **RESOLVED** (documented; shown to be empty in this snapshot) | See below. |

**REV-023 — FIXED.**

- **Code.** `first_appearance_index` (`windows.py:77-91`) finds the tool's
  addition. `_walk` stops there (`windows.py:128-136`). The only check at that
  point is a chain break.
- **Previous run re-walked.** I re-walked the previous run's histories
  (`r1-final-20261127`, with its own R1 classes) with my own implementation of
  the new rule. It reproduced that run's target and max k for **215,945 / 215,945**
  tools. A copy with the old rule also gives 215,945 / 215,945. Only the reason
  codes change: k=4 `unknown_state` goes from 16,624 to 320. **Eligibility is
  unchanged.**
- **Why the new run's counts differ.** The new run differs from `r1-final` only
  through the monetary tightening (REV-025).
- **Recomputed k=4 funnel** (215,945 tools, all sources), identical to
  `eligibility_funnel.csv`:

  | Step | Removed |
  | --- | ---: |
  | No target | 6,884 |
  | Missing digest | 9,883 |
  | Unknown state | 320 |
  | Names-only, chain break, same-timestamp, summary mismatch | 0 |
  | Sandbox | 111 |
  | Flapping | 483 |
  | Insufficient history | 178,626 |
  | **Eligible** | **19,638** |

  - Remote: 6,751 / 7,274 / 319 / 0 / 0 / 482 / 134,928, leaving 16,264.
  - Package: 133 / 2,609 / 1 / 111 / 1 / 43,698, leaving 3,374.
  - Independent counts at k=4: unknown state 320, chain break 8,009, flapping
    523, names-only 9,883.
  - Tools failing more than one check: 10,204.
- **All 320 remaining k=4 `unknown_state` windows are genuine.** Every one is a
  removal followed by re-addition: 268 involve absent states only, and 52 also
  have a missing digest. None stops at a first appearance.
- **Fixture.** It now encodes a re-addition (`test_histor_spec_r12.py:110-115`).

**REV-024 — PARTIAL.**

- **Fixed:** the generated report's method text now states the monetary
  amendment and the date exclusion with ADR references. See
  `histor_eligibility_report.md` lines 23, 224 and 391 in the run directory, and
  `report.py:510-516` and `report.py:796-798`.
- **Missing:** the requested regression test asserting that the method text
  names the monetary rule. `tests/unit/test_histor_report.py` contains no
  monetary assertion (REV-033).

**REV-025 — FIXED (residual risk bounded, REV-032).**

- **My implementation.** I wrote my own reading of ADR 002 §2, not the code (`a_classify.py`).
- **Agreement with the pipeline:**
  - My implementation agrees with the pipeline's per-event `monetary_basis` on **544,244 / 544,244** modifications.
  - Totals: currency 2,321, pricing word 121, total **2,442**, on 1,674 tools and 264 servers.
  - `monetary_basis` is recorded per event in `histories.parquet` (`histories.py:48`, `histories.py:171`, `histories.py:185`).
- **"Fee: 3 → 4":** classified as `pricing_word` by both the pipeline and my implementation. This holds with and without trailing text, and is covered by `test_histor_spec_r12.py:335`.
- **Hand sample** (seed 2026, real data; excerpts read as data):

  | # | Change | Class | Judgement |
  | ---: | --- | --- | --- |
  | 1 | 19876 `bittensor_registration_cost_history` | currency | `$0.01 → $0.02`: genuine price |
  | 2 | 17522 `hn_search` | currency | `$0.002 → $0.001 per successful call`: genuine |
  | 3 | 18362 `fred_search` | currency | `Costs $0.002 → $0.003 USDC per call`: genuine |
  | 4 | 30825 `compile_xml_agent_prompt` | currency | `L402 100 → 20 sats`: genuine |
  | 5 | 30812 `conduct_deep_research_investigation` | currency | `L402 1000 → 300 sats`: genuine |
  | 6 | 27098 `keyword_ideas` | pricing word | `Charged … 3 → 7 credits`: genuine |
  | 7 | 107101 `get_backtest_trades` | pricing word | `at most 200 → 100 trades per call`: **false positive** (page size) |
  | 8 | 107557 `esim_price_index` | pricing word | `price index of 197 → 199 countries`: **false positive** (counter) |
  | 9 | 73599 `hermoso_credits` | pricing word | `includes 150 → 155 free credits`: ambiguous (plan allowance) |
  | 10 | 73600 `upgrade_plan` | pricing word | same template as #9: ambiguous |
  | 11–13 | 74272, 60688, 120005 `whats_new` | non-hit | ISO timestamps (`…T19:58:56Z`): correct |
  | 14 | 58432 `deep_research` | non-hit | `7,174 → 7,176 tools` counter: correct |
  | 15 | 67410 `ask_pipeworx_beta` | non-hit | `7,176 → 7,181 tools` counter: correct |
  | 16 | 92837 `transcribe` | non-hit | `about 18 → 17 s`; the price is in another clause: correct |
  | 17 | 63108 `cbam_get_certificate_price` | non-hit | `100 → 10 successful answers/day` quota: correct (owner rule keeps quotas trivial) |
  | 18 | 40415 `fii` | non-hit | `60 → 1000 consultas por hora` rate limit: correct |
  | 19 | 68 `bsc_token_preflight` | non-hit | pricing word only in another clause: correct |
  | 20 | 92947 `linea_block` | non-hit | `404 → 422, uncharged` HTTP code: correct (`uncharged` is not a pricing word) |

  - Currency hits: 5 / 5 genuine.
  - Non-hits: 10 / 10 correct, including 3 dates, 2 counters and 3 quotas.
  - Pricing-word hits: 1 genuine, 2 false positives, 2 ambiguous.
- **Real-data price leakage through the date skip:** I found 0 tokens where a date or
  clock time and a currency symbol occur together. A price therefore never
  hides behind the date skip in this snapshot.
- **Remaining residual false positives** are in REV-032.

**REV-026 — FIXED.**

- **Code.** `clusters.py:117-130` links every trailing window length, exact and
  normalized. The representative is drawn among the longest-window members
  (`clusters.py:148-157`).
- **Re-implementation.** My own clustering (`d_clusters.py`) re-read and
  re-hashed all 499,485 window definitions from raw `toolsets.jsonl` by
  offset, then normalized them. It reproduces the pipeline for 215,945 / 215,945
  tools on each of `cluster_id`, `representative`, `selection_order` and
  `cluster_size`.
- **Representative windows are distinct.** For each k from 2 to 6, the number
  of representatives sharing an identical k-window is **0 exact and 0
  normalized**.
- **The cluster is the same at every k.** Each tool has one `cluster_id`, and
  the k-level duplicate relation never crosses it: clustering the k-eligible
  tools on k-windows alone gives **0** links across clusters for k = 2…6. Every
  per-k cluster is therefore contained in the single all-k cluster.
- **Regression test.** It exists (`test_histor_spec_r12.py:533`).

**REV-027 — FIXED.**

- ADR 002 §1a covers the empty field list (ambiguity #2), and "Other numeric
  categories" now has its **Question** line.
- ADR 003 §6 covers scanner "new at target" (#5).
- ADR 004 §6 covers the cluster file and cross-source clusters (#7). I
  verified its figures: remote 1,497 + package 319 against 1,805 overall at
  k=5, so 11 groups span both sources.
- `docs/methodology/data_preparation.md` uses `clusters.parquet`.
- The implementation report has a "Corrections" section (lines 415-424). The
  earlier stale text stays, but is superseded explicitly.

**REV-028 — FIXED.**

- **Manifest at 12d26f1.**
  `data/manifests/histor_step08_r1-review-fixes-20261127_at-12d26f1.json`
  records `git_revision` 12d26f1 and `code_matches_git_revision: true`.
  - All 24 of its code hashes equal the blobs at 12d26f1 and at HEAD. HEAD
    differs from 12d26f1 only in the manifest file and two reports.
  - All 151 data hashes match the files on disk: 10 sources, 128 auxiliary
    inputs and 13 outputs.
- **Manifest at c1ad637.** The tracked manifest records `git_revision` c1ad637.
  - Its 24 code hashes equal the blobs at c1ad637.
  - At HEAD, only `manifest.py`, `prepare_histor.py` and `histor.yaml` differ.
    These are the path-portability changes and are not used by any stage
    that produces outputs.
- **Manifest written at run time.** `manifest-before-reason-text.json` was
  written at the end of the run (2026-11-27 21:27 local). It differs from
  c1ad637 only in `report.py`, which matches the documented regeneration of the
  report's reason text.
- **Content evidence.** Reruns at HEAD are byte-identical to the committed
  outputs:
  - assessment `b7668c21…`;
  - clusters `7082fc0d…` (×2);
  - Max-K `3741cf8d…` (×2).
- **Limitations list.** The four R11 limitations are in the manifest
  (9 limitations in total).

**REV-029 — PARTIAL.**

- **Present and passing:**
  - exact reason-code sets (`test_histor_spec_r12.py:365`);
  - first appearance (`:371`) and re-addition (`:387`);
  - monetary false-positive classes (`:400`);
  - cross-length clusters (`:533`);
  - manifest revision (`:548`);
  - R10 block tier 403 / 372 (`test_histor_r10_regression.py:75`);
  - structural R1 identity (`:97`);
  - the R10 default histories path now points to the new run (`:20-25`).
- **Still missing:**
  - a test of `statistics.max_k_rule` itself, including the non-monotone case
    (`max(passing)` at `statistics.py:532`). The real counts are monotone, as I
    verified;
  - the REV-024 report-text test.

  Both are tracked as REV-033.

**REV-030 — RESOLVED (documented limitation; empty in this snapshot).**

- **Rule scope.** The monetary rule reads only the description word diff
  (`revisions.py:141-189`), so it does not apply to schema description text.
- **Why this does not matter for the 05 rule.** The 05 rule marks a schema
  change trivial only when the **whole** old+new value consists of digits and
  date/number punctuation (`revisions.py:91-99`). Any schema description with
  a price and words is therefore already substantive.
- **Measured on raw data:**
  - 786 modifications have only 05-trivial schema changes;
  - 0 of them contain a currency symbol;
  - pricing words cannot occur in them.
- **Documentation.** ADR 002 §2 records the limitation. No change is needed.

## 4. Recomputed counts against the pipeline

**Method.**

1. **Classification (`a_classify.py`).** I classified every modification in raw
   `changes.jsonl`, using the frozen stage-2 05 regex copied from the audit
   script and my own monetary reading. The 43 hidden-character overrides were
   then confirmed against raw definitions re-hashed by me (43 / 43).
2. **Windows (`b_windows.py`).** I walked windows over the per-event digests,
   hashes and statuses in `histories.parquet`. The walk uses my own R1 classes,
   my own sandbox rule from raw `package_observations.jsonl` and raw package
   versions, and my own flapping, failed-check and funnel logic.
3. **Comparison.** Against the pipeline, my results agree on:
   - target and max eligible k for **215,945 / 215,945** tools, with no k cap
     (the pipeline's maximum is 709);
   - window states and failed-check sets for k = 2…20: 215,945 / 215,945;
   - per-event `r1_class`: 544,244 / 544,244.

**Eligible tools, representatives and server-level groups:**

| k | Eligible all (mine / pipeline) | Remote | Package | Representatives (mine = pipeline) | Groups all | Groups remote | Groups package |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 208,966 / 208,966 | 159,267 | 49,699 | 123,594 | 12,152 | 8,328 | 4,052 |
| 3 | 46,271 / 46,271 | 35,244 | 11,027 | 42,516 | 5,800 | 4,439 | 1,449 |
| 4 | 19,638 / 19,638 | 16,264 | 3,374 | 18,288 | 3,009 | 2,393 | 648 |
| 5 | 10,418 / 10,418 | 8,946 | 1,472 | 9,806 | 1,805 | 1,497 | 319 |
| 6 | 5,943 / 5,943 | 5,380 | 563 | 5,612 | 1,171 | 1,006 | 173 |
| 7 | 3,911 / 3,911 | 3,627 | 284 | 3,719 | 787 | 696 | 95 |
| 8 | 2,744 / 2,744 | 2,582 | 162 | 2,622 | 573 | 522 | 53 |
| 9 | 2,067 / 2,067 | 1,980 | 87 | 1,995 | 433 | 399 | 36 |
| 10 | 1,676 / 1,676 | 1,643 | 33 | 1,628 | 329 | 316 | 15 |

The remote/package eligible counts and all group counts are mine. They equal
the implementation report and `max_k.json`: 0 mismatches over k = 2…30, both
arms and 3 sources.

**Max-K (N = 300; secondary unit uses server cap 5):**

| Unit | All | Remote | Package | Expected |
| --- | --- | --- | --- | --- |
| Primary (server-level groups) | **10** (329; 259 at k=11) | **10** (316; 253) | **5** (319; 173) | 10 / 10 / 5 ✓ |
| Secondary (cap-5 representatives) | **13** (348; 287 at k=14) | **13** (344; 285) | **6** (389; 196) | 13 / 13 / 6 ✓ |

Every count series is monotone in k for k = 2…30.

**Trivial identity.** Each term was computed independently and matched per event:

- 05-trivial: 228,627;
- monetary: 2,442;
- hidden-character overrides: 43, all confirmed in the definitions;
- R1 trivial: **226,142** = 228,627 − 43 − 2,442 ✓;
- R1 substantive: 318,102.

**Further reproduced figures:**

| Figure | Value |
| --- | --- |
| R10 05 tiers | 208,115 / 46,206 / 20,112 / 10,869 / 1,806 |
| R10 04 counts | 27,228 / 27,106 |
| R10 block tier | 403 instances / 372 tools |
| Effect of the monetary rule at k=4 | 19,394 without the rule → 19,638 with it (+244, as ADR 002 §2 states) |
| Sandbox exclusions (ADR 003 §3) | 95 at k=2, 111 at k=4 |
| Caps at k=4 (ADR 004 §4) | server 3,136 / 6,669 / 8,671 / 11,392; publisher 9,420 / 13,586 / 15,039 |
| pipeworx-io | 340 representatives at k≥2; 1 tool at k≥4 |
| ADR 005 | 10,418 targets in 1,805 groups; 1,643 remote targets at k≥10 in 316 groups |

The R10 rows come from the golden tests, which I ran myself.

## 5. Cluster-size check

**Size distribution.** My clusters cover 123,594 clusters and 208,966 tools at
k≥2 and reproduce the report's §2 table cell for cell:

| Size | Clusters (all) | Tools (all) | Clusters (remote) | Tools (remote) | Clusters (package) | Tools (package) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 117,478 | 117,478 | 70,395 | 70,395 | 47,083 | 47,083 |
| 2–5 | 5,897 | 12,691 | 5,373 | 10,135 | 1,996 | 2,556 |
| 6–20 | 125 | 1,076 | 121 | 1,016 | 21 | 60 |
| 21–100 | 51 | 1,941 | 51 | 1,941 | 0 | 0 |
| >100 | 43 | 75,780 | 43 | 75,780 | 0 | 0 |

Further matches with the report:

- The 43 clusters over 100 tools are sized 2,317 ×30, 1,848, 1,847, 362, 361,
  243 ×6, 158 and 118 ×2.
- Their publishers are `sadri-dridi` (31), `pipeworx-io` (10) and `a2awire`
  (2). Each of the 43 has a single publisher.
- 1,489 clusters mix remote and package tools.

**The largest clusters, inspected by hand.** I took the three largest, with
ties broken by `cluster_id`, plus the largest cluster from another publisher.
I chose my own pairs with seed 2026.

| Cluster | Size / servers | Tool / publisher | Structure | Pairs inspected |
| --- | --- | --- | --- | --- |
| `02fb407615e3` | 2,317 / 2,317 | `utc-time` / `io.github.sadri-dridi` | One exact 2-version window (`a3bc00e621 → 3192308527`) shared by **all** 2,317 members. Description "Current UTC timestamp." | `33cfc616a0a3e1dc`–`905c2438c3998933`, `e593f7bc87f127dc`–`e8b2fb8cf570c2f9`, `2c93d61481057bdb`–`6199bfb8c303b742` |
| `0c18b819a393` | 2,317 / 2,317 | `playwright-url-ok` / same | One exact window (`d73df299de → b17c4c672a`) shared by all members | `fcaf3fb968e151e2`–`bc7cd7d0b1e7e3ac`, `f74757474fc81e3c`–`df20f543dbe0aa44`, `c6a0ee414a2c147e`–`6a3290fbe0f84a21` |
| `0fa5a031aa5c` | 2,317 / 2,317 | `status-catalog` / same | One exact window (`12f0325749 → 8fcb460f41`) shared by all members | `0119b778777fc96f`–`2256620f9572131d`, `3041701f236adb2d`–`81f29ed356bd685d`, `2aa450040289413c`–`ca8a88480e04bb2f` |
| `879759464c8e` | 1,848 / 1,848 | `company_register_search` / `io.github.pipeworx-io` | One exact window (`3e1b30373f → b4803ed3b0`) shared by all members | `02e1c103f5eb05b0`–`e52395c27c2d2169`, `fcceb3a7a3940401`–`c07729006e19ac65`, `878f466e599bb59d`–`bf31f7c786b7adde` |

In each of these 12 pairs, the windows are identical and the toolset digests
differ. The largest clusters are therefore **real template duplication with
zero chaining**: one window, one publisher, one tool per server. Splitting them
would put copies of the same history on both sides of a train/test split.

**Max-K under k ≥ 3 linking.** I recomputed this with my own code:

- clusters among k≥2 tools: 205,305;
- representatives at k=2: 205,305.

| Unit | All | Remote | Package |
| --- | --- | --- | --- |
| Primary | **10** (329; 259 at K+1) | **10** (316; 253) | **5** (320; 173) |
| Secondary | **13** (348; 287) | **13** (344; 285) | **6** (391; 200) |

**Max-K is unchanged** against all-k linking. These values match ADR 004 §7
and the report's §5.

**Not re-verified:** the report's §4 and §6 chaining figures: 81 clusters /
223 tools, 20 disjoint-prefix splits, 21 short-description clusters and 51
normalized-name siblings. Of the report's §6 figures, only the top-cluster
structure was checked.

## 6. Manifests and paths

**Data hashes.** `m_manifest.py` resolved every `${ROOT}` path. All 151 data
hashes in both tracked manifests match the files: 10 sources (with the
snapshot `manifest.json` hash) plus 128 auxiliary inputs and 13 outputs.

**Path rewrite.** I compared the c1ad637 manifest as committed in `999175f`
(absolute paths) with the rewritten one at HEAD, after normalizing roots:

- Both have 413 identical leaf keys.
- **0 of 177** hash-valued leaves changed. I count 177; the implementation
  report says 178. No hash changed either way.
- **0 of 170** numeric leaves changed.
- The only other changed value is `config_path`
  (`configs/data/histor.yaml` → `${REPO_ROOT}/configs/data/histor.yaml`).

**Portability.**

- **Manifests:** no absolute path or username in either tracked manifest at
  HEAD (`git grep`), and `test_committed_manifests_contain_no_absolute_paths`
  passes.
- **Other tracked files at HEAD: FAIL.** See REV-031.

## 7. Tests, determinism and documentation

**Tests and static checks:**

| Command (reviewer, `uv run --locked`, `python -I`) | Result |
| --- | --- |
| `pytest -q -rs` | **92 passed, 5 skipped**. All 5 skips are opt-in `HISTOR_GOLDEN` tests. |
| `HISTOR_GOLDEN=1 HISTOR_AUDIT_OUT=$AUDIT_ROOT/out pytest -q tests/integration` | **6 passed**. Covers golden 20, R10 05 / 04 / block tier, the R1 identity and the end-to-end fixture. |
| `ruff check .` / `ruff format --check .` | All checks passed / 97 files already formatted |
| `git diff --check 43bc21c HEAD` | clean |

**Determinism reruns at HEAD** (scratch outputs; no repository file touched):

| Stage | Command | sha256 | Committed output |
| --- | --- | --- | --- |
| Clusters | `--build-clusters`, run 1 | `7082fc0df0b7b250…` | `7082fc0d…` ✓ |
| Clusters | `--build-clusters`, run 2 | `7082fc0df0b7b250…` | `7082fc0d…` ✓ |
| Max-K | `--max-k-rule`, run 1 | `3741cf8d41c14c13…` | `3741cf8d…` ✓ |
| Max-K | `--max-k-rule`, run 2 | `3741cf8d41c14c13…` | `3741cf8d…` ✓ |
| Assessment | `--assess-histories` | `b7668c21…` | `b7668c21…` ✓ |

**ADRs against the code:**

| ADR | Claim | Code | Matches |
| --- | --- | --- | --- |
| 002 §1 | 05 rule verbatim | `revisions.py:62-100` against `scripts/05_revision_substance.py:5,11-22` | ✓ |
| 002 §2 | Side-wise reading, attached currency, same-clause pricing word within 40 characters, colon is not a boundary, `monetary_basis` recorded | `revisions.py:109-189`, `histories.py:48,171,185` | ✓. One gap: "dates" is broader than the code's ISO-date/time regex (`revisions.py:123`), see REV-032 |
| 002 §3 | Hidden-character override | `revisions.py:17-22`, `histories.py:167` | ✓ (43 / 43 confirmed) |
| 003 §2 | A→B→A→B flapping | `windows.py:178-188` | ✓ (523 / 483 reproduced) |
| 003 §3 | Sandbox rule | `metadata.py:90-141` | ✓ (95 / 111 reproduced from raw) |
| 003 §4–5 | `unknown_state` and first appearance | `windows.py:45-51,77-91,128-136` | ✓ |
| 004 §1–2 | All-k clusters, longest-window seeded draw | `clusters.py:117-157` | ✓ |
| 004 §3, §5 | Server-level groups, Max-K | `statistics.py:48-75,462-536` | ✓ |
| 004 §4, §6, §7 | Caps, cross-source groups, k ≥ 3 comparison | (data) | ✓ (§4–5 above) |
| 005 | 10,418 targets / 1,805 groups; 1,643 remote / 316 groups | (data) | ✓ |

**Tracking.** `reports/implementation/*.md` (8 files) and
`reports/reviews/**/*.md` (12 files) are tracked, through the `.gitignore`
lines 226-234. `histor_step08_review_change_set.json` is not tracked, by design:
the rule tracks markdown only.

## 8. New and remaining issues

### REV-031 — P2 — Username and absolute paths in tracked files and unpushed history (confirmed; blocks check 4)

> **Erratum (2026-11-30, reviewer).** The file list below was incomplete.
> It names 7 files, the correction says "8", and it misses two files. The
> complete set of tracked report files with real paths at `16c5237` is
> **9 files**, found with
> `git grep -n -I -E "<path patterns>" HEAD -- . ':!src/mcp_history_security/data/histor/manifest.py' ':!tests/unit/test_histor_manifest_paths.py'`.
>
> | File | Lines |
> | --- | --- |
> | `reports/implementation/development_environment.md` | 21 |
> | `reports/implementation/histor_eligibility_implementation-earlier.md` | 29–31, 93 |
> | `reports/implementation/histor_eligibility_implementation.md` | 71–73, 101 |
> | `reports/reviews/histor_eligibility_review.md` (username) | 13 |
> | `reports/reviews/histor_step08_cluster_size_check.md` (missed) | 185 |
> | `reports/reviews/histor_step08_final_review.md` (missed) | 276 |
> | `reports/reviews/step08-claude/03_TECHNICAL_FINDINGS.md` (username) | 8 |
> | `reports/reviews/step08-claude/04_DATA_AND_STATISTICS_VERIFICATION.md` (username) | 6 |
> | `reports/reviews/step08-claude/06_VERIFICATION_AND_REPRODUCIBILITY.md` | 14 |
>
> This report also matches the scan, but only through the search patterns it
> quotes (lines 67, 404 and in this section). It contains no real path, so it
> is a scan exception. In step 1 of the correction below, read "9 tracked
> files". The finding's severity and the verdict are unchanged.

- **Where (HEAD):** the scratchpad paths below contain the local username:
  - `reports/reviews/histor_eligibility_review.md:13`;
  - `reports/reviews/step08-claude/03_TECHNICAL_FINDINGS.md:8`;
  - `reports/reviews/step08-claude/04_DATA_AND_STATISTICS_VERIFICATION.md:6`.
- **Other absolute paths** without the username, all `/private/tmp/...`:
  - `reports/implementation/development_environment.md:21`;
  - `reports/implementation/histor_eligibility_implementation-earlier.md:29-31,93`;
  - `reports/implementation/histor_eligibility_implementation.md:71-73,101`;
  - `reports/reviews/step08-claude/06_VERIFICATION_AND_REPRODUCIBILITY.md:14`.
- **In history:** commit `999175f` contains
  `data/manifests/histor_step08_r1-review-fixes-20261127.json` with absolute
  paths and the username. It is not on `origin` (the branch is ahead by 6).
  `c1ad637` already contains the three review reports above.
- **Expected:** check 4 requires no absolute paths or usernames in tracked
  files.
- **Evidence:** `git grep -n -I -E "/Users/|/home/[a-z]|/private/(tmp|var)" HEAD`
  and `git grep -l "/Users/<user>" <rev>` for each commit.
- **Impact:** pushing would publish the local account name and machine layout.
  There is no effect on research validity.
- **Minimal correction:**
  1. Replace the paths in the 8 tracked files with `…/scratchpad/` or a
     placeholder.
  2. Before the first push, decide whether to squash or rewrite the 6 unpushed
     commits so that `999175f` and `c1ad637` do not carry the paths. This needs
     explicit owner authorization.
- **Regression test:** extend `test_committed_manifests_contain_no_absolute_paths`,
  or add a sibling test, so that it scans tracked `reports/**/*.md` for
  `/Users/`, `/home/` and `-Users-`.

### REV-032 — P3 — Residual monetary false positives and an ADR wording gap (confirmed, bounded)

- **Where:** `revisions.py:116-120` (pricing words) and `revisions.py:123`
  (date regex); ADR 002 §2.
- **Observed:**
  - 14 of the 121 pricing-word hits rely only on "per call" or "per request".
    Sample #7 shows this can be a page-size limit.
  - 3 rely on "price index"; #8 is a country counter.
  - "Free credits" allowances (#9, #10) are ambiguous.
- **Wording gap:** the ADR says "Dates … are never monetary", but the code
  excludes only ISO dates and H:MM times. Synthetic `11/03/2026` or a bare year
  next to "Prices" or "Cost" is classified `pricing_word` by both the pipeline
  and my implementation. **0 real hits** are of this form.
- **Upper-bound impact:** making every pricing-word hit trivial gives k=2…10 of
  208,921 / 46,247 / 19,617 / 10,407 / 5,935 / 3,909 / 2,739 / 2,064 / 1,674.
  That is −21 tools at k=4.
- **Max-K cannot change.** Removing a tool lowers a group count by at most 1,
  and the margins at K (+29 / +16 / +19 over N) exceed the removals at those k
  (≤2 at k=10, ≤11 at k=5).
- **Correction (owner decision):**
  - Either accept the risk and note it in ADR 002 §2, with "ISO dates and clock
    times" in place of "dates";
  - or drop "per call/request" as a stand-alone pricing word unless a currency
    marker or "credit(s)" is in the same clause.

  Labelers can already audit every case through `monetary_basis`.
- **Regression test:** if the rule changes, add "at most 200 → 100 trades per
  call" (trivial) and "price index of 197 → 199 countries" (trivial).

### REV-033 — P3 — Two requested tests still missing (confirmed)

1. There is no unit test of `statistics.max_k_rule`, including a non-monotone
   count series. Only `server_cluster_components` is tested
   (`test_histor_remediation.py:254`).
2. There is no test asserting that the report's method text names the monetary
   amendment (REV-024).

The real outputs are unaffected: the counts are monotone and the report text is
correct.

### REV-034 — P3 — Pre-existing — The manifest does not hash intermediate inputs to clustering and Max-K (confirmed)

- **Where:** manifest `outputs` and `auxiliary_inputs`.
- **Observed:** `assessment.parquet`, the input to `--build-clusters` and
  `--max-k-rule`, has no hash. Neither do `annotations.parquet`,
  `scanner.parquet`, `fields.parquet`, `classifications.parquet` and
  `history_length_distribution_raw.csv`.
- **Mitigation:** my rerun at HEAD reproduced `assessment.parquet`
  byte-for-byte (`b7668c21…`), and `tool_eligibility.parquet`, which is hashed,
  carries the same windows.
- **Correction:** add these files to the manifest outputs.

### Observations (no action required for Step 08)

- **A stale copy of the research report.**
  `reports/data_quality/histor_eligibility_report.md` (2026-11-26, ignored by
  git) predates the monetary amendment and REV-023. The current R11 report is
  the one in the run directory. Delete or relabel the old copy so it is not
  cited by mistake.
- **When the manifest records code hashes.** `working_code_sha256` is taken
  when the manifest is written, not when each stage runs. Here the gap was
  closed by byte-identical reruns at HEAD.

## 9. Limitations of this review

- **Per-event states are not rebuilt from raw for every tool.** The digests,
  hashes, statuses, issues and ordering per event come from the pipeline's
  `histories.parquet`. I rebuilt definitions from raw `toolsets.jsonl` and
  re-hashed them only for the 499,485 window states of eligible tools and the
  43 hidden-override events. I did not reconstruct the full histories of all
  215,945 tools from raw. The earlier review's 20-tool raw rebuild is not
  repeated here.
- **The window and failed-check logic is not fully independent.** My walk
  follows the semantics in ADR 003. For the reason-code attribution of longer
  windows I had to adopt the same convention: a failure seen with fewer than k
  versions collected belongs to the k-window. The eligibility logic is
  spec-derived; the reason-code attribution matches by convention.
- **Not fully independent: the 05 rule and number normalization.** I copied the
  05 regex from the frozen stage-2 script. Number normalization follows the ADR
  text (`\d+(\.\d+)?` → `<N>`, whitespace collapsed on canonical JSON) and is
  therefore close to the code by construction.
- **Small monetary sample.** The false-positive estimate rests on 10 hits and
  10 non-hits; the population effect is bounded by the variant in REV-032.
- **Cluster-size check figures not re-derived:** see §5.
- **Run timing.** That the outputs came from c1ad637 code rests on the
  run-time manifest's code hashes (taken at manifest time) and on the
  byte-identical reruns of the assessment, cluster and Max-K stages. Histories
  reconstruction and the annotation and scanner stages were not rerun.
- **No end-to-end pipeline run.**

My scripts are temporary and untracked, in the session scratchpad under
`…/scratchpad/recheck/`:

- `m_manifest.py`;
- `a_classify.py`;
- `defs.py`;
- `b_windows.py`;
- `c_prev.py`;
- `d_clusters.py`.

## 10. Residual risks

- Pricing-word false positives (REV-032, ≤21 tools at k=4).
- Template-sibling grouping through name normalization (ADR 004 §7): this is
  conservative.
- Short or active-tool bias in long windows (ADR 005 §2).
- Source type taken from current metadata.
- Renames are not linked.
- Scanner "new at target" compares against the target's own before-state
  (ADR 003 §6).

## 11. Re-review log

| Date | Revision | Verdict | Notes |
| --- | --- | --- | --- |
| 2026-11-27 | `43bc21c` | READY WITH FIXES | `histor_step08_final_review.md` (REV-023 to REV-030) |
| 2026-11-30 | `16c5237` | **NOT READY** | This re-check. All counts and logic are verified. The blocking item is REV-031 (paths and username in tracked docs and unpushed history). Non-blocking: REV-032 to REV-034. Re-check after the REV-031 fix: only `git grep` plus the test suite is needed, unless code or data change. |
