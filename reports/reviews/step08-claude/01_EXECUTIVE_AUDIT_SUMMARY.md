# 01 — Executive Audit Summary: Step 08 HISTOR Eligibility

**Verdict: FAIL — REMEDIATION REQUIRED.** The software is correct; the
research reporting is incomplete. See 09.

**Reviewed:** commit `835908d` on `feat/histor-step-08-eligibility`. The work was
committed during the review, and the tree was clean. Artifacts are under
`data/interim/histor/eligibility/`. Snapshot: `data/raw/histor/2026-11-16`.

## Implementation status

- The code faithfully implements ADR 002. An independent stdlib-only
  reimplementation from raw JSONL reproduced, for **all 215,945 tools**, the
  same target, maximum k and ordered state references.
- Every Codex count is reproduced exactly:
  - starting counts: 215,945 tools and 544,244 modifications;
  - exclusion counts W02–W06;
  - cumulative k = 2…20.
- Codex's cluster counts are reproduced to within 0.02%.
- Raw data is unchanged: all 10 source hashes match the baseline.
- Tests (59), Ruff, format and diff checks pass.

## Most important technical findings

- **REV-006 (P2):** manifest and change-set code hashes are stale for 10
  modules. The changes are comment-only, as verified against recovered blobs.
- **REV-007 (P2):** unused duplicate window logic in `eligibility.py`.
- **REV-008 (P2):** tests miss research-critical cases.
- **REV-003 (P2):** the launch rule blocks on HISTOR observer-sandbox image and
  version changes. They account for 903 + 97 of 939 transitions, and 98% of
  those transitions are genuine package version bumps.

## Most important academic findings

- **REV-001 (P1): "version" means an observed definition change.**
  - 42.4% of all modifications are description digit-only edits.
  - 30.9% of k≥4 windows contain only mechanical transitions.
  - Only ≤15,680 k≥4 tools have four distinct definitions joined by three
    non-mechanical changes.
- **REV-002 (P1): concentration and independence.**
  - k≥20 is 97.4% `io.github.pipeworx-io`.
  - The four largest k≥4 clusters are four tool names replicated on about
    1,850 servers each.
  - Clusters are finer than servers: merging server and cluster groups gives
    **2,821** groups at k=4, not 17,118.
- **REV-004 (P2):** the 100% scanner coverage comes from an off-repository local
  rescan under a different ruleset. Upstream scans cover 5.9% of k≥2 targets.
- **REV-005 (P2):** 1,729 k≥4 windows have fewer than 4 distinct definitions.
  Upstream documents per-session A↔B alternation.

## Verified statistics (unit: unique tool, one latest target)

| k | Structural (verified) | Clusters (verified) | Server ∪ cluster groups |
| ---: | ---: | ---: | ---: |
| 2 | 208,597 | 115,429 | — |
| 3 | 49,870 | 38,536 | — |
| 4 | 26,101 | 17,118 | 2,821 |
| 5 | 17,618 | 9,455 | — |
| 10 | 9,269 | 1,783 | — |
| 20 | 7,589 | 189 | — |

The strict k=4 subset has 15,680 tools across 2,834 servers, 2,267 prefixes and
2,558 server∪cluster groups.

## Critical blockers (for labeling, not for researcher review)

1. There is no semantic validation of changes, so the meaningful-history count
   is unknown.
2. The split grouping unit is undecided.
3. The scanner-evidence provenance needs recording.

## Feasibility

The four-version thesis is plausible: thousands of continuous, same-target
windows exist with a fair baseline design. But the population shrinks to
**60–69%** of the headline 26,101 once mechanical churn is removed
(15,680–18,043 tools). Its independent groups number about **one-sixth** of
the reported 17,118 clusters (2,821). Natural malicious updates are
not evidenced. Proceed to researcher decisions (07) and a manual semantic
sample before labeling.
