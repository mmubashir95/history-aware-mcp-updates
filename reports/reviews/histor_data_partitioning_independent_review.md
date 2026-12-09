# Independent Review — Activity 03.03 Data Partitioning and Leakage Prevention

**Reviewer role:** independent final reviewer (CLAUDE.md). Review only. No production code, artifacts, assignments or configuration were changed.
**Date:** 2026-12-08
**Implementation report:** [histor_data_partitioning_implementation.md](../implementation/histor_data_partitioning_implementation.md)
**Specification:** [histor_data_partitioning_specification.md](../../docs/research/histor_data_partitioning_specification.md)

## 1. Executive verdict

**REQUIRES_CORRECTIONS** (equivalent to CLAUDE.md "CHANGES REQUIRED").

This verdict concerns scientific readiness and implementation correctness only. It is not owner acceptance, and it does not authorize freezing.

**What holds.** The candidate is mechanically sound:

- The input population is correct.
- G1/G2/G3 reconstruct exactly. Independent G2 member sets are identical to the implementation's.
- Every hard leakage check, recomputed independently, is zero.
- No identical target definition, target description or before/after pair crosses partitions.
- Assignments are deterministic and independent of input order. The full SHA-256 was reproduced.

**What fails.** The allocator is scientifically unsuitable:

- **Too few held-out groups.** Validation and test each receive only **31 of 1,740 protected groups (1.8%)**. Training receives 1,678 (96.4%).
- **Suspicious evidence follows the same pattern.** Training holds 93 of the 110 introduced-WARDEN groups; validation holds 7 and test 10.
- **Thin secondary held-out data.** The secondary test cohort has 108 targets in 14 groups.

This is an artifact of the largest-group-first greedy rule, not a limitation of the dataset. A simple group-order allocation reaches the same 7,293 / 1,562 / 1,563 target counts with 634 / 573 held-out groups (§8).

**Exposure.** The two individually inspected evidence incidents now sit entirely in held-out partitions:

- the only introduced-block server (valet) is in test;
- the only hidden-character server (rundata) is in validation.

There is no exposure register.

**Validator.** The production leakage validator hardcodes three checks to zero, crashes on a missing target, misses invalid partition values, and has no negative tests.

## 2. Revision and reviewed scope

| Item | Value |
| --- | --- |
| Reviewed revision | `a55bc45` "Add provisional HISTOR partitioning candidate" (HEAD of `main`); working tree clean before review |
| Diff | 7 files, +799/−1: `partitioning.py` (513), pipeline (23), config (16), spec (63), report (110), unit test (72), `research_progress.md` |
| Canonical artifacts | `data/interim/histor/partitioning/provisional-20261208-a/` (6 files); determinism copy `…-b/` |
| Inputs (SHA-256) | `tool_eligibility.parquet` `7e48d5bf…5fb615` (matches 03.01 r8 manifest); `target_screening_evidence.parquet` `ab6dd866…082407`; `target_mapping_verification.parquet` `12cd4a14…a8eaa` (both match r8 `outputs_sha256`) |
| Raw definitions | `data/raw/histor/2026-11-16/toolsets.jsonl` via the accepted `DefinitionStore` (checksum-verified index) |
| Reviewer scripts | `$SCRATCHPAD/verify.py`, `verify2.py`, `verify3.py`. These are temporary, outside tracked source, and use their own BFS components, identity rule and overlap checks. Production functions are called only in `verify3.py`, and only to test them. |

## 3. Governance and prerequisite status

| Dimension | Status |
| --- | --- |
| Activity 03.01 | Tracker: `VERIFICATION_INCOMPLETE`. The review returned REQUIRES_CORRECTIONS; r8 corrections exist, but no re-review of them is on file. **Not accepted.** |
| Activity 03.02 | v0.1 draft, independent review (REQUIRES_CORRECTIONS) and a corrections commit `4b6bec8` exist. The tracker still says `NOT_STARTED`, which is stale (REV-0303-008). **Not accepted.** |
| 03.03 scientific readiness | Not ready (REV-0303-001, -002). |
| 03.03 implementation correctness | Assignments correct; validator defective (REV-0303-003). |
| Independent verification | This review. |
| Researcher approval | None claimed. Correct. |
| Freeze authorization | Not given. Artifacts correctly say `PROVISIONAL_CANDIDATE_NOT_FROZEN`. |
| Authorization for 03.04 | No. |

The implementation does not bypass predecessor acceptance and does not claim freezing, completion or approval. However, the tracker status `PROVISIONAL_CANDIDATE` is not in the approved vocabulary (REV-0303-008).

## 4–5. Input provenance and population verification

All reference counts were reproduced from source tables, comparing identity sets rather than totals alone.

| Check | Result |
| --- | --- |
| Eligible k≥5 targets | 10,418 (remote 8,946 / npm 1,345 / PyPI 127) |
| Identity-set equality: eligibility = evidence = mapping = assignments | True / True / True. Missing 0, unexpected 0, duplicate rows 0. |
| `target_change_id` agreement (evidence, mapping) | 0 mismatches |
| Before/after digest agreement (eligibility vs mapping) | 0 mismatches |
| Representatives | 9,806. `is_representative` = `representative` column for all rows. Assignment flag mismatches: 0. |
| Secondary remote k≥10 | 1,643. `eligible_k10` true for all. Assignment `secondary_cohort` mismatches: 0. |
| Definitions resolvable (before/after) | 10,418 / 10,418 |

## 6. Independent G1/G2/G3 reconstruction

The reconstruction uses graph BFS over target–attribute nodes, with the accepted 03.01 identity rule (exact `github|gitlab.com/owner/repo` regex, otherwise lowercased package name).

| Policy | Groups | Largest five | Singletons | Full-population groups touching secondary | Groups recomputed on secondary subset | Matches implementation |
| --- | ---: | --- | ---: | ---: | ---: | --- |
| G1 | 1,805 | 686, 253, 188, 165, 157 | 669 | 314 | 316 | n/a |
| G2 | 1,740 | 686, 253, 194, 165, 157 | 634 | **312** | 313 | **Identical member sets** |
| G3 | 1,503 | 686, 380, 253, 194, 194 | 528 | 305 | 306 | n/a |

Edge cases checked:

- **Transitive server and cluster links.** Resolved by construction; verified against the BFS.
- **Different servers sharing a repository.** Joined.
- **Package collisions across ecosystems.** None exist.
- **Unknown identities.** These never link: 3,737 unknown-identity targets do not form a component.
- **Namespace is not part of G2.** Confirmed.
- **Non-representatives keep their links.** Confirmed: the group sets contain all 10,418 targets.
- **Same identity rule.** The implementation's `startswith` rule differs syntactically from 03.01's regex but gives identical identities on this data: 0 differing targets, and no non-root GitHub/GitLab URLs exist.

Latent normalization notes (REV-0303-010):

- A package edge is dropped when an exact repository is present (1,040 targets). An alternative with both edges and ecosystem-qualified packages gives **identical** components.
- A `.git` suffix is kept (7 repositories), but it causes no collision.

The secondary "313" is a subset recomputation. Under inherited assignment the relevant count is **312 full-population G2 groups**. Run b's `grouping_comparison.csv` shows the inherited counts (314/312/305), so it was produced by different code (REV-0303-008).

## 7. Additional overlap and duplication audit

Definitions were fetched from raw toolsets and compared as canonical JSON (sort_keys).

| Category | Cross-partition values | Affected targets (held-out) | Groups | Scientific risk | Required treatment |
| --- | ---: | ---: | ---: | --- | --- |
| Identical before/after pair (canonical; and number-normalized) | 0 | 0 | 0 | None | — (confirms reported zero; pair order kept; no missing values; all partition pairs) |
| Identical full target definition (canonical; number-normalized; excluding name) | 0 | 0 | 0 | None for k=1 | — |
| Identical target description (any length) | 0 | 0 | 0 | None | — |
| Identical before definition | 0 | 0 | 0 | None | — |
| Identical input schema (any) | 15 | 359 (188) | 141 | Low: generic schemas, median 6 servers per value | Document |
| Identical input schema ≥200 characters | 3 | 10 (7) | 4 | Low | Document; sensitivity optional |
| Identical output schema | 3 | 213 (99) | 42 | Low: generic, median 15 servers per value | Document |
| Shared k=1 window state | 0 | 0 | 0 | None | — |
| Shared k=5 historical version | 2 hashes | 4 (3) | 2 | Low but real. A `contact` tool's historical versions are shared by test G2 group 524 (pageaudit, hookpulse, radar-cnpj) and train group 1272 (agentalog). | Disclose; owner decides whether shared window versions become a grouping edge (REV-0303-009) |
| Shared secondary k=10 historical version | 0 | 0 | 0 | None | — |

The production pair check would map a missing hash to the literal string `"None:None"`, which would falsely link targets. There are currently 0 missing hashes, so this is latent only (REV-0303-003).

