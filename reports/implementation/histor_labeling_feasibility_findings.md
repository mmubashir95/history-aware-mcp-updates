# Activity 03.01 — Labeling Feasibility Analysis: Consolidated Findings

**Research location:** Phase 03 — HISTOR Data Labeling / Activity 03.01 —
Labeling Feasibility Analysis (formerly Step 09.0).
**Status:** `COMPLETED`. The owner formally accepted it on 2026-12-09, with the
independent verdict APPROVED_WITH_NON_BLOCKING_LIMITATIONS ([acceptance record](../../docs/research/phase03_activities_0301_0303_acceptance_record.md)). This report
is the implementer's account; acceptance rests on the independent review.
**Snapshot:** HISTOR 2026-11-16. **Accepted Phase 02 source:**
`data/interim/histor/eligibility/r1-review-fixes-20261127/`.
**Current run:** `data/interim/histor/labeling_feasibility/r8-20261207/`
(determinism repeat `r9-determinism-20261207`), produced after the targeted
corrections in §9. **Previous corrected run:** r6-20261203 (determinism
repeat r7), reviewed in the
[independent scientific review](../reviews/histor_labeling_feasibility_independent_review.md)
(verdict REQUIRES_CORRECTIONS; REV-001 to REV-005).
**Historical runs preserved unchanged:** r2, r3, r4 (complete historical run),
r5 (determinism repeat of r4), r6 and r7. Their outputs keep the former
scenario name `weak_negative_pool_no_detected_evidence`; that name is
superseded by `outside_candidate_queue` (§9).

No labels, partitions, scans, external model calls or Activity 03.02 work were
produced. All counts below are measured on the actual snapshot unless marked
*illustrative* or *assumed*.

---

## 1. Executive summary

Activity 03.01 asks whether the existing evidence in HISTOR is good enough to
plan labeling of the 10,418 fixed target updates (the last substantive
modification of every tool with at least five R1 versions). The analysis
re-verified every target against the raw records, re-examined the three
evidence sources (WARDEN pattern scans, the HISTOR LLM classifier, hidden
Unicode characters), measured source-identity concentration and grouping, and
estimated review workload. All important numbers were recomputed by a second,
independently written script.

Key findings:

1. **Targets are correctly mapped.** All 10,418 targets map to exactly one raw
   modification of the right tool, with matching digests, timestamps and raw
   before/after definitions; every one of the 6,183 involved toolset digests
   was recomputed from its content (RFC 8785) and matched.
2. **WARDEN is the only broad evidence source.** Both raw states were scanned
   for every target (local Phase 02 WARDEN 0.27.0 rescan). **258 targets
   (2.48%) gained at least one newly introduced WARDEN finding** — all of them advisory —
   and **8 of those (0.08%) also gained block-tier findings**. The historical
   "258" claim is confirmed. The 8 block targets all come from **one server
   and two change events**, so block evidence covers essentially one incident.
3. **The HISTOR classifier is nearly absent for targets.** Only 3 targets have
   complete classifier assessments of both states, and none of them shows a
   finding; no target's after-state has any tool-specific classifier finding.
   The classifier cannot screen this cohort, and agreement statistics with
   WARDEN are not computable.
4. **The old overlap table was misleading (corrected).** It presented 258
   "WARDEN yes / classifier no" targets and 10,160 "neither" targets. In fact
   all 258 WARDEN candidates and 10,157 of the others have **no comparable
   classifier evidence**; only 3 targets are genuinely "both covered, no
   finding". There is no observed agreement or disagreement.
5. **Hidden characters add almost nothing.** No target introduces or removes
   hidden characters. The historical 28 cases split into **19 persistent
   unchanged** and **9 modified** (3 add occurrences, 6 only remove). All 28
   are on one server and involve only U+00A0 (no-break space). The
   dataset's language metadata is `unknown`; the observed text and
   typography make a French-language server plausible, but this is not
   verified and does not establish that the updates are legitimate. They add
   3 review candidates (11 combined with block findings).
6. **Concentration is moderate overall but severe in the secondary cohort.**
   The largest exact repository accounts for 6.6% of primary targets (top
   ten: 15.9%), but **40.5% of the remote k≥10 cohort** (top five: 49.1%).
   Shares use the complete cohort, including targets with unknown identity,
   as the denominator.
   No verified publisher-ownership information exists in the dataset.
7. **Extended identity grouping is feasible as a sensitivity analysis.**
   Linking exact repository/package identities reduces primary groups from
   1,805 to 1,740 and leaves Max-K unchanged (10 overall, 10 remote, 5 package).
   The remote k≥10 cohort keeps only 313 groups (threshold 300); an
   unverified-namespace sensitivity drops it to 306 and package Max-K to 4.
8. **Workload.** Prioritized review of all automatically surfaced candidates
   is small (267 unique targets in 112 groups; ≈9–45 person-hours at assumed
   2–10 minutes per target). Reviewing every target would take ≈347–1,736
   hours. The other 10,151 targets are *outside the selected candidate-review
   queue under its current evidence-selection criteria*. They are **not**
   clean or evidence-free: 2,634 carry an after-state WARDEN finding (65
   block-tier), 213 a modified WARDEN finding, and 10,148 lack comparable
   classifier coverage (§3 Task H). No weak-legitimate population has been
   established; candidate review cannot estimate their contamination, which
   requires random auditing.

**Overall feasibility:** labeling is feasible, but existing automated
evidence is thin. It can supply a small prioritized queue; it cannot establish
legitimate labels. New assessment (GPT/Claude) of a defined subset plus human
reference labeling and random contamination audits will be necessary.

---

## 2. Dataset population (verified)

| Metric | Accepted reference | Verified here |
| --- | ---: | ---: |
| Candidate tool identities (modified tools) | 215,945 | 215,945 |
| Recorded modification events | 544,244 | 544,244 (manifest count; not recounted) |
| Eligible targets at k≥5 | 10,418 | 10,418 (unique identities 10,418) |
| Remote / npm / PyPI | 8,946 / 1,345 / 127 | 8,946 / 1,345 / 127 |
| Duplicate-cluster representatives (k≥5) | 9,806 | 9,806 |
| Primary groups (server/duplicate components) | 1,805 | 1,805 (two independent algorithms) |
| Remote-only targets at k≥10 | 1,643 | 1,643 |
| Remote-only primary groups at k≥10 | 316 | 316 |

