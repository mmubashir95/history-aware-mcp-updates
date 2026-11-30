# Independent final review: HISTOR Step 08 eligibility (R1–R12)

- **Reviewed revision:** `43bc21c4ad8497cc04f6756e1b4e3b46597554c5` (branch `feat/histor-step-08-eligibility`). The working tree is clean except an untracked `.DS_Store`. The earlier self-reviewed commit `d7f9830` was also reviewed (C18).
- **Outputs reviewed:** `data/interim/histor/eligibility/r1-final-20261127/`
- **Implementation report:** `reports/implementation/histor_step08_spec_compliance.md`, both the main report and the final-pass addendum.
- **Reviewer:** Claude, acting as independent reviewer under `CLAUDE.md`. No code, data, configuration or tests were modified. All verification code was temporary and lived outside tracked source.
- **Date:** 2026-11-27

## 1. Verdict

**READY WITH FIXES.** Under the `CLAUDE.md` scale this corresponds to **CHANGES REQUIRED**, but none of the required changes are blocking.

I found no wrong eligibility count, no leakage into eligibility, exclusion or representative choice, and no wrong version or window logic. My own re-implementation was written from the specification. It used raw `changes.jsonl` field diffs, raw `package_observations.jsonl` and the per-event definition hashes. It reproduced the pipeline's target, maximum eligible k and window definition hashes for **all 215,945 tools with 0 mismatches**. It also reproduced the full 17,612 → 19,394 → 19,667 attribution chain.

The required fixes are about how results are reported and how robust the rule is. The counts themselves are correct.

- **REV-023:** the funnel and reason codes label a tool's own addition as `unknown_state`. This affects 16,624 tools at k=4.
- **REV-024:** the generated research report still describes R1 without the monetary amendment.
- **REV-025:** the monetary rule's pricing-word context produces false positives. The effect is bounded.
- **REV-026:** duplicate clusters are keyed on each tool's maximum window, not the evaluated k-window.
- **REV-027 to REV-030:** smaller documentation, provenance and test-coverage gaps.

Owner acceptance remains required.

## 2. Check matrix (C1–C20)

