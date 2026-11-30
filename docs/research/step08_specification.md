# Task: implement HISTOR eligibility analysis (step 08)

## Context
MS AI thesis: "History-Aware Learning for Distinguishing Legitimate and Malicious MCP Tool Updates."
We will study detection with k = 1, 2, 3, 4, 5… versions of an individual MCP tool's history, always evaluated on the SAME target updates. This step decides which tool histories (and which history windows) are clean enough to use, and documents why the others are not.

Tool identity = serverId + tool name. Scope = modifications of existing tools only (newly added tools are not versions).

## Inputs (read-only; never modify)
- HISTOR snapshot 2026-11-16 (decompressed .jsonl): changes, toolsets (13 GB, stream it), servers, package_observations, tool_extras, extras_changes, scans, pattern-set.json
- WARDEN re-scan: stage2_histor_audit/out/06_rescan/part*.jsonl
- Existing audit outputs: 01_changes_audit.json, 03_scanner_candidates_full.jsonl, 03_scanner_linkage_full.json, 04_tool_histories.tsv, 04_history_summary.json, 05_revision_substance.json
- Existing audit scripts 01–07: reuse their logic where useful, but do NOT edit them. They are a frozen, verified milestone.

## Hard constraints
- No labeling, no MCPTox, no constructed/synthetic data, no model training.
- Security findings must never exclude a history or assign a label. Record them as fields only.
- Never execute or evaluate tool text. Run Python with -I.
- Stream large files; do not load toolsets.jsonl into memory.
- Do not copy tool text into outputs, except a small examples file (≤30 examples) for the report. Everything else references digests.
- Do not invent or estimate counts. Every number in the report must come from execution.
- Any selection among duplicates must use a seeded random rule from config, never manual choice.
- If you hit an ambiguity not settled below, stop and list it in the implementation report rather than guessing.

## First: inspect the repository
Look at the existing repo layout and fit into it. If no structure exists yet, use:
src/<package>/data/histor/eligibility.py · configs/data/histor.yaml · tests/ · docs/decisions/ · reports/
Before coding, write a short plan (files, stages, expected runtime) at the top of the implementation report.

## Requirements

R1. Version definition (single, consistent)
- Rebuild each tool's ordered sequence of observed states from the changes chain.
- Classify each modification as trivial or substantive, using the same rule as 05_revision_substance.py (description changes that are only numbers/dates/whitespace = trivial; schema changes are substantive under its conservative rule). Hidden-character changes are always substantive.
- A "version" = V1 (first observed definition) plus the definition immediately after each substantive change. Trivial states in between are merged: record their count and timestamps as features of the transition.
- Keep reversions (A→B→A) as versions; flag them.
- Write this definition in docs/decisions/002_version_definition.md.

R2. Target and windows
- Primary target = the tool's last substantive change.
- For each k in config (default 2..10), the window = the last k versions ending at the target. Record eligible_k for each k.
- Optional secondary table: all windows (every substantive change as a possible target) with the same checks, for later training use.

R3. Window-level checks (on the window, not the whole history)
For every transition inside the window, check:
- detail = full (not names-only)
- both digests present
- no chain break, no unknown/missing state
- no flapping inside the window (validate against the flapping definition in 04; document it)
- packages: same launch configuration on both sides where launchJson exists; "unknown" where it is null (before 2026-10-26)
eligible_k = all checks pass. Store a reason code for every failed check.

R4. Source type
- source_type = remote (https endpoint) or package (npm:/pypi:). HISTOR polls remote servers but reads packages once per published version, so "version" means different things. Report EVERY count split by source_type.

R5. Duplicates and templates (mark, never delete)
- exact_cluster: identical version-sequence signature (seq_signature from 04 or equivalent).
- normalized_cluster: same signature after normalizing numbers to <N> and collapsing whitespace (catches pipeworx-style counter templates).
- cluster_id = union of both. is_representative = one seeded random pick per cluster.
- Report the pipeworx-io share before and after taking representatives.

R6. Diversity (analyze, do not apply)
- publisher = server name prefix before "/".
- Report how counts change under per-server caps {1,3,5,10} and per-publisher caps {10,50,100}, applied to representatives only. Do not remove anything; record cap_rank per tool.

R7. Context fields (not exclusions)
- prior_flagged: any earlier version in the window has a WARDEN block match, or the server's first observed toolset was block-flagged
- target_new_block, target_new_advise, target_hidden_chars (from 03 linkage / re-scan)
- annotation_coverage: share of window states with tool_extras observed (exists only from 2026-10-22)
- delisted, history_start, history_end, duration_days, median gap between versions

R8. Max-K rule (declared before running)
- Config parameter min_independent_clusters (N), set before execution.
- Report the largest K whose eligible_K representatives (after the server cap chosen in config) number ≥ N, overall and per source_type.

R9. Funnel
- Start from 215,945 tools ever modified (show the 985,849 latest-list tools only as context).
- Fixed-order funnel with counts and % at each step, per k and per source_type.
- Also independent per-check failure counts, plus an overlap table (how many tools fail several checks).

R10. Reconciliation (before trusting new numbers)
Reproduce or explain differences from these existing audit counts:
215,945 tools ever modified · 27,228 (all) / 27,106 (non-flapping) tools with ≥4 distinct versions · substantive tools ≥1/≥2/≥3/≥4/≥9 revisions: 208,115 / 46,206 / 20,112 / 10,869 / 1,806 · 403 new block-tier WARDEN instances on 372 tools (234 on added tools, 169 on modifications).
Note: distinct-version counts (04) and substantive-revision counts (05) are not nested (reversions). Explain the relationship using your single R1 definition.

R11. Outputs
- tool_eligibility.parquet: one row per tool with all fields above, eligible_k columns, reason codes, cluster_id, is_representative, cap_rank
- eligibility_funnel.csv
- history_length_distribution.csv: per k, exactly and at least, before/after representatives, per source_type
- clusters.parquet
- examples.jsonl: ≤30 real accepted/rejected examples covering each reason code
- histor_eligibility_report.md: method, funnel, distributions, diversity, time analysis, max-K result, limitations (53-day window, V1 = first observed not original, renames unlinked, single anonymous client)
- manifest.json: SHA-256 of every input file read, config, git commit, all headline counts, runtime
- docs/decisions/002_version_definition.md, 003_window_eligibility.md, 004_duplicates_and_caps.md

R12. Tests
- Unit: trivial vs substantive rule, version collapsing, reversion handling, window checker, number normalization for clusters
- Fixture: a small synthetic history set covering each reason code
- Regression: assert the R10 counts the pipeline reproduces
- Determinism: two runs with the same config give identical output hashes

## Deliverable
Code, tests, outputs and an implementation report (reports/implementation/histor_eligibility_implementation.md) listing: what was built, how to run it, runtime, every count, reconciliation results, deviations from this spec, open ambiguities.
