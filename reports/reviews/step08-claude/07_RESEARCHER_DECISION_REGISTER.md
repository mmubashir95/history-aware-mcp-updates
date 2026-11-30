# 07 — Researcher Decision Register

None of these decisions has been made by the reviewer.

**Decided by the owner (2026-11-27):** D-03 is to report both definitions. The specification's R1 trivial-merging rule is primary, and the conservative every-change definition is the sensitivity analysis. **Still required before rerun:** a value for N (`min_independent_clusters`) and the server cap used by the R8 Max-K rule. The recommendations are
advisory. Evidence references point to 04 and 03.

| ID | Decision | Evidence | Alternatives | Trade-offs | Reviewer recommendation |
| --- | --- | --- | --- | --- | --- |
| D-01 | Minimum and primary history length | k≥4: 26,101 structural, 15,680 strict, about 2,821 server∪cluster groups. k≥5: 17,618 structural | k=3 / k=4 / k=5 primary | Higher k gives fewer groups and more concentration | Keep k=4 primary. Report k=3 and k=5 as sensitivity |
| D-02 | Maximum experimental k | k≥10 is dominated by pipeworx; 97.4% at k≥20 | cap at 5, 6 or 8 | Long k mostly adds one publisher's churn | Cap at k≤6 unless strict-subset diversity supports more |
| D-03 | Treatment of uncertain and mechanical revisions | 42.4% of modifications are digit-only; 30.9% of k≥4 windows are all-mechanical | (a) count all, as now; (b) count only non-mechanical changes toward k; (c) keep all but stratify | (b) loses numeric security edits; (a) inflates history | (c) now, plus a manual semantic sample. Do not auto-declare trivial |
| D-04 | Launch-configuration policy | 903/939 differences are observer image, 97 observer version; 918/939 coincide with package version bumps | block all (current); block only supplied args/env/pins; treat as unknown | Upstream says "compare lists launched alike". Blocking removes 14.7% of package candidates | Block supplied-config changes; mark observer-only changes as unknown, not blocked |
| D-05 | Oscillation and session alternation | 1,729 k≥4 windows have <4 distinct definitions; upstream documents per-session alternation | keep; exclude A↔B flapping; require ≥k distinct | Exclusion might drop a real reversion attack | Require ≥3 distinct definitions in k=4, as a sensitivity analysis |
| D-06 | Split grouping unit | clusters 17,118 vs. server∪cluster 2,821 at k=4 | cluster; server; server ∪ cluster; publisher prefix | Finer grouping leaks sibling tools | server ∪ cluster as the minimum; test the prefix level |
| D-07 | Minimum independent groups | `minimum_independent_clusters: null` | e.g. ≥1,000 groups per split | Needs label and attack availability | Set after the labeling feasibility check |
| D-08 | Publisher and server caps | 44 scenarios exist; pipeworx is 28.5% of k≥4 | server cap 5/10; prefix cap 50 | Caps reduce dominance and size | Server cap ≤5 plus prefix cap; report the effect |
| D-09 | Duplicate representative selection | lexicographic first identity in the cluster | random seeded; most-recent; diverse-by-server | Lexicographic order is arbitrary but deterministic | Seeded random with a recorded seed |
| D-10 | Unknown launch compatibility | 39,073 package targets unknown, still eligible | include; exclude; stratify | Exclusion halves the package data | Include and stratify |
| D-11 | Incomplete security evidence | upstream scans cover 5.9% of k≥2 targets; LLM classifications 0.9% | rely on the local rescan; rescan everything with the upstream ruleset | Ruleset provenance | Record the rescan version. Never use scans as labels |
| D-12 | Annotation-only updates in scope? | invisible to the definition digest; 78% of target annotations unknown | out of scope (current); add an extras-change target stream | Scope versus attack coverage | Explicitly declare out of scope, or plan a separate experiment |
| D-13 | Semantic assessment before labeling | no confirmed-substantive changes exist | proceed as is; manual sample; LLM-assisted rubric with human audit | Cost versus validity | Run the manual stratified sample (about 200 windows) before labeling |
