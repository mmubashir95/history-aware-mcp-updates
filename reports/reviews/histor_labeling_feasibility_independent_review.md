# Independent Scientific Review — Activity 03.01 Labeling Feasibility Analysis

**Research location:** Phase 03 — HISTOR Data Labeling / Activity 03.01 —
Labeling Feasibility Analysis (legacy Step 09.0).
**Implementation report under review:**
[histor_labeling_feasibility_findings.md](../implementation/histor_labeling_feasibility_findings.md)
**Reviewer role:** independent final reviewer (CLAUDE.md). Review only: no
code, test, configuration, Phase 02 artifact or historical output was
modified. No scans, model calls, labels or partitions were produced.
**Review date:** 2026-12-07.

## 1. Verdict

**REQUIRES_CORRECTIONS** (CLAUDE.md: *CHANGES REQUIRED*).

The computation is sound. My independent recomputation from the raw records
matched every per-target value the module wrote, all population counts, all
grouping and Max-K series, the classifier coverage and the WARDEN categories.
I found no calculation error. The tests and Ruff pass, and r6 is
deterministic.

Two confirmed defects block acceptance. Both are about how review
populations are defined and described, not about arithmetic:

- **REV-001 (P2).** The specification and findings report define a WARDEN
  `finding` as an "introduced *or modified*" finding. The implementation and
  the validator count **introduced findings only**. Under the stated
  definition the overlap would be 471 / 3 / 9,944, not 258 / 3 / 10,157.
- **REV-002 (P1).** The 10,151-target remainder is called "no detected
  evidence" and a "weak-negative pool". In fact **2,634 (25.9%) of those
  targets carry WARDEN findings in their after state** (65 of them
  block-tier), 213 have modified findings, and 10,148 have no comparable
  classifier evidence. Only 7,174 have no WARDEN finding on either side.

Both can be fixed with definition text, one renamed scenario, a breakdown
table and two regression tests. No change to methodology, targets or other
results is needed. After the fix, a short re-review of the exact diff should
be enough.

## 2. Reviewed repository state

| Item | Observed |
| --- | --- |
| Branch / HEAD | `main` at `64b8d1d` "Complete Activity 03.01 labeling feasibility analysis" (parent `f171fe2`) |
| Working tree | clean (only ignored files) |
| Prompt / report claim | "uncommitted on `main` at `f171fe2`": **out of date**. The change was committed as `64b8d1d`. |
| Diff reviewed | `git diff f171fe2 64b8d1d`: specification (+56/−), research progress (1 line), validator (+1,246), findings report (+616), module (+910/−), tests (+468/−). |
| Code that produced r6 | The r6/r7 manifest `code_sha256` for `labeling_feasibility.py` = `2d8100df…d370`, which **equals** the committed file at `64b8d1d`. So r6 was produced by the committed code. |

## 3. Input and output provenance

| Artifact | SHA-256 (prefix) | Check |
| --- | --- | --- |
| `changes.jsonl` | `4a7b52b347ff` | file = r6 manifest = Phase 02 manifest |
| `toolsets.jsonl` | `a2314ff3e92a` | file = r6 = Phase 02 |
| `scans.jsonl` | `7bd7894c2f41` | file = r6 = Phase 02 |
| `classifications.jsonl` | `d6181212c473` | file = r6 = Phase 02 |
| `tool_eligibility.parquet` (r1-review-fixes) | `7e48d5bff17b` | file = r6 = Phase 02 outputs |
| `scanner.parquet` | `86f9e4f793e9` | file = r6 = r4 |
| `definitions-step08-offset.sqlite` | `a895a94ad882` | file = r6 = Phase 02 auxiliary input |
| Phase 02 r1-review-fixes outputs | 13 hashed outputs | 13/13 match their manifest |
| r4 / r5 outputs | 10 + 10 | all match their manifests (protected, unchanged) |
| r6 / r7 outputs | 11 + 11 | all match manifests; **r6 = r7 byte-identical** (11/11) |
| Validator outputs (20261204) | `c97a1c5a…` / `dcaeed30…` | equal to the hashes in the findings report |
| WARDEN rescan | `…/stage2_histor_audit/out/06_rescan` | 48 data shards, each with a `.ok` marker (144 files including logs); ruleset `sha256-s6KT1C2Y…`; `07_rescan_validation.json` 32,826/32,826 exact |

## 4. Eight-task scientific validation matrix

Evidence levels: **R** = independently recomputed by the reviewer from raw
records; **A** = artifact-level check; **I** = interpretation.