Targets come from 1,919 servers; target timestamps range from
2026-09-27T11:31:16Z to 2026-11-16T06:29:14Z. Per-source groups at k≥5:
remote 1,497, package 319 (11 groups span both).

---

## 3. Results by task

### Task A — Target mapping verification

**Question.** Does every target correspond to the correct individual tool
modification?
**Sources.** `tool_eligibility.parquet` (accepted), `changes.jsonl`,
`toolsets.jsonl`, the definition-offset index.
**Method.** For each target: find its change ID among the server's raw
changes; require the tool to appear exactly once under `modified` (not
added/removed), matching server, before/after digests and timestamp, and
`detail = full`; require that the server's immediately preceding recorded
change ends at the target's raw before digest (chronological continuity);
recompute both toolset digests from their content; extract exactly one
definition of the tool from each raw toolset; require before ≠ after; require
the target R1 window to end at the target change, chronologically ordered, and
its stored definition hash to equal the raw after definition.

| Metric | Result |
| --- | ---: |
| Expected targets | 10,418 |
| Successfully mapped targets | 10,418 |
| Missing target mappings | 0 |
| Duplicate targets | 0 |
| Incorrect before definitions | 0 |
| Incorrect after definitions | 0 |
| Digest mismatches (6,183 toolsets recomputed) | 0 |
| Other discrepancies (timestamp, chain break, unchanged, window) | 0 |

**Raw predecessor versus retained R1 history.** For **25 targets** the raw
before definition differs from the previous *retained* R1 version, because
trivial edits occurred between them and were merged into the target version
(this equals the 25 targets with `merged_trivial_count > 0`). A further 35
targets have later, trivial recorded modifications. All security evidence in
this activity uses the **raw** before/after pair of the target change, never
two retained versions, so these cases are handled correctly.

**Validation.** Independent script (no project imports) plus the module's
index-based check; both report 10,418/10,418. (A first validator run reported
38 digest "failures"; these were traced to the validator's own number
formatting — RFC 8785 serializes numbers as ECMAScript doubles — fixed, and
all 24 affected toolsets then matched.)

**Interpretation.** The target population is sound for labeling evidence
analysis.

### Task B — WARDEN evidence

**Sources.** Phase 02 local WARDEN 0.27.0 rescan of all 166,645 toolsets
(ruleset `sha256-s6KT1C2Y…`, accepted Stage 2 artifact, not a new scan) via
`scanner.parquet`; recomputed independently from the 48 rescan data shards
(144 files including logs and `.ok` markers).

**Coverage.** Both versions scanned: **10,418**; before only 0; after only 0;
neither 0. Coverage is per tool: findings are attributed by the finding's own
`tool` field, so a toolset scan yields tool-level evidence; a scanned tool with
no findings is a genuine no-finding. For comparison, the upstream HISTOR
`scans.jsonl` covers both states of only 647 targets (after only 2,784;
neither 6,987), so it is not usable as a primary source.

**Matching.** Accepted Stage 2 identity: rule code + parsed location
(description / input schema / output schema / name), with multiplicity.
Introduced = identity count increased; removed = decreased; persistent =
matched; *modified* = matched identity whose full message (matched text or
context) changed. All 1,261,505 rescan findings had a parsable location, so
no comparison is indeterminate for that reason. Two stricter identities were
tested as sensitivity checks — adding tier, and adding the regex signature —
and gave **identical** introduced counts, so no advise→block escalation or
signature substitution is hidden in this cohort.

| Evidence category | Findings | Unique targets | % of cohort |
| --- | ---: | ---: | ---: |
| Newly introduced block | 10 | 8 | 0.08% |
| Newly introduced advise | 374 | 258 | 2.48% |
| Newly introduced, any tier (deduplicated) | 384 | 258 | 2.48% |
| Persistent | 4,699 | 2,782 | 26.70% |
| … of which modified (persistent identity, changed message) | 253 | 233 | 2.24% |
| Removed | 431 | 404 | 3.88% |
| No findings on either side | — | 7,183 | 68.95% |
| Indeterminate | — | 0 | 0.00% |

* Modified findings are a **subset of persistent findings** (same rule and
  location, changed message text), not a mutually exclusive category. The
  message embeds matched text and context, so editing nearby text can make a
  finding "modified"; it does not by default indicate increased risk.
* **Introduced versus modified populations** (unique targets; independently
  verified by the scientific review and reproduced in r8):

  | Category | Unique targets |
  | --- | ---: |
  | Introduced only | 238 |
  | Modified only | 213 |
  | Both introduced and modified | 20 |
  | All introduced | 258 |
  | All modified | 233 |
  | Deduplicated introduced or modified | 471 |

* Block ∩ advise: all 8 block targets also gained advisory findings; the
  deduplicated block-or-advise candidate set is 258 targets.
* Block targets: 1 server (`io.github.valetdotdev/valet`), 2 change events, 8
  clusters, **1 primary group**; codes: `TOOL_DEF_SECRET_REQUEST` (description
  2, output schema 8).
* Block-or-advise targets: 117 servers, 125 change events, 250
  representatives, 111 primary groups; one server contributes 62 (24%).
  Introduced rules: credential-parameter 262, imperative-language 111, secret
  request 10, environment reference 1.
* 2,892 targets (27.8%) carry *some* WARDEN flag in the after state, but most
  are persistent.

**Historical claim.** "258 affected targets" is **confirmed** (258 with any
introduced finding; 8 with block). Phase 02 table fields `target_new_block`
and `target_new_advise` agree per target (0 mismatches).

**Interpretation.** WARDEN is useful candidate-discovery evidence with full
coverage. Block findings deserve priority but represent a single incident;
advisory findings multiply the queue ≈32× and are dominated by generic
credential/imperative patterns. Persistent findings describe the tool before
the update and do not indicate that this update introduced risk. The
primary WARDEN finding is a *newly introduced* finding only (Task D). None of this
is ground truth: every candidate needs human verification, and WARDEN's
false-negative rate (malicious edits matching no pattern) is unknown.

### Task C — HISTOR LLM classifier

**Sources.** `classifications.jsonl`: 4,192 toolset-level records (one per
digest), all from model `deepseek-flash`. Each verdict gives `toolCount`,
`checkedTools`, `truncatedTools` and tool-named findings, but not *which* tools
were checked or truncated.