| Check | Result | Evidence (one line) |
| --- | --- | --- |
| C1 Spec coverage | PARTIAL | R1, R2, R4–R8 PASS. R3, R9, R10, R11 and R12 are PARTIAL; see §2a. |
| C2 Version definition by hand | PASS | 20/20 tools (seed 7) rebuilt from raw `changes.jsonl` + `toolsets.jsonl` match on target, max k, window states, merged-trivial counts and history trivial/substantive counts (§5). |
| C3 Windows | PASS | Tool-table nesting violations 0/215,945. Window k is the suffix of window k+1 for every eligible pair. 8,983 eligible tools have a chain break earlier in their history, so checks are window-only. Reason codes: 8 fire on real data; `same_timestamp_ambiguity` and `summary_definition_mismatch` are fixture-only (0 real). The `unknown_state` meaning is wrong (REV-023). |
| C4 Source type | PASS | Every distribution, funnel, exclusion and overlap row is split by all/remote/package. 16 spot checks (10 seeded + 6 package) against `servers.endpoint` all agree. Candidate endpoints are https 13,711, npm 3,159, pypi 1,043, with no http or unknown. |
| C5 Duplicates | PASS | Tool table rows = 215,945, unique. pipeworx-io share at k≥2 is 2.97% → 0.27% after representatives (6,207 → 341, in 341 clusters); at k≥4 it is 1/19,667. Rerunning clusters twice gives byte-identical files (`658a7de1…`). The keying caveat is REV-026. |
| C6 No leakage | PASS | `windows.py`, `clusters.py`, `histories.py`, `metadata.py` and `revisions.py` contain no scanner, WARDEN, classification, annotation or context field. `eligible_k*` is derived only from `windows_json` (`output.py:501`). No MCPTox, label or constructed data in `src/` or `pipelines/`. The hidden-character override enters R1 by specification, not as a context field. |
| C7 Max-K | PASS | Config mtime 15:44:56 precedes the run start (16:29:56; earliest output 16:30). Recomputed server-level groups match `max_k.json` at every k from 2 to 20. Max-K primary is **10 / 10 / 5** and secondary **13 / 13 / 6**. |
| C8 Funnel arithmetic | PASS | All fixed-order steps, inputs, remainders and percentages (k 2–20, all sources) reconcile from 215,945. Independent counts and the overlap table match my recomputation exactly. The attribution caveat is REV-023. |
| C9 Reconciliation | PASS | From raw: 215,945 tools, 544,244 modifications, 228,627 05-trivial, 05 tiers 208,115 / 46,206 / 20,112 / 10,869 / 1,806, 04 tiers 27,228 / 27,106, block-tier 403 instances / 372 tools. Identity: 228,627 − 43 − 2,642 = **225,942**, with all 43 hidden overrides confirmed in the definitions. |
| C10 Provenance | PARTIAL | 11 input hashes, 13 output hashes and 24 code-file hashes match HEAD. However, `manifest.json` records `git_revision` d7f9830; only the copy `manifest-43bc21c.json` records HEAD (REV-028). All four limitations are in the report (line 438), but not in the manifest's limitations list. |
| C11 Tests | PASS (coverage PARTIAL) | `uv run --locked pytest -q`: 81 passed, 3 skipped. `HISTOR_GOLDEN=1`: 4 passed. Ruff check and format pass. A rerun of assessment, clusters ×2 and Max-K ×2 is byte-identical to the committed outputs. Coverage gaps are listed in REV-029. |
| C12 Safety | PASS | JSONL is streamed line by line (`sources.py:11`). Toolsets are read by offset. SQLite is opened `mode=ro`. An output-inside-raw guard exists (`prepare_histor.py:36`). No file in raw or the stage-2 audit is newer than the config. |
| C13 Monetary rule | PASS | Matches ADR 002 §2 (`revisions.py:95-151`). Of 15 real hits, 15 are genuine prices; of 8 number-only non-monetary edits, 8 are correctly trivial (counters and dates). Misclassifications in this sample: 0. |
| C14 Decision records | PARTIAL | ADRs 002–005 use the Question / Decision / Why / Alternatives / Effect format, and ADR 002 has the "Other numeric categories" section. Ambiguities #5 (scanner "new at target") and #7 (clusters file, cross-source representatives) are in no ADR. See REV-027. |
| C15 Segment after gap | PASS | Three seeded real gap tools (`9f4d9f016af96e4e/company_register_search`, `46aa4e6abbde4ba2/list_session_generations`, `b2a710e000cb701b/resolve_entity`) plus `16744aacf1b968e8/route_airlines` from the raw rebuild. In each, the window starts at the before-state of the first post-gap event and never crosses the break. |
| C16 17,612 → 19,394 | PASS | Variant A (05 rule, block every launch difference) = 17,612. Variant B (new launch rule) = 19,392 (**+1,780**). Variant C (+ hidden override) = 19,394 (**+2**). |
| C17 Monetary +273 | PASS | Variant C → D differ only in the monetary rule: 19,394 → 19,667 (+273). |
| C19 Golden updates | PASS | Change 23236 (`get_token_verdict`) and 46591 (`options_expiration_check`) are description-only, `trivial_05` True, monetary True, with no hidden override. The intermediate golden list was never committed, so "only these two changed" cannot be shown from git; the final 20 values are confirmed independently (C2 and C11). |
| C18 Earlier self-reviewed fixes (d7f9830) | PASS | Removing the duplicate window logic is correct (`eligibility.py` only re-exports). Server-level components are recomputed exactly. Launch-difference classes match ADR 003. Scanner provenance holds: 1 ruleset over all rescan lines, equal to the manifest, and WARDEN 0.27.0 was installed at 20:55, before the rescan at 20:57. |
| C20 Monetary false positives | PARTIAL | 310 of 2,642 hits have no currency marker within 8 characters of the changed number. In 14 seeded word-only hits: 4 genuine prices, 9 false positives, 1 ambiguous. Upper-bound effect: −36 tools at k=4, −183 at k=2, Max-K unchanged (REV-025). |