| Task | Status | Independently verified result | Remaining concern |
| --- | --- | --- | --- |
| A — Target mapping | **Verified (R)** | 10,418/10,418 map to exactly one raw change of the right server and tool. The tool is modified exactly once and not added or removed; digests, timestamp, `detail=full` and the server chain are continuous; before ≠ after. **6,183/6,183 toolset digests recomputed with the reviewer's own RFC 8785 code.** 25 targets whose raw before differs from the retained R1 predecessor (all with `merged_trivial_count>0`). 35 targets with 50 later edits, **all 50 trivial under the accepted `r1_trivial` rule**, so the fixed target is the last substantive change. | None. Security evidence correctly uses the raw target pair. |
| B — WARDEN | **Verified (R)** | Both sides scanned for all 10,418 targets; 0 unresolved locations. Introduced 384 findings / 258 targets; block 10 / 8; advise 374 / 258; persistent 4,699 / 2,782; modified 253 / 233; removed 431 / 404; none on either side 7,183; any after-state finding 2,892; after-state block 76. Tier-aware and signature-aware identities give identical introduced counts. Block: 1 server (`io.github.valetdotdev/valet`), 2 change events, 8 clusters, 1 primary group; block ⊂ advise. | "Modified" is a **subset of persistent** (same rule and location, different message text), not a separate category. The report table does not say so (REV-001 note). |
| C — HISTOR classifier | **Verified (R)** | One record per digest; all records carry `checkedTools`, `toolCount`, `truncatedTools`. **`toolCount` equals the actual tool count of the toolset in every recorded case**, so "complete" really means every tool was checked. Record both 31; checked-all both 29; complete both 3; complete before-only 10, after-only 0, neither 10,405. Tool findings in after states: 0 (also 0 when names are matched case-insensitively). One before-side finding (truncated before, missing after). Snapshot-wide 368 findings reproduced. | "Assessed mostly current toolsets" is an untested explanation (REV-005). The conclusion "unsuitable for broad screening" is supported. |
| D — Screening overlap | **Arithmetic verified (R); definition defect** | Nine cells reconcile to 10,418 in both scopes. Missing coverage is never read as clean. Cells: 258 / 3 / 10,157 (any tier), 8 / 3 / 10,407 (block). | **REV-001:** the documented `finding` definition includes modified findings; the implementation does not. "3 comparable negatives" is not an estimate of agreement or accuracy (the report already says so). |
| E — Hidden characters | **Verified (R)** | Introduced 0, persistent-unchanged 19, removed 0, modified 9 (added 3, removed-only 6), none 10,390, indeterminate 0. The 28 = Phase 02 `target_hidden_chars` exactly. All 28 are on `re.rundata/temps-reel`; the only code point is U+00A0; fields: description 28, inputSchema 9. Overlap with WARDEN introduced and with classifier: 0. | The dataset language field is `unknown` for all 28. "French-language server" is an interpretation; the NBSP context (274 next to « », 465 before `: ? ;`) supports it but does not prove legitimacy (REV-005). |
| F — Source concentration | **Verified (A + R)** | Every concentration row matches the module. Largest primary identity 686 (6.58%), top-10 15.9%; remote k≥10 largest 666/1,643 (40.5%), top-5 49.1%. Denominators **include** unknown identities (3,737 at k≥5; 432 at remote k≥10). Normalization (`.git`, case) merges 0 identities. "Not ownership" wording is in place. | Secondary-cohort concentration is material (see §11). |
| G — Extended grouping | **Verified (R)** | Third algorithm (min-label propagation): **57/57** population × k rows equal the module (existing, exact-identity extended, namespace). `existing_group_id` is the same partition as the reviewer's server/cluster components. Max-K: all 10/10/10, remote 10/10/10, package 5/5/**4**. Remote k≥10: 316 → 313 → 306. Representatives-only gives 1,864 groups (larger, as reported). | Group counts are not a demonstrated effective sample size (the report says so). |
| H — Review workload | **Counts verified (R); description defect** | 8 / 258 / 0 / 3 / 9 / 11 / 261 / 267 / 2,892 reproduced. 267 − 261 = the 6 removed-only hidden cases. Hours and audit sizes (59/149/299/598) are arithmetically correct. | **REV-002:** the 10,151 remainder is misdescribed. **REV-003:** the validator never computed 267 or 10,151, so "Identical" overstates what it checked. |

## 5. Independently verified numerical results

| Quantity | Reported | Reviewer | Evidence |
| --- | ---: | ---: | --- |
| Modified tool identities | 215,945 | 215,945 | Phase 02 manifest `counts` (A) |
| Recorded modification events | 544,244 | 544,244 | Phase 02 manifest (A; not recounted) |
| Targets k≥5 / unique | 10,418 | 10,418 / 10,418 | R |
| Remote / npm / PyPI | 8,946 / 1,345 / 127 | same | validator + A |
| Representatives | 9,806 | 9,806 | R |
| Primary groups | 1,805 | 1,805 | R (third algorithm) |
| Remote k≥10 targets / groups | 1,643 / 316 | 1,643 / 316 | R |
| Mapped targets / digests recomputed | 10,418 / 6,183 | 10,418 / 6,183 | R |
| WARDEN introduced / block / advise targets | 258 / 8 / 258 | 258 / 8 / 258 | R |
| WARDEN modified targets | 233 | 233 | R |
| **Introduced only / modified only / both / union** | not reported | **238 / 213 / 20 / 471** | R |
| Classifier complete both / before-only / after-only | 3 / 10 / 0 | 3 / 10 / 0 | R |
| Hidden 19 / 3 / 6 / 10,390 | as reported | same | R |
| Queue 261 / 267 | 261 (validator) / 267 (module) | 261 / 267 | R |
| Remainder outside 267 | 10,151 | 10,151 | R |
| Per-target field agreement (13 fields + subtype + mapping) | — | **156,270 comparisons, 0 mismatches** vs r6 | R |