**States distinguished.** record exists; *complete* (all checked, none
truncated); *truncated* (all checked, some truncated — tool was evaluated,
perhaps on truncated text); *partial* (not all checked — unknown whether this
tool was evaluated); finding present; finding absent after meaningful
evaluation.

| Coverage category | Record exists | Tool evaluated | Complete assessment |
| --- | ---: | ---: | ---: |
| Both versions | 31 | 29 | **3** (0.03%) |
| Before only | 41 | 41 | 10 |
| After only | 11 | 11 | 0 |
| Neither | 10,335 | 10,337 | 10,405 |
| Total | 10,418 | 10,418 | 10,418 |

Per side: before — complete 13, truncated 57, partial 2, missing 10,346;
after — complete 3, truncated 37, partial 2, missing 10,376. All covered
targets are remote.

**Comparisons.** Strictly comparable (both complete): 3 targets, all with no
finding on either side. Relaxed (both evaluated, truncation allowed): 29
targets, none with an introduced, modified, persistent or removed finding.
Across the whole cohort, one target has a tool-specific classifier finding
on its *before* state and **none** on any after state. (Snapshot-wide the
classifier produced 368 findings: instruction-to-model 333, concealment 51,
exfiltration 10, secret request 4; severity low 274, medium 92, high 2.)

**Historical claim.** "Only three target pairs with complete coverage" is
**confirmed**.

**Interpretation.** The existing classifier covers < 1% of target states and
contributes no candidates; it is irrelevant for broad screening and adds no
evidence WARDEN lacks for this cohort. Its comparable coverage is extremely
sparse; why is not established (that it assessed mostly current toolsets is
an untested hypothesis). If LLM
assessment is wanted, it must be newly run on target pairs (GPT/Claude),
scoped and validated in Activity 03.02. No classifier accuracy can be stated.

### Task D — Screening source overlap (corrected)

**Defect.** The r4 table encoded each source as a boolean "new finding", so
missing classifier evidence was counted as *False* — equivalent to a clean
result — and 258 targets appeared to be WARDEN/classifier disagreements.

**Correction.** Each source now has three target-level states: `finding`,
`no_finding` (comparable, none), `insufficient_coverage`. The `finding`
definitions differ by source (corrected after REV-001):

* **WARDEN primary finding:** a newly introduced finding only. WARDEN
  `no_finding` therefore means "no newly introduced finding"; persistent,
  modified or removed findings may still exist, so it is not evidence that
  no security finding exists.
* **WARDEN modified finding:** a persistent rule/location identity whose
  message changed (a subset of persistent). Reported only in the separate
  sensitivity scope below.
* **Classifier finding:** an introduced or modified finding under comparable
  (both complete) coverage.

All nine combinations are written for the primary any-tier, block-only and
introduced-or-modified sensitivity WARDEN scopes; each reconciles to the
cohort.

Any-tier WARDEN (denominator: all 10,418 targets):

| WARDEN state | Classifier state | Unique targets | Interpretation |
| --- | --- | ---: | --- |
| Finding | Finding | 0 | Both sources identify evidence |
| Finding | No finding | 0 | Comparable difference |
| Finding | Insufficient | **258** | Cannot establish disagreement |
| No finding | Finding | 0 | Comparable difference |
| No finding | No finding | **3** | Both covered without detected finding |
| No finding | Insufficient | **10,157** | Classifier comparison unavailable |
| Insufficient | Finding | 0 | WARDEN comparison unavailable |
| Insufficient | No finding | 0 | WARDEN comparison unavailable |
| Insufficient | Insufficient | 0 | Neither comparison available |

Block-only scope: 8 / 0 / 3 / 10,407 in the corresponding non-zero cells.

**Sensitivity scope — WARDEN introduced or modified** (`warden_scope =
introduced_or_modified_sensitivity`): finding / insufficient **471**; no
finding / no finding **3**; no finding / insufficient **9,944**; all other
cells 0. This broader population is a potential review scope for Activity
03.02, **not** an approved replacement for the primary queue, which remains
introduced-only.
Comparable subset for both sources: 3 targets (denominator for any agreement
statistic). Additional unique candidates: WARDEN 258 (block 8), classifier 0;
deduplicated union 258.

| | Previous r4 output | Corrected r6 |
| --- | --- | --- |
| "WARDEN new, classifier not" | 258 (read as disagreement) | 0 comparable; 258 classifier-unavailable |
| "Neither" | 10,160 (read as clean) | 3 comparable without a newly introduced finding (2 of the 3 carry persistent after-state WARDEN findings); 10,157 classifier-unavailable |

**Interpretation.** Combining the sources does not currently improve
candidate discovery; agreement, precision or recall cannot be estimated from 3
comparable targets.

### Task E — Hidden characters

**Policy.** The accepted R1 detector (Unicode Cf, Co, Cs, U+00A0, U+3000),
applied per character; no new policy.
**Method.** For the raw before and after definitions, every string (and object
key) is mapped by JSON path to its ordered hidden characters.
`persistent_unchanged`: identical per-path sequences (characters that only
shift position because surrounding text changed remain persistent).
`modified`: both sides contain hidden characters but sequences differ —
subtypes `occurrences_added`, `relocated` (same code-point multiset, other
paths), `occurrences_removed_only`. `introduced` / `removed`: one side empty.
`indeterminate`: a definition unavailable.

| Category | Unique targets |
| --- | ---: |
| Introduced | 0 |
| Persistent unchanged | 19 |
| Removed | 0 |
| Modified — occurrences added | 3 |
| Modified — occurrences removed only | 6 |
| None | 10,390 |
| Indeterminate | 0 |

**Reconciliation with "28".** The 28 historical `retained_or_modified` targets
are exactly the 28 Phase 02 `target_hidden_chars` overrides: 19 persistent +
9 modified. The Phase 02 override concerns definitions *containing* hidden
characters; a broader 30 targets have hidden characters somewhere in the
selected R1 window — neither is evidence that the target update introduced
any.

**Details.** All 28 belong to one server (`re.rundata/temps-reel`, remote,
1 primary group); the only code point present is **U+00A0 NO-BREAK SPACE**,
in descriptions (28) and input-schema strings (9). The 3 added-occurrence
targets add U+00A0 only. Overlap with new WARDEN block 0, WARDEN advise 0,
classifier 0 — they are **3 additional unique candidates** (9 if all modified
cases are reviewed).