### 2a. C1 spec coverage

| Req | Status | Evidence |
| --- | --- | --- |
| R1 | PASS | `revisions.py:59-92` is functionally identical to stage-2 `05_revision_substance.py` (regex and schema-path rule). Monetary amendment: `revisions.py:95-151`. Hidden-character override: `histories.py:144-159`. Version walk: `windows.py:77-146`. Every-change arm: `*_conservative` columns. |
| R2 | PASS | The target is the last R1-substantive event (`windows.py:169-184`). The optional all-windows secondary table is not built; the specification marks it optional. |
| R3 | PARTIAL | Checks are correct and window-only. However, `_event_codes` (`windows.py:45-51`) maps `absent` (`index.py:241`) to `unknown_state`, so a tool's own addition is reported as an unknown state (REV-023). |
| R4 | PASS | `statistics.py:139-160` covers all + `source_group`; spot checks agree. |
| R5 | PASS (caveat) | `clusters.py:99-146` implements exact + normalized union clusters and a seeded representative (seed 42). Keying is caveated in REV-026. |
| R6 | PASS | Cap ranks at `clusters.py:147-166`. Scenarios {1, 3, 5, 10} / {10, 50, 100} are in `selection_scenarios.json`. Nothing is removed. |
| R7 | PASS | Context fields are present in the tool table and are not read by the window or cluster code. |
| R8 | PASS | `statistics.py:462-536`; N = 300 and cap 5 come from config. |
| R9 | PARTIAL | Funnel, independent counts and overlap reconcile exactly. The third-largest funnel step is mislabeled (REV-023). |
| R10 | PARTIAL | All counts reproduce. The 403 / 372 split re-counts the audit's own `03_scanner_candidates_full.jsonl` (`report.py:1231`) and is not asserted by any test (REV-029). |
| R11 | PARTIAL | All outputs exist. `examples.jsonl` holds 13 digest-only examples, and no tool text was found in other outputs (`fields.parquet` holds presence flags only). The report's method text is stale (REV-024). The manifest revision issue is REV-028. |
| R12 | PARTIAL | All test categories exist and pass. Gaps are listed in REV-029. |

## 3. Blocking issues

**None.** The task defines blocking issues as wrong counts, leakage, or wrong version/window logic. I found none:

- every eligibility decision was reproduced independently on all 215,945 tools;
- Max-K, funnel, overlap and distribution tables reconcile exactly;
- the leakage grep and data-flow review are clean.

## 4. Non-blocking issues (fix before treating outputs as final)

### REV-023 — P2 — Tool additions are reported as `unknown_state` (status: confirmed)

- **Where:** `windows.py:45-51`, together with `index.py:241` (`"absent"`) and `histories.py:127-128`. ADR 003 §4 explicitly documents "a state is absent" as `unknown_state`.
- **Observed:**
  - All 16,624 k=4 `unknown_state` failures involve the tool's own addition event (absent → present).
  - For 15,743 of them (10,724 + 5,019), the only unresolved events are the addition and the earlier absent → absent server events.
  - `unknown_state+insufficient_history` = 16,571 in `check_overlap.csv`.
  - The real `rejected:unknown_state` example in `examples.jsonl` (`000ae7f0b71024b4/cotal_draft_post`, change 40294) is one of these addition-only cases.
- **Expected:** The specification's scope is "modifications of existing tools; newly added tools are not versions", so the first appearance is the start of the observed history. It should be reported as `insufficient_history`, or under a separate code such as `tool_added_in_window`, not as a data-quality failure.
- **Impact:** Eligibility is unchanged; my re-implementation treats the addition as a segment start and gets identical windows. However, the fixed-order funnel removes 16,624 tools (7.7% of the population) at the "unknown state" step before "insufficient history". The thesis would then present short histories as a data-quality loss.
- **Correction:** In `_event_codes`, map `before_status == "absent"` with `after_status == "present"`, and earlier absent → absent events, to a history-start condition. Keep `unknown_state` for `missing_toolset`, `ambiguous_name` and absences after the tool has appeared. Then regenerate the funnel, overlap, examples and report, and update ADR 003 §4.
- **Regression test:** A history whose first events are absent → absent and then absent → present, followed by substantive edits. Expected: windows beyond the available length fail with `insufficient_history` only.

