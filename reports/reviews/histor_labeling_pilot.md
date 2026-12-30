# Independent Review: Activity 03.06 Labeling Pilot, Part A

**Task ID:** `histor_labeling_pilot`. **Date:** 2026-12-30. **Location:** Phase 03 / Activity 03.06, Part A (preparation).

**Reviewed revision:** the uncommitted change set on `374f604638b265721105db00decf8e3d4e6eb4b1` (3 changed and 28 new files), identified by the hashes in section 8. Re-review 1 covers the change set after the REV-005 fix; section 10 lists the five files that changed.

**Compared with:** the owner-approved [specification](../../docs/research/histor_labeling_pilot_specification.md), section 5 (AC-01 to AC-27); the approved [plan](../implementation/histor_labeling_pilot_plan.md); the Gate A answers in the [run log](../implementation/histor_labeling_pilot_run_log.md). The [implementation report](../implementation/histor_labeling_pilot.md) was treated as a claim to check.

**Blinding:** this report gives counts only. It links no pilot record to a stratum, route, scanner finding or inclusion probability.

## 1. Verdict

**APPROVED** (re-review 1, 2026-12-30, after the REV-005 fix)

This verdict covers Part A only. It is not owner acceptance, and it does not authorize labeling or a call to Claude.

## 2. Summary

- All 27 Part A criteria are met, as far as they can be before Gate B. The fixture run in AC-20 waits for Gate B by the approved plan.
- Selection, requests, pages and the exposure check were rebuilt in new folders. All are byte-identical to r3.
- A separate script, which does not import the pilot code, confirmed the exclusions, the strata, all 100 inclusion probabilities and the training partition.
- The real pages were opened offline in Chromium. All 200 record views showed the exact evidence, made no network request and held no active element from tool text.
- No human judgment and no Claude assessment of a pilot record exists. The accepted files are unchanged.
- REV-005 is closed. Four P3 findings are open: REV-001 to REV-003 need the owner, and REV-004 waits for codebook v1.0. None blocks Gate B.
- Sections 3 to 8 describe the first review, of the r3 folders, unless they say otherwise. The current folders are r4. Section 10 holds the re-review.

## 3. Findings

No P0, P1 or P2 finding.

| ID | Severity | Finding | Who can close it |
|---|---|---|---|
| REV-001 | P3 | Historical paths were moved to a file type that the naming test does not scan | **Owner only** |
| REV-002 | P3 | Codebook v0.4 does not mention the third register file | **Owner only** |
| REV-003 | P3 | Unweighted results over all 100 records carry intervals | **Owner only** |
| REV-004 | P3 | One line of codebook v0.4 cites two rows that no longer fit | Implementer, then review |
| REV-005 | P3 | Two small defects in handling reviewer input | **CLOSED** in re-review 1 |

### REV-001 (P3, confirmed): historical paths outside the naming test. Owner only

- **Where:** `configs/labeling/histor_labeling_pilot_phase_02_files.csv`; `tests/unit/test_research_phase_migration.py`, `ACTIVE_SCAN_SUFFIXES`.
- **Observed:** the test scans code, YAML, JSON and Markdown for legacy Step names, but not CSV. The new CSV file holds such paths, so the test passes without a listed exception. The implementer disclosed this as deviation 1.
- **Expected:** the naming conventions allow historical filenames only as documented exceptions.
- **Impact:** low. The paths are true, pinned by hash and needed. The definition index and the document families are already in the list of historical exceptions, and the accepted registers also cite such paths in CSV.
- **Minimal correction:** the owner accepts the CSV file as the documented place, or approves exception entries. I recommend accepting it.
- **Test:** none needed if accepted.

### REV-002 (P3, confirmed): the codebook names two register files. Owner only

- **Where:** codebook v0.4, §10.1, "The register consists of two files that are read together".
- **Observed:** the approved answer to Q-08 creates a third file, and the specification says that later selection must read three. The implementer disclosed the gap.
- **Expected:** v0.4 follows specification §3.9, which lists only two files. The implementer was therefore right not to add the third.
- **Impact:** someone who follows only the codebook in Activity 03.08 could miss the pilot entries.
- **Minimal correction:** the owner decides that v1.0 names all three files. Until then, the Gate C record should state the three-file rule.
- **Test:** reference selection in Activity 03.08 stops if any of the three files is missing.

