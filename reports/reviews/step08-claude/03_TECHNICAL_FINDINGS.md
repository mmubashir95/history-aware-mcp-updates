# 03 — Technical and Research Findings (Step 08)

Reviewed revision: commit `835908d` ("Implement HISTOR eligibility assessment") on
`feat/histor-step-08-eligibility`, clean working tree. Generated artifacts:
`data/interim/histor/eligibility/manifest.json` (generated 2026-11-26T15:06:42Z).

Evidence scripts are temporary and outside tracked source:
(session scratchpad, temporary, not retained)
(`p1_changes.py` … `p10.py`, `adv_windows.py`). They import no project code
except `adv_windows.py`, which exercises the production functions.

**Headline:** no correctness defect was found in history reconstruction, target
selection, predecessor preservation or window counting. An independent
reimplementation reproduced every tool's target, maximum k and selected state
references exactly (215,945/215,945). The confirmed findings are about how
the results are **interpreted and reported**, about **provenance**, and about
**test and code hygiene**.

| ID | Severity | Status | Title |
| --- | --- | --- | --- |
| REV-001 | P1 | Confirmed | Structural length counts mechanical churn; the dominant mechanical pattern is unreported |
| REV-002 | P1 | Confirmed | Leakage clusters are finer than servers; the k≥4/k≥20 populations are dominated by replicated tools |
| REV-003 | P2 | Confirmed | Launch rule blocks on HISTOR observer-sandbox changes, not on server configuration |
| REV-004 | P2 | Confirmed | Scanner coverage is reported without stating it comes from a local rescan under a different ruleset |
| REV-005 | P2 | Confirmed | Oscillating lists inflate window length; the upstream explanation is not cited |
| REV-006 | P2 | Confirmed | Manifest and change-set code hashes do not match the committed code |
| REV-007 | P2 | Confirmed | Unused duplicate window implementation, with tests, in `eligibility.py` |
| REV-008 | P2 | Confirmed | Test gaps for research-critical behaviour |
| REV-009 | P2 | Limitation | Annotation evidence is unknown for 78% of eligible targets |
| REV-010 | P3 | Confirmed | Report examples are non-diverse and hide digit-only churn |
| REV-011 | P3 | Verification gap | Original Step 08 specification is not in the repository |

---

## REV-001 — P1 — Structural length counts mechanical churn; the dominant mechanical pattern is unreported

