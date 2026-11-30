# Step 08 implementation and review handoff

## Status and scope

**IMPLEMENTED — VERIFICATION INCOMPLETE.** Full-snapshot artifacts have been
produced, with the checks below. They remain provisional: not every acceptance
criterion or generated artifact has an independent end-to-end reproduction, and
research decisions and independent review remain open. No labels, attacks,
training, or changes to raw source data were introduced.

The goal is to assess observed individual-tool histories, not to assert that
observed changes are complete real-world release histories. The snapshot is
`data/raw/histor/2026-11-16`. Prior audit inputs were reused from the supplied
`stage2_histor_audit/out`; their historical methodology is distinguished from
the new eligibility methodology in the research report. Existing audit index
and shards were reused rather than regenerated unnecessarily.

## Approach and decisions

The pipeline now validates source data, identifies exact server/tool identities
with recorded modifications, reconstructs observations and retains source
references. It checks per-window continuity and latest-target predecessor,
conservatively handles unknowns and recorded launch differences, groups exact
and numeric-template relationships, and records scanner, annotation and field
coverage separately from eligibility. Structural eligibility and simulated
selection are separate. See `docs/decisions/002_histor_eligibility.md` and
`docs/methodology/data_preparation.md` for rules and reproduction commands.

All 544,244 recorded modifications were classified substantive or uncertain;
the narrow recognized counter rule matched none. Thus these counts are not a
claim that all events are meaningful changes. The older audit's broad numeric
heuristic is not used to collapse potentially security-sensitive changes.
Publisher counts are server-name-prefix proxies, source type is inferred from
current endpoint metadata, and similarity-based leakage groups are approximate,
not proof of statistical independence. Uncertain package configurations remain
unknown. Minimum independent cluster threshold, caps and maximum experimental k
remain research decisions. Gzip manifest checksums cannot authenticate the
available decompressed JSONL; local byte hashes provide a later-change baseline.

## Outputs and reconciliation

The assembled eligibility Parquet contains 215,945 candidate identities and
544,244 modifications. Validation returned 208,597 eligible k=2 identities.
Cumulative eligible counts and approximate cluster counts are k=3: 49,870 /
38,536; k=4: 26,101 / 17,118; k=5: 17,618 / 9,455; k=10: 9,269 / 1,783;
k=20: 7,589 / 189. The maximum structural length is 1,007. Source and publisher
caveats above apply. See `reports/data_quality/histor_eligibility_report.md`
and `data/interim/histor/eligibility/history_length_distribution.csv` for full
distributions, exclusions, scanner coverage, diversity and limitations.

Core artifacts are `data/interim/histor/eligibility/tool_eligibility.parquet`,
`duplicate_clusters.parquet`, `eligibility_funnel.csv`, `exclusion_reasons.csv`,
`history_length_distribution.csv`, `selection_scenarios.json`,
`annotation_change_summary.json`, `revision_pattern_summary.json`, and
`manifest.json`, plus source-derived history and companion assessment, scanner,
annotation, field and classification Parquet files. The manifest hashes raw
local bytes and identifies the specific selected inputs and artifacts; its
status remains `verification_incomplete`. Generated data and reports are local
and ignored by Git; provide them separately to the reviewer when appropriate.

The original audit's methods reproduced 27,228 tools with at least four
unique definitions, 27,106 after its flapping rule, 20,112 with at least four
versions using its substantive heuristic, 228,627 trivial events and 403 new
block-tier finding instances affecting 159 tools. These numbers are not
consecutive stages of the new eligibility funnel.

## Actual verification

| Check | Result |
| --- | --- |
| `UV_CACHE_DIR="$TMPDIR/histor-uv-cache" uv run --locked pytest -q` | 59 passed after the hidden-character report update |
| `UV_CACHE_DIR="$TMPDIR/histor-uv-cache" uv run --locked ruff check .` | passed |
| `UV_CACHE_DIR="$TMPDIR/histor-uv-cache" uv run --locked ruff format --check .` | passed, 67 files |
| Full source validation | Manifest row counts matched; local source hashes recorded; gzip hashes are not compared to decompressed bytes |
| Final manifest generation | Current local raw bytes matched the saved baseline; artifact hashes recorded |
| Full tool table validation | 215,945 identities, 544,244 modifications, 208,597 k=2 eligible |
| History reconstruction, offset index versus original index | 215,945 records identical; 1,915,430 server-transition entries |
| Repeated assessment and clustering | 215,945 assessment records identical; 215,945 cluster records identical; offset-index cluster comparison also identical |
| Offset-index selected field coverage | 723,128 selected-state records matched earlier index results |
| Repeated annotation and classification coverage | Each matched all 723,128 selected-state records |
| Repeated scanner coverage | All 215,945 candidate records matched |
| Reassembled eligibility table | All 215,945 records matched |
| Repeated distributions, funnel, exclusions and selection scenarios | Byte-identical to the earlier outputs |
| Scenario diversity | All 44 updated scenarios, including selected server, publisher-prefix and repository-reference counts, matched their fresh-run counterparts byte for byte |
| Repeated prior research report | Byte-identical before the later report enhancements |
| Fresh sequential reproduction | Passed from raw-source validation through report generation using the validated index and prior rescan; 215,945 assembled records matched, and funnel, exclusions, distribution, scenarios and the then-current report were byte-identical. Wall time 856.36 seconds. |
| Annotation-value change analysis | 5,929 changed, 40,033 unchanged and 162,635 unknown among 208,597 eligible target pairs; a repeat on fresh-run inputs matched byte for byte. The updated report was also reproduced byte for byte. |
| Text-pattern analysis | All 544,244 recorded modifications resolved. There were 467 description-only whitespace-pattern candidates and 610 description-only ISO-date-pattern candidates; a repeat on the fresh histories matched byte for byte. Both remain substantive or uncertain. The first scan took 89.80 seconds. |
| Hidden-character presence | Among eligible target pairs, presence was introduced in 5 and removed in 3; it was present on both sides in 51. Presence on both sides does not establish whether the characters changed. The report matched its independently regenerated copy. |
| Report summary reconciliation | The 11 displayed exact and cumulative distribution rows matched the distribution CSV after the report update |
| Offset index against earlier index | 1,809,885 definition rows and occurrence counts matched; 100 offset references checked against source |
| `git diff --check` | passed; untracked files require review separately |

