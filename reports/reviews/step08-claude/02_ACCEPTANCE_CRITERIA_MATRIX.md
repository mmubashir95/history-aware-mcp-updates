# 02 — Acceptance Criteria Matrix

**Verification gap (REV-011):** the original Step 08 specification is not in
the repository. Criterion IDs and groupings follow Codex's
`histor_step08_acceptance_audit.md`. Requirement wording is reconstructed from
those IDs, ADR 002, `docs/methodology/data_preparation.md` and the owner's
review brief. Statuses apply to commit `835908d` and the artifacts in
`data/interim/histor/eligibility/`.

| Criterion ID | Requirement | Implementation evidence | Verification performed | Result | Finding |
| --- | --- | --- | --- | --- | --- |
| E01 | Validate snapshot files, row counts and checksums on the correct representation | `sources.py:41-89`; source baseline | Row counts recomputed (126,105; 166,645). Pipeline rerun from raw; local hashes compared with the baseline | PASS (local integrity). Upstream authentication of JSONL is not possible, and this is stated correctly | — |
| E02 | Candidate population: exact modified individual tools | `histories.py:19-60` | Independent parse: 215,945 identities, 544,244 items | PASS | — |
| E03 | Exact identity, chronology, digest linkage, unknown/missing state | `histories.py`, `index.py` | Independent per-event issue counts identical; adversarial sequences | PASS | — |
| E04 | Source type and package launch evidence | `metadata.py` | Launch differences decomposed by JSON path | PARTIAL: launch rule conflates observer runtime with server configuration | REV-003 |
| E05 | Change significance: trivial vs. substantive with documented rationale; numbers and dates not auto-trivial | `revisions.py` | Adversarial tests; full-population pattern classification | PARTIAL: rule is correct and conservative, but diagnostics omit the 42.4% digit-only class | REV-001 |
| E06 | Incomplete data handling; no fabricated continuity | `windows.py` | Independent reimplementation; A→?→C→D, A→B→C→? | PASS | — |
| E07 | Window selection: same target, actual predecessor, nested windows | `windows.py`, `validate.py` | 215,945/215,945 exact state agreement | PASS | — |
| E08 | Reversions and flapping preserved; indicators | `quality.py` | A→B→A→C, A→B→C→A; distinct definitions per window | PARTIAL: preserved correctly, but length inflation and the upstream cause are not reported | REV-005 |
| E09 | Exact duplicate and template grouping | `clusters.py` | Exact-definition clusters rebuilt independently (17,121 vs. 17,118) | PASS (algorithm) | — |
| E10 | Leakage grouping fit for splitting | `clusters.py` | Server ∪ cluster components: 2,821 vs. 17,118 | PARTIAL: clusters are finer than servers | REV-002 |
| E11 | Deterministic representative and cap scenarios | `statistics.py:205-296` | Code review; rerun of scenarios (see 06) | PASS (simulation only) | D-08, D-09 |
| E12 | Temporal distribution | report | Window spans recomputed (median 102 h) | PASS | — |
| E13 | Scanner coverage and new/persistent distinction; unscanned ≠ clean | `scanner.py` | Code review; upstream coverage recomputed (5.9%) | PARTIAL: rescan provenance and ruleset not reported | REV-004 |
| E14 | Annotation and optional-field coverage | `annotations.py`, `fields.py` | Code review; denominators checked against report | PASS with a material limitation | REV-009 |
| E15 | LLM classification coverage, not labels | `classifications.py` | Recomputed (0.9% / 0.4% both sides) | PASS | — |
| E16 | Distribution by length and source | `history_length_distribution.csv` | All lengths 2–20 reproduced exactly | PASS | — |
| E17 | Traceability to source records | parquet state references | Raw→output and output→raw traces (04 §9) | PASS | — |
| F01–F15 | Research report: provenance, rules, funnel, exact/cumulative counts, examples, diversity, limitations | `report.py`, the report | Every numeric claim checked against independent results | PARTIAL: numbers correct; interpretation gaps; non-diverse examples | REV-001, 002, 004, 005, 010 |
| G01–G09 | Tests and static checks | 59 tests, Ruff | Run independently: 59 passed; Ruff and format clean; diff check clean | PARTIAL: passing, but research-critical gaps and a dead duplicate implementation | REV-007, REV-008 |
| H | Full-dataset run and reproducibility | fresh run with cached index and rescan | Rerun from raw with index **rebuilt** (see 06) | PASS for index→statistics; scanner rescan not regenerated | 06 |
| I–J | Handoff, provenance and change set | implementation report, change-set JSON | Hashes checked against the commit | FAIL: 10 stale code hashes; report says no commit exists (comment-only drift) | REV-006 |
| R-1 | Minimum k, caps, grouping, uncertain policy | config `null` values | — | RESEARCH DECISION REQUIRED | 07 |