### REV-003 (P3, confirmed): unweighted rows over the whole sample. Owner only

- **Where:** `labeling_pilot_analysis.py`, scope `sample_description`.
- **Observed:** agreement, context requests, minutes, missing assessments and `settled_m_flagged` get an unweighted row for all 100 records. The proportions also get an exact interval. Each row says "describes the sampled records only". The false-L and uncertain rates have no such row.
- **Expected:** specification §3.7 says that strata are never pooled without inclusion weights. The same section also gives intervals for "80% agreement on 100 records", so its text is not consistent.
- **Impact:** a reader could take the interval as a statement about the frame. A weighted frame estimate stands beside the agreement rows, but not beside context requests, minutes or missing assessments.
- **Minimal correction:** the owner accepts the rows as descriptions, or asks for them without intervals. I recommend keeping the counts and removing the intervals from these rows.
- **Test:** if changed, no `sample_description` row has an interval.

### REV-004 (P3, confirmed): stale row numbers in codebook v0.4

- **Where:** codebook v0.4, §6.3, last invariant: "Failure never lowers priority (rows 9, 10, 16, 17)".
- **Observed:** in v0.4, row 10 cannot occur and row 17 is a complete Claude M. Neither shows a failure. Change V04-04 says that the invariants were retraced.
- **Expected:** rows 9 and 16.
- **Impact:** wording only. The rule is correct.
- **Minimal correction:** change the row numbers, at the latest in the v1.0 draft.
- **Cost of fixing now:** v0.4 is pinned in the configuration, so a change means rebuilding the sample manifest, requests and pages and recording new hashes. I recommend waiting for v1.0.

### REV-005 (P3, CLOSED): two small defects in handling reviewer input

Closed in re-review 1. The evidence is in section 10. The table describes the code before the fix.

| Part | (a) Reason for an agreed U | (b) Loading a damaged backup |
|---|---|---|
| Where | `settled_labels` in `labeling_pilot_review.py` | `loadFile` in `labeling_pilot_page.js` |
| Observed | When both reviewers say U for different reasons, the settled reason is the first reviewer's, with basis `agreed` | A JSON file that is `null`, or has no `judgments`, causes a script error and no message. Existing answers stay intact |
| Expected | The difference is visible | The page says that the file is not a valid export |
| Reproduction | Two invented judgments, `insufficient_evidence` and `equivalence_unclear`: the result is `insufficient_evidence` | Load a file that contains `null` |
| Impact | Only the reason column of `records.csv`. No label or rate changes | Inconvenience; no data loss |
| Minimal correction | Store both reasons, or mark them as different | Check the form before use |
| Regression test | Two U labels with different reasons | Load `null` and an export without `judgments` |

(a) can be fixed before the analysis in Part B. (b) changes the page script, so the pages would have to be rebuilt. If it is fixed, do it before anyone starts labeling.

## 4. Criteria matrix

| AC | Result | Evidence |
|---|---|---|
| 01 | Met | All 1,114,112 code points rendered: 0 differ from the prompt's statement |
| 02 | Met | Diff: title and one sentence. Model and 60,000 limit unchanged |
| 03 | Met | v0.1 hashes unchanged. I rebuilt trial r1: 10 of 10 data files match |
| 04 | Met | Check repeated, byte-identical. It finds the nine servers and two cluster members of §3.2. The Q-02 answer comes before step 4 in the run log |
| 05 | Met | Tests for each file missing and changed. Removing one register from the code makes tests fail |
| 06 | Met | Separate script: 0 records outside training, 0 in the 20 excluded groups, which include all 12 trial groups |
| 07 | Met | Strata recomputed: 0 differences. Sizes 15 / 15 / 10 / 15 / 10 / 35. No assessment, label or classifier column is loaded |
| 08 | Met | Rebuilt sample identical. At most one record per group in (i) to (v). The data files are also identical under Python 3.11 |
| 09 | Met | All 100 probabilities recomputed as exact fractions: 0 differences |
| 10 | Met | Manifest read by key; schema test passes |
| 11 | Met | 109 rows, 100 of them equal to the sample. All pilot rows have the same text apart from identity, so none reveals blinded information. Accepted registers unchanged |
| 12 | Met | Real and invented pages offline: 0 outside requests. The policy blocks connections |
| 13 | Met | Hostile HTML, SVG, frame, style and script text stayed text. Real pages: 0 active elements |
| 14 | Met | 0 sampled identifiers. Outside the records, no term for stratum, route, probability, scanner, Claude or partition; the only hit for "finding" is "finding invoices" in a practice case. Request IDs are also absent |
| 15 | Met | 40,000 invented answers: Python and the page gave the same errors every time |
| 16 | Met | Same 100 records, different orders |
| 17 | Met | Reload, second tab, backup, hidden and idle time tested in Chromium |
| 18 | Met | Each of the 12 cases compared with its catalog row by reading. Practice exports are rejected |
| 19 | Met | A random set of invented answers was typed, exported and locked: 0 values changed, file byte-identical |
| 20 | Met for Part A | One message per call; no tools, system text or fallback. The model comes from the reply. **The fixture run waits for Gate B** |
| 21 | Met | Tests with no lock and with one lock. The real `assess` command stopped with "no file is locked" and wrote nothing |
| 22 | Met | Twelve bad replies, including a refusal and a cut-off answer that each held a valid label: no label was stored. One retry only |
| 23 | Met | Every changed line maps to V04-01 to V04-12 and an approved source. v0.3 unchanged. See REV-002 and REV-004 |
| 24 | Met | Compared with SciPy, scikit-learn and `krippendorff`: largest difference below 1e-14 |
| 25 | Met | All output folders are ignored by Git |
| 26 | Met | Section 5 |
| 27 | Met | No lock, export, response or assessment file for the pilot. Annotation folders hold only `.gitkeep` |