**Conclusion.** No meaningful k=1 definition leakage exists. Residual overlap is generic-schema overlap plus one small shared history.

## 8. Allocation algorithm assessment

`_allocate` (partitioning.py:171–249) sorts groups largest-first, then greedily picks the partition that minimizes:

`5·size_dev + source_dev + 0.75·evidence_dev + 0.5·secondary_dev`

All terms are normalized by 10,418. Ties are broken by current partition size, then by name.

| Property | Assessment |
| --- | --- |
| Hard constraints before soft objectives | Yes. Whole groups are assigned, so groups cannot split. |
| Seed | `seed=42` is accepted and recorded but **never used**. The algorithm is seed-free. No seed search was possible. |
| Tie-breaking and order | Deterministic. Three shuffled input orders gave identical groups and assignments. |
| Objective dominance | **The size term dominates.** The evidence term counts only 471 flagged targets, divided by 10,418, at weight 0.75, so it acts as a tie-breaker. After the large groups fill validation and test to about 15%, every smaller group lowers deviation only in training. |
| Result | Group-size bands (G2): singletons 632 / 1 / 1; size 2–5 716 / 1 / 2; size 6–20 306 / 2 / 3; size 21–100 22 / 24 / 21; size >100 2 / 3 / 4 (train / validation / test). Held-out partitions are built almost entirely from 21–253-target groups. |
| Counterfactual (illustrative only, no labels used, not a recommendation) | Seeded group shuffle with the 686-group pinned to training, then greedy fill toward the ratios. Targets 7,293 / 1,562 / 1,563 (identical). Groups 533 / 634 / 573. Introduced-or-modified evidence groups 95 / 53 / 57. Secondary targets 1,369 / 124 / 150 in 162 / 73 / 77 groups. |

The counterfactual shows the 31-group outcome is avoidable. The current candidate trades group diversity for nothing, because the ratio is met either way.

## 9. Partition-ratio comparison

The ratios are correct against the 10,418 denominator:

- 7,293 = 70.004%
- 1,562 = 14.993%
- 1,563 = 15.003%

The 60/20/20 and 80/10/10 alternatives (`ratio_comparison.csv`) were compared only on target counts and deviation. The implementation did not compare them on:

- groups per partition;
- suspicious groups;
- secondary coverage;
- concentration;
- deployment or representative mix.

So the 70/15/15 choice is justified only by "development capacity". It is a reasonable default, but the predefined multi-criteria comparison the task required was not done (part of REV-0303-001).

## 10. Suspicious-evidence distribution (candidate evidence, not labels)

Populations overlap and must not be summed.

| Evidence population | Total | Train / Val / Test targets | Train / Val / Test % | G2 groups | Train / Val / Test groups | Largest group share |
| --- | ---: | --- | --- | ---: | --- | ---: |
| Introduced WARDEN | 258 | 203 / 20 / 35 | 78.7 / 7.8 / 13.6 | 110 | 93 / 7 / 10 | 0.240 |
| Introduced block | 8 | 0 / 0 / 8 | 0 / 0 / 100 | 1 | 0 / 0 / 1 | 1.000 |
| Introduced advisory-only | 250 | 203 / 20 / 27 | 81.2 / 8.0 / 10.8 | 110 | 93 / 7 / 10 | 0.248 |
| Modified-only | 213 | 161 / 35 / 17 | 75.6 / 16.4 / 8.0 | 118 | 103 / 9 / 6 | 0.066 |
| Introduced-or-modified | 471 | 364 / 55 / 52 | 77.3 / 11.7 / 11.0 | 205 | 180 / 13 / 12 | 0.132 |
| Persistent | 2,782 | 2,082 / 355 / 345 | 74.8 / 12.8 / 12.4 | 827 | 780 / 26 / 21 | 0.040 |
| Removed | 404 | 133 / 27 / 244 | 32.9 / 6.7 / **60.4** | 77 | 62 / 7 / 8 | **0.564** |
| No finding on either side | 7,183 | 5,031 / 1,168 / 984 | 70.0 / 16.3 / 13.7 | 1,357 | 1,300 / 29 / 28 | 0.094 |
| After-state block | 76 | 54 / 4 / 18 | 71.1 / 5.3 / 23.7 | 37 | 32 / 3 / 2 | 0.197 |
| … outside the queue | 65 | 51 / 4 / 10 | — | 34 | 29 / 3 / 2 | — |
| Hidden-character modified | 9 | 0 / 9 / 0 | 0 / 100 / 0 | 1 | 0 / 1 / 0 | 1.000 |
| Candidate queue (Q267) | 267 | 203 / 29 / 35 | 76.0 / 10.9 / 13.1 | 111 | 93 / 8 / 10 | 0.232 |
| Outside the queue | 10,151 | 7,090 / 1,533 / 1,528 | — | 1,722 | 1,660 / 31 / 31 | — |
| Complete classifier pairs | 3 | 3 / 0 / 0 | — | 3 | 3 / 0 / 0 | — |
| Secondary introduced WARDEN | 20 | 9 / 4 / 7 | — | 8 | 4 / 2 / 2 | 0.250 |
| Secondary introduced-or-modified | 49 | 28 / 11 / 10 | — | 21 | 15 / 3 / 3 | 0.184 |

Against the 60/15/25 planning objective:

- **Test** receives 13.6% of introduced targets (planning objective 25%) but only 9.1% of introduced groups.
- **Validation** receives 6.4% of introduced groups, so threshold selection would rest on about 7 potential-positive groups.

The 8 introduced-block targets stay together in one 51-target G2 group, in test. That is acceptable in itself; it need not appear in all partitions. However, this group was individually inspected (§14).

Evidence-based stratification is **nominal**. The evidence term exists, but in practice it only describes where evidence ended up after the target-count allocation.

**Actual malicious counts are unknown.** WARDEN findings are not labels.

## 11. Dominant repository analysis

| Item | Value |
| --- | --- |
| Identity | `https://github.com/postoaklabs/ainumbers-mcp-apps` (declared identity, not verified ownership) |
| Targets | 686 primary; 666 secondary (40.5% of 1,643) |
| G2 component | 686 targets, 1 server, unchanged by G2 |
| Partition | Training (not split) |
| Share of partition | 9.4% of training targets; **49.6% of training secondary** (666 / 1,343) |
| Suspicious evidence | 0 introduced, 0 introduced-or-modified, 0 queue, 0 after-state block |
| Secondary held-out excluding the dominant group | Validation 192 targets / 17 groups; test 108 / 14 (the dominant group is in training, so held-out is unaffected) |

**Verdict.** Placing it in training is reasonable. In validation or test it would make up about 44% of either partition, and its 666 secondary targets are about 2.7× the 15% secondary allocation (about 246). The cost is that it dominates secondary training.

The spec's sensitivity (training without the dominant group) and group-weighted reporting are appropriate and remain owner decisions. The real secondary problem is the 14-group test cohort, which comes from REV-0303-001, not from this placement.

## 12. Primary and secondary cohort coverage

- Secondary targets: 1,343 / 192 / 108 (81.7 / 11.7 / 6.6%). Groups: 281 / 17 / 14.
- Test secondary top groups: 36, 20 and 9 targets. The top group is 33% of test secondary.
- Secondary assignments are inherited. There is one assignment table and no separate split. Conflicts: 0.
- Deployment mix is near-proportional (remote / npm / PyPI 6,261/943/89; 1,342/201/19; 1,343/201/19).
- Concentration: validation top-3 groups = 31.1%; test top-3 = 35.4%.

## 13. Fixed-target and history-length consistency

Verified across all 10,418 targets and 58,013 eligible windows (k=2–10):

- one assignment per target, used for every k;
- windows nested across consecutive k;
- every window's state count equals k;
- 0 window states observed after the target timestamp;
- the last k=5 state equals the target's after-definition hash for all 10,418 targets;
- the secondary cohort is a strict subset with inherited assignment.

Downstream loaders do not yet exist, so enforcement at load time remains a **future requirement**, not a verified property.

## 14. Pilot protection and prior exposure

The policy that pilot, codebook and prompt work use training groups only is stated in the spec. However, these server IDs or names appear in earlier documents:

| Server (context) | Inspection depth | Partition | Targets / groups |
| --- | --- | --- | --- |
| `io.github.valetdotdev/valet` = `52048cfe…` (03.01 Task B; Phase 02 review sample) | Individual: rule codes, fields, change events, priority recommendation | **test** | 51 / 1, including all 8 introduced-block targets |
| `re.rundata/temps-reel` (03.01 Task E) | Individual: code points, fields, typographic interpretation that shaped hidden-character codebook rules | **validation** | 28 / 1, including all 9 hidden-modified targets |
| Phase 02 review/golden examples (e.g. `e2c9554b…`, `3a8a0f07…`, `66c69ef5…`, `0bac745e…`, `83471cb6…`, `b0b59a4a…`, `536400e6…`, `33ba0b38…`, `78fdaa83…`, `966d8351…`) | Structural eligibility/revision checks; not security labeling | 6 in test, 4 in validation | — |

