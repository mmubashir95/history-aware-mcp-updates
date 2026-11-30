# 10 — Specification Compliance Addendum (Step 08)

The owner supplied the original Step 08 specification on 2026-11-27. It is
archived unchanged at `docs/research/step08_specification.md`, which closes
REV-011. This addendum re-reviews commit `835908d` against the real
requirements. The earlier acceptance matrix (02) was reconstructed without the
specification and is superseded by the table in §2.

## 1. Owner decisions recorded (2026-11-27)

- **D-03 / R1 version definition: report both.** The specification's R1
  trivial-merging rule (number/date/whitespace-only description changes are
  trivial, as in audit script 05) becomes the **primary** definition. Codex's
  conservative "every change is a version" definition is reported alongside as
  a **sensitivity analysis**.
- **Remaining specification gaps: review only.** They are recorded below as
  findings for the implementer and are not implemented by the reviewer.

## 2. Requirement-by-requirement compliance

| Req. | Requirement (summary) | Commit `835908d` | Status | Finding |
| --- | --- | --- | --- | --- |
| R1 | Trivial rule as in 05; versions = V1 plus the definition after each substantive change; merge trivial states and record their count and timestamps | Only the standalone counter rule (0 trivial); every observed change is a version | **FAIL** (undeclared deviation) | REV-012 |
| R1 | ADR `002_version_definition.md` | Single combined `002_histor_eligibility.md` | PARTIAL | REV-020 |
| R2 | Primary target = last substantive change; k default 2..10 | Last recorded modification; k up to 20 and beyond | PASS for the target under the current definition. Must be recomputed after R1 | REV-012 |
| R2 | Optional all-windows table | absent | NOT DONE (optional) | — |
| R3 | names-only, digests, chain break, unknown state checks per window | implemented and verified exactly | PASS | — |
| R3 | **No flapping inside the window** | flapping never excludes; reported as a sensitivity count only | **FAIL** | REV-013 |
| R3 | Launch: same config where present, "unknown" where null | implemented | PASS (see REV-003 on observer-runtime differences) | REV-003 |
| R3 | A reason code for **every** failed check | one stop reason per window, plus the target's blocking issues | PARTIAL | REV-019 |
| R4 | source_type remote/package; **every** count split by source | npm/pypi/remote reported for distributions and some tables, not for all | PARTIAL | REV-019 |
| R5 | exact_cluster plus normalized_cluster (numbers to `<N>` and whitespace collapsed over the version sequence); cluster_id = union | shared-definition and per-definition numeric-template edges; no whitespace collapsing; no separate exact/normalized columns | PARTIAL | REV-014 |
| R5 | **`is_representative` = seeded random pick (hard constraint)** | lexicographically first identity; `random_seed: 42` unused | **FAIL** | REV-014 |
| R5 | pipeworx-io share before **and after** representatives | before only | PARTIAL | REV-014 |
| R6 | Server caps {1,3,5,10}, publisher caps {10,50,100}, applied to representatives; **`cap_rank` per tool** | caps 5 and 10, publisher 50; no `cap_rank` | **FAIL** | REV-015 |
| R7 | `prior_flagged`, `target_new_block`, `target_new_advise`, `target_hidden_chars`, `annotation_coverage` share, `history_start`/`end`, `duration_days`, median gap | none exist as table columns. Related data is buried in JSON columns or appears only in report aggregates | **FAIL** | REV-016 |
| R8 | `min_independent_clusters` declared **before** execution; report Max-K overall and per source | config `null`; no Max-K result | **FAIL** | REV-017 |
| R9 | Funnel from 215,945, per k and per source | present | PASS | — |
| R9 | **Overlap table** for tools failing several checks | absent (the report only says reasons overlap) | **FAIL** | REV-019 |
| R10 | Reproduce 27,228 / 27,106 and 208,115 / 46,206 / 20,112 / 10,869 / 1,806 | reproduced | PASS | — |
| R10 | 403 block instances on **372** tools (234 added / 169 modifications) | report gives 403 / **159** modified tools without reconciling to 372 or the 234/169 split. Verified: 372 includes added tools; 169 instances fall on modifications | PARTIAL | REV-018 |
| R10 | Explain the 04-versus-05 relationship using the R1 definition | not possible without R1 | FAIL | REV-012 |
| R11 | `examples.jsonl` (≤30 real examples covering each reason code) | absent; examples exist only in report tables | **FAIL** | REV-020 |
| R11 | `clusters.parquet` | named `duplicate_clusters.parquet` | PASS (name differs) | — |
| R11 | ADRs 002 / 003 / 004 | one ADR | **FAIL** | REV-020 |
| R11 | Manifest runtime | `runtime_seconds: null` | PARTIAL | REV-006 |
| R11 | Report limitation "single anonymous client" | not stated explicitly | PARTIAL | REV-019 |
| R12 | Unit tests for trivial rule, collapsing, reversion, window, normalization | partial (no version-collapsing tests, because R1 is absent) | PARTIAL | REV-021 |
| R12 | Fixture covering **each** reason code | absent | **FAIL** | REV-021 |
| R12 | **Regression test asserting the R10 counts** | absent | **FAIL** | REV-021 |
| R12 | **Determinism test** (two runs, identical hashes) | absent as a test. Determinism was shown manually in the review rerun (06) | **FAIL** | REV-021 |
| Process | "If you hit an ambiguity … stop and list it" | R1 rule replaced with a narrower rule and never listed as a spec deviation needing approval | **FAIL** | REV-022 |
| Process | Run Python with `-I` | pipeline runs as `uv run python` without `-I` | PARTIAL | REV-022 |