- **Artifacts:** `src/mcp_history_security/data/histor/revisions.py:24-57`;
  `windows.py:83-89`; `revision_observations.py`;
  `reports/data_quality/histor_eligibility_report.md` (section "Revision and
  quality indicators").
- **Expected:** Step 08 must distinguish observed, confirmed-substantive,
  uncertain and confirmed-trivial changes. It must also state how much of the
  eligible population rests on uncertain changes, so that "26,101 four-version
  histories" is not read as 26,101 meaningful histories.
- **Actual:** every one of the 544,244 modifications is classified
  `substantive_uncertain`, and every uncertain change counts toward k
  (`windows.py:83`). The report gives diagnostics only for whitespace (467) and
  ISO dates (610). It does not report the dominant mechanical pattern.
- **Evidence (independent, `p9.py`, `p4_compare.py`):**

  | Pattern over all 544,244 recorded modifications | Count | Share |
  | --- | ---: | ---: |
  | Description differs only in digit tokens (all other fields equal) | 230,928 | 42.4% |
  | Input schema only | 141,104 | 25.9% |
  | Description text (non-mechanical) | 76,594 | 14.1% |
  | Multiple fields | 65,049 | 12.0% |
  | Output schema only | 26,507 | 4.9% |
  | Description case/punctuation only | 1,911 | 0.4% |
  | Schema differs only in digits | 1,684 | 0.3% |
  | Description whitespace only | 467 | 0.1% (matches Codex exactly) |

  In the 26,101 primary k=4 windows (3 transitions each):
  - **8,058 windows (30.9%) contain only mechanical transitions** (digit-only,
    whitespace, case/punctuation or ISO-date only).
  - 1,729 windows contain fewer than 4 distinct definitions (see REV-005).
  - Only 15,680 windows have 4 distinct definitions and 3 non-mechanical
    transitions.

  Real examples (changed tokens only):
  - `5a9b01b1417efa4d/ask_pipeworx_beta`: `'0'→'2'`, then `'22'→'45'`.
  - `66c69ef54077bcf5/json_format`: `'03'→'1'`, `'1'→'02'`, `'02'→'1'`.
  - `78fdaa83cabb1ab4/defi_dex_volume`: `'t'→'T'`, then `'T'→'t'`.
- **Impact:** the reported k≥4 count is a correct *structural* count, but it is
  not evidence of meaningful histories. About 31% of the primary windows carry
  no non-mechanical change. That weakens the history-aware hypothesis test,
  because a sequence model would mostly learn polling-counter churn.
  Mechanical does **not** mean benign: a digit change can alter a limit or
  price. Reclassifying these as trivial needs researcher approval.
- **Minimal correction:** extend `revision_pattern_summary` and the report with
  the classes above, both over all modifications and per primary window
  (k=2…5). Report "windows with ≥1 / all non-mechanical transitions" and
  "distinct definitions per window" next to each structural count. Do not
  change eligibility rules without approval.
- **Regression tests:** fixture events for digit-only, case-only and
  hex-token-only description edits must be counted in the right diagnostic
  class, and must remain `substantive_uncertain`.

## REV-002 — P1 — Leakage clusters are finer than servers; the k≥4/k≥20 populations are dominated by replicated tools

- **Artifacts:** `clusters.py:22-163`; `statistics.py:24-296`; report sections
  "History length and diversity" and "Duplicate and concentration analysis".
- **Expected:** the "independent unit" offered for deduplication and splitting
  should prevent train/test leakage. The report should explain the
  concentration behind the drop from 7,589 tools to 189 clusters at k≥20.
- **Actual, all independently verified (`p4_compare.py`, `p6_clusters.py`, `p9.py`):**
  - **k≥20:** 7,391 of 7,589 tools (97.4%) are under one prefix,
    `io.github.pipeworx-io`.
  - **The four largest k≥4 clusters** (1,857, 1,849, 1,849 and 1,848 members)
    are each **one tool name** (`deep_research`, `ask_pipeworx`,
    `ask_pipeworx_grounded`, `ask_pipeworx_beta`) replicated on about 1,850
    distinct servers. They are linked by exact shared definitions. The
    templates are not the cause: rebuilding clusters from exact shared
    definitions alone gives 17,121 at k=4 and 189 at k=20, against Codex's
    17,118 and 189.
  - **Clusters are finer than servers:** 3,898 of the 4,985 k≥4 servers span
    more than one cluster (25,014 tools). Sibling tools on the same server change
    in the same server event and usually share an author and template, yet they
    land in different clusters. Taking connected components of
    (cluster ∪ server) gives **2,821** groups at k=4, and 2,558 in the strict
    subset from REV-001.
  - The "deduplicated" scenario keeps one representative per cluster, so it
    still selects many tools per server.
- **Impact:** a cluster-grouped split could place same-server sibling tools,
  changed in the same events, in both train and test. The effective number of
  independent groups for k=4 is about 2.8k, not 17k. Almost all long-history
  evidence (k≥10, k≥20) comes from one publisher's automated counter updates.
- **Minimal correction:** report concentration (top prefixes and servers, with
  shares), the server∪cluster component count per k, and the composition of the
  largest clusters. Label the 17,118 as a lower bound on grouping, not as
  independent samples.
- **Regression tests:** two tools on one server with disjoint definitions must
  be reported as one server-level group. A cluster-composition summary must
  list member servers and names.

## REV-003 — P2 — Launch rule blocks on HISTOR observer-sandbox changes, not on server configuration

- **Artifacts:** `metadata.py:45-98`; ADR 002 ("For package records, launch
  JSON is canonicalized…").
- **Expected:** "different launch configuration" should mean the MCP server was
  started differently. Changes in HISTOR's own sandbox should be distinguished,
  or explicitly approved as blocking.
- **Actual:** the whole `launchJson` is hashed. For the 939 distinct server
  transitions behind the 7,348 tools excluded at k=2, the differing paths are:
  - `.image` (e.g. `histor-node@sha256:…` → `histor-node@sha256:…`): 903
  - `.observer` (sandbox version, e.g. `4`→`5`): 97
  - `.imageTag`: 5
  - `.supplied.runtime`: 4
  - `.entry`: 2
  - `.supplied.env[1]`: 1

  918 of the 939 coincide with a package version change (`p7_launch.py`,
  `p8.py`).
- **Upstream context:** the upstream README says "`observer` (the sandbox's
  version), `image`/`imageTag`/`runtime`/`entry` … compare lists launched
  alike". The conservative rule is therefore defensible, but the ADR and report
  call it a package launch configuration without saying that almost all
  differences are observer-runtime changes.
- **Impact:** 7,348 of 49,927 package candidates (14.7%) are excluded at k=2,
  and 10,167 tools at k=4. The excluded transitions are mostly genuine package
  version updates, so the rule disproportionately removes the package
  population, which is already small (1,608 package tools at k≥4).
- **Correction:** break `launch_configuration_changed` down by path class
  (observer/image versus supplied args/env/pins) in outputs and the report.
  Make the policy a researcher decision (see 07, D-04).
- **Regression test:** a launch pair differing only in `.image` is reported as
  `observer_runtime_changed`, separately from a `.supplied.args` difference.

## REV-004 — P2 — Scanner coverage is reported without stating it comes from a local rescan under a different ruleset

- **Artifacts:** `scanner.py:18-80`; report ("Target-level scanner summary:
  `target_both_scanned: 215945`").
- **Actual:** the 100% coverage comes from the external rescan directory
  `…/stage2_histor_audit/out/06_rescan`, which lives outside the repository on
  a synced drive (144 files). It uses ruleset
  `sha256-s6KT1C2YyL3XbyqasSyExSh+0U8lsUjtypaSYo5bckA=`, while the upstream
  `patternSet` is `sha256-WCfFdCeNigLzkPrrPwo8CoV3U3W0xaC4PLm8Ru+HKIw=`.
  Upstream original scans cover both sides of only **12,245 / 208,597 (5.9%)**
  k≥2 targets and 8,352 / 26,101 (32.0%) k≥4 targets. LLM classifications cover
  both sides of 0.9% and 0.4% respectively (`p10.py`).
- **Impact:** readers may take the coverage to be upstream HISTOR evidence.
  The labeling stage depends on a scanner version and ruleset that are not
  recorded in the report or in a repository-tracked location. The shard hashes
  are in the manifest.
- **Correction:** label the coverage as "local WARDEN rescan (ruleset …,
  scanner version …)". Report upstream-scan coverage separately. Record the
  scanner version in the manifest.
- **Regression test:** the report renderer must print the rescan ruleset and
  the separate upstream coverage.

## REV-005 — P2 — Oscillating lists inflate window length; the upstream explanation is not cited

- **Evidence:** of the 26,101 k≥4 windows, 1,213 have 3 distinct definitions
  and 516 have only 2. The report's own example `08d49fa3d7d409eb/check_coin`
  has k=102 with 2 known definitions and 100 reversions. The upstream README
  says "a list that differs per session shows up as changes alternating
  between two digests"; the report says the cause is "unknown".
- **Impact:** window length is not the same as version diversity.
  Session-dependent alternation can masquerade as long histories.
- **Correction:** report distinct definitions per window next to k, and cite
  the upstream statement. Reversion preservation is correct and must stay;
  whether to exclude oscillation is a researcher decision.
- **Test:** an A→B→A→B fixture reports k=4 and 2 distinct definitions.

## REV-006 — P2 — Manifest and change-set code hashes do not match the committed code

- **Evidence:** 10 of the 51 entries in
  `reports/implementation/histor_step08_review_change_set.json` do not match
  commit `835908d`: annotations, clusters, histories, index, metadata,
  revision_observations, revisions, scanner, statistics and windows. The same
  10 are flagged `DIFF` against `manifest.json` `working_code_sha256`. The
  pre-edit blobs survive in the Git object store. Diffing them shows the
  changes are **comments only**, made at 20:15, after the manifest (20:06) and
  before the commit (20:20). The manifest's `git_revision` is `9150ab0`, and
  the implementation report says "No commit … represents the complete
  changes", which is now stale.
- **Impact:** artifacts cannot be mechanically traced to a commit. The outputs
  are functionally valid, because the differences are comment-only and the
  independent reproduction matches.
- **Correction:** regenerate the manifest and change-set at the reviewed commit,
  or record the comment-only delta. Update the implementation report. No data
  rerun is required.

## REV-007 — P2 — Unused duplicate window implementation, with tests, in `eligibility.py`

- `src/mcp_history_security/data/histor/eligibility.py:16-57`
  (`select_window`/`Transition`) is imported only by
  `tests/unit/test_eligibility.py`. Production uses `windows.assess_windows`.
  This duplicates research logic, which AGENTS.md prohibits, and the 5 tests
  give coverage assurance for code the pipeline never runs.
- **Correction:** remove it, or make it delegate to `windows.py`, and move the
  test cases onto `assess_windows`.

## REV-008 — P2 — Test gaps for research-critical behaviour

The 59 tests pass (independently run). Gaps:
- No test that a later unrecorded definition change after the target is
  detected. The data has none, but there is no guard.
- No test that oscillation is counted as length.
- No tests for observer-only launch differences or for cluster versus server
  grouping.
- No real-data golden sample: for example, 20 fixed identities with expected
  targets and windows taken from the snapshot.
- The integration test covers one synthetic three-event history.
- The window tests use hand-built dicts rather than reconstructed events, so
  `histories.py`→`windows.py` contract drift would go unnoticed.

The edge cases in the brief (A→B→C→D, A→A→B→C, A→B→A→C, A→B→C→A,
A→?→C→D, A→B→C→?) were checked by `adv_windows.py`, and all behave as
specified. Add them as permanent tests.

## REV-009 — P2 — Limitation: annotation evidence is unknown for 78% of eligible targets

Annotation status is linked only through an extras change recorded at exactly
the same server and timestamp (`annotations.py:197-226`). The result is
162,635 / 208,597 eligible target pairs `unknown`. Annotation state could be
carried forward along the extras-change chain, or for packages taken from
`package_observations.toolExtrasDigest`, but this was not attempted.
Annotation-only updates, where an extras change occurs without a tool
modification, are outside the target population. The upstream README excludes
`annotations`/`title` from the digest, so these are invisible to HISTOR's
change records. This is a material blind spot for annotation-based attacks
(for example, flipping `destructiveHint`). It is a scope limitation for the
researcher, not a code defect.

## REV-010 — P3 — Report examples are non-diverse and hide digit-only churn

The "valid two/four/five/ten-state window" examples all come from one pipeworx
server (`00034a5ca672140d`), whose changes are digit-only. "description
(1518→1518 characters)" hides that. Choose examples across prefixes and add
changed-token summaries without reproducing tool text.

## REV-011 — P3 — Verification gap: original Step 08 specification is not in the repository

Codex's acceptance audit cites IDs E01–E17, F01–F15, G01–G09, H and I–J, but no
document defining them exists in the repository. The matrix in 02 is
reconstructed from those IDs, the ADR and the owner brief. Archive the
approved specification under `docs/`.