## 6. Closure matrix — IMPL-01 to IMPL-07

| ID | Original defect confirmed in r4 | Correction in code | Regression test | r6 real-data result | Status |
| --- | --- | --- | --- | --- | --- |
| IMPL-01 | Yes: r4 `screening_overlap.csv` has only `False/False 10,160`, `True/False 258` | Three-state `_warden_state` / `_classifier_state`, nine cells, reconciliation assertion, block scope | `test_missing_classifier_evidence_is_not_a_clean_result`, `test_warden_state_distinguishes_unscanned_from_no_finding`, end-to-end overlap asserts | 258 / 3 / 10,157; reconciles; validator agrees | **Resolved** for coverage. The WARDEN-modified definition is a new finding (REV-001), not a reopening. |
| IMPL-02 | Yes: r4 `retained_or_modified 28` | Per-path ordered comparison with subtypes | 3 hidden unit tests + end-to-end | 19 / 9 (3 + 6); reviewer recomputed | **Resolved** |
| IMPL-03 | Yes: r4 `publisher_distribution.csv`, column `publisher` | `source_identity`, `identity_type`, `attribution_reliability`; namespace kept separate | `test_source_identity_is_exact_and_never_an_owner`, end-to-end asserts no publisher file | Verified | **Resolved** |
| IMPL-04 | Yes (r4 merged truncated and partial) | `complete` / `truncated` / `partial` / `missing`; severity change → `modified` | 2 classifier tests | 13/57/2/10,346 before; 3/37/2/10,376 after (R) | **Resolved** |
| IMPL-05 | Yes: r4 `existing_group_id == server_id` for 10,418 rows (1,919 distinct) | Accepted server/duplicate components | end-to-end group asserts | 1,805 distinct; same partition as reviewer (R) | **Resolved** |
| IMPL-06 | Yes (weaker checks) | `_mapping_problems` with reasons; repeated tool; before ≠ after | 4 mapping tests | 0 problems (R) | **Resolved** |
| IMPL-07 | Yes (no index or code hash) | Index hash, `code_sha256`, git status, workload columns | end-to-end manifest test, hours/concentration/Max-K tests | Manifest complete; code hash = committed file | **Resolved.** Note: the manifest records pre-commit state `f171fe2` + uncommitted files (REV-004). |

**Intermediate defects caught by the validator.** I could not inspect them
because the intermediate code was never committed. The final code is
correct on both points: namespace links are added independently of exact
identity (`_components`), and the package-name view covers every target
with a package (`package_names`). The regression test
`test_namespace_sensitivity_links_alongside_exact_identity` exists and
passes. My grouping recomputation (57/57) confirms the real-data effect.

## 7. Modified WARDEN population (mandatory investigation)

| Question | Answer |
| --- | --- |
| 1. Targets with introduced findings only | **238** |
| 2. Targets with modified findings only | **213** (130 servers, 120 primary groups; 3 also carry an after-state block finding) |
| 3. Targets with both | **20** |
| 4. Deduplicated combined population | **471** (208 primary groups, 453 representatives) |
| 5. Does the overlap implementation include modified findings? | **No.** `_warden_state` tests `warden_new` only (module line 219–224). The validator does the same. The classifier state does include `modified`. |
| 6. Does the specification describe this behaviour? | **No.** The specification says "`finding` (comparable, with an introduced or modified finding)" for both sources, and the findings report Task D repeats it. |
| 7. Are the overlap counts correct under the stated definition? | **No.** Under the stated definition the any-tier cells would be finding/insufficient **471**, no_finding/no_finding 3, no_finding/insufficient **9,944**. They are correct under the narrower "introduced only" definition the code implements. |
| 8. Should modified findings be a separate scenario? | **Yes, as a separate sensitivity or review scope.** That is a research-policy decision, not an implementation fix. |

**What "modified" means.** It means a persistent rule-and-location identity
whose full message changed. The message embeds the matched text and its
context, so an edit to surrounding text with the same match also counts as
"modified". No tier change occurs in any persistent identity in this cohort
(0 targets). Modified-only codes are mostly `TOOL_DEF_CREDENTIAL_PARAM` (148)
and `TOOL_DEF_IMPERATIVE` (77). It must **not** be read as increased risk by
default.