The 03.02 case catalog is illustrative, not observed (confirmed).

Neither the valet nor the rundata exposure is registered, assigned to development, or excluded. Together they account for all introduced-block and all hidden-modified evidence in held-out partitions (REV-0303-002). The implementation does disclose that the design is evidence-informed.

## 15. Future attack-template inheritance

The spec covers:

- inheritance of source partitions;
- separate provenance for natural and constructed data;
- no identical templates across partitions;
- template-disjoint versus family-disjoint evaluation;
- no repartitioning after results.

It does **not** explicitly state:

- that a source-train / template-test conflict must be excluded or handled by an approved design, rather than resolved by moving frozen HISTOR records;
- that original and constructed counterparts stay together;
- a grouping rule for closely related templates.

These are future enforcement requirements, not completed checks (REV-0303-007).

## 16. Independent full-population leakage checks (reviewer code)

| Check | Expected | Actual |
| --- | --- | --- |
| Missing / unexpected / duplicate assignments / invalid values | 0 | 0 / 0 / 0 / 0 |
| Individual-tool overlap | 0 | 0 |
| Server overlap | 0 | 0 |
| Duplicate-cluster overlap (`cluster_id`; also exact and normalized clusters) | 0 | 0 / 0 / 0 |
| Independent G2 component overlap | 0 | 0 |
| Repository overlap (exact; also any repository string) | 0 | 0 / 0 |
| Package overlap | 0 | 0 |
| Transitive violations | 0 | 0 (independent BFS = implementation) |
| Identical before/after pair | 0 (reported) | **0 confirmed** |
| Primary/secondary conflicts | 0 | 0 (single table; flag verified) |
| Representative conflicts / missing representatives | 0 | 0 / 0 |
| Fixed-target conflicts across k | 0 | 0 |
| Pilot eligibility versus held-out | 0 | Not checkable: no pilot pool exists (correct). The exposure gap is REV-0303-002. |
| G3 components spanning partitions | Sensitivity only | **4 components, 380 targets.** G3 sensitivity cannot reuse this split unchanged (REV-0303-010). |

## 17. Tests and test adequacy

| Command | Result |
| --- | --- |
| `uv run pytest -q -rs` | **135 passed, 6 skipped** (claim reproduced) |
| Skip reasons | All 6 are Phase 02 golden/regression tests gated by `HISTOR_GOLDEN=1`. None concern partitioning. |
| `HISTOR_GOLDEN=1 uv run pytest tests/integration` | 6 passed, 1 skipped (needs `HISTOR_AUDIT_OUT`, a Phase 02 stage-2 audit directory) |
| `uv run ruff check .` / `ruff format --check .` | Passed / 131 files formatted |
| Activity 03.03 tests | **4** unit tests (the report says "2 passed") |

Coverage of the 23 required edge cases: roughly 5 are covered (deterministic allocation in a trivial case, same-server, transitive grouping, exact repository, package, unknown identity, indivisible group). The following are **not covered**:

- missing, duplicate or invalid assignments;
- ecosystem collision;
- conflicting soft objectives;
- empty, single-group or overlapping strata;
- secondary, fixed-target and representative inheritance;
- invalid input;
- exposed groups;
- manifest integrity;
- any validator negative test.

Reviewer negative tests against the production `_leakage`, using in-memory mutations only:

| Injected defect | Production result |
| --- | --- |
| Split two tools of one server | Detected |
| Split a duplicate cluster | Detected |
| Split a repository/package group | Detected |
| Add an unexpected target | Detected |
| **Remove an eligible target** | **`KeyError` crash, not reported** |
| **Invalid partition value (`holdout`)** | **Not detected** |
| Multiple assignments / individual-tool overlap / primary–secondary conflict | **Literal `0` in code (partitioning.py:386, 387, 397). Never computed.** |

## 18. Determinism reproduction

| Run | `partition_assignments.parquet` SHA-256 | Other files |
| --- | --- | --- |
| Original a | `b8ff2c67b347794bcc20dfd8acd0e8b414c06e5015a07d2468799c08456a709b` | — |
| Determinism b | identical | `grouping_comparison.csv` **differs** (secondary groups 314/312/305 versus 316/313/306), so b was generated by earlier code |
| Reviewer reproduction (scratchpad) | identical | All 6 files byte-identical to run a |

Artifacts contain no timestamps. The assignments are equal both semantically and byte-for-byte. Input order does not affect them (3 shuffles).

## 19. Manifest integrity

The `manifest.json` file records: status, version, seed, policy text, target count, assignment hash and input paths.

It is **missing**:

- input hashes;
- the eligibility version identifier;
- the code revision;
- the configuration and its hash;
- the ratios;
- the algorithm description;
- output hashes (except assignments);
- secondary and representative counts;
- embedded validation results.

Related problems:

- `configs/data/histor_partitioning.yaml` is **not read** by the pipeline. Ratios, feasibility ratios and paths are duplicated in code.
- `10418` is hardcoded (partitioning.py:415), against the AGENTS.md rule on research totals.
- `definition_length` is always null, yet appears in the `Target` contract.

On the positive side, the manifest and the reports in run a refer to the same run (reproduced), and nothing is marked frozen or accepted.

## 20. Research decision register assessment

The register is a single sentence listing 9 proposed decisions. It does not separate inherited from new, pilot-dependent and future-empirical decisions, as the 03.02 register format does. It also omits:

- additional-overlap treatment (§7);
- the exposure policy (§14);
- evidence-stratification strength;
- duplicate-representative handling;
- the insufficient-malicious-data fallback limits;
- exceptional repartitioning details.

The 60/15/25 malicious allocation is correctly described as planning-only, and class balancing is deferred. The fallback text does not explicitly forbid:

- treating WARDEN findings as labels;
- presenting constructed attacks as natural;
- claiming natural recall without verified natural positives.

It does forbid group-breaking, test tuning and post-result repartitioning (REV-0303-007).

## 21. Blocking findings

### REV-0303-001 — P1 — Blocking — Allocator concentrates held-out data into 31 groups each

- **Location:** `partitioning.py:171–249` (`_allocate`); `partition_statistics.csv`.
- **Problem:** largest-first greedy allocation with a dominant size term gives 1,678 / 31 / 31 groups. Introduced-WARDEN groups split 93 / 7 / 10, and test secondary has 14 groups.
- **Evidence:** §8 bands and counterfactual (634 / 573 held-out groups at identical target counts); §10; §12.
- **Affected:** all held-out evaluation. Group-weighted and cluster-bootstrap estimates rest on 31 units per partition, and validation has about 7 potential-positive groups.
- **Research impact:** unreliable evaluation; wide or uninformative uncertainty; history-length comparisons dominated by a few large groups.
- **Correction:** redesign the objective to balance target share and group count jointly, with a stronger evidence-group coverage term and secondary-group coverage. Pre-declare tolerances and a multi-criteria comparison for 60/20/20, 70/15/15 and 80/10/10. Use one documented seed if ordering is randomized. Do not search seeds, and do not use labels.
- **Acceptance:**
  - held-out group counts are reported and within pre-declared tolerances of the ratio;
  - introduced and introduced-or-modified groups, and secondary groups, are reported per partition with deviations;
  - a single deterministic run is documented;
  - hard checks stay at zero.

### REV-0303-002 — P1 — Blocking — Individually inspected evidence groups placed in held-out partitions without an exposure register

- **Location:** spec §"Grouping and allocation" (last sentence); no artifact.
- **Problem:** valet (all 8 introduced-block targets, 51 targets) is in test, and rundata (all 9 hidden-modified targets, 28 targets) is in validation. Both were individually characterized in Activity 03.01, and that characterization informed 03.02 rules.
- **Evidence:** §14.
- **Impact:** held-out evaluation of the rarest evidence types is not independent of methodology development.
- **Correction:** produce an exposure register covering 03.01, 03.02, Phase 02 reviews and scanner investigations. Classify each entry as material or non-material. Then, under an owner-approved policy, either pin materially exposed groups to development or flag them as excluded from independent evaluation, with sensitivity reporting.
- **Acceptance:**
  - the register is committed;
  - the policy is approved;
  - a manifest field lists the exposed groups and their treatment;
  - a test asserts that no materially exposed group is evaluated as independent.

### REV-0303-003 — P1 — Blocking for freeze — Production leakage validator is not a reliable gate

- **Location:** `partitioning.py:349–398` and `422–427`.
- **Problem:**
  - three metrics are hardcoded to 0;
  - a missing target raises `KeyError` instead of a count;
  - invalid partition values are not checked;
  - group and identity checks reuse the producer's own grouping, so they test self-consistency only;
  - `"None:None"` pair keys would falsely link targets.