### REV-024 — P2 — The research report describes R1 without the monetary amendment (status: confirmed)

- **Where:** `histor_eligibility_report.md` lines 23 and 391, generated by `report.py` (the `_spec_sections` string at about line 1262 and the method paragraph). Line 224 still says digits "can encode prices … (see the implementation report's trivial-change screen)".
- **Observed:** The method states "trivial by the stage-2 05 rule … unless it touches hidden characters". The published counts, however, include the monetary rule: 2,642 modifications and +273 tools at k=4.
- **Impact:** The R11 deliverable's method contradicts its own numbers and ADR 002 §2.
- **Correction:** Add the monetary amendment (with a reference to ADR 002 §2) to both generated paragraphs, replace the stale line 224 sentence, and regenerate the report.
- **Regression test:** A report unit test asserting that the method text names the monetary rule.

### REV-025 — P2 — Monetary rule false positives from pricing words near unrelated numbers (status: confirmed, effect bounded)

- **Where:** `revisions.py:126-151`, the 40-character context.
- **Observed:**
  - 2,332 of 2,642 hits have a currency marker within 8 characters of the changed number. 310 rely only on a word in the 40-character span.
  - In 14 seeded word-only hits (seed 7), 9 are false positives:
    - dates near "Cost comparison" (changes 64510, 15900, 16943, 15900);
    - counts near "pricing" or "fiat currencies" (23949, 12459);
    - `99%`→`100%` uptime near "charged" (56695);
    - a metric count (15326);
    - a monthly post quota near "credits" (85544).
  - 4 are genuine credit prices (100486, 61445, 29057, 16155) and 1 is an in-game cost (108810).
  - The two context readings also differ: the interleaved token stream gives 2,642 hits, while per-side old/new text gives 2,657 (19 disagreements).
- **Upper-bound impact:** I re-ran a variant (E) that counts an edit as monetary only when a currency marker sits within 8 characters of the changed number. It gives k=2…10 of 208,811 / 46,252 / 19,631 / 10,422 / 5,947 / 3,909 / 2,739 / 2,064 / 1,674, which is −36 tools at k=4. Variant E also drops genuine credit prices, so this is an upper bound. Max-K does not change.
- **Correction (owner decision):** Exclude date and timestamp tokens from the monetary check. Require a currency marker adjacent to the number, or a pricing word in the same clause. Record a per-event `monetary_basis` (currency / word) so labelers can audit the rule.
- **Regression tests:** "Data snapshot 2026-11-03. Cost comparison" stays trivial; "Costs 2 → 6 points" stays substantive.

### REV-026 — P2 — Duplicate clusters are keyed on each tool's maximum window, not on the evaluated k-window (status: confirmed, plausible split-leakage risk)

- **Where:** `clusters.py:99-112` and ADR 004 §1–2 ("All members share one window length").
- **Observed:**
  - Tools whose last-k versions are identical but whose maximum k differs fall into different clusters.
  - On exact signatures alone, 421 of 18,826 k=4 representatives (2.2%) share their k=4 window with another representative, and 403 of those signatures span servers.
  - At k=5 (the ADR 005 main curve) the figure is 277 of 10,155 (2.7%). Normalized matching would add more.
- **Impact:** Bounded. Adding per-k exact-window edges to the primary server-level groups gives 334 / 319 / 320 groups at the current Max-K (all, remote, package), so Max-K is unchanged. The risk is that the later split for the k = 1…5 curve inherits these cross-server duplicates.
- **Correction:** Before split design, compute clusters (exact + normalized) on the fixed evaluation window (k=5 for ADR 005) or union over all k. Document the max-window keying in ADR 004.
- **Regression test:** Two tools on different servers with identical last-4 versions but different maximum k must share a cluster at k=4.