**Interpretation.** The dataset's language metadata for all 28 targets is
`unknown`. The observed text and typography (NBSP next to « » and before
":", "?", ";") make a French-language server *plausible*, and French
typography uses NBSP in these positions; this is an interpretation, not
verified language metadata. The presence of no-break spaces does not by
itself make these updates legitimate; they remain unlabeled and warrant a
quick human look. Zero-width, bidirectional-control, tag or private-use
characters — the high-risk kinds — do not occur in any target.

### Task F — Source identity and concentration

**What identity exists.** The snapshot has **no publisher or owner field**.
Available: (a) `repository` URL — self-declared in registry metadata
(GitHub/GitLab `owner/repo` used exactly; it names one repository, not an
owner); (b) package name (`npm:`/`pypi:` endpoint) — identifies one package;
(c) registry name prefix (e.g. `io.github.<user>`) — a namespace whose
verification is not recorded in the snapshot; (d) repository owner — a
heuristic. The previous output `publisher_distribution.csv` labelled (a)+(b)
as "publisher"; this was corrected (now `source_identity_distribution.csv`
and `identity_concentration.csv` with an `attribution_reliability` column).

| Cohort (targets) | Identity type | Distinct | Unavailable | Largest | Top 5 | Top 10 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Primary k≥5 (10,418) | exact repo or package | 996 | 3,737 | 6.6% | 11.7% | 15.9% |
| | registry namespace (unverified) | 1,553 | 0 | 6.6% | 16.4% | 23.8% |
| Representatives (9,806) | exact repo or package | 984 | 3,486 | 7.0% | 11.8% | 16.0% |
| Remote k≥5 (8,946) | exact repository | 719 | 3,737 | 7.7% | 12.6% | 16.5% |
| Package k≥5 (1,472) | exact repo or package | 322 | 0 | 11.2% | 26.4% | 34.2% |
| | registry namespace (unverified) | 169 | 0 | 25.8% | 53.7% | 63.9% |
| Remote k≥10 (1,643) | exact repository | 153 | 432 | **40.5%** | **49.1%** | 52.9% |

All shares use the **complete applicable cohort** (the target count in the
first column) as the denominator, including the targets with unknown identity
counted under "Unavailable".

Largest identities (primary cohort): one repository with 686 targets on one
server (6.6%), then 165, 157 (8 servers), 103, 103. Full table:
`source_identity_distribution.csv` (targets, servers, primary groups, share).

**Interpretation.** Overall concentration is moderate, but a single
repository/server supplies 40% of the secondary long-history cohort, so
secondary results risk reflecting one author's writing style and update
habits. Same-repository tools are correlated observations; group diversity,
not target counts, is the effective sample size. Concentration is not
evidence of malicious behaviour.

### Task G — Extended grouping feasibility

Groupings (identical candidate populations, transitive components, accepted
links always kept, unknown identities never merged; two independent
implementations — union-find in the module, BFS in the validator — agree):

| Population | Min k | Accepted groups | Exact-identity extended | Reduction | Namespace sensitivity | Feasible (≥300) |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Primary, all sources | 5 | 1,805 | 1,740 | 65 | 1,503 | yes |
| Remote | 5 | 1,497 | 1,467 | 30 | 1,368 | yes |
| Package | 5 | 319 | 318 | 1 | 168 | accepted/extended yes; namespace **no** |
| All sources | 10 | 329 | 325 | 4 | 316 | yes |
| Remote (secondary) | 10 | 316 | 313 | 3 | 306 | yes, thin margin |

Max-K (≥300 groups): accepted 10 / 10 / 5 (all / remote / package); exact
extension 10 / 10 / 5; namespace sensitivity 10 / 10 / **4**. Largest group:
686 targets at k≥5 (unchanged by extension); 666 of 1,643 at remote k≥10.
Grouping representatives alone yields *more* groups (1,864) because removing
duplicate members removes cluster links — group counts must be computed on
the full population.

**Recommendation.** Use exact repository/package extension as a
**sensitivity analysis** (and a candidate for primary partitioning, for the
researcher to decide in Activity 03.03): it costs little and keeps both
experiments feasible. Do not adopt namespace or owner linking as primary —
reliability is unverified and it would make the package k=5 slice fall below
300 groups. No partitions were created.

### Task H — Review workload

Unique targets (deduplicated), primary k≥5 cohort; hours assume 2 / 5 / 10
minutes per target (assumed, not measured); dual review = two independent
reviewers (×2).

| Review scenario | Targets | Repr. | Groups | Ext. groups | % | Remote k≥10 | Hours 2/5/10 min (single) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| All primary targets | 10,418 | 9,806 | 1,805 | 1,740 | 100% | 1,643 | 347 / 868 / 1,736 |
| New WARDEN block | 8 | 8 | 1 | 1 | 0.08% | 4 | 0.3 / 0.7 / 1.3 |
| New WARDEN block or advise | 258 | 250 | 111 | 110 | 2.48% | 20 | 8.6 / 21.5 / 43.0 |
| New classifier finding (comparable) | 0 | 0 | 0 | 0 | 0% | 0 | 0 |
| Hidden introduced or added | 3 | 3 | 1 | 1 | 0.03% | 1 | 0.1 / 0.2 / 0.5 |
| Hidden introduced or modified | 9 | 9 | 1 | 1 | 0.09% | 2 | 0.3 / 0.8 / 1.5 |
| Combined: block ∪ classifier ∪ hidden-added | 11 | 11 | 2 | 2 | 0.11% | 5 | 0.4 / 0.9 / 1.8 |
| Combined: all candidate evidence | 267 | 259 | 112 | 111 | 2.56% | 22 | 8.9 / 22.2 / 44.5 |
| Existing S1: any WARDEN after-flag | 2,892 | 2,686 | 879 | 848 | 27.8% | 385 | 96 / 241 / 482 |
| Existing S2/S3/S4 | 8 | 8 | 1 | 1 | 0.08% | 4 | 0.3 / 0.7 / 1.3 |
| Outside candidate queue (`outside_candidate_queue`) | 10,151 | 9,547 | 1,786 | 1,722 | 97.4% | 1,621 | 338 / 846 / 1,692 |