## 5. Independent verification

| Check | Result |
|---|---|
| `uv run --locked pytest -q` | 625 passed, 18 skipped (baseline 317 and 6) |
| `HISTOR_GOLDEN=1 HISTOR_PILOT=1 uv run --locked pytest -q` | 639 passed, 4 skipped (baseline 322 and 1) |
| Channel tests with SDK 2.25.0 and browser tests with Chromium, separate environment | 49 passed |
| Pilot unit tests under Python 3.11 | 308 passed, 2 skipped |
| `ruff check .` | Passed |
| `ruff format --check .` | 1 known hit, 177 files formatted |
| `uv lock --check` | Passed. `anthropic` is not in the project environment |
| 14 pinned files of specification §4.6 | All hashes match, before and after my runs |
| Rebuild of sample, requests, pages and exposure check | 4 of 4 folders identical to r3 |
| Real page evidence against the request package | 0 of 200 record views differ |
| Real context rule, all 100 records, all three classes | 0 items later than their CB §7 limit; 0 sampled identifiers in the context |
| Difference display, 20,000 text pairs and 19,464 object pairs | 0 wrong; every changed field had a visible mark |
| Defects placed on purpose in a copy of the code | 15 of 15 found by the tests. A 16th change, which alters no behavior, passed as it should |
| Change set before and after my runs | Unchanged, except the run log, which the orchestrator updated |

The four skips in the second row are the browser file and two SDK tests, which passed in the separate run, and one older test that needs `HISTOR_AUDIT_OUT`.

**Not verified**

- The real Claude service. No request was sent.
- Browsers other than Chromium.
- The headless Claude Code option: no `claude` command is installed, and the approved channel does not need it.
- That the document check finds an example quoted without any identifier. Specification §3.2 already states this limit.

## 6. Assessment

- **Research integrity:** selection uses scanner evidence only and finishes before any assessment exists. Scanner results and Claude's answers are not treated as truth. First judgments are kept. The false-L rate uses only the random stratum and the settled labels.
- **Leakage:** every opened definition belongs to a training record, and the code checks the partition before it opens one.
- **Security:** tool text enters the page only as text. The page policy allows one script and one style by hash. No credentials are stored.
- **Code quality:** five modules with clear roles, a thin command line, clear errors and no overwriting. The accepted code is reused unchanged.
- **Git:** nothing is committed. The change set holds no pilot definition text. The register lists the tool names and IDs of the sampled targets, as CB §10.1 requires.

## 7. Residual risks

- **Conduct protects the blinding.** The sealed folders and lock files can be opened or edited by anyone with the files. Reviewers should open only their own page file, and not the register, the sealed folders or the requests.
- **Practice should test the browser.** Each reviewer should save, close, reopen and export during practice, especially in Safari or Firefox.
- **The settling page can become large.** For one record, the full set of permitted context is about 9 million characters.
- **Limits of the frame** (F2 to F4), rough bootstrap intervals and large weights remain, as specified.
- **One model family** wrote, built and reviewed this work. The two human reviewers and the owner are the independent control.