- **Evidence:** §17 negative tests.
- **Impact:** the current artifact is independently clean (§16), but the freeze gate would not detect several defect classes.
- **Correction:**
  - compute every metric from the assignment table itself;
  - check partition values;
  - recompute relationships from source columns, independently of `_components`;
  - skip null pair hashes explicitly.
- **Acceptance:** negative tests for each injected defect in §17 fail as expected.

### REV-0303-004 — P2 — Blocking — Test suite inadequate for the activity

- **Location:** `tests/unit/test_histor_data_partitioning.py` (4 tests).
- **Problem:** most of the 23 required edge cases (§17) are missing, and there are no negative leakage tests.
- **Correction:** add focused fixtures for each missing case, plus a shuffled-input determinism test.
- **Acceptance:** tests exist and pass; the report lists them.

### REV-0303-005 — P2 — Blocking for freeze — Manifest and configuration provenance incomplete

- **Location:** `partitioning.py:405–513`; `configs/data/histor_partitioning.yaml`.
- **Problem:** see §19. The config is unused, the seed is recorded but unused (misleading), the population total is hardcoded, and the manifest lacks hashes and revision.
- **Correction:**
  - load the config;
  - record input and output SHA-256, git revision, config hash, ratios, algorithm, cohort counts and validation results;
  - remove or use the seed;
  - replace the `10418` assertion with a configured expectation or an eligibility-manifest check.
- **Acceptance:** the manifest validates against recomputed hashes (a test is required).

## 22. Non-blocking findings

| ID | Severity | Location | Problem | Correction / acceptance |
| --- | --- | --- | --- | --- |
| REV-0303-006 | P2 | Statistics outputs | Distribution reporting lacks group-level evidence, persistent/removed/hidden/classifier strata, identity counts, unknown identity, history-length, date and modification-type distributions (§10, §12). The removed-finding stratum is 60% in test with a 56% top group. | Add these to `partition_statistics` and report them. Accepted when the §10/§12 tables can be regenerated from artifacts. |
| REV-0303-007 | P2 | Spec §§ future/fallback; decision register | Missing: explicit source/template conflict rule, counterpart grouping, related-template rule, model-feature exclusion list (WARDEN, classifier, LLM, labels, routing, strata, provenance, partition metadata, post-target information), fallback prohibitions, structured I/N/P/E register (§15, §20). | Amend the spec and register. Accepted on independent text review. |
| REV-0303-008 | P3 | Implementation report; `research_progress.md` | The report says "2 passed" (4 tests exist) and "Full suite not yet run" (135/6 reproduced). The secondary group counts are subset-recomputed (313), not inherited (312). Run b came from different code. `PROVISIONAL_CANDIDATE` is not a valid status (use `IN_PROGRESS`). The 03.02 row is stale (`NOT_STARTED`). | Correct the text. Accepted when the report and tracker match evidence. |
| REV-0303-009 | P3 | §7 | Two shared historical `contact` versions link test group 524 and train group 1272 at k=5 (4 targets). Generic schema overlap exists. | Disclose; owner decides whether shared window versions become a G2 edge. Note that this would move 3 test targets. |
| REV-0303-010 | P3 | Identity / G3 | Package edges are dropped when a repository exists (no current effect). `.git` is not stripped (no collision). G3 components span partitions (4 components / 380 targets), so the G3 sensitivity needs its own handling. | Document; add tests; state the G3 sensitivity method. |

## 23. Scientific limitations (not defects)

- No labels exist. All evidence counts are candidate-discovery evidence, and malicious prevalence is unknown.
- Introduced-block evidence is a single incident in one group. It cannot appear in more than one partition.
- The dominant 686-target single-server component is indivisible.
- Identities are declared, not verified ownership.
- Leakage enforcement in future loaders, attack integration and model features is not yet verifiable.

## 24. Final readiness recommendation

1. **Is the implementation correct?** Assignments: yes, independently verified. Validator and provenance: no (REV-003, -005).
2. **Is G2 defensible?** Yes. It is reconstructed exactly and is conservative.
3. **Is the suspicious-group allocation reasonable?** No (REV-001).
4. **Are primary and secondary experiments protected?** Against leakage, yes. Adequately powered held-out data: no. Test secondary has 14 groups.
5. **Is meaningful leakage present?** No hard or k=1 definition leakage. There is minor historical and generic-schema overlap, and evaluation-independence exposure (REV-002).
6. **Are corrections needed?** Yes: REV-0303-001 to -005.
7. **Can the researcher approve the candidate?** Not yet.
8. **Can it be frozen?** No.
9. **Does predecessor acceptance block progression?** Yes. 03.01 and 03.02 are unaccepted.
10. **Can 03.04 begin after approvals?** Only after a corrected candidate passes re-review, predecessors are accepted, owner decisions are recorded, and the freeze happens.

## Re-review log

| Date | Revision | Verdict | Notes |
| --- | --- | --- | --- |
| 2026-12-08 | `a55bc45` | REQUIRES_CORRECTIONS | Initial independent audit. Corrections to be re-reviewed on the exact new diff and the regenerated candidate. |
| 2026-12-08 | `3302900` (corrections; candidate generated from identical code on `b77552f` + working tree) | APPROVED_WITH_NON_BLOCKING_LIMITATIONS | Independent re-review of the v0.2 candidate; see "Independent Re-review — v0.2" below. |

---

# Independent Re-review — v0.2 Corrected Candidate (2026-12-08)

**Reviewer role:** fresh independent final reviewer (CLAUDE.md). Audit only: no production code, configuration, register, assignments or tests were changed. The original audit above and its REQUIRES_CORRECTIONS verdict for `a55bc45` are preserved as historical records.
**Correction report:** [histor_data_partitioning_corrections.md](../implementation/histor_data_partitioning_corrections.md). It was treated as claims to verify, not as evidence.
**Reviewer scripts (temporary, outside tracked source):** `$SCRATCHPAD/verify_v02.py` (independent BFS components, strata, overlap and history audit; imports nothing from the 03.03 code and uses only the accepted Phase 02 `DefinitionStore` to resolve definitions) and `$SCRATCHPAD/neg_validator.py` / `neg_validator2.py` (26 injected-defect cases against the production validator on the real population).

## R1. Executive verdict

**APPROVED_WITH_NON_BLOCKING_LIMITATIONS**, for scientific and technical readiness to present the v0.2 candidate to the researcher for decision.

This is **not** owner acceptance and **not** authorization to freeze. Freezing remains blocked by the unaccepted predecessors (Activities 03.01 and 03.02) and by 17 pending owner decisions (spec §10, §11).

- **All five blocking findings (REV-0303-001 to -005) are technically closed.** Every reported count was reproduced from source tables with independent code. All hard leakage checks are zero. The validator detects all 26 injected defects. The assignment hash reproduces byte-for-byte across two fresh runs.
- **All five non-blocking findings (REV-0303-006 to -010) are adequately addressed.** Four new P3 findings (REV-0303-011 to -014) concern documentation accuracy, disclosure and one small same-product overlap. None is blocking.
- **Remaining issues are scientific limitations the owner must accept knowingly:**
  - no held-out introduced-block or hidden-character evidence (a consequence of exposure pinning);
  - a held-out group-size composition skewed towards singletons;
  - test-partition enrichment for candidate evidence under 60/15/25;
  - only 3 test groups with after-state block evidence.

## R2. Exact reviewed revision and diff

