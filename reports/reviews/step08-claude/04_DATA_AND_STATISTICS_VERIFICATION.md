# 04 — Independent Data and Statistics Verification

All "independent" numbers come from audit scripts that parse the raw snapshot
`data/raw/histor/2026-11-16` directly, using the standard library only and no
project code. They re-implement the ADR-002 rules from their written text.
Scripts: (session scratchpad, temporary, not retained).

## 1. Source integrity

| Check | Result |
| --- | --- |
| Snapshot `createdAt` | 2026-11-16T06:30:13Z. Change interval 2026-09-24 → 2026-11-16, **about 7.5 weeks** |
| `changes.jsonl` rows | 126,105 = manifest ✔ |
| `toolsets.jsonl` rows | 166,645 = manifest ✔ |
| Digests needed for candidate servers | 130,908, all found; 0 missing; no duplicate digest |
| Local hashes vs. Codex source baseline | recomputed in the pipeline rerun (see 06) |
| Upstream authentication | **Not possible** for JSONL: upstream SHA-256 values are for `.gz` files. `pattern-set.json`/`record-set.json` are verified directly. The signed tree head (Ed25519) was not verified. Codex states this correctly |
| Raw immutability | Local hashes match Codex's baseline (see 06). Raw files are mode 0700 and were not written by the pipeline |

Three properties must be kept apart:
1. Upstream authenticity: unverified for the decompressed files.
2. Local integrity since Codex's baseline: verified.
3. Reproducibility of derived outputs: verified (see 06).

## 2. Starting population

| Metric | Codex | Independent | Diff |
| --- | ---: | ---: | ---: |
| Modified tool identities (serverId + exact name) | 215,945 | 215,945 | 0 |
| Recorded modification items | 544,244 | 544,244 | 0 |
| Servers with ≥1 modified tool | — | 17,913 | |
| `names-only` server changes | 5,369 | 5,369 | 0 |
| Events with a duplicate modified name | — | 0 | |
| Case-insensitive name collisions within a server | — | 0 | |
| Null from/to digests | — | 4,720 / 5,205 | |

Identity checks: no case folding or normalization is applied anywhere. Renames
are not linked, consistent with upstream "a renamed tool is a removal plus an
addition". Duplicate names within a toolset resolve to `ambiguous_name`, and no
selected state used one.

## 3. Per-event reconstruction (all candidate × server-event pairs)

| Issue | Codex | Independent |
| --- | ---: | ---: |
| unresolved_state | 226,837 | 226,837 |
| names_only | 51,501 | 51,501 |
| server_chain_break_before | 17,834 | 17,834 |
| launch_configuration_changed | 34,715 | 34,715 |
| same_timestamp_ambiguity | 0 | 0 |
| summary/definition mismatch | 0 (implied) | 0 |
| Recorded modifications resolved present→present with differing hashes | — | 544,244 (100%) |
| Unrecorded definition change after a tool's target | — | 0 |

## 4. Eligibility distribution (unit: unique tool identity, one target each)

Each count is a **unique tool identity** with its single latest target. Windows
for different k are nested suffixes of one window, so these are not counts of
distinct target updates or of multiple windows per tool.

| Min k | Codex | Independent | Diff | Explanation |
| ---: | ---: | ---: | ---: | --- |
| 2 | 208,597 | 208,597 | 0 | exact |
| 3 | 49,870 | 49,870 | 0 | exact |
| 4 | 26,101 | 26,101 | 0 | exact |
| 5 | 17,618 | 17,618 | 0 | exact |
| 6 | 13,442 | 13,442 | 0 | exact |
| 10 | 9,269 | 9,269 | 0 | exact |
| 15 | 7,764 | 7,764 | 0 | exact |
| 20 | 7,589 | 7,589 | 0 | exact |

Per-tool agreement: target change ID, max eligible k and the full ordered
state list (change ID, side, definition hash) match for **215,945/215,945**
tools. k≥4 by source: remote 24,493, npm 1,397, pypi 211; this matches the
report.

## 5. Funnel and exclusion reconciliation

Population 215,945 → k≥2 208,597. All 7,348 k=2 exclusions are
`launch_configuration_changed` on the target. Reasons for k<4 among k≥2 tools:

| Reason, independent (k=4) | Count | Codex report |
| --- | ---: | --- |
| insufficient_history | 155,523 | W06 155,523 ✔ |
| unresolved | 15,374 | |
| names_only + unresolved | 1,566 | W03 1,566 ✔ |
| launch_changed + unresolved | 192 | |
| W02, unknown state (15,374 + 1,566 + 192) | 17,132 | W02 17,132 ✔ |
| chain_break | 7,214 | W04 7,214 ✔ |
| launch_changed at k=4 (7,348 + 2,627 + 192) | 10,167 | W05 10,167 ✔ |

The reasons overlap, and the report correctly says they must not be summed.

## 6. What the k≥4 population contains (new evidence)