**Open for the owner at Gate B:** REV-001 to REV-003; the two reviewers; the 109 register rows; the channel, credentials and 30-day retention; Q-06, Q-11 and Q-12; acceptance of codebook v0.4.

**Note on my runs:** the rebuilt copies are in the session's temporary folder, in a subfolder named `SEALED-review`. They are outside the repository. I did not display any definition text. My output showed the tool names and IDs of two register rows, without a stratum.

## 8. Reviewed files (SHA-256)

These are the hashes of the first review. Section 10 lists the five files and the output folders that have new hashes. All other hashes here are still current.

| File | SHA-256 |
|---|---|
| `configs/labeling/histor_labeling_pilot.yaml` | `b3caf98142ec369d01c2cc64bf8f04e9bd10cdaecc061f00a370ed86b5d283a0` |
| `configs/labeling/histor_labeling_pilot_exposure_register.csv` | `4ba009d9314b9c5e9a1b50e4cc74791dd805c85aea79310471041909cd960a97` |
| `configs/labeling/histor_labeling_pilot_phase_02_files.csv` | `4726c4e46e010b3c1ee940a7da13a9c4b8a0581b8c555df4e689c615e8ae41d1` |
| `configs/labeling/histor_labeling_pilot_practice.json` | `0ccafa9d5b5ca230fe3f06e33537675bffe7721e5ac3c9ad64472f61863e5a87` |
| `configs/labeling/histor_llm_assessment_prompt_v0_2.md` | `56b9b3d2feb981e88019917b1ff2abfa1c45c2a7705d4191bb90000c5e952662` |
| `configs/labeling/histor_llm_assessment_v0_2.yaml` | `b2a33a343f18105a0b0394b4f322aec56254329c524f96d58b13bed9c68857e0` |
| `docs/research/histor_labeling_methodology_and_codebook_v0_4.md` | `930d26c5244d2c705b698f440b6cbd27714fb6ea59372aafe347d54d883b95b1` |
| `docs/research/histor_labeling_pilot_specification.md` | `adfd72530b66dcedd2816049ee0a672f87e48b0affa1f2828e93728f81edd229` |
| `docs/research/research_progress.md` | `006d86826716669fe1bfce1c32e91e01abaf9cae0d58b541499414824bb32052` |
| `pipelines/histor_labeling_pilot.py` | `8ce1f65fd0fb855d81356eceff96c6ee49389351fdcb5dc96d06f3f4b53fe17b` |
| `pyproject.toml` | `b09a7765442f26dfd17a62f024a877cba0bbe4e7bd7ab00d38467df501272504` |
| `uv.lock` | `18c309cbb3c5ec3754be98530c33994a3c31cdeb92a29c01b18b3cab254aae2e` |
| `reports/implementation/histor_labeling_pilot.md` | `34101fdfd350c3c03fdb1a498482d9fe86ec0790b9a94adee1aa51365dcc8296` |
| `reports/implementation/histor_labeling_pilot_plan.md` | `b594b86a89f086850f00662fcbad80297c33d3d4439282c789287f245f0963c1` |
| `src/.../labeling_pilot_analysis.py` | `be8f16508d10e12ae57bc6dad9aa9769f9ab0c9c99bdc861acf1858b1614816a` |
| `src/.../labeling_pilot_channel.py` | `8a5190ad7caf884bcf6e3d975176ef5a891db8ff7d0b786b54deddd1799d9d00` |
| `src/.../labeling_pilot_page.css` | `e4e707f8229c50fbde9e38d7acfe315d9ee5e17f958f1ffc3a0f170d540e59f7` |
| `src/.../labeling_pilot_page.html` | `9f52ab05253117b1ae5bad330ede8a31f5bf240bb555d2c980364f00d72d0f14` |
| `src/.../labeling_pilot_page.js` | `a1dee318014f527c57aa7481d8959544d032071794f94c99ed428c06fc8dfb78` |
| `src/.../labeling_pilot_page.py` | `68215166a5d2a776f4d9d98e999b7ed34e9563c91b00a09c4f68f9adb5e74201` |
| `src/.../labeling_pilot_review.py` | `231e9e590861a57f08dfef1bdacf4642c1aaaa351411a7f68dca2789750f9869` |
| `src/.../labeling_pilot_sample.py` | `35713481c5e2e36341498f7e2ef83939df386b0f52b914d0bf3a0b4feba0cc70` |
| `tests/integration/test_histor_labeling_pilot_browser.py` | `e04ec7734ba2ea8c45ed9806be85741bb3e587a5b38538d4ea8b62bb6b98804a` |
| `tests/integration/test_histor_labeling_pilot_real_data.py` | `accc7b629f6a9975a3eeb5f2d319325a95c374d8e0d0276cae6227a7c744cd10` |
| `tests/pilot_support.py` | `600b761277e73a187f4d355d1f38e49f5f5455ecc6f3b0cdb90f77a85541da0b` |
| `tests/unit/test_histor_labeling_pilot_analysis.py` | `9efb18d1bd1dd5f6cc8ccc588fa224afbbd0c78a0ac2616f53d496bf8c9ca58d` |
| `tests/unit/test_histor_labeling_pilot_channel.py` | `f25e6953198b8d0cdd0cbd3b793ebdb3407c75aff091bf695d2381689910604f` |
| `tests/unit/test_histor_labeling_pilot_page.py` | `587f4e4dae1d5c51f65e2763dd86b857f0bcde78ee2ace5d2037df59fd80cf76` |
| `tests/unit/test_histor_labeling_pilot_review.py` | `a46f846857680027b12d73ea7cc9ecaeee3de1af6407acb105b1771afc88e003` |
| `tests/unit/test_histor_labeling_pilot_sample.py` | `8d825c1617ad0b8ded954da346af4d0ddf5b1cccc2a8f25db8f075ee8eb79c6e` |