**Classification.** The implementation is internally consistent, and
module and validator agree. The defect is a **specification and report
inconsistency** (REV-001). Whether modified findings join a review queue is a
**research decision** for Activity 03.02.

## 8. Candidate queues 261 and 267 (mandatory investigation)

| Set | Definition | Size | Reproduced |
| --- | --- | ---: | --- |
| Q261 | WARDEN introduced ∪ classifier comparable finding ∪ classifier after-finding ∪ hidden **introduced or occurrences-added** | 261 = 258 + 3 | reviewer and validator |
| Q267 | same, with hidden **introduced or any modified** | 267 = 258 + 9 | reviewer and module |

The 6-target difference is exactly the 6 `occurrences_removed_only` NBSP
targets. Hidden and WARDEN sets are disjoint (0 overlap). Both numbers are
correct for their definitions; this is an **intentional scenario
difference**. However, the validator never computed Q267, and never computed
the 10,151 remainder. The findings report's statements "Workload — Identical"
and "Both reconcile" overstate what was cross-checked (REV-003). Putting
removal-only NBSP cases in a risk queue is conservative; that is a policy
choice for 03.02.

## 9. The remaining 10,151 records (mandatory investigation)

These are the targets outside Q267 (module scenario
`weak_negative_pool_no_detected_evidence`).

| Existing evidence among the 10,151 | Targets |
| --- | ---: |
| Persistent WARDEN finding (any after-state finding) | **2,634** (25.9%) |
| … of which an after-state **block-tier** finding | **65** (35 groups) |
| Modified WARDEN finding | 213 |
| Removed WARDEN finding (any) | 398 |
| Before-side findings only, all removed | 343 |
| No WARDEN finding on either side | **7,174** |
| Classifier `insufficient_coverage` | **10,148** (3 comparable no-finding) |
| Persistent unchanged NBSP | 19 |
| No WARDEN finding on either side, no hidden characters **and** classifier comparable with no finding | **1** |

Partition check: 2,634 + 343 + 7,174 = 10,151.

**Correct description.** These records are *outside the selected candidate
queue: no newly introduced WARDEN finding, no added or changed hidden
characters, and no classifier finding (classifier coverage almost entirely
missing)*. They are **not** "no detected evidence" and **not** "no scanner
finding". They are **not** candidates for weak legitimate labels until
03.02/03.06 define and audit such a pool. They are certainly **not**
human-verified legitimate updates. The six categories asked about relate
as follows:

1. Outside the selected queue — **10,151**.
2. No newly introduced WARDEN finding — 10,160 cohort-wide; 10,151 here.
3. No scanner finding on either side — **7,174** of the 10,151.
4. Missing evidence — classifier 10,148; WARDEN 0.
5. Weak-legitimate candidate — **undefined** (03.02 decision; at most a subset of 3).
6. Human-verified legitimate — **0**.

## 10. Confirmed findings

### Blocking

**REV-001 — P2 — Open — WARDEN `finding` definition contradicts implementation.**
- *Artifacts:* [specification](../../docs/research/histor_labeling_feasibility_specification.md) ("introduced or modified finding"); [findings report](../implementation/histor_labeling_feasibility_findings.md) Task D; [labeling_feasibility.py:219-224](../../src/mcp_history_security/data/histor/labeling_feasibility.py#L219-L224); validator `warden_state`.
- *Observed:* the stated definition includes modified findings; the code and the validator use introduced only. Report Task B lists "Persistent" and "Modified" as parallel categories although modified ⊂ persistent.
- *Expected:* one definition used consistently in the specification, code, report and outputs.
- *Evidence:* §7; the reviewer's recount gives 238 / 213 / 20 / 471 and the hypothetical cells 471 / 3 / 9,944.
- *Impact:* the published overlap and candidate-queue populations do not match their documented definition. Readers of 03.02 would believe modified findings were screened.
- *Minimum correction:* state "introduced findings only" for WARDEN in the specification and report (or change the code; the narrower reading is the defensible default). Note that modified ⊂ persistent. Report 238/213/20/471 and, optionally, an `introduced_or_modified` sensitivity scope.
- *Required test:* a unit test asserting a modified-only WARDEN row has state `no_finding` under the primary scope (and `finding` under any added sensitivity scope).

**REV-002 — P1 — Open — The 10,151 remainder is mischaracterized as "no detected evidence" / weak-negative pool.**
- *Artifacts:* findings report §1 item 8, Task H table row, §5, decision matrix ("10,151 targets with no detected evidence"), §7 item 2; output scenario name `weak_negative_pool_no_detected_evidence` in `review_workload_estimate.csv` and `summary.json`; module scenario definition (the code comment is accurate, the name is not).
- *Observed:* 2,634 of these targets have after-state WARDEN findings (65 block-tier), 213 modified, 398 removed; 10,148 lack classifier coverage.
- *Expected:* the description says what the selection actually is (outside the candidate queue / no new candidate evidence) and shows the residual-evidence breakdown.
- *Impact:* invites treating flagged-but-persistent tools, including 65 with block-tier findings, as clean or as weak-legitimate candidates. That is exactly the "missing or persistent evidence read as legitimacy" error the methodology forbids.
- *Minimum correction:* rename and redefine the scenario description (for example `outside_candidate_queue`) in the report and specification. Add the §9 breakdown. Either rename it in code and rerun (r8 + determinism repeat; preferred) or record an explicit erratum against r6.
- *Required test:* a unit or end-to-end test in which a target with a persistent after-state WARDEN finding is outside the queue and is reported in the residual "after-state finding" breakdown, not as evidence-free.

### Non-blocking (fix in the same edit)

**REV-003 — P3 — Validator equivalence overstated.** The cross-check table
says "Workload — Identical" and Task H says "Both reconcile", but the
validator computes neither Q267 nor the 10,151 remainder. Correction: say the
validator reproduced the components (258, 9) and Q261, and that Q267 and the
remainder were checked by this review (§8–9).

**REV-004 — P3 — Provenance text out of date.** The report says the code is
uncommitted at `f171fe2`; it is committed at `64b8d1d`, and the code hash
matches. "144 rescan shards" is 48 data shards (144 files). The validator
docstring's usage path (`reports/labeling/…`) is wrong. Correction: update
the text; no rerun is needed.

**REV-005 — P3 — Interpretations stated as facts.** "One French-language
server" (language metadata is `unknown`; typography evidence makes it
plausible). "Sparse classifier coverage reflects that it assessed mostly
current toolsets" (untested). Correction: mark both as interpretations.

