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