## 3. New findings

### REV-012 — P1 — Version definition deviates from R1 (confirmed)

- **What the spec requires (R1):** use audit script 05's trivial rule, where
  description changes that differ only in numbers, dates or whitespace are
  trivial. Merge trivial states into the surrounding version and record their
  count and timestamps.
- **What was built:** `revisions.py:24-57` recognizes only the standalone
  "Offers N tools." counter. It classifies 0 changes as trivial, and every
  observed change becomes a version (`windows.py:83-89`).
- **Impact:** every k-count, window, cluster and diversity figure is computed
  under a definition the owner did not approve. Under the old 05 rule, about
  20,112 tools have ≥4 versions, against the 26,101 reported. The new
  diagnostics put 230,928 modifications in the digit-only class.
- **Correction (per D-03, "report both"):**
  - Implement R1 as the primary definition: version collapsing, trivial-state
    count and timestamps as transition features, and a target equal to the last
    substantive change.
  - Keep the current definition as `conservative_sensitivity`.
  - Report both side by side and reconcile them with 04/05 (R10 note).
  - Hidden characters stay substantive.
- **Tests:** unit tests for collapsing, for trivial-state features, and for the
  rule matching audit script 05 on fixtures.

### REV-013 — P1 — Flapping inside the window is not an exclusion (R3)

- **Required:** a window containing flapping (as defined in 04) is ineligible,
  with a reason code.
- **Actual:** only `flapping_indicator`, plus a sensitivity count (249
  four-version tools).
- **Correction:** add the window-level flapping check, validated against
  `04_tool_histories.py`'s definition, and document it.

### REV-014 — P1 — Representatives are not seeded random (R5 hard constraint)

- `clusters.py:151` and `statistics.py` take the lexicographically first
  identity.
- **Correction:**
  - Select a seeded random representative using `reproducibility.random_seed`.
  - Add `exact_cluster` and `normalized_cluster` columns, where the normalized
    cluster normalizes numbers to `<N>` and collapses whitespace over the
    version-sequence signature.
  - Report the pipeworx share after representatives.

### REV-015 — P2 — Cap scenarios and `cap_rank` incomplete (R6)

Add server caps {1, 3, 5, 10} and publisher caps {10, 50, 100}, applied to
representatives, and a per-tool `cap_rank` column.

### REV-016 — P1 — R7 context fields missing from `tool_eligibility.parquet`

Add these columns:
- `prior_flagged` (with the first-toolset block rule)
- `target_new_block`, `target_new_advise`, `target_hidden_chars`
- `annotation_coverage` (as a share)
- `history_start`, `history_end`, `duration_days`, `median_version_gap_days`

### REV-017 — P1 — Max-K rule not executed (R8)

`min_independent_clusters` is `null`. The owner must declare N, and the server
cap for this rule, **before** the run. Then report Max-K overall and per
source type.

### REV-018 — P3 — R10 block-finding reconciliation incomplete

Explain in the report how 403 instances on 372 tools splits into 234 on added
tools and 169 on modifications, and how the modifications map to the 159
modified tools. The underlying numbers reconcile; the report just doesn't show
it.

### REV-019 — P2 — Reason codes, overlap table and source splits incomplete (R3, R4, R9)

- Store **every** failed check per window, not only the first stop reason.
- Add the R9 overlap table.
- Split every headline count by source.
- State the "single anonymous client" limitation.

### REV-020 — P2 — Missing R11 outputs

- `examples.jsonl` (≤30 real examples covering every reason code)
- separate ADRs `002_version_definition.md`, `003_window_eligibility.md`,
  `004_duplicates_and_caps.md`
- manifest `runtime_seconds`

### REV-021 — P1 — R12 tests missing

- A fixture covering every reason code.
- A regression test that asserts the R10 counts on real data (opt-in, like the
  golden test).
- A determinism test: two runs with the same config give identical output
  hashes.

### REV-022 — P2 — Process deviation

The implementation replaced R1 instead of stopping and listing the ambiguity,
and the implementation report doesn't list the specification deviations. The
pipeline also isn't run with `python -I`.

## 4. Effect on earlier review work

- The earlier findings REV-001 to REV-010 remain valid.
- The reviewer's diagnostic remediation (implemented on 2026-11-27, still
  uncommitted, pending fresh independent review) is compatible with the
  specification. It reports the conservative definition's composition, which
  becomes the sensitivity arm under D-03.
- **Verdict unchanged: FAIL — REMEDIATION REQUIRED.** Implementing REV-012 is
  a core-pipeline change, so all counts must be regenerated and re-reviewed
  afterwards.
