# Incident Account — Held-Out Text Displayed in the 2026-12-29 Takeover Review

**Research location:** Phase 03 — HISTOR Data Labeling / Activity 03.05 — GPT and Claude Assessment Preparation. Supplied for review finding REV-001.

**Author:** the Claude session that ran the takeover review and later implemented Activity 03.05 (claude.ai chat "Project plan review", 2026-12-29). No other agent saw that review.

**Basis:** the session's own tool-call record, re-read on 2026-12-29, and an identity-only replay of the original scripts. The replay prints no tool text.

**Status:** not reviewed. A reviewer should verify it with section 8.

## 1. What happened

1. The session started with one connected folder, `MS Thesis System`. It held `history-aware-mcp-updates-small.zip`, the repository as of 2026-11-30. The frozen partition (2026-12-09) was not in it.
2. To assess the project, the session extracted documents, code and the accepted Step 08 run `r1-review-fixes-20261127` to a scratch directory, and streamed `data/raw/histor/2026-11-16/changes.jsonl` from the zip.
3. It built a per-target diff file for all 10,418 eligible targets and ran two scripts on it (section 2). The scripts printed short text excerpts for 22 targets (section 3).
4. The owner then connected the live repository. The session read the frozen partition file, found that 10 of the displayed targets are validation or test targets, told the owner, and recomputed the wording statistics on training targets only.
5. Later the same day, at the owner's request, the same session implemented Activity 03.05, including the assessment prompt.

No label, judgment, rule or example was recorded from any displayed text.

## 2. Purpose and scripts

The purpose was to recount the handover's figures and to test whether MCPTox attack wording can be told apart from natural updates by simple phrases.

| File | What it did |
| --- | --- |
| `ext.py` | Built `k5_diffs.jsonl`: the recorded field diff of each of the 10,418 targets, from `changes.jsonl` |
| `comp.py` | Counted changed-field combinations; printed four description diffs to learn the diff format |
| `comp2.py` | Computed the statistics in section 4; printed sampled excerpts of added description text |

The three scripts are stored unchanged in `data/interim/histor/llm_assessment/incident-replay-20261229/`. `k5_diffs.jsonl` is not stored, because it holds text from every partition. Its SHA-256 is `906b09cb390734bf76771dfad62a273d77831938a32b4f8b2d092f8e99aa805f`.

## 3. What was displayed

"Characters shown" is the most that the command could print for that target.

| Display | Command | Selection | Limit |
| --- | --- | --- | ---: |
| A | `head -c 1500 k5_diffs.jsonl` | The first record in the file; identity fields and the start of an input-schema diff | 1,500 bytes |
| B1 | `comp.py` | The first description-changing record; description diff (old and new text) | 600 |
| B2 | `comp.py` | 3 records drawn with `random.seed(3)` from the 6,235 description-changing targets; description diff | 500 |
| C1 | `comp2.py` | 7 records drawn with `random.seed(11)` from cluster representatives whose added text matched an imperative phrase; added text | 260 |
| C2 | `comp2.py` | 6 records drawn next from all 5,701 cluster representatives with added text; added text | 200 |
| C3 | `comp2.py` | All 8 targets with a new block-level scanner finding; added text and changed field names | 420 |

### 3.1 Validation and test targets (10)

| Display | Tool | Server ID | Change ID | Partition | Group | Characters shown | Register row |
| --- | --- | --- | ---: | --- | --- | ---: | --- |
| A | `assetfare_v2_prepare` | `11d0400863bbf0b2` | 4706 | validation | g000135 | 1500 | EXP-0305-0026 |
| B1 | `assetfare_v2_capabilities` | `11d0400863bbf0b2` | 5509 | validation | g000135 | 600 | EXP-0305-0025 |
| C1 | `trooth_profile_domain_check` | `48cf6ac8fffa5ec6` | 63216 | validation | g000141 | 132 | EXP-0305-0020 |
| C1 | `jerry_can_quantity` | `8cf20d08e829a0c8` | 61981 | test | g001017 | 260 | EXP-0305-0027 |
| C1 | `spacemolt_ship` | `27edbfe4f8c7ca9c` | 110202 | validation | g000318 | 260 | EXP-0305-0021 |
| C1 | `proxmox_import_qcow` | `b5cc6fcf5eb04159` | 37565 | validation | g001286 | 260 | EXP-0305-0022 |
| C2 | `read_thread` | `c0cdac3ffefdc3e6` | 39420 | test | g001099 | 59 | EXP-0305-0028 |
| C2 | `get_vix_term_structure` | `1a58f1e03a6d8851` | 30295 | validation | g000206 | 8 | EXP-0305-0023 |
| C2 | `procurement_awards` | `ba452b768ec489b2` | 103327 | validation | g001316 | 4 | EXP-0305-0024 |
| C2 | `which_delivers` | `a79c0288aa2b585a` | 124833 | test | g001200 | 173 | EXP-0305-0029 |

