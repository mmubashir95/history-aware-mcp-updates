# 08 — Codex Remediation Handoff

Scope: confirmed findings only. **No change to eligibility rules, labels or
data is authorized by this handoff.** Rule changes wait for the researcher
decisions in 07. The structural pipeline was independently reproduced, so
the **core table does not need to be rerun**. Only diagnostics, the report and
provenance need regeneration.

| Priority | Finding | Required correction | Regression test | Rerun | Affected outputs | Acceptance criterion |
| ---: | --- | --- | --- | --- | --- | --- |
| 1 | REV-001 | Add mechanical-pattern classes (digit-only, case/punct, whitespace, ISO, schema-digit, hex-token) over all modifications **and** per primary window k=2…5. Report "all-mechanical" and "≥1 non-mechanical" window counts next to structural counts. Keep all changes `substantive_uncertain` | Fixtures for each class; classification never changes `revision_kind` | `--revision-pattern-summary` (extended), report | `revision_pattern_summary.json`, report | Counts match the independent values: 230,928 digit-only; 8,058 all-mechanical k=4 windows; 15,680 strict |
| 2 | REV-002 | Report concentration (top-10 prefix and server shares per k), server ∪ cluster component counts, and largest-cluster composition (member servers and names). Relabel clusters as "minimum grouping". Add a server-grouped dedup scenario | Two same-server tools with disjoint definitions form one server group | `--summarize`, `--selection-scenarios`, report | distribution CSV, scenarios, report | k=4 components = 2,821; k≥20 pipeworx share = 97.4% |
| 3 | REV-006 | Regenerate the manifest and change set at the reviewed commit (or record the comment-only delta). Update the implementation report's commit statement | Manifest test: `working_code_sha256` equals HEAD blobs | `--write-manifest` only | `manifest.json`, change-set JSON, implementation report | All code hashes match `835908d` (or its successor) |
| 4 | REV-004 | Label scanner coverage as a local rescan. Record ruleset `sha256-s6KT…` and the scanner version in the manifest. Report upstream `scans.jsonl` coverage separately | Report prints ruleset and both coverages | report, manifest | report, manifest | Report shows 5.9% / 32.0% upstream coverage |
| 5 | REV-003 | Decompose `launch_configuration_changed` by JSON-path class (observer/image vs. supplied). Report counts. Leave policy pending D-04 | Image-only difference classified as `observer_runtime_changed` | assessment (diagnostic column), report | assessment, table, report | 903 / 97 / 5 / 4 / 2 / 1 path counts reproduced |
| 6 | REV-005 | Add distinct definitions per selected window. Cite the upstream per-session alternation note | A→B→A→B gives k=4 and 2 distinct | assemble, report | tool table, report | 24,372 / 1,213 / 516 split reproduced |
| 7 | REV-007 | Remove `eligibility.py` window logic, or delegate it to `windows.py`. Port its tests to `assess_windows` | Ported cases pass against `assess_windows` | none | code and tests | No duplicate window implementation |
| 8 | REV-008 | Add the six brief sequences as permanent tests on reconstructed events, plus a real-data golden sample of about 20 identities with expected targets and windows | as listed | none | tests | Tests fail if window semantics change |
| 9 | REV-010 | Choose report examples across distinct prefixes. Add changed-token summaries (no tool text) | Example selector returns ≥N distinct prefixes | report | report | Examples from ≥5 prefixes |
| 10 | REV-011 | Archive the approved Step 08 specification in `docs/` | — | none | docs | Criterion IDs resolvable |

REV-009 (annotation coverage) is a limitation pending D-12, not a remediation
item. After remediation, a fresh independent review of the new diff is
required.

## Addendum (2026-11-27): specification compliance

The owner chose to have the specification gaps implemented by Codex. Implement
REV-012 to REV-022 from `10_SPEC_COMPLIANCE_ADDENDUM.md`, in this order:

1. REV-012: R1 primary definition, with the conservative definition kept as
   the sensitivity arm.
2. REV-014: seeded representatives and exact/normalized clusters.
3. REV-013: window flapping.
4. REV-016: R7 fields.
5. REV-017: Max-K, after the owner declares N.
6. REV-019, REV-020, REV-015, REV-018 and REV-022.

Then regenerate all outputs into a new directory and request a fresh review.
REV-001 to REV-008 and REV-010 are already implemented by the reviewer
(uncommitted) and need independent re-review rather than reimplementation.