**Two valid queue definitions.** Q261 = 258 WARDEN candidates + 3
hidden-character added-occurrence candidates. Q267 = 258 WARDEN candidates +
all 9 modified hidden-character candidates. The six-record difference is
exactly the six hidden-character `occurrences_removed_only` cases. The
original independent validator calculated Q261 and the component counts
(258, 3, 9); it did **not** calculate Q267 or its 10,151-target complement.
Q267 and the 10,151 complement were subsequently verified by the
[independent scientific review](../reviews/histor_labeling_feasibility_independent_review.md)
(§8–9). The module's queue is Q267.

**Targets outside the candidate queue.** These 10,151 targets are *outside
the selected candidate-review queue under its current evidence-selection
criteria*: comparable WARDEN coverage with no newly introduced finding, no
introduced or modified hidden characters, and no classifier finding. They are
**not** clean, evidence-free, presumed legitimate, or an established
weak-negative population. Residual existing evidence
(`outside_queue_residual_evidence.csv`, r8):

| Existing evidence outside the queue | Targets | Category type |
| --- | ---: | --- |
| Any after-state WARDEN finding | 2,634 | WARDEN partition |
| Before-side findings only, all removed | 343 | WARDEN partition |
| No WARDEN finding on either side | 7,174 | WARDEN partition |
| … after-state block-tier finding | 65 | overlapping (⊂ after-state finding) |
| … modified WARDEN finding | 213 | overlapping (⊂ after-state finding) |
| … any removed WARDEN finding | 398 | overlapping (spans after-state and before-only) |
| Insufficient classifier coverage | 10,148 | overlapping |
| Comparable classifier evidence without findings | 3 | overlapping |
| Persistent unchanged hidden characters | 19 | overlapping |

The three WARDEN-partition rows are mutually exclusive and exhaustive:
2,634 + 343 + 7,174 = 10,151 (asserted by the module). All other rows overlap
them and each other. Queue reconciliation: 267 + 10,151 + 0 targets lacking
WARDEN coverage or determinate hidden state = 10,418. **No weak-legitimate
population has been established.** The definition and acceptance criteria
for weak legitimate labels belong to Activity 03.02 and subsequent pilot
validation.

*Illustrative* contamination audit of the outside-queue population (simple random
sample; if zero contaminated items are found, the one-sided 95% upper bound on
the contamination rate is p when n = ln 0.05 / ln(1−p)): p = 5% → 59 targets
(≈5 h at 5 min); 2% → 149 (≈12 h); 1% → 299 (≈25 h); 0.5% → 598 (≈50 h). Group
correlation would widen these bounds; sample sizes are **not** decided here.

**Limits.** Reviewing a representative does not label other cluster members:
duplicates share definitions but can differ in context, and the 2–10 minute
times are guesses. A review queue is not the labeled population, and
suspicious-candidate review says nothing about undetected malicious updates
among the 10,151 targets outside the queue.

---

## 4. Implementation defects and corrections

| ID | Severity | Defect (r4) | Scientific impact | Correction (r6) | Regression test |
| --- | --- | --- | --- | --- | --- |
| IMPL-01 | P1 | `screening_overlap.csv` encoded missing classifier evidence as "no new finding" | 258 targets presented as disagreements; 10,160 as "neither", conflating 3 comparable targets without a newly introduced finding with 10,157 unknown | Three-state evidence per source; all 9 combinations; reconciliation assertion; block-only scope | `test_missing_classifier_evidence_is_not_a_clean_result`, `test_warden_state_distinguishes_unscanned_from_no_finding`, end-to-end overlap test |
| IMPL-02 | P2 | Hidden-character change combined persistence and modification (`retained_or_modified`, 28) | Could not tell whether the update changed hidden characters | Per-path ordered comparison: 19 persistent, 9 modified (3 added, 6 removed-only); fields and added code points reported | `test_hidden_*` (4 tests) and end-to-end raw-pair test |
| IMPL-03 | P2 | Repository/package identifiers reported as "publisher" (`publisher_distribution.csv`, `publisher_extended_*`) | Overstated attribution; implied ownership evidence that does not exist | Renamed to source identity; `identity_type` and `attribution_reliability` columns; unverified namespace reported separately; concentration across cohorts | `test_source_identity_is_exact_and_never_an_owner`, end-to-end identity test |
| IMPL-04 | P2 | Classifier `ambiguous` merged "all checked but truncated" with "partially checked" | Tool-evaluated evidence indistinguishable from unknown coverage | States `complete` / `truncated` / `partial` / `missing`; severity change reported as `modified` | `test_classifier_side_states_and_other_tool_findings`, `test_classifier_severity_change_is_modified_not_new` |
| IMPL-05 | P3 | Evidence column `existing_group_id` held the server ID (all 10,418 rows), not the accepted group | Any group count from that column would have been wrong (none was published) | Column now holds the accepted server/duplicate component | Covered by end-to-end group assertions |
| IMPL-06 | P3 | Mapping did not check before ≠ after, repeated tools in one change, or report reasons | Weaker Task A evidence | `_mapping_problems` with explicit reasons column; result unchanged (0) | 4 mapping tests |
| IMPL-07 | P3 | Manifest omitted the index hash and code hash; review workload lacked representatives/groups/hours | Weaker provenance; incomplete Task H | Added `index` input hash, `code_sha256`; workload columns | end-to-end manifest test, `test_review_hours_*`, `test_concentration_*`, `test_max_k_*` |

Two defects introduced during this correction (namespace links applied only
when the exact identity was unknown; package-name view restricted to targets
without repositories) were caught by the independent validator before r6 and
fixed (`test_namespace_sensitivity_links_alongside_exact_identity`).

**Checked and not a defect.** WARDEN identity without tier: tier-aware and
signature-aware identities give identical introduced counts for this cohort;
the limitation is documented. Mapping, WARDEN counts and classifier counts
are numerically unchanged from r4 for every target.

**Previous vs corrected results.** Unchanged: mapping (10,418 verified), all
WARDEN per-target counts, classifier counts, existing/extended groups (1,805 /
1,740), extended Max-K, review scenarios S1–S4. Changed: overlap table
(IMPL-01), hidden categories (IMPL-02), identity outputs (IMPL-03),
classifier state labels (IMPL-04); new metrics added (Task B categories, Task
F/G cohorts and namespace sensitivity, Task H columns).

---

## 5. Labeling implications

* **WARDEN** is useful: full tool-level coverage, 258 new-finding candidates,
  8 block candidates (one incident). Treat as discovery evidence only.