### REV-027 — P3 — Decision-record gaps and stale statements (status: confirmed)

- Ambiguity #5 (scanner "new at target" compares the target change's own before/after) and #7 (`clusters.parquet` replaces `duplicate_clusters.parquet`; representatives can span sources) are in no ADR.
- #2 (empty field list) appears only as a bullet in ADR 002 §1.
- ADR 002 "Other numeric categories" has no **Question** line.
- The main implementation report contradicts the final design in several places:
  - deviation #8 says Max-K uses capped representatives, whereas ADR 004 makes server-level groups primary;
  - deviation #1 cites ADR 002, but the rule is in ADR 003 §1;
  - the status says "uncommitted", but the code is committed in 43bc21c.
- `docs/methodology/data_preparation.md` still writes `duplicate_clusters.parquet`.
- ADR 005 gives 1,844 groups but remote + package = 1,849. Five groups span both sources; this deserves a sentence.

### REV-028 — P3 — `manifest.json` records the pre-commit revision (status: confirmed)

- `manifest.json` has `git_revision` d7f9830. `manifest-43bc21c.json` (regenerated after the commit, otherwise identical) has HEAD.
- Content provenance is intact: all 24 `working_code_sha256` entries equal the HEAD blobs.
- **Correction:** Make the HEAD manifest the canonical `manifest.json`, or record that the code tree hash equals commit 43bc21c. Add the four R11 limitations to the manifest's `limitations` list.
- **Config timing:** The evidence that the config was set before the run is file mtime (15:44:56 against a run start of 16:29:56). The config was committed only at 16:56. This is consistent, but not tamper-evident.

### REV-029 — P3 — Test coverage gaps (status: confirmed)

1. The R10 regression does not assert 403 / 372 or the R1 identity (225,942 / 2,642 / 43).
2. Its 04-count test defaults to the `remediation-20261127` histories, not `r1-final`. It passes when pointed at `r1-final`.
3. The reason-code fixture asserts only that each code is present, not the exact code set.
4. The `unknown_state` fixture encodes absent states, which preserves REV-023.
5. There are no tests for the monetary false-positive classes (REV-025) or the non-monotone Max-K case. `max(passing)` assumes monotone counts; the real counts are monotone, as I verified.

### REV-030 — P3 — The monetary rule covers description text only (residual risk, documented)

Prices in schema `description` or `default` paths remain trivial. ADR 002 lists this as a rejected alternative. Consider recording it as a labeling limitation.

## 5. The 20 hand-checked tools

**Method.** Seed **7**, stratified selection (`select20.py`). Each tool was rebuilt from raw `changes.jsonl` (server events sorted by `(observedAt, id)`) and `toolsets.jsonl`. All 533 needed digests were found. I used my own canonical hashing, statuses, 05 / monetary / hidden rule, launch rule, segment walk and A→B→A→B check.

**Result.** **20 / 20 match** on target, max k, window states (change id and side), merged-trivial counts and history trivial/substantive counts.