| Measure (26,101 k≥4 primary windows) | Value |
| --- | ---: |
| Windows with 4 / 3 / 2 distinct definitions | 24,372 / 1,213 / 516 |
| Windows whose 3 transitions are all mechanical | **8,058 (30.9%)** |
| Windows with ≥1 non-mechanical transition | 18,043 |
| Strict subset: 4 distinct definitions and 3 non-mechanical transitions | **15,680** |
| Window time span, median / p25 / p90 | 102 h / 12.5 h / 539 h |
| Windows spanning ≤24 h | 9,188 (35.2%) |
| Transition classes (78,303 transitions) | desc text 18,346; digits-only 25,271; multi-field 14,316; input-schema-only 11,795; output-schema-only 7,961; case/punct 359; schema-digits 202; whitespace 53 |

"Mechanical" means that the definitions differ only in digit tokens,
whitespace, case/punctuation or ISO dates, with all other fields equal. It is
**not** a triviality or benign judgement. The strict subset is an upper bound
on "defensibly meaningful": description edits that only swap hex or commit
tokens (seen under `co.ainumbers`) still count as "text".

## 7. Duplicate, leakage and concentration

| k | Codex clusters | Independent exact-shared-definition clusters | Servers | Server ∪ cluster components |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 115,429 | 115,437 | 17,692 | — |
| 3 | 38,536 | 38,540 | 8,058 | — |
| 4 | 17,118 | 17,121 | 4,985 | **2,821** |
| 5 | 9,455 | 9,458 | 3,706 | — |
| 10 | 1,783 | 1,785 | 2,251 | — |
| 20 | 189 | 189 | 1,956 | — |

The numeric-template edges add almost nothing (3 extra merges at k=4). The
drop at long k is caused by exact cross-server clones:
- The 4 largest k≥4 clusters (1,857 / 1,849 / 1,849 / 1,848) are each one
  `io.github.pipeworx-io` tool name on about 1,850 servers.
- The next largest are 43-member clusters spanning `ai.trendsapi` and
  `ai.trendsmcp`.

Concentration:

| Population | Top prefix share | Top-10 prefix share |
| --- | --- | ---: |
| k≥2 | `io.github.sadri-dridi` 71,802 (34%; 2,317 servers; every one max k=2) | |
| k≥4 | `pipeworx-io` 7,428 (28.5%) | 41.9% |
| k≥20 | `pipeworx-io` 7,391 / 7,589 (97.4%) | |
| Strict k=4 subset | `co.ainumbers` 688 (4.4%); pipeworx absent | |

Strict k=4 subset diversity: 15,680 tools, 2,834 servers, 2,267 prefixes,
14,509 clusters, 2,558 server∪cluster components.

## 8. Scanner, classification and annotation coverage

| Evidence | k≥2 targets (208,597) | k≥4 targets (26,101) |
| --- | ---: | ---: |
| Local WARDEN rescan, both sides | 100% (Codex) | 100% |
| Upstream `scans.jsonl`, both sides | 12,245 (5.9%) | 8,352 (32.0%) |
| Upstream scans, all 4 window states | — | 7,482 |
| LLM `classifications.jsonl`, both sides | 1,865 (0.9%) | 104 (0.4%) |
| Annotation value known on both sides (Codex) | 45,962 (22%) | not reported |

No scanner or classification output feeds eligibility, which I verified in
`windows.py`/`assessment.py`. Unscanned is kept distinct from clean
(`scanner.py:88`, coverage `incomplete`). "Failed scan" is not represented,
because the rescan has no failure records and absence is treated as unscanned.

## 9. Source → output traces

- **Raw → output:** change 124624 (2026-11-16T03:51:58Z), server
  `00034a5ca672140d`, tool `ask_pipeworx_beta`. The before/after digests
  `sha256-DPQwBX…` / `sha256-6b29BJ…` are the k=2 states in
  `tool_eligibility.parquet`, and the independent reconstruction matches.
- **Output → raw:** `0151d319dec9b540/carton_add`, target 65168. The k=3 states
  [64573:before = `j+V809…`, 65168:before = `gKtGHm…`, 65168:after = `j+V809…`]
  are a genuine recorded reversion A→B→A. They are reproduced independently
  and resolved in `toolsets.jsonl`.
- **Exclusion:** `0021675471ebf25b/commit_slx`, target 100483, pypi. Excluded
  for a launch difference; package version 2026.8.14.2 on both sides, server
  version 4.1.6→4.1.8. See REV-003.
- **Mechanical churn:** `66c69ef54077bcf5/json_format`, k=5. The description's
  digit tokens alternate `03→1→02→1`.

## 10. Differences from Codex's reported results

None in any count Codex reported. The differences are omissions:
- the digit-only class (REV-001);
- server-level grouping and concentration shares (REV-002);
- the composition of launch differences (REV-003);
- upstream scan coverage (REV-004);
- distinct definitions per window (REV-005).