### Checked, not defects

- RFC 8785 number handling in the validator is correct. My first own
  implementation failed 10 digests on integers ≥ 2⁵³; ECMAScript prints
  `18446744073709552000`, which is exactly what the validator's correction
  does. After fixing my code, 6,183/6,183 match.
- A provisional reviewer hypothesis that later edits were substantive came
  from using the rejected `revision_kind` rule. Under the accepted
  `r1_trivial` (ADR 002) all 50 are trivial. It is withdrawn.
- Concentration denominators include unknown identities. This is consistent
  and shown in the "Unavailable" column, but it should be stated explicitly
  when quoting shares.

## 11. Regression tests, reproducibility and artifact integrity

| Check | Command | Result |
| --- | --- | --- |
| Activity 03.01 tests | `uv run --no-sync pytest -q tests/unit/test_histor_labeling_feasibility.py` | **22 passed** |
| Default suite | `uv run --no-sync pytest -q -rs` | **129 passed, 6 skipped** (all 6: "set HISTOR_GOLDEN=1") |
| Opt-in real data | `HISTOR_GOLDEN=1 HISTOR_AUDIT_OUT=<…/stage2_histor_audit/out> uv run --no-sync pytest -q -rs` | **135 passed, 0 skipped** |
| Ruff lint / format | `ruff check .`; `ruff format --check .` | All checks passed; 121 files already formatted |
| Reviewer recomputation | `uv run --no-sync python -I scripts/review_verify.py <out>` (≈50 s, 1.0 GB) | §5; 0 per-target mismatches |
| Reviewer grouping | `scripts/review_groups.py` | 57/57 rows equal; Max-K equal |
| Later edits / predecessors / NBSP context | `scripts/review_later.py` (uses accepted `r1_trivial`) | 50/50 trivial; 25 predecessor cases; NBSP stats |
| Queue / remainder / r4 defects | `scripts/review_extra.py` | §7–9, §6 |

`UV_CACHE_DIR` was set to a writable temporary directory.

**Test adequacy.** The tests do protect the corrected coverage states,
hidden subtypes, identity terminology, grouping and manifest. **No test
pins** the WARDEN-modified semantics or the remainder's composition; those
are the REV-001 and REV-002 tests.

**Reviewer evidence** (new directory; nothing overwritten):
`data/interim/histor/labeling_feasibility/independent-review-20261207/`

- `reviewer_results.json` (`ed481050…`)
- `reviewer_targets.parquet` (`6701f613…`; identifiers and counts only, no tool text)
- `scripts/` (5 scripts)
- test logs

## 12. Research-integrity, leakage and security assessment

- Scanner and classifier output is treated as candidate evidence, never as
  labels. "No scan" and "no finding" are distinguished; new and persistent
  findings are distinguished. **Exception:** REV-002, where persistent
  findings disappear from the remainder's description.
- No labels, partitions, model calls or scans were created. Fixed targets
  and the R1 methodology are unchanged. Phase 02 artifacts are intact.