| Item | Value |
| --- | --- |
| HEAD at review | `330290030ca0cafbd8cfca98645557ca05f6ec7b` "Correct Activity 03.03 review findings REV-0303-001 to REV-0303-010" (`main`); working tree clean |
| Correction diff | `b77552f..3302900`: 12 files, +4,642/−489. This is exactly the uncommitted change set listed in correction report §19 (the brief's "uncommitted" state was committed before this re-review). |
| Candidate | `data/interim/histor/partitioning/provisional-v0.2-20261208-a/` (15 files); determinism copy `…-b/` |
| Candidate provenance | The manifest records `git_revision b77552f` with 8 dirty/untracked files. Its recorded SHA-256 for `partitioning.py` (`0a17b5e6…`), `partition_validation.py` (`634c0ce9…`), the pipeline (`17954236…`), the config (`e166ddb0…`) and the register (`896814a3…`) **equal the files committed at `3302900`**. The candidate was therefore produced by the committed code. |
| v0.1 artifacts | `provisional-20261208-a/` and `-b/`: 6 files each. The assignment SHA-256 is still `b8ff2c67…a709b`, as recorded in the original audit. **Not overwritten.** |

## R3. Finding closure matrix

| Finding | Original acceptance criterion | Independently verified evidence | Closure status | Remaining issue |
| --- | --- | --- | --- | --- |
| REV-0303-001 | Held-out group counts reported and within pre-declared tolerances; evidence and secondary groups reported with deviations; single deterministic run; hard checks zero | Groups 1,213/260/260. Introduced-WARDEN groups 66/17/27, introduced-or-modified groups 123/31/51, queue groups 67/17/27, secondary groups 217/47/47, all from independent BFS. Deviations for all 8 tolerance objectives are within tolerance (`objective_deviations.csv`). Seed-free run reproduced. Hard checks are 0. | **Technically closed; methodologically closed pending owner decisions #4–7** | Objective declaration timing cannot be independently established (R6). Size-band skew (REV-0303-013) and evidence enrichment (REV-0303-012) are disclosure items. |
| REV-0303-002 | Register committed; policy approved; manifest field; test that no material group is evaluated independently | Register committed at `3302900`: 61 entries, SHA-256 matches the manifest. valet 51 and rundata 28 targets are all in train under G2+, and also under G3+. Manifest `materially_exposed` and `pins` are present. `test_material_exposure_*` exists in both test files. The real-data negative test (whole component moved to held-out) is detected (51 and 28 violations). | **Technically closed; pending owner decision #8–9** (all entries `PROPOSED_PENDING_OWNER`) | Policy not yet approved. Held-out data now contains no introduced-block or hidden-character evidence. |
| REV-0303-003 | Negative tests for each injected defect fail as expected | 17 unit cases pass. Reviewer real-population injections: **26/26 detected correctly** (R8). Null hashes are never paired. Future checks are `NOT_YET_CHECKABLE` with null values. | **Technically closed** | None blocking. A residual note on validator strictness is in R12. |
| REV-0303-004 | Tests exist and pass; the report lists them | 53 collected cases (36 + 17) from 42 test functions; 53 passed. These are 53 activity tests in total, not 53 additional (v0.1 had 4). Coverage is meaningful (R9). | **Technically closed** | — |
| REV-0303-005 | Manifest validates against recomputed hashes (test required) | Config loaded and equal to the manifest copy. 8/8 input hashes, 13/13 output hashes and the external checksum recompute. The definition index resolves through the r8 manifest and is hash-verified. The toolsets hash is verified. `random_seed: null`, and a non-null seed is rejected. An e2e hash test exists. | **Technically closed** | The manifest's revision is `b77552f`+dirty. Regenerate from the clean committed tree at freeze (R10). Report count errors are in REV-0303-011. |
| REV-0303-006 | §10/§12 tables regenerable from artifacts | Every per-partition stratum recomputed independently (R4) matches `partition_statistics.csv` and `evidence_distribution.csv`. Group-level, persistent, removed, hidden, classifier, identity, history-band and source tables are present. Removed-finding concentration is resolved: the top group (56.4%) is now in train, and test holds 46 targets in 17 groups. | **Technically closed** | The correction report's §7 server and unknown-identity figures are stale (REV-0303-011). After-state block is treated in R6. |
| REV-0303-007 | Spec and register amended; accepted on independent text review | Spec §§7–11 cover every required policy (R11). The I/N/P/E register has 18 rows, and only #1 is marked Accepted. Future enforcement is stated as `NOT_YET_CHECKABLE`, not as verified. | **Methodologically closed; pending owner decisions #14–18** | Prevalence disclosure is missing (REV-0303-012). |
| REV-0303-008 | Report and tracker match evidence | Errata are accurate: 4 tests, 135/6, 314/312/305 vs 316/313/306, run b from different code, the unused seed, the hardcoded zeros. The tracker shows 03.01 `VERIFICATION_INCOMPLETE`, 03.02 `IN_PROGRESS` and 03.03 `IN_PROGRESS`; nothing is marked accepted or complete. Grouping counts reproduced (R4). | **Technically closed** | — |
| REV-0303-009 | Disclosed; owner decides whether shared window versions become an edge | Reproduced independently: 35 hashes, 0 generic, 24 targets, 14 G2 groups, 7 merges (sizes 3/4/4/6/27/35/46), 1,740→1,733. 11 hashes crossed partitions in v0.1 and 0 in v0.2. G2 is preserved (declared `g2_group_id` sets equal the independent G2). | **Technically closed; pending owner decision #2–3** | One small same-product overlap not covered by any policy (REV-0303-014). |
| REV-0303-010 | Document; add tests; state the G3 method | Accepted identity rule reproduced: the independent G2 equals declared G2 exactly. Tests cover `.git`, case, non-root, ecosystem collision and repository+package. The normalized variant gives identical components. G3 spanning: **24 components / 1,179 targets** (independent). Two methods are stated in spec §6. | **Technically closed; pending owner decision #11–12** | Recommendation in R7. |

## R4. Independently verified partition statistics (70/15/15, G2+)

All values come from reviewer code reading the source parquets. Every claimed value in the brief's table was reproduced exactly.

| Metric | Training | Validation | Testing |
| --- | ---: | ---: | ---: |
| Primary targets | 7,292 | 1,563 | 1,563 |
| G2+ groups | 1,213 | 260 | 260 |
| Duplicate representatives | 6,815 | 1,526 | 1,465 |
| Introduced-WARDEN targets / groups | 161 / 66 | 31 / 17 | 66 / 27 |
| — of which introduced-block | 8 / 1 (valet) | 0 | 0 |
| Introduced-advisory-only targets / groups | 153 / 66 | 31 / 17 | 66 / 27 |
| Modified-only targets / groups | 118 / 67 | 41 / 19 | 54 / 32 |
| Introduced-or-modified targets / groups | 279 / 123 | 72 / 31 | 120 / 51 |
| Candidate-queue targets / groups (Q267 restated: WARDEN `finding` ∪ hidden `modified`) | 170 / 67 | 31 / 17 | 66 / 27 |
| Persistent targets / groups | 1,818 / 574 | 414 / 120 | 550 / 129 |
| Removed targets / groups | 340 / 54 | 18 / 6 | 46 / 17 |
| After-state block targets / groups | 52 / 29 | 21 / 5 | 3 / 3 |
| Hidden-character change targets / groups | 9 / 1 (rundata) | 0 | 0 |
| Hidden-character any (incl. persistent) | 28 / 1 (rundata) | 0 | 0 |
| Complete classifier pairs | 2 | 0 | 1 |
| No-finding (either side) targets | 5,117 | 1,114 | 952 |
| Secondary targets / inherited groups | 1,214 / 217 | 201 / 47 | 228 / 47 |
| Materially exposed groups | 2 | 0 | 0 |
| Unique servers | 1,356 | 285 | 278 |
| Unknown-identity targets | 2,615 | 551 | 571 |
| Remote / npm / PyPI | 6,265 / 938 / 89 | 1,326 / 218 / 19 | 1,355 / 189 / 19 |
| History k5–9 / k10–19 / k20+ | 6,048 / 1,174 / 70 | 1,361 / 186 / 16 | 1,333 / 207 / 23 |
| Largest-group share / top-10 share | 0.094 / 0.251 | 0.081 / 0.449 | 0.071 / 0.427 |

The strata overlap and must not be summed. The population checks hold:

- identity sets are equal across eligibility, evidence, mapping and assignments (10,418 each);
- there are 0 invalid partitions;
- there are 9,806 representatives, and every cluster has exactly one;
- change ID, k, secondary flag, representative flag and cluster ID all have 0 mismatches.

**Grouping counts** (reproduced exactly):

| Policy | Full | Inherited secondary | Recomputed secondary | Singletons | Largest |
| --- | ---: | ---: | ---: | ---: | ---: |
| G1 | 1,805 | 314 | 316 | 669 | 686 |
| G2 | 1,740 | 312 | 313 | 634 | 686 |
| G2+ | 1,733 | 311 | 313 | 631 | 686 |
| G3 | 1,503 | 305 | 306 | 528 | 686 |
| G3+ | 1,501 | 305 | 306 | 528 | 686 |

## R5. G2+ assessment

**Construction verified.** The windows audit used `windows_json[str(min(max_k, 10))]`. Reviewer checks:

- Windows are strictly nested: the last j states of the K window equal the j window for every j ≤ K. There were 0 violations over all 10,418 targets.
- The last state equals the mapping's `after_definition_hash` for all targets.

Auditing one window per target therefore covers every representation permitted in primary k=1–5 (windows start at k=2 in the data; k=1 is the target state) and secondary k=1–10. Hashes are the Phase 02 complete-definition hashes, re-verified by `DefinitionStore` on lookup.

**Claims reproduced:**

- 35 shared hashes across G2 groups; 0 generic; 24 targets; 14 G2 groups; 7 merges; 1,740 → 1,733.
- 9 of the hashes are a participant's target definition.
- 11 hashes crossed partitions in v0.1, involving 7 held-out targets (4 validation, 3 test). 0 cross in v0.2.
- Tools: `area_rents`, `calculate_tax`, `compute_return`, `contact`, four `getmattered_*`, `list_categories`, `reservation_book`, `run_plugin`.
- Description lengths are 158–2,682. Definition lengths are 265–355,142 under reviewer serialization (the report's 257–340,795 uses compact serialization).

**Necessary versus conservative.** 11 of the 35 hashes are visible to two or more G2 groups within k ≤ 5, so they are necessary for the primary experiment. The other 24 are visible only through k6–10 windows of at least one holder. Because the secondary cohort inherits the primary row's single partition, these edges are also necessary to protect the secondary k=1–10 experiment, not merely conservative.

**Cost.** The merges are small, with no new large component. Group count falls by 7 and secondary inherited groups by 1. All tolerances still hold. **G2+ is scientifically defensible.**

**Generic rule.** A hash is generic only if its description is under 20 characters and it has no input properties. No hash is affected on this data, so the rule is untested in practice. Several meaningful hashes have 0 input properties but descriptions of 166–1,639 characters, and these are correctly kept as edges.

**Raw-before definitions.** 25 targets' raw before-definition is not in their R1 window (trivial-event merging). Cross-partition overlap of the union of window and raw-before hashes is **0**, so no separate overlap disclosure beyond this fact is needed.

**Recomputed overlap on v0.2:**

| Overlap on v0.2 | Values | Targets | G2+ groups |
| --- | ---: | ---: | ---: |
| Identical before/after pair; target definition; before definition; any window hash (k ≤ 10) | 0 | 0 | 0 |
| Identical full definition excluding name | 0 | 0 | 0 |
| Identical input schema (any / ≥200 chars) | 16 / 3 | 358 / 7 | 160 / 5 |
| Identical output schema | 7 | 254 | 68 |
| Identical non-empty description | **1** | **2** | **2** (REV-0303-014) |

Residual schema overlap is generic and of the same magnitude as v0.1 (15/359; 3/10; 3/213).

## R6. Allocation and rare-evidence assessment

**Objective function** (`partitioning.py` `_State`, `allocate`):

- Each objective is normalized by its own population, so the denominators are correct. The v0.1 division of evidence by 10,418 is gone.
- The three overlapping suspicious-group objectives (110, 205 and 111 groups; heavily nested) share one family weight of 4 (1.333 each). This totals the protected-group weight and avoids triple-counting. Each still carries a ×100 tolerance penalty, so the evidence objectives are binding, not nominal: introduced-WARDEN groups landed at 66/17/27 against targets of 66/16.5/27.5.
- **Hard constraints cannot be broken by optimization.** Groups are the unit of assignment, so membership is never split, and pinned groups are excluded from `free` and never moved. Conflicting or unmatched pins abort, and tests cover both. Tolerances are soft penalties, but breaches are reported and counted by the adequacy rule; there are 0 breaches.
- No label enters the allocation, because none exists. WARDEN and queue evidence are candidate-discovery evidence only. Using them makes the design evidence-informed, which is disclosed.

**Rare strata.** Introduced-block (1 group), hidden-character change (1 group) and complete classifier pairs (3) are not configured objectives at all. The `minimum_objective_population` mechanism did not trigger on real data, because every configured objective has a population of at least 109. The report's wording ("reported as rare strata, not optimized") is therefore loose (REV-0303-011), but the treatment itself is correct.

**Development changes.** The swap phase (moves alone left a 15% largest group in validation) and the planned-size concentration denominator (the current-size denominator prevented empty partitions from being seeded) are legitimate algorithm corrections. Neither alters an objective, weight or tolerance, and the disclosure is adequate.

**Limitation:** whether objectives, weights and tolerances were declared before generation and never changed **cannot be independently established**. The v0.2 config and its results first appear together in `3302900`, and superseded trial artifacts were moved out of the repository. If the owner still holds those trial manifests, preserving them would substantiate the claim.

**Tolerance-objective count.** There are **8** tolerance-controlled objectives (5 high-priority group objectives, plus primary, suspicious and secondary targets), with 24 within-tolerance rows. The report's "9" is an error (REV-0303-011).

**Ratio comparison.** All three ratios use the same grouping, pins, objectives and validator. All pass hard checks and have 0 breaches, and all are adequate under the pre-declared thresholds (held-out groups ≥150; evidence groups ≥10 in validation and ≥15 in test; secondary groups ≥30). 80/10/10 passes the secondary threshold only narrowly (31). Because the rule selects the preferred ratio whenever it is adequate, the comparison is confirmatory rather than discriminating.

Training receives 66 introduced-WARDEN groups under every ratio, since the evidence ratio is fixed. The real trade-off is therefore training size against held-out secondary diversity. 70/15/15 is a sensible compromise (47 secondary groups per held-out partition versus 31; 7,292 training targets versus 6,251), not a uniquely optimal one.

**Group-size composition (REV-0303-013).** Training holds 645 of 717 two-to-five-target groups (90%). Test holds 29 such groups (68 targets, **4.4%** of test targets, against 20.6% of the population) and 168 singletons (65% of test groups, against 36% of the population).

This is a representativeness difference, not leakage. Fixed-target, paired history-length comparisons remain valid because every approach is evaluated on the same held-out targets. Group-weighted test estimates are, however, dominated by single-tool servers. **Not a blocker.** Disclose it in the specification and report size-band-stratified results.

**After-state block** (Special question):

- **Composition.** Every one of the 76 after-state block targets also carries a persistent WARDEN finding. The only introduced blocks are valet's 8 (training, pinned).
- **Test (3 targets in 3 groups).** Two of the three targets also carry introduced advisory findings and are in the queue. One is persistent-only.
- **Validation (21 targets in 5 groups).** All are persistent-only, with no queue membership. One group has 12 targets on 2 servers.
- **Without valet.** The stratum has 36 groups, split 28 / 5 / 3. Proportional allocation would give about 25 / 5 / 5, and the evidence ratio about 22 / 5 / 9.

The research target is malicious updates. Under R-PERS (codebook H3), persistent harm is recorded as `existing_concern` and is not by itself an update label. These cases therefore act as hard negatives or confounders rather than positives. More related targets do not add independent evidence, and the introduced-block group cannot enter evaluation because of exposure.

**Recommendation:** option 1 — retain the candidate and disclose the limitation. Treat after-state block as describe-only. Pre-register that no test-set claim will be made about discrimination between persistent and introduced harm, with only 3 test groups. Analyze that contrast descriptively, or by grouped development CV within training.

Option 2 (a new versioned candidate with after-state block groups as a secondary objective) is justified only if the owner makes persistent-versus-introduced discrimination a primary thesis claim. The expected gain is about 2 test groups.

## R7. Prior-exposure verification and G3

**Register (61 entries).** Classification counts are confirmed: 1 aggregate, 2 material and 58 structural. Of the structural entries, 24 resolve into the population (19 train / 4 validation / 1 test) and 35 fall outside it (`exposure_register_resolved.csv`).

**Completeness.** The 03.01 findings and review, the 03.02 codebook, the case catalog, the 03.02 review, the Phase 02 reviews and the v0.1 review were searched for individually cited records:

- The case catalog states that every excerpt is an illustrative paraphrase, not an observed record.
- The only observed-record derivation is F1/R-HID1 (rundata, registered as material).
- The only individually characterized security incident is valet (registered as material).
- The four `contact` servers inspected in the v0.1 review are registered as structural.

No structural entry was found to have informed a semantic labeling rule. **The 58 structural classifications are accepted.**

**Pins.** The valet component has 51 targets and the rundata component 28. Both are single-server components, both are wholly in training under G2+ and G3+, and both are tagged `EXP-0002` and `EXP-0003` on every member. **0 of the 79 material-component targets are in validation or test.**

**Acknowledged consequence.** Held-out data now contains **no introduced-block and no hidden-character evidence of any kind**. All 8 introduced-block targets and all 28 hidden-character targets (9 modified, 19 persistent) are in training. Held-out evaluation therefore cannot measure these evidence types. That is an acceptable and necessary price of evaluation independence: both came from one server each, so held-out estimates would have been n=1-group anecdotes contaminated by methodology development in any case. The register policy remains **proposed** and is not owner-approved.

**G3.** The G2+ candidate has 24 G3 components spanning partitions, covering 1,179 targets (781 train / 241 validation / 157 test). In every case the spanning component links held-out targets to training.

The namespace-consistent subset keeps:

| Partition | Targets | Groups | Introduced-WARDEN groups |
| --- | ---: | ---: | ---: |
| Validation | 1,322 | 221 | 15 of 17 |
| Test | 1,406 | 220 | 25 of 27 |

Restricting evaluation to held-out targets whose G3 component has no training member removes every namespace link to training. It needs no retraining and keeps fixed-target pairing across history lengths.

**Recommendation:** use the subset as the pre-registered G3 sensitivity. Keep the separate G3+ candidate (1,051 / 225 / 225 groups) only as an optional supplementary experiment, explicitly labelled as not paired with G2+.

**Dominant component** (`postoaklabs/ainumbers-mcp-apps`):

- 686 targets on 1 server; 666 secondary; pinned to training.
- 9.4% of training targets and 54.9% of training secondary targets.
- No introduced, modified, queue, after-state block, hidden or removed evidence.
- 14 targets with persistent findings and 672 with no finding on either side. "No suspicious evidence" is accurate for the suspicious strata, but it is not finding-free.
- Placement in validation or test would make it about 44% of that partition, with a loss of about 43 against 0.29.

Training placement, group-weighted secondary reporting, and a training sensitivity that excludes the component are all appropriate. The component stays in the canonical population.

## R8. Leakage-validation results

**Full-population independent checks on v0.2.** Every result is 0:

- server, cluster, exact cluster and normalized cluster;
- exact repository, and any repository string;
- package in any ecosystem, whether or not a repository is present;
- G1, G2 and G2+ components;
- before/after pair, target definition and raw-before definition;
- any window hash at k ≤ 10;
- the union of window and raw-before hashes;
- missing pair hashes.

The declared `protected_group_id` sets equal the independent G2+ components exactly.

**Production validator on the real population**, with defects injected by the reviewer: **26/26 correct.**

| Injected defect | Result |
| --- | --- |
| Missing target | `missing_eligible_targets`=1, no crash |
| Unexpected target | `unexpected_targets`=1 |
| Duplicate identical row / conflicting duplicate | `duplicate_assignment_rows`=1 / plus `multiple_partition_assignments`=1 |
| `holdout`, `Train`, `None`, `""`, missing key, non-string server ID | invalid / invalid / missing / missing / malformed / malformed |
| One tool of a multi-tool server moved | server, repository, protected-component and transitive checks |
| Same move with the protected group ID relabelled to hide it | still caught by `server_overlap` and the independent `transitive_component_overlap`, so the check is **producer-independent** |
| One server of a cross-server cluster moved | cluster (27), exact (27), normalized (27), pair, definition and history checks |
| Repository-linked / package-linked server moved | `exact_repository_overlap` / `exact_package_overlap` |
| Whole G2 group moved, linked only by shared history | `historical_definition_overlap`=5 plus transitive. With history not protected, the history check is non-blocking, but the declared-group check still fails. |
| Whole valet component moved to test / whole rundata component to validation (no other overlap) | `material_exposure_violations`=51 / 28 |
| Secondary flag, representative flag, change ID, history length or cluster ID altered | the matching mismatch check (=1 each) |
| Cluster's representative removed in the source | `clusters_without_exactly_one_representative`=1 |
| Two targets in different partitions with null hashes | counted as `missing_required_definition_hashes`=2, **never paired** |
| Identical pair injected across partitions | pair and target-definition checks |
| History hashes not supplied | `NOT_YET_CHECKABLE`, value `None` |

Pilot, attack-template, loader and model-feature checks are `NOT_YET_CHECKABLE` with null values, not zeros. **The validator is reliable enough to serve as the freeze gate.**

## R9. Test and determinism results

| Check | Command | Result |
| --- | --- | --- |
| Activity 03.03 tests | `uv run pytest -q tests/unit/test_histor_data_partitioning.py tests/unit/test_histor_partition_validation.py` | **53 passed** (36 + 17 collected cases; 28 + 14 functions with parametrization) |
| Full suite | `uv run pytest -q -rs` | **184 passed, 6 skipped**. All skips are `set HISTOR_GOLDEN=1` (Phase 02 golden/r10 regression). |
| Opt-in integration | `HISTOR_GOLDEN=1 uv run pytest -q -rs tests/integration` | **6 passed, 1 skipped** (needs `HISTOR_AUDIT_OUT`, a Phase 02 audit directory; not available; unrelated to 03.03) |
| Lint / format | `uv run ruff check .` / `uv run ruff format --check .` | All checks passed / 136 files already formatted |
| Fresh run 1 and run 2 | `uv run python pipelines/histor_data_partitioning.py --output-dir $SCRATCHPAD/rerun-{1,2}` from clean `3302900` | Exit 0; hard checks passed |
| Determinism | SHA-256 of all 15 files: candidate a, candidate b, rerun 1, rerun 2 | **All 13 data artifacts are byte-identical across all four.** `partition_assignments.parquet` = `16772f55fcf11ec2a11b94b4ea265fbf541d755a1aaa46a3648cf29624d547f9` (claim reproduced). |
| Manifest difference | JSON diff, candidate vs rerun | Only `git_revision` (`b77552f` → `3302900`) and `working_tree_status` (8 entries → empty). These are legitimate working-tree metadata. Candidate a = b manifest `d85f0843…64b2` (claim reproduced). The reruns have their own consistent manifest hash. |
| Implementation utility | `notebooks/histor/…independent_validation.py` | Ran (exit 0). Used for comparison only, not relied upon. |

**Test adequacy.** The tests cover every edge case required by the original review:

- negative leakage;
- configuration validation (6 invalid cases, plus an unknown objective and a missing key);
- invalid registers (4 cases);
- exposure pinning of whole components;
- conflicting and unmatched pins;
- a large indivisible group;
- rare, empty, single-group and overlapping strata;
- inheritance;
- G2+ meaningful versus generic history and unresolvable history;
- repeated and shuffled-input determinism;
- an end-to-end manifest hash recompute;
- the no-overwrite guarantee;
- an index-hash mismatch.

The tests use the production validator. The allocator is deterministic and seed-free, with no randomness anywhere in the module.

## R10. Manifest verification

| Item | Recorded | Recomputed |
| --- | --- | --- |
| Configuration SHA-256 / content | `e166ddb0…0f70` / embedded | Equal / `yaml.safe_load` equal |
| Inputs (8): register, eligibility manifest and parquet, definition index, r8 manifest, summary, mapping, evidence | 8 hashes | **8/8 equal** |
| Toolsets (verified through the index) | `a2314ff3…fba6` | Equal |
| Definition index | Resolved from the r8 manifest's single `.sqlite` entry | Path and hash `a895a94a…1efb` equal |
| Code (3 files) | 3 hashes | Equal to the committed `3302900` files |
| Outputs | **13** hashes | **13/13 equal**. 13 + `manifest.json` + `manifest.json.sha256` = 15 files. |
| External checksum | `manifest.json.sha256` | Equals SHA-256 of `manifest.json` |

**Provenance is sufficient to reproduce the exact candidate**, as shown by R9. For the eventual freeze, regenerate from a clean committed tree so the manifest records a clean revision; the data artifacts will be identical. The report's "14 output SHA-256 values" and "14 data artifacts" should read 13 (REV-0303-011).

## R11. Scientific policy text review (REV-0303-007)

Spec §§7–11 contain explicit policies for:

- counterpart inheritance;
- exact-template protection;
- the related-template similarity prerequisite;
- the source-train/template-test prohibition (frozen targets are never moved);
- template- versus family-disjoint designs;
- natural versus constructed provenance;
- the model-feature exclusion list (WARDEN, classifier, LLM, labels and rationales, routing, strata, provenance, partition metadata including group and exposure IDs, post-target information);
- annotation context kept separate from model inputs;
- insufficient-malicious-data prohibitions and permitted fallbacks;
- a training-only pilot (#17);
- exceptional repartitioning (new version, manifest and review);
- the freeze gate.

Inherited (I), new (N), pilot-dependent (P) and empirical (E) decisions are labelled, and no N, P or E item is marked approved. Future checks are described as future enforcement, not as verified. **Accepted.** The prevalence disclosure is missing (REV-0303-012).

## R12. Findings from this re-review

There are no new P0–P2 findings. All new findings are **P3, non-blocking**.

| ID | Severity | Location | Observed | Expected / minimal correction | Regression test |
| --- | --- | --- | --- | --- | --- |
| REV-0303-011 | P3 | `reports/implementation/histor_data_partitioning_corrections.md` §§4, 7, 13, 14, 19 | (a) Unique servers "1,325/294/300" and unknown identity "2,761/531/445" do not match the artifacts or the reviewer's figures (1,356/285/278 and 2,615/551/571). (b) "All 9 objectives with tolerances": there are 8. (c) "14 output SHA-256 values" / "14 data artifacts": the manifest has 13. (d) "Nothing was committed" and an "uncommitted" base: the change set is now committed at `3302900`. (e) The rare-strata wording implies the minimum-population mechanism was applied; it was not triggered. Cosmetic: `_git` strips the porcelain output, so the first `working_tree_status` entry loses its leading space. | Correct the text. Add a note that the candidate manifest's `b77552f`+dirty code equals `3302900` by hash. | None (documentation) |
| REV-0303-012 | P3 | Spec §4/§9; decision #6 | Under 60/15/25, test carries 25% of evidence groups but 15% of targets, so its candidate-evidence share (7.7% of test targets introduced-or-modified, against 3.8% in training) is enriched. Labeled class prevalence in test will therefore differ from training and the population. This affects precision and PR-AUC interpretation, and it is not disclosed. | State the enrichment in the spec. Require test prevalence to be reported, and prevalence-independent metrics (or prevalence-reweighted precision) used in evaluation. | None (text) |
| REV-0303-013 | P3 | Spec §4 limitations | Held-out composition by group size: test holds 4.4% of its targets from 2–5-target groups (population 20.6%), and 65% of test groups are singletons (population 36%). This is disclosed only in the correction report. | Carry it into the spec limitations. Require size-band-stratified reporting of held-out metrics. | None (text) |
| REV-0303-014 | P3 | Residual relatedness | One product is deployed twice: `com.prometiam/risk-mcp` (remote, unknown identity; 10 targets, validation) and `io.github.matiasmaquieira96/risk-mcp` (npm, repository `…/prometiam-risk-mcp`; 11 targets, train). They share 9 tool names and 1 identical 258-character description (`directors_network`), with no identical complete definition. G2/G2+/G3 cannot link them because unknown identity never links and the namespaces differ. A population screen (≥4 shared tool names, Jaccard ≥0.6, different groups) finds only 2 such pairs, and only this one crosses partitions. | Disclose. Validation only; impact is negligible. If a new candidate version is generated for any other reason, add this pair as a declared relatedness edge. | If adopted, a validator case for a declared manual relatedness edge |

**Residual notes (not findings):**

1. The validator receives every window hash, including generic ones, so it is stricter than the G2+ edge rule. With 0 generic overlaps this has no effect, but a future dataset containing generic cross-group overlap would fail hard checks until the validator is given the policy's edge set.
2. The 03.02 "after-state block = priority review" rule is an annotation-routing rule and does not constrain partitioning.

## R13. Remaining blockers

- **Technical blockers for presenting to the researcher:** none.
- **Blockers for freezing (outside this activity's code):**
  1. Activities 03.01 (`VERIFICATION_INCOMPLETE`) and 03.02 (`IN_PROGRESS`) are not accepted.
  2. Owner decisions #2–18 are pending, including approval of the exposure register policy.
  3. A final regeneration from a clean committed tree is required, with the hard checks re-run on the frozen artifacts.

## R14. Non-blocking scientific limitations

- **No labels exist.** All strata are candidate-discovery evidence. Actual malicious counts are unknown, so **the 60/15/25 allocation of confirmed malicious samples has not been achieved and cannot be claimed.** Only the evidence-group planning objective was met.
- Held-out data contains no introduced-block and no hidden-character evidence (exposure pinning).
- Group-size composition (REV-0303-013), evidence enrichment (REV-0303-012), and after-state block coverage of 3 test groups.
- The dominant component is 54.9% of training secondary targets, so group-weighted reporting is required.
- The G2+ candidate is not namespace-disjoint; the G3 sensitivity uses the subset.
- Identities are declared, not verified. One same-product pair is not captured (REV-0303-014).
- The swap search is local and does not guarantee a global optimum.
- The pre-generation declaration of objectives cannot be verified from repository history.

## R15. Owner-decision recommendations (reviewer recommendations, not acceptance)

| Decision | Recommendation | Reason |
| --- | --- | --- |
| G2+ grouping | **Approve** | Reproduced exactly. Necessary for k ≤ 10 windows (11 hashes already visible at k ≤ 5). Costs 7 groups with no concentration. |
| Generic-definition exclusion rule | **Approve, with a note** | Conservative and does not trigger on this data. Revisit only if a future dataset produces generic overlap. |
| 70/15/15 allocation | **Approve** | Adequate, with 0 breaches. A reasonable compromise between training size and held-out secondary diversity; not uniquely optimal. |
| 70/15/15 group objective | **Approve** | 260 held-out groups per partition (v0.1: 31). |
| 60/15/25 evidence allocation | **Approve, with disclosure** (REV-0303-012) | Achieves 66/17/27 introduced groups. Requires prevalence-aware reporting. It is a planning objective, not a class allocation. |
| Objective weights and tolerances | **Approve, noting the limitation** | Sensible and all met. Pre-generation declaration is unverifiable from the repository. |
| Material-exposure training restriction | **Approve (pin to train)** | Preserves held-out independence, and the alternative, exclusion, loses training signal. Accept the loss of held-out introduced-block and hidden-character evidence. |
| Structural-exposure classification | **Approve** | Completeness check found no structural entry that shaped labeling. |
| Dominant repository in training | **Approve** | The alternatives would make it about 44% of a held-out partition. |
| Group-weighted reporting | **Approve** | Required by the dominant component and the group-size composition. |
| Dominant-repository sensitivity | **Approve** | Training excluding the component; it stays in the canonical population. |
| G3 sensitivity method | **Revise: subset primary, G3+ optional** | The subset keeps pairing and needs no retraining (test: 1,406 targets, 220 groups). |
| Seed-free deterministic allocation | **Approve** | Verified byte-identical across 4 runs. |
| After-state block allocation treatment | **Approve option 1 (describe-only, disclose)** | Persistent-only evidence, not the research target. Pre-register no test claim on persistent-versus-introduced discrimination. |
| Constructed-sample inheritance | **Approve (policy); empirical enforcement deferred** | Spec §7 is complete. Enforcement is later-phase work. |
| Freeze and exceptional repartitioning | **Approve** | New version, manifest and independent review; no post-result repartitioning. |

## R16. Final readiness recommendation

1. **Are all five original blocking findings technically resolved?** Yes (R3, R8–R10).
2. **Are all five non-blocking findings adequately addressed?** Yes. The four new P3 items are documentation and disclosure items.
3. **Is G2+ scientifically defensible?** Yes (R5).
4. **Is the corrected allocator suitable for the thesis?** Yes, with the disclosed size-band, enrichment and after-state limitations (R6).
5. **Is the prior-exposure policy properly implemented?** Yes. 0 of 79 material targets are held out, and the register is complete as far as the documents show. The policy is not yet owner-approved.
6. **Is the leakage validator reliable?** Yes. 26/26 injected defects were handled correctly on the real population, and the checks are producer-independent.
7. **Are configuration and manifest provenance complete?** Yes. Every hash recomputes. Regenerate from a clean tree at freeze.
8. **Is the candidate deterministic and reproducible?** Yes. 13 data artifacts are byte-identical across 4 runs, and the assignment hash is reproduced.
9. **Does the after-state block distribution require another correction?** No. Retain and disclose, unless the owner makes persistent-versus-introduced discrimination a primary claim.
10. **Can the candidate be presented to the researcher for approval?** Yes. Correcting REV-0303-011 first is recommended.
11. **Do any unresolved scientific decisions remain?** Yes. Decisions #2–18 are pending, and the after-state block and G3 method choices are open.
12. **Do predecessor acceptance requirements still prevent freezing?** Yes. Activities 03.01 and 03.02 are unaccepted.

**Technical approval is distinct from freeze authorization.** This re-review approves the candidate's readiness for researcher decision. It does not freeze the partition, mark Activity 03.03 complete, or authorize Activity 03.04.

## Re-review log (v0.2)

| Date | Revision | Verdict | Notes |
| --- | --- | --- | --- |
| 2026-12-08 | `3302900` / candidate `provisional-v0.2-20261208-a` | APPROVED_WITH_NON_BLOCKING_LIMITATIONS | REV-0303-001 to -010 closed technically (owner decisions pending). New P3 findings REV-0303-011 to -014. Not frozen; predecessors unaccepted. |

## R17. Closure of REV-0303-011 to -014 — 2026-12-09 (documentation only)

| Finding | Correction | Verification |
|---|---|---|
| REV-0303-011 | Corrections report: servers 1,356/285/278; unknown identity 2,615/551/571; 8 tolerance objectives (24 rows); 13 outputs; commit state `3302900`; rare-strata wording (mechanism not triggered) | Recomputed from `partition_assignments.parquet` and `objective_deviations.csv`. The manifest code, config and register SHA-256 values equal the files at `3302900`, and `src pipelines configs` are unchanged from `3302900` to HEAD |
| REV-0303-012 | Spec §4.1: enrichment disclosed; prevalence-aware evaluation required; decision #20 | Text |
| REV-0303-013 | Spec §4.1: size-band composition; group-weighted and size-band reporting; decision #19 | Text |
| REV-0303-014 | Spec §4.1: same-product pair disclosed; assignment unchanged | Text |

The spec also gains decisions #21 (after-state block is describe-only) and #22 (seed-free), plus a §12 freeze procedure that preserves `partition_assignments.parquet` SHA-256 `16772f55…d547f9`. No code, configuration or assignment changed, and the candidate is **not frozen**. **Verdict unchanged: APPROVED_WITH_NON_BLOCKING_LIMITATIONS; no open findings.**