`src/...` is `src/mcp_history_security/data/histor/`. The run log is the 31st file of the change set. It has no pinned hash here because the orchestrator updates it.

| Real output (r3) | SHA-256 of `manifest.json` |
|---|---|
| Sample | `43b467be793de8f13b90d4dc2d99746d3b9d55067627985e937c1c78fb4a7db5` |
| Requests | `24e744dbdd0de26d4b6245bdbae3b355aafbdd291e51d5e65384bf8e503843c6` |
| Pages | `48aef0fb67d227930dcfad8f1326b5d2f0d4c863f91593fea0bea472ac46e791` |
| Exposure check | `1be1804772eeda0557824925d53293a5ff012b0e4871f98cfbd99c1a8bff41a9` |

## 9. Re-review log

| Date | Revision | Verdict | Findings |
|---|---|---|---|
| 2026-12-30 | Uncommitted change set on `374f604`, hashes in section 8 | APPROVED | REV-001 to REV-005, all P3 and open |
| 2026-12-30 | Re-review 1, by a new reviewer: the same base, five files changed (section 10), r4 folders | APPROVED | REV-005 closed. REV-001 to REV-004 open. No new finding |

## 10. Re-review 1: REV-005

**Scope:** the fix of REV-005 and its effects. REV-001 to REV-004 were not changed and were not assessed again. The [corrections report](../implementation/histor_labeling_pilot_corrections.md) was treated as a claim to check.

**Diff:** I compared the change set with saved copies of the approved files. All 30 copies with a hash in section 8 match it. Five of those files changed, and the corrections report is new. The run log also changed, but the orchestrator maintains it.

| Changed file | SHA-256 now |
|---|---|
| `src/.../labeling_pilot_review.py` | `5f3579f49562cb2f0a5c1da72fef55d97def75374034770351d8124976334de0` |
| `src/.../labeling_pilot_page.js` | `1d91d09874e5b741841857b8b44e328b22236f52fac64311d1df66cc4d6ee395` |
| `tests/unit/test_histor_labeling_pilot_review.py` | `2801d91d064d91302e4e26038d2187d3102d2219b8aafcf292fae41414de8ceb` |
| `tests/integration/test_histor_labeling_pilot_browser.py` | `1822f303eb09620fa296d34c570fc8120f5dd05303a6e9bc1d02b3c3eaead484` |
| `tests/integration/test_histor_labeling_pilot_real_data.py` | `35af5b0c3ca2a9b6bfb6a17a797f0c4501ef4be679e66e5e940c98bfdf216628` |
| `reports/implementation/histor_labeling_pilot_corrections.md` (new) | `6b8c17432a080deb2b2c074a05f60ea14794e2619e15cd3e17749b8d771a9392` |