- No leakage arises: Activity 03.01 creates no splits. The proposal to
  protect evaluation groups from pilot tuning is consistent with ADR 006
  order (03.03 before pilot tuning).
- Outputs contain identifiers, counts and code points only. My scripts never
  printed tool text. No embedded instructions were executed.

## 13. Scientific limitations (not blockers)

- Malicious prevalence, and scanner and LLM precision/recall, are unknown.
  The 8 block targets are one server and two change events: effectively one
  candidate incident, not eight.
- Natural malicious-sample sufficiency has not been established. It may be
  near zero in a 52.8-day window.
- Classifier evidence is absent for more than 99% of target states.
- Identity is not ownership. One repository/server holds 666/1,643 (40.5%)
  of the secondary cohort but is one of 316 groups. Without it, 977 targets
  in 315 groups remain (still ≥ 300).
- Workload hours are assumptions. Audit sizes assume simple random sampling
  of independent items with a zero-failure binomial bound. Sampling without
  replacement from 10,151 changes this only slightly; clustering by group
  needs a design effect, or sampling by group. Stratification needs
  per-stratum bounds. UNCERTAIN human judgements must be pre-assigned
  (counted as contaminated for a conservative bound, or reported
  separately), otherwise the bound is biased. A zero-failure bound limits
  the contamination rate; it does not measure prevalence.

## 14. Research recommendations

1. Keep WARDEN for candidate discovery. Keep the HISTOR classifier out of
   broad screening; report it as unavailable.
2. Define review tiers explicitly: block-introduced (8) → advise-introduced
   (258) → hidden added/modified (3–9) → optionally modified-only (213) and
   after-state block-tier (76 overall including the 8 new; 65 outside the queue) as separate,
   labelled strata. Persistent block-tier tools raise an
   unanswered policy question for the codebook: an update may be benign
   while the tool is already risky.
3. Sample the random audit from the corrected residual population,
   stratified by residual WARDEN evidence (none / persistent / removed),
   with group-aware sampling.
4. Blind initial human judgements to automated verdicts where practical.
   Keep an UNCERTAIN path. Pilot measured review times before sizing.
5. Secondary experiment: report results with and without the dominant
   remote k≥10 group, or with group-weighted metrics, as a sensitivity
   analysis. This does not change the approved design; ADR 004's server
   cap already provides a precedent.
6. Use exact-identity extended grouping only as a sensitivity analysis
   unless 03.03 adopts it. Namespace linking is not suitable as primary
   (package Max-K would fall to 4).

## 15. Decisions requiring researcher approval

| Decision | Activity |
| --- | --- |
| Whether modified (and persistent block-tier) WARDEN findings enter a review stratum | 03.02 (codebook / routing); evidence prepared in 03.04 |
| Definition of any weak-legitimate pool and its acceptance policy | 03.02 policy; validated in 03.06 and 03.08 |
| Audit target bound, sample design (random / stratified / group), handling of UNCERTAIN | 03.02 design; executed in 03.08 |
| GPT/Claude assessment scope and prompts | 03.05, piloted in 03.06 |
| Primary vs sensitivity use of extended identity grouping; secondary concentration sensitivity | 03.03 |
| Pilot sample, blinding, measured review times, protection of evaluation groups | 03.06 (after 03.03 partition rules) |

## 16. Final acceptance assessment

- **All 10,418 mappings correct?** Yes (independently recomputed, including digests).
- **Calculations correct?** Yes. 0 mismatches across 156,270 per-target comparisons and all aggregate tables checked.
- **IMPL-01 to IMPL-07 resolved?** Yes, all seven.
- **New blocking defects?** Yes: REV-001 (definition inconsistency) and REV-002 (misdescribed remainder). Both are documentation and scenario-definition corrections.
- **Formal acceptance now?** Not yet. After REV-001/002 are corrected (with the two tests) and a short re-review of the exact diff, the activity should qualify as **APPROVED_WITH_NON_BLOCKING_LIMITATIONS**, and Activity 03.02 can begin after owner acceptance.
- [Research progress](../../docs/research/research_progress.md) remains `VERIFICATION_INCOMPLETE`, correctly; this review does not change it.

## 17. Re-review log

| Date | Revision | Verdict | Notes |
| --- | --- | --- | --- |
| 2026-12-07 | `64b8d1d` (r6/r7, validator 20261204) | REQUIRES_CORRECTIONS | REV-001 (P2), REV-002 (P1) blocking; REV-003–005 P3 |
| 2026-12-09 | `e2822ef` (r8/r9); HEAD `d55f878` | APPROVED_WITH_NON_BLOCKING_LIMITATIONS | REV-001–005 closed; RR-001–003 P3 non-blocking; see §18 |

## 18. Focused re-review — 2026-12-09