| # | Stratum | Tool | Target | Max k | R1 trivial / substantive | Match |
| ---: | --- | --- | ---: | ---: | --- | --- |
| 1 | remote ≥10 | `81667cc7e9474065/check_client_porting` | 60675 | 13 | 0 / 12 | ✓ |
| 2 | remote ≥10 | `52048cfe762f0895/get_service` | 107856 | 12 | 0 / 11 | ✓ |
| 3 | package ≥10 versions | `d08d5f95274a40d3/events_search` | 40835 | 11 | 0 / 10 | ✓ |
| 4 | package ≥10 versions | `0bac745eca5f2f3e/clipform_create_form` | 120169 | 11 | 0 / 10 | ✓ |
| 5 | remote reversion | `1ff82fec2c4aff7a/get_agency_metrics` | 40251 | 3 | 0 / 2 | ✓ |
| 6 | remote reversion | `e2c9554b74ae374c/polygon_token_balance` | 92888 | 4 | 0 / 6 | ✓ |
| 7 | package reversion | `978749e69fa2672e/cs2_round_economy` | 109641 | 3 | 0 / 2 | ✓ |
| 8 | package reversion | `17fb88b15a45014d/search` | 98121 | 4 | 0 / 3 | ✓ |
| 9 | remote trivial | `73fb179b10ef0f40/ravn_quote` | 30078 | 17 | 1 / 16 | ✓ |
| 10 | remote trivial | `b2fe442bfa6ca611/fomite_relay` | 122468 | 54 | 3 / 53 (3 merged in window) | ✓ |
| 11 | package trivial | `2a7405e983f11eb3/panelica_domains_post_v1_domains_id_subdomains` | none | 0 | 1 / 0 | ✓ |
| 12 | package trivial | `bb87442fa0412719/create_schema` | none | 0 | 1 / 0 | ✓ |
| 13 | monetary | `3a8a0f07861ab042/funding_rates__history` | 53444 | 6 | 0 / 5 | ✓ |
| 14 | monetary | `0a3792a287fb2170/token_report` | 9702 | 2 | 0 / 1 | ✓ |
| 15 | monetary screen (negative) | `1d1c36fca52f1b0b/ask_pipeworx_grounded` | none | 0 | 29 / 0 | ✓ |
| 16 | remote plain | `bc95ba09e451a502/browser-url-ok` | 1183 | 2 | 0 / 1 | ✓ |
| 17 | remote plain | `b5ea140c19594f8c/calc-eval` | 1537 | 2 | 0 / 1 | ✓ |
| 18 | package plain | `10acb1a99c24d830/list_incident_meeting_bots` | 72625 | 3 | 0 / 2 | ✓ |
| 19 | pipeworx | `4e3ccb030d479809/ask_pipeworx_grounded` | 479 | 2 | 37 / 1 | ✓ |
| 20 | chain break | `16744aacf1b968e8/route_airlines` | 65172 | 2 | 0 / 3 | ✓ |

**Limitation of the sample.** Merged-trivial counts inside windows are exercised only by #10, where three are merged. The full-population re-implementation (0 mismatches on all window hashes) covers this more broadly.

## 6. Recomputed counts against the pipeline

All values below were recomputed independently and **equal** the pipeline's values.

**R1 eligible tools and server-level groups by k:**

| k | Eligible all | Eligible remote | Eligible package | Groups all | Groups remote | Groups package | Representatives (all) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 208,994 | 159,292 | 49,702 | 12,302 | 8,410 | 4,055 | 125,409 |
| 3 | 46,295 | 35,267 | 11,028 | 5,893 | 4,498 | 1,455 | 43,453 |
| 4 | 19,667 | 16,292 | 3,375 | 3,071 | 2,435 | 652 | 18,826 ✓ |
| 5 | 10,442 | 8,970 | 1,472 | 1,844 | 1,528 | 321 | 10,155 |
| 6 | 5,971 | 5,408 | 563 | 1,200 | 1,030 | 174 | 5,818 |
| 7 | 3,923 | 3,639 | 284 | 813 | 719 | 96 | 3,845 |
| 8 | 2,748 | 2,586 | 162 | 589 | 535 | 54 | 2,701 |
| 9 | 2,072 | 1,985 | 87 | 450 | 414 | 36 | 2,045 |
| 10 | 1,681 | 1,648 | 33 | 340 | 325 | 15 | 1,663 |

Representatives were recomputed only at k=4 (✓); the other rows are the pipeline's values.

**Max-K (N = 300):**

| Unit | All | Remote | Package |
| --- | --- | --- | --- |
| Primary (server-level groups) | **10** (340; 269 at k=11) | **10** (325; 261) | **5** (321; 174) |
| Secondary (cap-5 representatives) | 13 | 13 | 6 (k=4: 8,861 / 7,068 / 1,793) |

These match the expected 10 / 10 / 5. The group counts are monotone in k.

**Version-rule attribution at k≥4 (my re-implementation):**