* **HISTOR classifier** provides no usable evidence for these targets.
* **Combining sources** adds nothing now (classifier contributes 0).
* **Prioritized investigation:** 8 (block) to 267 (all candidate evidence)
  targets, in 1–112 primary groups.
* **Hidden characters** add 3–9 low-priority candidates, all NBSP on one
  server (language metadata `unknown`; French plausible, not verified).
* **Concentration** is moderate for the primary cohort and severe for remote
  k≥10 (40.5% one repository) — secondary results need a concentration
  caveat or sensitivity check.
* **Extended grouping** is feasible (1,740 groups; Max-K unchanged).
* **Effort:** ≈9–45 h single review for all candidates; ≈5–50 h per
  illustrative random audit; ≈350–1,740 h to review everything.
* **Needed from GPT/Claude:** a target-pair assessment protocol (raw before vs
  after) run on (i) all 267 candidates, (ii) a random sample of the targets
  outside the candidate queue, and (iii) a human-labeled calibration set, to measure
  agreement and cost.
* **Unknown until human validation:** malicious prevalence, WARDEN and LLM
  precision/recall, whether advisory findings are ever meaningful, and the
  contamination rate of targets outside the candidate queue.

## 6. Scientific limitations

* Classifier evidence covers < 1% of target states; missing coverage is
  unknown, not clean.
* No reference labels exist; false-positive/negative rates of every source
  are unknown, and pattern scanners miss semantically malicious text.
* No verified publisher ownership; repository URLs are self-declared and
  namespaces unverified within the snapshot.
* Duplicates and same-server tools are correlated; one repository dominates
  the secondary cohort.
* Definitions show advertised text only, not runtime behaviour; HISTOR reads
  anonymously from one client.
* The window is 52.8 days; the first observed version is not the first
  release; natural malicious-update prevalence is unknown and may be ≈0 in
  this sample.
* Person-hours use assumed, unmeasured review times.

## 7. Preliminary inputs for Activity 03.02 (not decisions)

1. Codebook unit: the raw before→after modification of one tool; show reviewers
   both definitions and the diff, with WARDEN findings marked
   introduced/persistent/removed.
2. Evidence routing tiers to pilot: (a) new block, (b) new advise, (c) hidden
   added/modified, (d) random audit sample of targets outside the queue,
   stratified by residual WARDEN evidence (none / persistent / removed); keep
   `insufficient_coverage` distinct from `no_finding` in all records.
3. Keep an explicit UNCERTAIN path; persistent findings and NBSP-only changes
   should not by themselves move an update toward MALICIOUS.
4. Pilot measured review time on a few dozen targets before sizing work.
5. Define the GPT/Claude prompt on raw pairs, calibrate against human labels,
   and evaluate cost per target before scaling.
6. Decide in Activity 03.03 whether exact-identity extended grouping becomes
   primary; report remote k≥10 concentration either way.

### Research decision matrix

| Research decision | Actual supporting evidence | Recommendation | Further validation required |
| --- | --- | --- | --- |
| Use WARDEN | 100% both-side tool-level coverage; 258 new-finding targets, 8 block | Use as primary candidate-discovery signal, not as labels | Human review of a sample of flagged and unflagged targets |
| Use HISTOR classifier | 3 comparable targets; 0 findings on any after-state | Do not rely on it; report as unavailable | None for screening |
| GPT assessment scope | No existing LLM evidence on target pairs | Pilot on the 267 candidates + random outside-queue sample + calibration set | Agreement with human labels; cost per target |
| Claude assessment scope | Same as GPT | Same scope, run independently to measure inter-model agreement | Same; compare with GPT |
| Prioritize block findings | 8 targets, 1 server, 2 events | Review first (cheap, < 2 h) | Human verification |
| Include advise findings | 258 targets, 111 groups, generic patterns dominate | Include as a second tier; do not treat as suspicious by default | Precision estimate from pilot |
| Review hidden-character candidates | 3 added / 9 modified, all NBSP on one server (language `unknown`) | Quick low-priority review only | None beyond pilot |
| Review modified WARDEN findings | 213 modified-only targets outside the primary queue | Possible separate stratum (sensitivity scope 471); 03.02 decision | Pilot precision |
| Extended identity grouping | 1,805→1,740 groups; Max-K unchanged; remote k≥10 313 | Sensitivity analysis; primary use is a 03.03 researcher decision | Identity reliability check if adopted |
| Weak legitimate training labels | 10,151 targets outside the queue, of which 2,634 carry after-state WARDEN findings; classifier absent for 10,148 | None established; definition and acceptance criteria are Activity 03.02 decisions | Pilot validation and random audit with pre-registered design |
| Human verification strategy | Candidate queue 8–267; full review 350–1,740 h | Review all candidates + stratified random samples; dual-review a subset for agreement | Measured times and inter-rater agreement |
| Contamination audit | Queue review cannot detect missed malicious updates | Plan a random audit; illustrative n = 59–598 | Choose target bound and design in 03.02 |

---

## 8. Reproducible validation evidence

**Reviewed implementation (committed at `64b8d1d`):**
`src/mcp_history_security/data/histor/labeling_feasibility.py`,
`tests/unit/test_histor_labeling_feasibility.py` (4 → 22 tests),
`docs/research/histor_labeling_feasibility_specification.md`,
`notebooks/histor/histor_labeling_feasibility_independent_validation.py`
(independent validator; imports no project code), and this report.

**Commands** (repository root; `UV_CACHE_DIR` set to a writable temporary
directory because the default cache is not writable):

```
uv run --no-sync python -I pipelines/histor_labeling_feasibility.py \
  --eligibility-dir data/interim/histor/eligibility/r1-review-fixes-20261127 \
  --raw-dir data/raw/histor/2026-11-16 \
  --index data/interim/histor/indexed/definitions-step08-offset.sqlite \
  --output-dir data/interim/histor/labeling_feasibility/r6-20261203
# repeated with --output-dir .../r7-determinism-20261203
uv run --no-sync python -I notebooks/histor/histor_labeling_feasibility_independent_validation.py \
  --eligibility-dir data/interim/histor/eligibility/r1-review-fixes-20261127 \
  --raw-dir data/raw/histor/2026-11-16 --rescan-dir "$AUDIT_ROOT/out/06_rescan" \
  --output-dir data/interim/histor/labeling_feasibility/independent-validation-20261204
uv run pytest -q
HISTOR_GOLDEN=1 HISTOR_AUDIT_OUT=data/interim/histor/audit-reproduction uv run pytest -q
uv run ruff check . && uv run ruff format --check .
```