**Scope.** Only the closure of REV-001 to REV-005, plus regressions caused by
the correction. This is not a repeat of the full audit (§1–16).
**Reviewed diff:** `git show e2822ef` (`ec02daa..e2822ef`: module, tests,
validator docstring/comments, specification, findings report §1/Tasks B–H/§9,
research progress). No later commit touches these files (HEAD `d55f878`).
**Runs:** `r8-20261207` (corrected), `r9-determinism-20261207`, and the
implementer's `r8-correction-verification-20261207/`.
**Implementation report:** [findings §9](../implementation/histor_labeling_feasibility_findings.md).

### 18.1 Verdict

**APPROVED_WITH_NON_BLOCKING_LIMITATIONS** (CLAUDE.md: *APPROVED*).

All five findings are closed against their original acceptance criteria.
The corrected statistics match my own recomputation per target, r8 and r9
are byte-identical, provenance is consistent, and the accepted Phase 02
artifacts and r4–r7 are untouched. Three new **P3** text defects remain
(RR-001 to RR-003). None changes a number, an output, or a decision. They
can be fixed in a documentation-only follow-up without a rerun or another
review gate. **Activity 03.01 is ready for researcher acceptance.** Owner
acceptance is still required. `research_progress.md` correctly stays at
`VERIFICATION_INCOMPLETE` until then.

### 18.2 Finding closure matrix

| ID | Original acceptance criterion | Correction verified | Regression test (mutation-checked) | r8 real-data evidence | Status |
| --- | --- | --- | --- | --- | --- |
| REV-001 (P2) | One WARDEN `finding` definition across spec, code, report and outputs; modified ⊂ persistent stated; 238/213/20/471 reported; optional sensitivity scope; test that a modified-only row is `no_finding` in the primary scope | `WARDEN_SCOPE_FIELDS` primary = `warden_new` only; docstrings, spec §definitions, findings Tasks B/D and validator comment all say "newly introduced only"; `warden_finding_definition` column in `screening_overlap.csv`; new `introduced_or_modified_sensitivity` scope | `test_modified_only_warden_target_is_not_a_primary_finding` passes; **fails** when the primary scope is mutated to include `warden_modified` | Primary 258/3/10,157 unchanged; sensitivity 471/3/9,944; metrics 238/213/20/471. All equal to my per-target recount | **Closed** |
| REV-002 (P1) | Remainder renamed and described accurately, with residual-evidence breakdown; rerun r8 + determinism repeat (preferred); test that a persistent after-state finding outside the queue appears in the residual breakdown | Scenario renamed `outside_candidate_queue` (same predicate, extracted to `_outside_candidate_queue`); new `outside_queue_residual_evidence.csv`; module asserts queue ∩ complement = ∅ and that the 3-way WARDEN partition reconciles; summary reconciliation 267 + 10,151 + 0 = 10,418; "not clean / not evidence-free / no weak-legitimate population" in spec, §1 item 8 and Task H | `test_persistent_warden_finding_outside_queue_is_residual_evidence` passes; **fails** when the after-state category is removed from the partition; end-to-end test pins the rename and reconciliation | Residual 2,634 / 343 / 7,174 (partition = 10,151); block 65; modified 213; removed 398; classifier-insufficient 10,148; comparable 3; hidden-persistent 19. All equal to my per-target recount | **Closed** (residual wording: RR-001, P3) |
| REV-003 (P3) | Validator scope stated accurately | Cross-check row: "Components (258, 3, 9) and Q261 identical; the validator did not compute Q267 or the 10,151 complement"; validator docstring scope note | n/a (text) | — | **Closed** |
| REV-004 (P3) | Commit, shard and usage-path text corrected | `64b8d1d` documented; r6 `f171fe2` pre-commit state explained; "48 rescan data shards (144 files)"; usage path `notebooks/histor/…` | n/a (text) | — | **Closed** (same class recurs for r8: RR-003) |
| REV-005 (P3) | Language and classifier-coverage explanations marked as interpretations | "French plausible, not verified" (metadata `unknown`, not evidence of legitimacy); classifier-coverage reason "not established… untested hypothesis"; concentration denominators stated | n/a (text) | — | **Closed** |

### 18.3 Independent verification

