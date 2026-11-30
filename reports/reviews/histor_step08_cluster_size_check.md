# HISTOR Step 08: cluster-size and chaining check (read-only)

- **Inputs:** `data/interim/histor/eligibility/r1-review-fixes-20261127/`, which contains:
  - `clusters.parquet`, `tool_eligibility.parquet` and `max_k.json`, all verified against that run's `manifest.json`;
  - `servers.jsonl` from snapshot 2026-11-16, used for publisher name prefixes.
- **Mode:** read-only. No code, configuration or output was changed; this file is the only new file. Python was run with `-I`, and no tool text was executed.
- **Date:** 2026-11-30.
- **Analyst:** Claude. Note that the same agent implemented the all-k cluster rule (REV-026), so this is not an independent review of that rule.

## 1. Verdict

**KEEP CURRENT RULE** (all-k exact + number-normalized linking).

None of the decision criteria for changing the rule is met:

- **Max-K is unchanged** when k=2-only links are removed: primary 10 / 10 / 5 and secondary 13 / 13 / 6, overall / remote / package (§5).
- **No top-10 cluster splits into unrelated publisher groups.** All ten are one publisher (`io.github.sadri-dridi`) whose identical two-version tool template is deployed on 2,317 servers. Removing k=2 links breaks each into 2,317 singletons of that same publisher. This happens only because the members have no third version, not because of chaining (§3–4).

**The k ≥ 3 alternative would be harmful.** It would stop grouping every duplicate that has only two versions:

| At k=2 | All-k rule | k ≥ 3 rule |
| --- | ---: | ---: |
| Clusters / representatives | 123,594 | 205,305 |
| pipeworx-io representatives | 340 | 5,965 |

**Genuine chaining is rare.** Of the 6,116 multi-member clusters, only 81 have members with ≥3 versions that separate without k=2 links (223 tools in total). In the 20 where the separated parts carry different publisher prefixes (18 of them size 2), the inspected cases share an identical recent template across related or white-label publishers. This is duplication, not unrelated tools (§4, §6).

## 2. Size distribution (eligible tools, k ≥ 2)

There are 123,594 clusters covering 208,966 tools.

| Cluster size | All: clusters | All: tools | Remote: clusters | Remote: tools | Package: clusters | Package: tools |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 117,478 | 117,478 | 70,395 | 70,395 | 47,083 | 47,083 |
| 2–5 | 5,897 | 12,691 | 5,373 | 10,135 | 1,996 | 2,556 |
| 6–20 | 125 | 1,076 | 121 | 1,016 | 21 | 60 |
| 21–100 | 51 | 1,941 | 51 | 1,941 | 0 | 0 |
| >100 | 43 | 75,780 | 43 | 75,780 | 0 | 0 |

How to read the table:

- Size is the cluster's total size.
- Per-source rows count the clusters that contain at least one tool of that source, and only that source's tools.
- 1,489 clusters mix remote and package tools, so they appear in both source columns.

**The 43 clusters over 100 tools:**

| Size | Clusters |
| ---: | ---: |
| 2,317 | 30 |
| 1,848 | 1 |
| 1,847 | 1 |
| 362 | 1 |
| 361 | 1 |
| 243 | 6 |
| 158 | 1 |
| 118 | 2 |

By publisher, 31 belong to `io.github.sadri-dridi`, 10 to `io.github.pipeworx-io` and 2 to `com.a2awire`. Every one of the 43 is single-publisher. In 42 of them every member has exactly 2 versions; the remaining one mixes 2- and 3-version members.

## 3. Top-10 largest clusters

The 30 clusters of size 2,317 are tied; the ten below are the first ten in `cluster_id` order. All ten share these properties:

- size 2,317, on 2,317 distinct servers;
- 1 publisher (`io.github.sadri-dridi` ×2,317);
- all remote;
- every member has max k = 2;
- the shortest shared window that links them is **k = 2**, which is also each member's full window;
- 2 shared-window links (an exact k=2 link and a normalized k=2 link to the same members).

| # | cluster_id (prefix) | Tool name (all members) |
| ---: | --- | --- |
| 1 | `02fb407615e3` | `utc-time` |
| 2 | `0c18b819a393` | `playwright-url-ok` |
| 3 | `0fa5a031aa5c` | `status-catalog` |
| 4 | `130730bb25bf` | `compatibility` |
| 5 | `1adae8523801` | `memory-key-count` |
| 6 | `1c27bc20a9ea` | `calc-eval` |
| 7 | `2afb2b38d95f` | `agent-ads-index` |
| 8 | `3987aa8ad69e` | `iana-zones` |
| 9 | `43a8f60727a4` | `timezone` |
| 10 | `4a20c895125b` | `people-search-index` |

