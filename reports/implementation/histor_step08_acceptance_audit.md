# Step 08 acceptance audit

This is a working audit against the original Step 08 specification. It does
not constitute independent review or owner approval. The research report and
manifest remain provisional pending the remaining checks and corrections.

| Requirement | Evidence and outstanding limitation |
| --- | --- |
| Source and candidates (E01–E02) | Source manifest and row checks, local hashes and 215,945 modified identities documented in the implementation report. Compressed-file hashes cannot validate the available decompressed JSONL. |
| Source and chronology (E03–E04) | `metadata.py`, `histories.py`, output references and tests; source classification is based on current endpoint, and unknown package launch compatibility remains explicitly unknown. |
| Change significance (E05) | `revisions.py` retains uncertain edits; all 544,244 recorded modifications in this snapshot are substantive or uncertain. Repeated diagnostics identify 467 whitespace-only and 610 ISO-date-only description-pattern candidates, without calling them trivial. Broader triviality rules would need justified research approval. |
| Incomplete data and windows (E06–E07) | `windows.py`, source-derived event issues, nested-window validator and output decisions; independent review still needed for interpretation and edge cases. |
| Reversions and flapping (E08) | `quality.py`, tests, candidate indicators and sensitivity counts; causes are unknown unless evidence supports otherwise. |
| Duplicate grouping and selection (E09–E11) | `clusters.py`, `statistics.py`, cluster and scenario outputs; groups are conservative proxies and name prefixes are not verified publishers. |
| Time, security and coverage (E12–E15) | Report and companion records provide observed-time distributions, scanner, annotation, classification and selected-field evidence, including field availability by source. Eligible target annotation values were compared where both exact-time links were known; annotation-only changes are outside this count. |
| Feasibility and traceability (E16–E17) | Distribution CSV covers observed lengths and source categories; outputs retain window and change references, snapshot and cluster metadata, and manifest records configuration and code hashes. |
| Research report (F01–F15) | Generated report includes authentic source references, rule explanations, a nested funnel, exact and cumulative counts, the history-bound distinction and narrow text-pattern diagnostics. It does not give a specific observed example for every rule, and the ISO pattern does not establish a date edit is nonfunctional or detect all date formats. |
| Tests (G01–G09) | 59 tests and both Ruff checks passed after the hidden-character report update. Tests do not replace independent verification of research methodology. |
| Full dataset and reproducibility (H) | A fresh sequential run from raw validation through the report completed in 856.36 seconds, reusing the validated definition index and WARDEN rescan inputs. The 215,945 assembled records matched and the summary CSV/JSON outputs and report were byte-identical. |
| Handoff (I–J) | Implementation report and reproduction guide exist; update after final checks. Independent reviewer must form their own verdict. |