### Finding status

| Finding | Status | Evidence |
|---|---|---|
| REV-005 (a) | **CLOSED** | All 36 pairs of reasons for an agreed U, with invented judgments: two different reasons are both kept, in reviewer order, and equal reasons appear once. Label, basis and first labels are as before, and the inputs are not changed. Agreed L, agreed M, ineligible and adjudicated records keep their old result |
| REV-005 (b) | **CLOSED** | `null` and an export without `judgments` give "This file is not a valid export." and keep the typed answer. Checked on made-up pages and on both real r4 pages, with no script error |
| REV-001, REV-002, REV-003 | Open | Owner decision |
| REV-004 | Open | Codebook v1.0 |

### Independent verification

| Check | Result |
|---|---|
| `uv run --locked pytest -q` | 626 passed, 18 skipped |
| `HISTOR_GOLDEN=1 HISTOR_PILOT=1 uv run --locked pytest -q`, real data in r4 | 640 passed, 4 skipped |
| Browser tests with Chromium and channel tests with the SDK, separate environment | 57 passed |
| New tests against the approved source of both files, in a copy | 9 failed as they should (1 for part a, 8 for part b); 92 passed |
| Could the new check refuse a good backup? 120 random backups, most of them incomplete, from labeling, practice and settling pages: export, load in a new browser profile, export again | 0 refused, 0 answers changed, 0 script errors |
| 471 altered exports, one part changed at a time, on a labeling page and a settling page | 120 refused with a message and the answer kept; 351 loaded; 0 script errors |
| Rebuild of sample, requests, pages and exposure check in new folders | Byte-identical to r4. The r4 repeat of the sample is identical too |
| r3 against r4 | Same `sample.jsonl`, requests and page records. Manifests differ only in the code hashes of the two source files and in the hashes and page build IDs that follow. Page data differ only in the build ID; the record order is the same |
| Real r4 pages, offline, 200 record views | 0 display mismatches, 0 active elements, 0 outside requests, 0 script errors |
| `ruff check .`, `uv lock --check` | Passed |
| `ruff format --check .` | The 1 known hit |
| 14 pinned files of specification §4.6 | All match |
| Change set and existing pilot folders, before and after my runs | Unchanged |

The four skips in the second row are the browser file and two SDK tests, which passed in the separate run, and one older test that needs `HISTOR_AUDIT_OUT`.

### Criteria and regressions

I found no regression. The results in section 4 still hold for r4. The fix touches the pages, settling and the sealed outputs (AC-08 and AC-11 to AC-19), and the checks above cover these. No lock file or human judgment exists for the pilot.

### Current outputs (r4)

| Folder | SHA-256 of `manifest.json` |
|---|---|
| Sample, and its repeat | `29aaf801ffb3475148db955bba043bdbbbc9e768763ddcec3c24e0a3e9a7cda1` |
| Requests | `8fd59dc3214e62e7c914aab07ad5b3e2130c26c5ebcfb4a9b32606e9c749c8d8` |
| Pages | `67f942ac78b18b9bb7caebe671456088867842ac81a1bc51ec9c1f06f538418e` |
| Exposure check | `7f41775ec809c4a7fc2fe4b926d7e39f1afb0a8ab9c5e69e4e2f6aa5e3c92090` |

### Residual risks from this round

- **Old pages remain.** `pages-r1`, `pages-r2` and `pages-r3` are still beside `pages-r4-20261230`. Answers made on an old page cannot be locked against r4, so the work would be lost. Give each reviewer only their own r4 file. Section 3.3 of the implementation report still names r3; the corrections report replaces that sentence.
- **The check looks at form, not content.** A backup with a wrong value in the right form loads. The page then lists what is missing or wrong where its rules cover it, and `lock` checks the whole file again.
- **Two reasons in one column.** `uncertainty_reason` in `records.csv` can hold two codebook values, joined by `/`. Later reference records allow only one value (codebook §12), so this column must not be copied into them unchanged.

**Not verified in this round:** the real Claude service, browsers other than Chromium, and the first review's separate recalculation of strata and probabilities. I did not repeat that recalculation, because `sample.jsonl` is byte-identical; the real-data tests check the same figures.

**Note on my runs:** the rebuilt copies are in the session's temporary folder, in `SEALED-rereview1`, outside the repository. I displayed no record text and no link between a record and its stratum.