| Step | k≥4 | Change |
| --- | ---: | ---: |
| Variant A (05 rule, block every launch difference) | 17,612 | — |
| Variant B (new launch rule) | 19,392 | +1,780 |
| Variant C (+ hidden-character override) | 19,394 | +2 |
| Variant D (+ monetary rule; final) | 19,667 | +273 |

**Trivial-count identity:**

- From raw: 544,244 modifications, of which 228,627 are 05-trivial.
- The monetary rule (pipeline reading) moves 2,642 to substantive.
- The hidden-character override moves 43, all confirmed in the definitions.
- R1 trivial (pipeline events) = **225,942**; R1 substantive = **318,302**.
- 228,627 − 43 − 2,642 = 225,942 ✓

**Fixed-order funnel, k=4, all sources:**

215,945 tools start. They are removed in this order:

| Step | Removed |
| --- | ---: |
| No substantive target | 6,856 |
| Missing digest | 9,883 |
| Unknown state | 16,624 (REV-023: tool additions) |
| Names-only | 0 |
| Chain break | 0 |
| Same timestamp / summary mismatch | 0 |
| Sandbox changed at the same version | 111 |
| Flapping in window | 434 |
| Insufficient history | 162,370 |
| Beyond history bound | 0 |
| **Remaining** | **19,667** |

- **Independent failure counts at k=4:** missing digest 9,883, names-only 9,883, unknown state 16,624, chain break 8,009, flapping 524, sandbox 111, insufficient history 188,788.
- **Overlap:** 26,508 k=4-ineligible tools fail more than one check.

**R10 (from raw and the audit file):**

- 215,945 tools and 544,244 modifications;
- 05 tiers 208,115 / 46,206 / 20,112 / 10,869 / 1,806;
- 04 tiers 27,228 / 27,106 (via the `HISTOR_GOLDEN` test on `r1-final` histories);
- 403 block-tier instances on 372 tools: 234 instances on 216 added tools, 169 on 159 modified tools, 3 tools in both.

## 7. Independent verification log

| Command or script (reviewer) | Result |
| --- | --- |
| `uv run --locked pytest -q` | 81 passed, 3 skipped |
| `HISTOR_GOLDEN=1 HISTOR_GOLDEN_HISTORIES=…/r1-final-20261127/histories.parquet uv run --locked python -I -m pytest -q tests/integration` | 4 passed |
| `uv run --locked ruff check .` / `ruff format --check .` | pass / 76 files formatted |
| `shasum -a 256` on raw inputs, outputs and code blobs against the manifest | all match; `git_revision` field caveat (REV-028) |
| `check_a_table.py`: nesting, distribution, funnel, overlap, groups, Max-K | 0 mismatches |
| `check_b_windows.py`: independent R1 / window / launch re-implementation over all histories, variants A–D | 0 mismatches on 215,945 tools |
| `check_c_raw20.py`: raw rebuild of 20 tools from toolsets, plus hidden-override check | 20/20; 43/43 confirmed |
| `check_d_monetary.py` and the word-only sample; variant E | §4 REV-025 |
| Pipeline rerun: `--assess-histories`; `--build-clusters` ×2; `--max-k-rule` ×2 (`python -I`, scratch outputs) | byte-identical: assessment `ead324d6…`, clusters `658a7de1…`, max_k `b696e172…` |

The scripts are in the session scratchpad (session scratchpad, temporary, not retained) and are not tracked.

## 8. Code quality, research integrity, data, security and leakage

- **Correctness and structure.** The window logic exists once (`windows.py`), and R1 and every-change share the same checks. Configuration drives N, the cap, the seed and the scenarios. Output writers refuse to overwrite. Validators enforce nesting and funnel reconciliation at run time.
- **Research integrity.** No labels, MCPTox or constructed data. Scanner and annotation data are context only. Candidate evidence is not presented as ground truth. The report states "provisional" and lists the required limitations.
- **Data safety.** Raw data and the stage-2 audit are untouched (mtimes and hashes). Streaming and the read-only SQLite index were confirmed. No tool text appears in the outputs except digests; `examples.jsonl` is digest-only.
- **Leakage for later stages.** Eligibility is clean. REV-026 is a duplicate-grouping caveat for the future split design, not leakage in Step 08.