**Input hashes** (r6 manifest): changes `4a7b52b3…`, toolsets `a2314ff3…`,
scans `7bd7894c…`, classifications `d6181212…`, tool_eligibility `7e48d5bf…`,
scanner `86f9e4f7…` — identical to the accepted Phase 02 manifest and to r4.

**r6 output SHA-256 (identical in r7):**

| Output | SHA-256 |
| --- | --- |
| classifier_coverage.csv | 0fbd59563cd5ed4c9a388b7278ad412fd9da7ada4ff2740be339dcdc41a9ce81 |
| grouping_comparison.csv | e946118d744d9e9aff72e51014e0b00583c48f713127d44f05239e80187b2221 |
| hidden_character_analysis.csv | 255f8f3d62deaa0ecec875d6d5e2b084317ff0a3a1ab5765f9b9f3cc244b6306 |
| identity_concentration.csv | aa4531f10daa7546777d565a2fb99f2ad75dc1c08f58e24893ee7589948a3063 |
| review_workload_estimate.csv | 930ce6385a93a95186af7968a06cace4d4fe4dd0c7811ef87cc2b086be79f815 |
| screening_overlap.csv | 150db1991ffa56b8c94ac7541eb3e36785a6a16837d5a215f3cd4069a243473e |
| source_identity_distribution.csv | 2177687a131cf5369957ba2b1fd97f4d0ab0445580604fe5b7ae5c8c26668f4f |
| summary.json | ff4e7f4f80a478481aeda5bc949b97b65d057cfef21772e287adffd28cc81c9c |
| target_mapping_verification.parquet | 12cd4a14bfb82785cfbe76b3b94f5668a271f2ff1dc4f4325d2d1f484c0a8eaa |
| target_screening_evidence.parquet | febbfb0bf1d01465f741816c7a4a6c4cb55e9ea1fe707a76b26ab94e8aac02e7 |
| warden_target_analysis.csv | 591f3a2c053c74c318fe1c84eaa1489175cdd7ef4c532aa850a3f4553b647895 |

The r6 manifest records the historical pre-commit state: `git_revision
f171fe2` with the three modified files listed as uncommitted. Its module
SHA-256 (`2d8100df…`) matches the implementation subsequently committed at
`64b8d1d`, so r6 was produced by the committed code. The historical manifest
is preserved as written.

**Independent cross-checks** (validator vs module, full population):

| Check | Method | Result |
| --- | --- | --- |
| Population counts | Direct parquet read | All 9 accepted references reproduced |
| Target mapping | Raw changes scan, chain continuity, RFC 8785 digest recomputation, raw definition extraction | 10,418/10,418; 6,183/6,183 digests |
| WARDEN categories | Recomputed from the 48 raw rescan data shards; tier/signature sensitivity | Identical to module (findings and targets); 0 mismatches with Phase 02 fields |
| Classifier coverage | Raw `classifications.jsonl` | Identical (3 strict, 29 relaxed, 0 findings after) |
| Overlap | Independent state functions | 258 / 3 / 10,157 identical |
| Hidden characters | Independent detector restatement and path diff | 19 / 9 (3 added, 6 removed) / 10,390 identical |
| Concentration | Independent identity parsing | Identical shares (after fixing two module defects) |
| Grouping and Max-K | BFS on bipartite graph vs module union-find | Identical for all strategies and k = 2–20 |
| Workload | Independent set unions | Components (258, 3, 9) and Q261 identical; the validator did not compute Q267 or the 10,151 complement (verified by the independent review, see Task H) |
| Per-target agreement | 14 fields per target (mapping, 6 WARDEN counts, WARDEN state, classifier sides and state, hidden category/subtype/fields) | 0 mismatches across 10,418 targets |
| Determinism | r6 vs r7 | 11/11 outputs byte-identical |

Validator outputs (`data/interim/histor/labeling_feasibility/independent-validation-20261204/`):
`independent_results.json` SHA-256 `c97a1c5a09707820f1a957472cf7ff073c3fb6edebeb25eb94c21bab4706142d`;
`independent_target_results.parquet` SHA-256
`dcaeed308aa68841360b5180a88b927d138d2de3be1c415a75afc55605f37abb`. They store
identifiers, counts and code points only — no tool text. Runtime ≈17 minutes,
≈5.4 GB peak memory. The superseded first validator run
(`independent-validation-20261203`, with the digest-formatting fault) is kept;
its Task B–H results are identical to the corrected run.

**Tests (r6, before the §9 corrections):** default suite 129 passed, 6
skipped (opt-in only); opt-in real-data suite (`HISTOR_GOLDEN=1`) 135 passed,
0 skipped; Activity 03.01 tests 22 passed; Ruff lint and format pass. Results
after the corrections are in §9.

**Protected artifacts:** raw snapshot, Phase 02 eligibility outputs and
manifests, and runs r2–r5 were not modified (r4 hashes re-verified against
its manifest).

---

## 9. Targeted corrections after independent review (REV-001 to REV-005)

The [independent scientific review](../reviews/histor_labeling_feasibility_independent_review.md)
of `64b8d1d` (r6) found the numerical analysis correct (10,418 mappings,
156,270 per-target comparisons, 0 mismatches) and returned
REQUIRES_CORRECTIONS for five definition, description and provenance
findings. Its findings and verdict are unchanged; this section records the
implementer's corrections, which await narrow independent re-review. Base
revision: `ec02daa` plus working-tree changes, since committed as `e2822ef`; the committed module SHA-256 equals the r8/r9 manifest `code_sha256` (RR-003). The manifests are not rewritten.