| Check | Method | Result |
| --- | --- | --- |
| Diff scope | `git show --stat e2822ef`; `git log e2822ef..HEAD` on 03.01 files | 6 files; no later 03.01 change; working tree clean |
| Code provenance | SHA-256 of module at `e2822ef` and HEAD vs r8/r9 `code_sha256` | All `c39fbd80…e05ec886`: r8 was produced by the committed code |
| Determinism | `cmp` r8 vs r9 for every output; manifest diff excluding run-specific keys | 12/12 byte-identical; manifests otherwise equal |
| Output integrity | Recompute every `outputs_sha256` for r4, r5, r6, r7, r8, r9 | 10/10/11/11/12/12, 0 mismatches. Historical runs preserved |
| Input integrity | Recompute the 7 r8 input hashes | 7/7 equal (same as r6 and Phase 02) |
| Phase 02 preservation | Recompute outputs in all 4 `r1-review-fixes-20261127` manifests | 13/13 each, 0 mismatches |
| Per-target statistics | My original `reviewer_targets.parquet` (built from raw records, §11) joined to r8 `target_screening_evidence.parquet` | 7 WARDEN fields × 10,418 targets: **0 mismatches**; outside-queue 10,151; residual 2,634/343/7,174, 65/213/398; sensitivity 471/3/9,944; 238/213/20 |
| r6 → r8 change | `cmp` per output | Unchanged: classifier coverage, grouping, hidden characters, identity concentration, source identities, target mapping (**6**). Changed: evidence parquet, overlap, WARDEN analysis, workload, summary, manifest. The implementer's 45-check script (PASS) confirms the changes are additive or renames |
| Activity 03.01 tests | `uv run --no-sync pytest -q tests/unit/test_histor_labeling_feasibility.py` | 24 passed |
| Default suite | `uv run --no-sync pytest -q -rs` | 184 passed, 6 skipped (all `HISTOR_GOLDEN`). Count is higher than §9's 131 because 03.02/03.03 tests were added later |
| Opt-in real data | `HISTOR_GOLDEN=1 HISTOR_AUDIT_OUT=data/interim/histor/audit-reproduction uv run --no-sync pytest -q -rs` | 190 passed |
| Lint / format | `ruff check .`; `ruff format --check .` | All checks passed; 136 files formatted |
| Regression-test strength | Temporary monkeypatch mutations (scratch only, outside the repository) restoring each defect | Each new test fails on its mutation and passes otherwise |

### 18.4 New findings (all P3, non-blocking)

**RR-001 — P3 — Open — Residual "clean" wording for the 3 comparable targets.**
- *Artifact:* findings report, Task D r4-vs-r6 table ("3 comparable clean") and §7 IMPL-01 row ("3 comparable-clean").
- *Observed:* r8 evidence rows show that **2 of these 3 targets carry persistent after-state WARDEN findings** (1 and 2 findings). "Clean" contradicts the specification ("never evidence that the tool has no security finding") and the REV-002 claim that every "clean" statement was corrected.
- *Expected:* "3 comparable without a newly introduced finding" (or "both covered, no new finding").
- *Impact:* low. Two historical comparison cells; no output, count or queue is affected.
- *Correction:* text only. No test or rerun required.

**RR-002 — P3 — Open — r6→r8 identity count misstated.**
- *Artifact:* findings report §9, "7 of 11 r6 outputs are byte-identical".
- *Observed:* the list names 6 files. `cmp` confirms exactly 6 of the 11 r6 files (10 outputs + manifest) are identical.
- *Correction:* "6 of 11".

**RR-003 — P3 — Open — §9 provenance describes the correction as uncommitted.**
- *Artifact:* findings report §9, "Base revision: `ec02daa` (working-tree changes, uncommitted)"; the r8/r9 manifests record `ec02daa` plus 4 modified files.
- *Observed:* the correction is committed as `e2822ef`. The committed module hash equals the r8 `code_sha256`, so provenance is consistent; only the text is stale. This is the same pattern as REV-004.
- *Correction:* add "committed as `e2822ef`; module hash equals the r8/r9 manifest". Do not rewrite the manifests.

### 18.5 Residual risks and limitations

- The scientific limitations of §13 are unchanged (unknown prevalence, more than 99% classifier unavailability, one candidate incident behind the 8 block targets, concentration in the secondary cohort).
- The `introduced_or_modified` scope and the residual strata are inputs for Activity 03.02 decisions (§15). They are not approved review scopes.
- The opt-in suite used `data/interim/histor/audit-reproduction`, as in the implementer's run, not the external `stage2_histor_audit/out` used in §11.
- The validator was not rerun. Its change is limited to a docstring and comments; I checked this in the diff.

### Re-review log (focused)

| Date | Revision | Verdict | Notes |
| --- | --- | --- | --- |
| 2026-12-09 | `e2822ef` (r8/r9) | APPROVED_WITH_NON_BLOCKING_LIMITATIONS | REV-001–005 closed; RR-001–003 P3 open, text only; ready for researcher acceptance |

### 18.6 Closure of RR-001 to RR-003 — 2026-12-09

Corrected directly at the owner's direction (text only, findings report): RR-001 "3 comparable without a newly introduced finding (2 of the 3 carry persistent after-state WARDEN findings)" in both cells; RR-002 "6 of 11 r6 files"; RR-003 base revision now states committed `e2822ef`. I verified that the committed module SHA-256 `c39fbd80…e05ec886` equals `code_sha256` in both the r8 and r9 manifests, and the manifests were not rewritten. No output, count or decision changed. **Verdict unchanged: APPROVED_WITH_NON_BLOCKING_LIMITATIONS; no open findings; ready for researcher acceptance.**