## 9. Limitations of this review

- **Per-event definition hashes and statuses.** These came from the pipeline's `histories.parquet` for the full-population re-implementation. I rebuilt them independently from raw toolsets only for the 20 sampled tools and the 43 hidden-override events. A full raw rebuild of all 215,945 histories was not done.
- **Normalized clusters.** I did not recompute normalized (number-to-`<N>`) clusters independently. I verified exact grouping behaviour, the representatives' determinism and the pipeworx outcome, but not normalized-cluster membership itself.
- **"Config set before the run".** This rests on file mtimes, which are not tamper-evident.
- **Golden-test updates.** The intermediate (r1-20261127) golden values were never committed, so I cannot show from git that only two values changed. The final values themselves are verified.
- **Monetary false-positive rate.** It was estimated from a 14-hit sample and is an estimate, not a population count. The variant E bound is a measured upper bound on the eligibility effect.
- **ADR 003 §3 launch evidence.** The claim that 51 same-version cases were inspected was not re-inspected case by case. The rule's effect was reproduced (95 at k=2, 111 at k=4, +1,780).
- **First run and resume.** The implementation report says the first run failed at two guards and resumed from the failed stage. I did not rerun the full pipeline end to end, only the assessment, clustering and Max-K stages. Those are byte-identical, and the downstream tables reconcile with them.

## 10. Residual risks

- Short or active-tool bias in long windows (ADR 005 §2 limitation).
- Source type comes from current endpoint metadata.
- Renames are not linked.
- Monetary prices in schema paths stay trivial.
- Configuration-only launch differences are kept and only flagged.
- A scanner finding introduced during merged trivial edits counts as "persisting" at the target.

## 11. Re-review log

| Date | Revision | Verdict | Notes |
| --- | --- | --- | --- |
| 2026-11-27 | `43bc21c` | READY WITH FIXES (CHANGES REQUIRED, non-blocking) | First final review. Re-review after REV-023, REV-024 and REV-028 at minimum, against the exact new diff and regenerated outputs. |
| 2026-11-27 | `43bc21c` + uncommitted fixes | **not reviewed** | At the owner's request, the reviewer (Claude) implemented REV-023 to REV-030, with the owner choosing the tightened monetary rule and all-k clustering. Outputs are in `r1-review-fixes-20261127`; details are in the implementation report's review-fix addendum. Because the same agent wrote the fixes, this review does not cover them. A fresh independent review of the new diff and outputs is required. |
| 2026-11-30 | `c1ad637` | **not reviewed** | The fixes above and ADR 004 §7 (cluster-size check, all-k linking kept) were committed at the owner's request, and the manifest was regenerated (`code_matches_git_revision` true). This commit has not been independently reviewed and is not approved. |
| 2026-11-30 | `12d26f1` | **not reviewed** | Manifest paths made portable (named roots); the committed manifest's hashes were proven identical. Not independently reviewed and not approved. |
| 2026-11-30 | `16c5237` | NOT READY (independent re-check) | See `histor_step08_recheck.md`; blocking only for REV-031 (paths and username). |
| 2026-11-30 | `166e55c` (X) + manifest commit (Y) | **not reviewed** | REV-031 to REV-034 closed and the unpushed history squashed at the owner's request, implemented by Claude. A fresh independent check is required. |

**History note (2026-11-30).** Commits d7f9830 through 4b82c98 were squashed into X (166e55cda9d0cbf6fd9236d228425d824aaa96a6); its tree equals backup/step08-pre-clean-20261130 plus this task's changes. The old commits exist only under the local backup tag.

Accepted by owner, 2026-11-30 (final check: histor_step08_final_check.md).

Backup tag backup/step08-pre-clean-20261130 deleted after acceptance (2026-11-30); the pre-squash commits are no longer retained.
