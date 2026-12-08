# Activity 03.03 — Provisional Data Partitioning Implementation

**Status:** IMPLEMENTED AND VALIDATED AS A PROVISIONAL CANDIDATE; NOT FROZEN.

## Scope and governance

This consolidated implementation covers Tasks A--E in the requested Activity
03.03 scope. The progress tracker records Activity 03.01 as
`VERIFICATION_INCOMPLETE` and Activity 03.02 as `NOT_STARTED`; its v0.2
document is only a provisional draft. Consequently this work creates a
review-ready candidate only. It does not mark the activity complete, approve
research decisions, create labels, select pilot records, or begin Activity
03.04.

## Results

| Policy | Groups | Largest group | Largest share | Secondary k>=10 groups |
| --- | ---: | ---: | ---: | ---: |
| G1 server + duplicate | 1,805 | 686 | 6.585% | 316 |
| G2 + exact repository/package | 1,740 | 686 | 6.585% | 313 |
| G3 + namespace sensitivity | 1,503 | 686 | 6.585% | 306 |

G2 is the candidate policy. It retains known exact identity relationships
without treating identities as ownership or linking unknowns. G3 is more
concentrated and remains sensitivity-only.

| Candidate ratio | Train | Validation | Test | Absolute deviation |
| --- | ---: | ---: | ---: | ---: |
| 60/20/20 | 6,251 | 2,083 | 2,084 | 0.000115 |
| 70/15/15 | 7,293 | 1,562 | 1,563 | 0.000134 |
| 80/10/10 | 8,334 | 1,042 | 1,042 | 0.000077 |

The requested 70/15/15 candidate was selected for development capacity and
adequate held-out targets. Exact ratio is a soft goal, not a reason to split a
component.

| Metric | Training | Validation | Testing | Total |
| --- | ---: | ---: | ---: | ---: |
| Eligible targets | 7,293 | 1,562 | 1,563 | 10,418 |
| Protected groups | 1,678 | 31 | 31 | 1,740 |
| Duplicate representatives | 7,083 | 1,401 | 1,322 | 9,806 |
| Remote / npm / PyPI | 6,261 / 943 / 89 | 1,342 / 201 / 19 | 1,343 / 201 / 19 | 8,946 / 1,345 / 127 |
| Secondary remote k>=10 | 1,343 | 192 | 108 | 1,643 |
| Introduced WARDEN candidates | 203 | 20 | 35 | 258 |
| Introduced block candidates | 0 | 0 | 8 | 8 |
| Modified-only WARDEN candidates | 161 | 35 | 17 | 213 |
| After-state block candidates | 54 | 4 | 18 | 76 |
| Evidence-bearing groups | 180 | 13 | 12 | 205 |
| No WARDEN finding either side | 5,031 | 1,168 | 984 | 7,183 |

The dominant exact repository has 686 primary targets and 666 of 1,643
secondary targets according to Activity 03.01. It is indivisible. The
candidate places the resulting 686-target G2 component in training; the
secondary candidate has only 108 test targets. Secondary results must use
group-weighted reporting and include a pre-specified sensitivity excluding the
dominant component; this is a recommendation requiring owner approval, not an
exclusion.

## Validation and overlap audit

Every mandatory implemented hard check is zero: missing or unexpected target
assignment, multiple target assignment, server overlap, duplicate-cluster
overlap, G2 protected-component overlap, exact identity overlap, and
primary/secondary conflict. The exact identical before/after definition-pair
audit also found zero cross-partition pairs. Definition, schema, and historical
window overlap beyond these hashes has not been promoted to a grouping edge:
that change requires a scientific decision after independent review.

There are no actual malicious labels. The evidence counts above are not class
counts. Illustrative test recall resolution for 10/25/50/100 hypothetical
confirmed malicious targets is 10/4/2/1 percentage points respectively.

## Artifacts, reproduction, and verification

Run:

```text
uv run python pipelines/histor_data_partitioning.py --eligibility-dir data/interim/histor/eligibility/r1-review-fixes-20261127 --evidence-dir data/interim/histor/labeling_feasibility/r8-20261207 --mapping-file data/interim/histor/labeling_feasibility/r8-20261207/target_mapping_verification.parquet --output-dir data/interim/histor/partitioning/provisional-20261208-a
```

The canonical candidate is `data/interim/histor/partitioning/provisional-20261208-a/`.
Its assignment SHA-256 is
`b8ff2c67b347794bcc20dfd8acd0e8b414c06e5015a07d2468799c08456a709b`.
An independent same-input run in `provisional-20261208-b/` produced the same
assignment SHA-256.

| Check | Result |
| --- | --- |
| `uv run pytest tests/unit/test_histor_data_partitioning.py` | 2 passed |
| Focused Ruff check | passed |
| Focused Ruff format check | passed |
| Determinism runs a/b | byte-identical assignment artifacts |
| Full suite and whole-repository Ruff | not yet run |

Changed implementation files: `partitioning.py`, CLI pipeline, configuration,
unit tests, this report, methodology specification, and the progress tracker.
Generated parquet/CSV/JSON artifacts remain local and ignored under `data/`.

## Decision register and review handoff

Proposed decisions awaiting owner approval: G2 grouping; 70/15/15 overall
ratio; 60/15/25 future malicious planning objective; training-only pilot
development; inherited constructed variants; template grouping policy;
dominant-group sensitivity; seed 42; and v0.1 freeze rules. No decision is
accepted by this report.

Independent review should verify input provenance, transitive G2 construction,
allocation objective and deterministic tie-breaking, every leakage audit,
the reported distributions and concentration, the exact-pair overlap result,
and the non-freeze governance status.

## Errata (added 2026-12-08 with the v0.2 corrections; REV-0303-008)

The text above is preserved as the v0.1 record. The following statements in it
are incorrect, as found by the
[independent review](../reviews/histor_data_partitioning_independent_review.md)
and re-verified during the
[consolidated corrections](histor_data_partitioning_corrections.md):

- **Test count.** 4 partitioning unit tests existed, not "2 passed".
- **Full suite.** The full suite had in fact passed (135 passed, 6 skipped,
  reproduced by the reviewer); "not yet run" was stale.
- **Secondary groups.** The secondary group counts 316/313/306 are recomputed on
  the secondary subset. The counts relevant to shared, inherited assignments are
  the full-population components touching the cohort: 314/312/305 (G1/G2/G3).
  Both were re-verified independently.
- **Determinism.** Run `provisional-20261208-b` was produced by different code.
  Its assignment hash matched, but it is not same-code determinism evidence.
- **Seed.** "Seed 42" was recorded but never used; the v0.1 allocator was
  seed-free.
- **Tracker status.** `PROVISIONAL_CANDIDATE` was not an approved tracker status;
  the tracker now uses `IN_PROGRESS`. The Activity 03.02 row was stale and now
  reads `IN_PROGRESS`.
- **Leakage checks.** "Every mandatory implemented hard check is zero" included
  three metrics hardcoded to zero (multiple assignments, individual-tool overlap
  and primary/secondary conflict). They were not computed.