The original-index repeated reconstruction took 177.52 seconds wall time. The
optimized offset-index reconstruction took 258.49 seconds wall time. Earlier
unoptimized offset runs were stopped after excessive runtime; their partial
Parquet files must not be treated as completed outputs. No whole-pipeline
runtime, comprehensive peak memory or test coverage percentage was measured.
The offset cache's byte limit covers serialized records; decoded memory can be
larger. The earlier 7.3 GB derived index was moved to
`$TMPDIR/histor-step08-legacy-definitions-31d13d9f.sqlite` (temporary, not retained), owner-only,
and may be cleaned by the system. Its SHA-256 is
`31d13d9f62c0846f69fb763c564a8c8a5096462ce8c8d4f9f625a5383d58adc0`.

## Acceptance and remaining limitations

| Area | Evidence and remaining work |
| --- | --- |
| Provenance, candidates, reconstruction | Full source checks, candidate reconciliation and exact history comparisons above; compressed upstream hashes cannot verify local decompressed files. |
| Definitions, windows, reversions, unknowns | ADR, implementation and tests; full table validator checks selected references and nested windows. Independent scientific review still required. |
| Source type and launch | Inferred current source and observed launch evidence are retained; unknown launch compatibility and historical source changes require caution. |
| Revision significance | Conservative uncertain classification; manual assessment is required before claiming meaningful substantive histories. |
| Duplicates, diversity, coverage | Full outputs and repeated cluster, field, annotation, classification and scanner comparisons; 44 cap scenarios include selected diversity counts. Groups and publisher prefixes remain proxies. |
| Report and outputs | Added rule explanations, nested funnel, exact counts, exclusion examples, field coverage by source, update-interval distribution, annotation-value changes and narrow whitespace/ISO-date pattern counts. Other date formats and semantic document classification are not covered. Annotation-only changes without a selected tool modification are outside the annotation comparison. |
| Reproducibility | A fresh sequential run beginning with source validation matched the assembled table and statistics, and its later annotation comparison and updated report also matched. It reused the validated offset index and scanner rescan rather than rebuilding them. |
| Tests and static checks | All current tests and configured Ruff checks passed; coverage not measured. |
| Independent review and acceptance | Not performed. Claude must form its own verdict; owner approval of scientific decisions remains outstanding. |

## Change set and independent-review handoff

The exact tracked and untracked working-tree change set is available with
`git status --short --untracked-files=all`, `git diff`, and by inspecting the
listed untracked paths; `reports/implementation/histor_step08_review_change_set.json`
records the current HEAD, tracked-diff hash and each changed file's content hash.
No commit or revision represents the complete changes.
Tracked changes include `AGENTS.md`, `README.md`, `configs/data/histor.yaml`,
`docs/methodology/data_preparation.md`, `pipelines/prepare_histor.py`,
`pyproject.toml`, the existing eligibility module, and pipeline tests. New
files include ADR 002, `uv.lock`, focused HISTOR source, change, index, history,
revision, window, assessment, metadata, clustering, scanner, annotation, field,
classification, statistics, output, validation, manifest and report modules,
and corresponding unit/integration tests. Preserve pre-existing user changes.

For review, use the source and output locations above and the full command
sequence in `docs/methodology/data_preparation.md`; run `uv sync --group dev`,
`uv run pytest`, `uv run ruff check .`, and `uv run ruff format --check .`.
The audit-rescan path is the researcher-supplied `06_rescan` directory; set the
configurable paths as documented. Compare the original audit methodology and
counts rather than expecting them to equal the new funnel. Review predecessor
preservation, unknown boundaries, launch handling, conservative revision
classification, clustering, scanner identity/coverage, source hashes and
report claims. Inspect the complete untracked change set and reproduce stages
where feasible. No independent review verdict or owner acceptance is asserted.