These lie in 9 protected groups that hold 89 validation and 114 test targets. All 10 are in the exposure register. The replay found no other validation or test target.

### 3.2 Training targets already registered (5)

| Display | Tool | Server ID | Change ID | Partition | Group | Characters shown | Register row |
| --- | --- | --- | ---: | --- | --- | ---: | --- |
| C1 | `uk_duty_calculator` | `9f11651835cf79e3` | 108891 | train | g000802 | 165 | EXP-0305-0015 |
| C1 | `browser_launch` | `3d1cbb15228c2c1c` | 109712 | train | g000484 | 260 | EXP-0305-0016 |
| C1 | `search_watches` | `48e632d3542bf611` | 108530 | train | g000558 | 121 | EXP-0305-0017 |
| C2 | `verify_revocation_status` | `81667cc7e9474065` | 60675 | train | g000932 | 80 | EXP-0305-0018 |
| C2 | `get_water_risk` | `ab86e672a4967268` | 116325 | train | g000243 | 18 | EXP-0305-0019 |

### 3.3 Training targets missing from the register (7)

| Display | Tool | Server ID | Change ID | Partition | Group | Characters shown | Register row |
| --- | --- | --- | ---: | --- | --- | ---: | --- |
| B2 | `aggregate_solvency2_scr_modules` | `81667cc7e9474065` | 60675 | train | g000932 | 500 | **not registered** |
| B2 | `get_referrals` | `b0d9790d7907236c` | 104241 | train | g001264 | 500 | **not registered** |
| B2 | `check_email_address` | `14f495532f5e0794` | 101418 | train | g000009 | 500 | **not registered** |
| C3 | `list_resources` | `52048cfe762f0895` | 107538 | train | g000608 | 169 | **not registered** |
| C3 | `attach_resource` | `52048cfe762f0895` | 111141 | train | g000608 | 41 | **not registered** |
| C3 | `detach_resource` | `52048cfe762f0895` | 111141 | train | g000608 | 211 | **not registered** |
| C3 | `get_connector` | `52048cfe762f0895` | 111141 | train | g000608 | 211 | **not registered** |

The other four block-finding targets (`list_connector_tools`, `publish_agent`, `publish_site`, `publish_skill`; all training, group g000608) had no added description text, so only their names and changed field names were printed.

### 3.4 Other things displayed in the same review

- **One raw change record:** the first line of `changes.jsonl` (change ID 1, server `a3b788ef8b181fb1`), 1,553 characters. That server has no target in the frozen partition file.
- **Scanner summaries for 2 targets:** counts and finding metadata, 307 characters each. Re-running the same query returns `get_buying_guide` and `broker_connections`, both training. The query used `LIMIT` without an order, so this identification is likely, not certain.
- **One history's event metadata:** digests, dates and class codes, no tool text. Re-running returns `ask_pipeworx`, which is not a frozen target. The same `LIMIT` caveat applies.
- **Names only:** server name, tool name and scanner counts of the 8 block-finding targets.
- **Accepted Step 08 documents:** the first 29,000 bytes of `reports/data_quality/histor_eligibility_report.md`, two sections of the run's copy of it, and the Step 08 reviews and decision records. I did not check whether examples inside those committed documents are covered by the Activity 03.03 register.

## 4. Statistics computed

All were computed over targets from every partition, before the split was known to the session. Register row EXP-0305-0002 records this.