| ID | Severity | Correction | Evidence |
| --- | --- | --- | --- |
| REV-001 | P2 | Primary WARDEN finding documented as *newly introduced only* (module docstring, `_warden_state`, specification, Task B/D, validator comment). Modified findings documented as a subset of persistent. New overlap scope `introduced_or_modified_sensitivity` (471 / 3 / 9,944) and Task B metrics 238 / 213 / 20 / 471; the primary queue is unchanged | `test_modified_only_warden_target_is_not_a_primary_finding`; r8: 0 modified-only targets in the primary finding state |
| REV-002 | P1 | Scenario `weak_negative_pool_no_detected_evidence` renamed `outside_candidate_queue` (same predicate, now `_outside_candidate_queue`); new output `outside_queue_residual_evidence.csv` and `summary.json` keys `outside_candidate_queue_residual_evidence` and `candidate_queue_reconciliation`; module asserts queue/complement disjointness and the WARDEN partition; all "clean / no detected evidence / weak-negative pool" statements corrected | `test_persistent_warden_finding_outside_queue_is_residual_evidence`; end-to-end reconciliation assertions; r8 residual table (Task H) |
| REV-003 | P3 | Q261 and Q267 both documented; validator scope stated accurately (Task H, §8 cross-check table, validator docstring) | Task H |
| REV-004 | P3 | Implementation committed at `64b8d1d`; r6 manifest's pre-commit `f171fe2` state preserved and explained; 48 rescan data shards (144 files); validator usage path corrected to `notebooks/histor/…` | §8 |
| REV-005 | P3 | French language described as plausible (metadata `unknown`), not as evidence of legitimacy; classifier-coverage explanation marked an untested hypothesis; concentration denominators stated | §1, Tasks C, E, F |

**Changed files.** `src/mcp_history_security/data/histor/labeling_feasibility.py`,
`tests/unit/test_histor_labeling_feasibility.py` (22 → 24 tests),
`notebooks/histor/histor_labeling_feasibility_independent_validation.py`
(docstring and comment only; no logic change, no rerun),
`docs/research/histor_labeling_feasibility_specification.md`, this report,
and `docs/research/research_progress.md` (evidence text only; status unchanged).

**Run.** Same command and inputs as §8 with `--output-dir
data/interim/histor/labeling_feasibility/r8-20261207`, repeated as
`r9-determinism-20261207` (≈51 s, ≈3.5 GB peak each). The r8 manifest
records `git_revision ec02daa`, the uncommitted working-tree files at run
time, module SHA-256 `c39fbd80…e05ec886` and input hashes identical to r6.

**r6 → r8 differences.** 6 of 11 r6 files (10 outputs + manifest) are byte-identical
(classifier coverage, grouping, hidden characters, identity concentration,
source identities, target mapping). Every other difference is additive or a
rename:

| Output | Difference from r6 |
| --- | --- |
| `target_screening_evidence.parquet` | New column `warden_introduced_or_modified_state`; all r6 columns identical |
| `screening_overlap.csv` | New column `warden_finding_definition`; new 9-row sensitivity scope; r6 rows otherwise identical |
| `warden_target_analysis.csv` | Four new metrics (introduced only 238, modified only 213, both 20, introduced or modified 471); r6 rows identical |
| `review_workload_estimate.csv` | Scenario renamed to `outside_candidate_queue`; every value identical |
| `summary.json` | Rename; new WARDEN metrics, reconciliation and residual keys; all r6 values identical |
| `outside_queue_residual_evidence.csv` | New |

**r8 output SHA-256 (identical in r9, 12/12):**

| Output | SHA-256 |
| --- | --- |
| classifier_coverage.csv | 0fbd59563cd5ed4c9a388b7278ad412fd9da7ada4ff2740be339dcdc41a9ce81 |
| grouping_comparison.csv | e946118d744d9e9aff72e51014e0b00583c48f713127d44f05239e80187b2221 |
| hidden_character_analysis.csv | 255f8f3d62deaa0ecec875d6d5e2b084317ff0a3a1ab5765f9b9f3cc244b6306 |
| identity_concentration.csv | aa4531f10daa7546777d565a2fb99f2ad75dc1c08f58e24893ee7589948a3063 |
| outside_queue_residual_evidence.csv | 44af65b60ed62434a8cf08818fd33498dec6d1bfe511f1ac27ebe2fdeb329c91 |
| review_workload_estimate.csv | 92d77ac7c3e347e30d2085fbe0a3aaade76df507e562b1970b75b007e15b7cfc |
| screening_overlap.csv | e0b66b5569d95a36df4196b14c95e4b3d3be02c9e06ac1f508096ee9af2a16b3 |
| source_identity_distribution.csv | 2177687a131cf5369957ba2b1fd97f4d0ab0445580604fe5b7ae5c8c26668f4f |
| summary.json | f2fe80bf9b7cef9518bb67c5066d6b9972c0af4a1f7156de19eb6701bdc075d8 |
| target_mapping_verification.parquet | 12cd4a14bfb82785cfbe76b3b94f5668a271f2ff1dc4f4325d2d1f484c0a8eaa |
| target_screening_evidence.parquet | ab6dd866368646bbc8a8ea90852f2524a5062ed130ec0c12f5f7d2d038082407 |
| warden_target_analysis.csv | a9e8f5c09d93ef6da9b950452ff807d09d92f5556ca5b45a7d8046ab637e1dcb |

**Verification against the review's reference values** (separate script
reading r6 and r8 outputs; not the module's helpers): 238 / 213 / 20 / 258 /
233 / 471; primary overlap 258 / 3 / 10,157; block 8 / 3 / 10,407;
sensitivity 471 / 3 / 9,944; residual 2,634 / 65 / 213 / 398 / 343 / 7,174 /
10,148 / 3 / 19; queue 267 + 10,151 + 0 = 10,418; outside-queue complement
recomputed from the evidence rows = 10,151; 2,634 outside-queue targets carry
persistent findings. All 45 checks passed. Script, log and protected-artifact
hash lists: `data/interim/histor/labeling_feasibility/r8-correction-verification-20261207/`.

**Tests after corrections:**

| Check | Result |
| --- | --- |
| Activity 03.01 (`pytest tests/unit/test_histor_labeling_feasibility.py`) | 24 passed (22 + 2 regression) |
| Default suite (`pytest -q -rs`) | 131 passed, 6 skipped (all "set HISTOR_GOLDEN=1") |
| Opt-in (`HISTOR_GOLDEN=1 HISTOR_AUDIT_OUT=data/interim/histor/audit-reproduction`) | 137 passed, 0 skipped |
| `ruff check .` / `ruff format --check .` | All checks passed / 122 files already formatted |

**Protected artifacts.** SHA-256 of all 109 files under
`labeling_feasibility/` (r1–r7, validator and review evidence) and the
accepted Phase 02 `r1-review-fixes-20261127/` were taken before the edits and
again after r8/r9: 109/109 identical. No scans, model calls, labels,
partitions or Activity 03.02 work were produced.