Example members of cluster #1: `0025a5e89bdff232/utc-time`, `0058326bf8f3553c/utc-time`, `00625c17c1863a22/utc-time`.

## 4. Chaining test

**Top 10.** For each cluster I rebuilt the link graph: one shared-window group per identical trailing window, exact or normalized, at each length k.

- Both of each cluster's links are k=2 links, and both are "k=2-only", because no member has a k ≥ 3 window.
- Removing k=2 links gives 2,317 singletons, all from the same publisher.
- All members carry the same two definition hashes. The split therefore reflects short histories, not bridges.
- **Classification: REAL DUPLICATION** (one publisher's template copied across servers) for all ten.

**Population.** Of 6,116 multi-member clusters, 3,892 split when k=2 links are removed. Most of these splits are clusters of 2-version tools, which have no k ≥ 3 window at all. Restricting to members with ≥3 versions, **81 clusters (223 tools)** separate:

- 61 are of size 2;
- the largest is `093e6be97652` (15 tools, `get_agent_wallet_status`, all `io.github.robertoyanguas-ops`), which splits into groups of 14 + 1.
- In 20 of the 81, the separated parts have disjoint publisher-prefix sets (18 of size 2, plus one each of size 14 and 5). Inspected:
  - `f15aaf272ecb` (`contact`, 5 tools): `com.radar-cnpj`, `net.gradetv`, `com.pontofato`, `net.hookpulse` and `online.pageaudit` all serve the identical last two definitions (`6a9419ae…`, `320985c4…`), the same "write to the people behind the product" template.
  - `976b0cbb909c` (`lookup_product`, 14 tools): the `de.wo*` family (`de.wotablet`, `de.wogrill`, `de.wospeicher`, `de.woebike`, …) serves identical definitions (`576a5bc9…`, `39b081b8…`).

  These are one operator or template under several name prefixes. The publisher prefix is a proxy, so "disjoint publishers" here does not mean unrelated tools.

## 5. All-k links vs k ≥ 3 links

Both versions use the same exact + normalized rule, seed 42, the same longest-window representative draw and the same cap order. My replication of the all-k version matches the pipeline exactly: 0 mismatches in `cluster_id`, `representative` and `selection_order` over 215,945 tools.

**Overall counts by k:**

| k | Clusters / reps, all-k | Clusters / reps, k ≥ 3 | Server groups, all-k | Server groups, k ≥ 3 | Cap-5 reps, all-k | Cap-5 reps, k ≥ 3 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 123,594 | 205,305 | 12,152 | 16,884 | 45,209 | 61,551 |
| 3 | 42,516 | 42,610 | 5,800 | 5,826 | 17,923 | 17,968 |
| 4 | 18,288 | 18,324 | 3,009 | 3,016 | 8,671 | 8,699 |
| 5 | 9,806 | 9,821 | 1,805 | 1,810 | 4,914 | 4,929 |
| 6 | 5,612 | 5,618 | 1,171 | 1,172 | 2,966 | 2,970 |

**Max-K (N = 300, server cap 5):**

| Unit | All-k: All | All-k: Remote | All-k: Package | k ≥ 3: All | k ≥ 3: Remote | k ≥ 3: Package |
| --- | --- | --- | --- | --- | --- | --- |
| Primary (server-level groups) | 10 (329) | 10 (316) | 5 (319) | 10 (329) | 10 (316) | 5 (320) |
| Secondary (cap-5 representatives) | 13 (348) | 13 (344) | 6 (389) | 13 (348) | 13 (344) | 6 (391) |

At K+1, both versions have 259 / 253 / 173 primary groups.

**Clusters split by removing k=2-only links:** 3,892 of 6,116 multi-member clusters. Only 81 of them involve members with ≥3 versions.

## 6. Hand inspection

**Method.** For the three largest clusters, I drew three random member pairs with seed 7. Description excerpts are ≤100 characters, and digests are truncated.

**Clusters #1–3 (`utc-time`, `playwright-url-ok`, `status-catalog`).** In all 9 pairs, both tools have exactly the same two-version window:

- the same definition hashes, e.g. `utc-time`: `a3bc00e62194…` → `319230852737…`;
- different toolset digests (different servers);
- the same description, for example:
  - "Current UTC timestamp.";
  - "Check whether a URL can be opened. No browser is launched.";
  - "Short catalog of common HTTP status codes."

Pairs inspected:
- `91520fa568b4bdf6`/`4180597c51e3d076`, `b1c69eb995b1c9c8`/`156db112f41d53d4` and `1e949a3e750eec17`/`f2648831d33bcc7a` (`utc-time`);
- `295770a7d11d4ba6`/`a456fe2bd6c2de54`, `18ee01451b888448`/`e7430b3ec80155f2` and `5d4b6ab005d8d1c5`/`0fac7919d2cf1c60` (`playwright-url-ok`);
- `250fc19ae3384ba0`/`c2dab15c9ede71d0`, `bb8d07a7d870a4a3`/`1db02648e71b43f9` and `6ad2e63c22686dec`/`283ccc522d61df1a` (`status-catalog`).

**Judgement:** these are genuinely the same tool history, a single template deployed per server.

**Extra: the largest long-member split (`093e6be97652`, `get_agent_wallet_status`).**

- Two pairs share the full 4-version window (exact and normalized): `b0c6f1159cc20ce4`/`9d2671db0de747d0` and `014d70fd92922b77`/`ddeea0afab9ec3c2`.
- The third pair (`b801b0a292c97814`, max k 5, and `5e61b4f6f8a7961d`, max k 4) shares only the last 2 versions, after diverging earlier.
- The same publisher and the same evolving template ("Inspect an agent's account ledger: remaining free trial calls (out of 5)…").

**Judgement:** a shared recent history, appropriate to group for leakage purposes.

**Trivial shared windows.** 21 clusters (2,408 tools) are linked only by windows whose descriptions are all shorter than 30 characters. The top 5 distinct clusters by tools linked:

| Cluster | Tools | Link | Tool names | Publisher(s) | Description length |
| --- | ---: | --- | --- | --- | --- |
| `02fb407615e3` | 2,317 | exact k=2 | `utc-time` | sadri-dridi | 22 |
| `cd26d9712d53` | 45 | normalized k=2 | `http-100` … `http-511` | sadri-dridi | 20 |
| `83a5c6d888a0` | 3 | normalized k=2 | `crc8-ok`, `crc16-ok`, `crc32-ok` | sadri-dridi | 26 |
| `275ce18eaccf` | 3 | normalized k=2 | `random-hex8`, `random-hex16`, `random-hex32` | sadri-dridi | 19 |
| `72b75fbedd71` | 3 | exact k=2 | `add_record_comment` | `com.quintadb`, `ru.quintadb` | 26 |

- The exact links are real copies.
- The three normalized links merge tools whose names differ only by a number. Number normalization also applies to the tool name inside the canonical definition (e.g. `http-511` and `http-300`, "Meaning of HTTP 511."). These are template siblings from one publisher, so grouping them is conservative for leakage, but they are not literally the same tool. This affects 51 tools and does not change Max-K.

## 7. Limitations

- **Trivial-window test.** It only checks description length (<30 characters). "Schema-only identical defaults" were not detected separately.
- **Publisher identity.** Publisher is the name prefix from current `servers.jsonl`. It is a proxy, so related operators under different prefixes (e.g. `de.wo*`, `com.quintadb`/`ru.quintadb`) look like different publishers.
- **Tied top 10.** The ten largest clusters are tied at 2,317. I picked them in `cluster_id` order, and the other 20 ties have the same structure by construction (§2 publisher sets). Hand inspection covered 9 pairs in 3 clusters plus 3 pairs in one chained cluster, not every member.
- **Link counts.** These count shared-window groups (identical trailing windows), not individual tool pairs. Pair counts in 2,317-member clusters would be about 2.7 million per cluster.
- **Not independent.** The analysis reuses the pipeline's `normalized_definition` and read-only `DefinitionStore`, so the normalized rule is exactly the pipeline's. My replication was validated against the pipeline's IDs, representatives and cap order, but it is not an independent re-derivation of normalization. Normalized texts were compared by SHA-256 of each normalized definition.
- **Method:** the scripts were run from `.venv/bin/python -I`:
  - `cs_extract.py` (window-state hashes via the read-only index, 499,485 states);
  - `cs_analyze.py` (link graph, size distribution, top 10, all-k vs k ≥ 3, Max-K);
  - `cs_inspect.py` (large, multi-publisher and chained clusters; hand inspection);
  - follow-up one-off queries.

  They live in the session scratchpad (session scratchpad, temporary, not retained) and are untracked.
