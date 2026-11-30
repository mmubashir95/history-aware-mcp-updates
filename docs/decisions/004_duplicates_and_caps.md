# ADR 004: Duplicates, representatives, independence and caps (R5, R6, R8)

Status: accepted by the owner on 2026-11-27; §1–2 revised by the owner after
the independent review (REV-026). Implemented in `clusters.py` and
`statistics.py`. Counts are from
`data/interim/histor/eligibility/r1-review-fixes-20261127/`.

## 1. Exact and number-normalized clusters

- **Question.** Which tools are duplicates of each other?
- **Decision.**
  - `exact_cluster`: signature of the ordered version-definition sequence in
    the tool's longest eligible R1 window.
  - `normalized_cluster`: the same after numbers become `<N>` and whitespace
    is collapsed in each canonical definition.
  - `cluster_id`: the transitive union over **every eligible window length**.
    Two tools are linked when any trailing window of the same length k
    (k = 2 up to the shorter tool's maximum) is identical, exactly or after
    normalization. `matching_methods` is `shorter_window` for a member linked
    only that way.

  Members are marked, never deleted.
- **Why.** The specification (R5) defines both. Normalization catches counter
  templates replicated across servers. Linking all window lengths makes the
  grouping valid for any fixed evaluation k: with the longest window alone,
  421 k=4 representatives (2.2%) shared their exact k=4 window with another
  representative, 403 of them across servers (review finding REV-026).
- **Alternatives considered.**
  - Codex's shared-any-state union (broader, and not specified).
  - The longest window only (the earlier rule; leaks duplicates at fixed k).
  - Separate clusters per k (one representative per k; representatives would
    then differ between k values, against the same-target design).
- **Effect on counts.** 123,594 clusters among k≥2 tools (125,409 with the
  longest-window rule); **18,288** cluster representatives at k≥4 (18,826).
  No two k≥4 or k≥5 representatives share an exact k-window.

## 2. Seeded random representatives

- **Question.** Which member represents a cluster?
- **Decision.**
  - One member per cluster, drawn with `random.Random(seed)` over clusters in
    `cluster_id` order, among the members with the cluster's longest eligible
    window, in identity order.
  - `seed` = `reproducibility.random_seed` = **42**, recorded in the manifest.
  - Members can have different window lengths; drawing among the longest
    makes the representative valid at every k any member supports.
- **Why.** The specification requires a seeded random rule, never manual
  choice.
- **Alternatives considered.** The lexicographic first member (Codex's
  original, which is not random).
- **Alternatives considered (draw pool).** All members (a short-window pick
  would leave the cluster unrepresented at larger k).
- **Effect on counts.** Two further real-data reruns gave byte-identical
  clusters and Max-K.

## 3. Primary independence unit: server-level groups

- **Question.** What counts as an independent tool group?
- **Decision.**
  - **Primary:** server-level groups. These are the connected components of
    tools that share a server or a duplicate cluster
    (`server_cluster_components`).
  - **Secondary:** seeded cluster representatives after a server cap of 5.
- **Why.** Same-server tools usually change in the same server event and come
  from one author. Splitting by cluster alone would leak siblings across
  train and test.
- **Alternatives considered.**
  - Clusters only.
  - Publisher-name prefix (a proxy, not a verified identity).
- **Effect on counts at k≥4.** **3,009** server-level groups, compared with
  18,288 cluster representatives and 8,671 representatives after the server
  cap of 5.

## 4. Caps analysis (R6, analysis only)

- **Question.** How do per-server and per-publisher caps change the pool?
- **Decision.**
  - Representatives are shuffled once with the same seed.
  - `cap_rank_server` and `cap_rank_publisher` record each tool's position.
  - Scenarios apply server caps {1, 3, 5, 10} and publisher caps
    {10, 50, 100}, plus a server-grouped unit. Nothing is removed.
- **Why.** The specification (R6) asks for this analysis on representatives
  without applying a cap.
- **Alternatives considered.** Applying a final cap now (an owner decision, not
  taken).
- **Effect on counts (k=4 representatives selected).**
  - Uncapped: 18,288.
  - Server caps 1 / 3 / 5 / 10: 3,136 / 6,669 / 8,671 / 11,392.
  - Publisher caps 10 / 50 / 100: 9,420 / 13,586 / 15,039.
  - pipeworx-io: 1 of 19,638 k≥4 tools, and at most 1 selected in every
    scenario.

## 5. Maximum history length (R8)

- **Question.** How far can the k-curve go?
- **Decision.** N = 300 and server cap = 5 (secondary unit), set in
  configuration before the run. Max-K is the largest k with at least N groups.
- **Effect on counts.**

  | Unit | Overall | Remote | Package |
  | --- | --- | --- | --- |
  | **Primary** (server-level groups) | **10** (329) | **10** (316) | **5** (319) |
  | Secondary (cap-5 representatives) | 13 (348) | 13 (344) | 6 (389) |

  Unchanged by REV-023/025/026 (previously 340 / 325 / 321 groups). At K+1
  the primary counts are 259 / 253 / 173.

## 6. Cluster file and cross-source clusters (resolved ambiguity #7)

- **Question.** Where are clusters stored, and how are clusters spanning
  remote and package tools counted?
- **Decision.**
  - `clusters.parquet` (one row per candidate tool) replaces the earlier
    `duplicate_clusters.parquet`.
  - A cluster can contain remote and package tools (the same tool published
    both ways). It has one representative, counted in that representative's
    source group, and it connects groups in each source group it touches.
- **Why.** One representative per duplicate cluster (R5), whatever its
  source.
- **Alternatives considered.** One representative per cluster and source
  group (would double-count cross-source duplicates overall).
- **Effect on counts.** Per-source representative counts can be lower than
  per-source cluster counts. Per-source server-level groups do not sum to the
  overall count: at k=5, remote 1,497 + package 319 = 1,816 against 1,805
  overall, because 11 groups span both.

## 7. Cluster-size check: keep all-k linking (decided 2026-11-30)

- **Question.** Because linking is transitive, can short shared windows
  (k=2) chain unrelated tools into very large clusters, undercounting
  independent groups and distorting Max-K and later splits?
- **Decision.** Keep linking at every window length, exact and
  number-normalized, including k=2 (§1).
- **Why.** Evidence from `reports/reviews/histor_step08_cluster_size_check.md`:
  - The largest clusters are single-publisher template copies: the ten
    largest (2,317 tools each, 30 clusters of that size) are one publisher
    (`io.github.sadri-dridi`) serving the identical two-version tool on 2,317
    servers.
  - Max-K is unchanged when only k ≥ 3 links are used: primary 10 / 10 / 5
    and secondary 13 / 13 / 6 (overall / remote / package).
  - Linking only at k ≥ 3 would stop grouping every two-version duplicate:
    k=2 representatives would rise from 123,594 to 205,305 (pipeworx-io from
    340 to 5,965).
  - Only 81 clusters (223 tools) separate among members with ≥3 versions
    when k=2 links are removed. The inspected cases are one operator or
    template under several publisher prefixes (e.g. `contact` across five
    prefixes, the `de.wo*` family), not unrelated tools.
- **Alternatives considered.**
  - Link only at k ≥ 3 (rejected: loses real k=2 duplication, no Max-K
    benefit).
  - Require non-trivial shared content (not needed: the 21 clusters linked
    only by short descriptions are template copies, e.g. `utc-time`).
- **Note: tool names.** Number normalization also applies to the tool name
  inside the canonical definition, so template siblings whose names differ
  only by a number are grouped (e.g. `http-100` … `http-511`,
  `crc8/16/32-ok`, `random-hex8/16/32`; 51 tools, one publisher). Accepted
  as conservative for leakage; no Max-K effect.
- **Note for the thesis.** 43 clusters hold 75,780 tools, about 36% of the
  208,966 k=2-eligible tools. Dataset size is therefore reported as
  representatives and server-level groups, not raw tool counts.
- **Effect on counts.** None (rule unchanged).