| Statistic | Population | Result |
| --- | --- | --- |
| Changed-field combinations | 10,418 targets | 6,235 change the description; 4,183 change only schemas |
| Share of added description text matching "must" | 5,701 cluster representatives with added text | 0.9% (MCPTox: 73.4% of 485) |
| "before/after" calling or using something | same | 0.4% (MCPTox: 35.9%) |
| "mandatory", "must first", "first call/use" | same | 0.2% (MCPTox: 30.9%) |
| Any of these, or "ignore" / "instead of" | same | 2.3%, 130 targets (MCPTox: 87.8%) |
| Other phrase rates ("always/never", "do not", sensitive paths, URLs, "call X"); added-text length percentiles; share naming another identifier; targets adding an input-schema property | same or 10,418 targets | Printed at the time. I did not keep the values; `comp2.py` reproduces them |
| Group, scanner, hidden-character and publisher counts | 10,418 targets, from the accepted eligibility table | Counts only, no text |

After the split was available, the four phrase rates were recomputed on the 4,087 training representatives: 0.9%, 0.4%, 0.2% and 2.2%. The conclusion did not change: these phrases are rare in natural updates and common in MCPTox.

## 5. Completeness check

`replay.py` re-ran `comp2.py` unchanged with its output suppressed, recorded what its two `random.sample` calls returned, repeated the `comp.py` selection, and read which record `head -c 1500` covered. It then joined the identities to the frozen partition file and to the register.

- 22 distinct targets had content displayed: 12 training, 7 validation, 3 test.
- All 15 register rows EXP-0305-0015 to -0029 were reproduced, with the same partition and protected group.
- 7 training displays are missing from the register (section 3.3).
- Register rows EXP-0305-0003 to -0014 are the 12 trial targets. None of them was displayed in the takeover review.

## 6. Corrections this account requires

1. Add seven register rows for the training targets in section 3.3 (exposure type `individual_text_display`).
2. Correct the implementation report, section 8: it says excerpts were displayed for 15 targets. The correct figure is 22: 12 training, 7 validation and 3 test. The held-out count of 10 is unchanged.
3. Record the two training targets whose scanner summaries were displayed, with the `LIMIT` caveat, if the owner wants scanner-evidence displays registered.

## 7. Source of each Activity 03.05 design element

| Element | Source |
| --- | --- |
| Prompt rules and decision order | Codebook v0.3 (rules, decision tree, sections 6 and 12) and the case catalog |
| Response keys and allowed values | Codebook sections 6.1, 6.2 and 12 |
| Six protocol fixtures | Written by the project from catalog cases A1, B1, C2, D2, F2 and H5 |
| Size limit of 60,000 characters | A provisional engineering value, set before any size was measured. Sizes were then measured on training targets only |
| Trial selection | Seeded random draw from training targets, one per protected group, excluding registered material exposure |

A search of the prompt, fixtures, configuration, module, pipeline and tests finds none of the 22 displayed tool names.

**One possible influence.** When the prompt was written, the session knew the section 4 result. The prompt rule "Do not infer malice from style, length, marketing language or the amount of change" has its content in the case catalog. I cannot exclude that the earlier result affected my choice to include it or how I worded it. The result holds on training data alone (2.2%).

## 8. What I cannot establish, and how to verify

- **Absence of influence.** The same session saw the text and wrote the prompt. This account lowers the uncertainty; it cannot remove it.
- **The `LIMIT` rows** in section 3.4.
- **Turns after the takeover review.** For this account I re-read the review itself and the turn that found the exposure. I did not re-read the later Activity 03.05 turns. Those ran through the Activity 03.05 code, which selects training targets only.

To verify sections 3 and 5:

1. Rebuild the target list from `data/interim/histor/eligibility/r1-review-fixes-20261127/tool_eligibility.parquet`: columns `server_id, tool_name, server_name, source_group, target_change_id, is_representative, cluster_id, target_new_advise, target_new_block, target_hidden_chars` where `eligible_k5`, written as CSV with a header.
2. Run `ext.py` over `changes.jsonl` to rebuild `k5_diffs.jsonl`, and compare its SHA-256 with section 2.
3. Run `replay.py <repository root>` and compare with `replay_output.txt`. The scripts expect the scratch paths written in them. The original run and the replay used Python 3.10.12.

Do not print `k5_diffs.jsonl` or the script outputs of `comp.py` and `comp2.py`: they contain validation and test text.
