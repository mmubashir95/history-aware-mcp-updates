# Independent Review: Automated Data Screening (Activity 03.07, before labeling)

**Task ID:** `histor_data_screening`. **Research location:** Phase 03 / Activity 03.07, steps 4 to 7. **Date:** 2027-01-01.
**Reviewed diff:** all uncommitted and new files against `441366bf8787318a65870a80162f2582d027805a` on `main`. Hashes of the revision that the present verdict covers are in section 9.7; those of round 1 are in section 8.
**Reviewers:** two Claude subagents, one for each round. Neither wrote the code, and the second did not write the first round. No person took part in this review.
**Implementation report:** [histor_data_screening.md](../implementation/histor_data_screening.md).

## 1. Verdict

**APPROVED.** Round 2, 2027-01-01, for the files in section 9.7 on top of `441366b`. REV-701 and REV-702 are closed. One new finding, REV-703, is P3 and does not block. The details are in section 9.

The approval covers the code, the tests, the documents and the trial builds **before labeling**. S-09 to S-15 and S-18 have parts that only the labeling run can show. They stay open until step 10.

**Sections 1.1 to 6 and 8 are the text of round 1.** They describe the files of section 8, not the present ones.

### 1.1 Verdict of round 1 (replaced by round 2)

**CHANGES REQUIRED.** Round 1. Two findings are open, both P2 and both blocking. Each needs a small change.

The sample, the request package, the run limits, the label rows and the summary are correct in every check made here. Neither finding changes a file of the sample or of the request package.

- **REV-701:** the pages, the summary and the documents say that every update in the group `standard_finding` has a lower-level scanner finding. This is not true for 20 of the 271 sampled updates with a standard route.
- **REV-702:** no test notices when Claude's reason or a tool name is written as HTML into the table of M and U records. The code is safe today, but the tests do not protect it.

## 2. Findings

### REV-701 — P2, blocking, open: an untrue sentence about `standard_finding`

**Status now: closed in round 2, see section 9.1.**

**Place**
- `src/mcp_history_security/data/histor/data_screening_page.js`, line 18: "The scanner route is standard: there is a lower-level finding."
- `src/mcp_history_security/data/histor/data_screening.py`, `screening_limits`, lines 942 to 944: "Updates in the group standard_finding have a lower-level scanner finding." This goes into the summary and the start page.
- ADR 011, limit 2; specification section 8; implementation report section 8.
- The tests that fix these sentences: `STATED_LIMITS` in the unit tests, `GROUP_FACTS` in the browser tests.

**Expected:** the results describe the group as the evidence shows it.

**Observed:** the route `standard` has other causes too. `_route` in `labeling_evidence.py` and codebook section 6.2 also give it for a finding that the update *removed*, and for hidden characters without any finding. Counts from the 03.04 evidence:

| Updates with a standard route | All | No scanner or classifier finding after the update | Only a removed finding | Only hidden characters |
|---|---:|---:|---:|---:|
| This sample | 271 | 20 | 9 | 11 |
| Remaining training updates | 2,101 | 315 | 287 | 28 |
| Activity 03.06 | 50 | 10 | 10 | 0 |

The 11 with hidden characters include all 9 updates that are taken first for changed hidden characters.

**Impact:** up to 20 record pages would state a finding that does not exist. The group was made so that training can run with and without it, and the sentence is meant for the thesis. The values of `scanner_group` are correct under the owner's rule.

**Note for the owner:** the sentence comes from the limits in the owner's document. The fix corrects the description only. The rule and the group name stay as approved.

**Smallest fix:** say what the route means. For example, on the page: "The scanner route is standard: an advisory, changed or removed finding, or hidden characters." In the limits: "Updates in the group standard_finding have a standard scanner route. Most have an advisory finding after the update. Some have only a finding that the update removed, or hidden characters." Use the same words in the ADR, the specification and the report, and record the correction in the ADR.

**Test needed:** the two expected texts, and a real-data test that counts the sampled `standard` updates without a finding after the update and checks that no page text claims a finding for all of them. It must fail with the present sentence.

### REV-702 — P2, blocking, open: the table of M and U records has no test with hostile text

**Status now: closed in round 2, see section 9.1.**

**Place:** `tests/integration/test_histor_data_screening_browser.py`, fixture `special`; code in `data_screening_page.js`, `markedRecords`, lines 115 to 126.

**Expected:** T-18 asks for HTML, scripts and links in tool text and in Claude's reason. The owner asks that the tests catch script text that runs.

**Observed:** the hostile text is only in record 2, which has the label L. The table "Records labeled M or U" is the only place on the start page that shows Claude's reason, and it never holds hostile text in a test.

**Evidence:** in a scratch copy, the reason cell was written with `innerHTML`. All 11 browser tests passed. The same change for the tool name in this table also passed the three tests that read hostile text or this table. After the M record also got the hostile text, `test_tool_text_and_reasons_are_inert` failed for both defects and passed for the real code. So the present code is safe, and only the test is missing.

**Impact:** S-14 is not protected in the place where an attack text is most likely. The content policy of the page would still block inline scripts, but not foreign links or other elements.

**Smallest fix:** give an M or U record of `special` the hostile reason and tool name. `test_search_and_no_match` must then expect two records for the hostile words. No code change is needed.

**Test needed:** the changed fixture. It must fail when either cell of `markedRecords` is written as HTML.

## 3. Criteria

"Met" means met for what can be shown before labeling. "Open" means that the labeling run is needed (step 10).

| # | State | Evidence of this review |
|---|---|---|
| S-01 | Met; the register file is open | ADR 011 read against the owner's document. Codebook and protocol v1.0 have their accepted hashes |
| S-02 | Met | Every stage loads the configuration first. 14 pinned files, missing and changed, stop all eleven stages. The defect "pin not verified" was caught |
| S-03 | Met; repeat on the final build | Own code: 1,000 different updates, 0 outside training, 0 labeled in 03.06, 0 over the limit |
| S-04 | Met; repeat on the final build | Own code: 44 of 44 are in the sample (35 priority, 9 changed hidden characters) |
| S-05 | Met; repeat on the final build | Own code: 956 drawn, at most 2 per group, 1 per cluster, 0 from a used cluster |
| S-06 | Met | Own draw gives the same 1,000 updates with the same record numbers. Two builds are identical |
| S-07 | Met | Own measurement of 7,186 messages: 0 differences. Over the limit: 2 priority, 260 standard, 233 none |
| S-08 | Met | 1,000 messages: same prompt as the pilot, only the four allowed keys, 0 with a record number, target, server, group, cluster or way of selection |
| S-09 | Gate met; **open** | Export refuses five matches, an unfinished run and a run of v0.3. The real fixture run is open |
| S-10 | Checks met; **open** | The checks of model, effort, message and isolation are unchanged. The real sessions are open |
| S-11 | Logic met; **open** | Changed answers and label files are refused. The real label file is open |
| S-12 | Logic met; **open** | All combinations of route and answer tested. The real records are open |
| S-13 | Logic met; **open** | The three parts add up in the trial run. REV-701 concerns one sentence of the limits |
| S-14 | **Not met** | REV-701 and REV-702. Read-only, offline, notice and file size are met |
| S-15 | Logic met; **open** | 1,000 proposed entries fit the sample. The four older registers are unchanged. The real register is open |
| S-16 | Met | Section 4, regression builds. Nothing under `data/interim` is tracked |
| S-17 | Met | Section 4 |
| S-18 | Logic met; **open** | Stops during export, labeling, collection and retry. In the trial run, 0 finished folders were offered again. The run log is open |

## 4. Independent verification

All commands were run by this reviewer on the reviewed files.

| Check | Result |
|---|---|
| `uv run pytest -q` | 1340 passed, 46 skipped |
| The same with coverage of lines and branches | 1340 passed, 46 skipped |
| Real-data run with `HISTOR_GOLDEN=1 HISTOR_PILOT=1 HISTOR_SCREENING=1`, `HISTOR_OUTSIDE_PAIRS` and `HISTOR_AUDIT_OUT` | 1382 passed, 4 skipped. Three need Playwright and one waits for the register |
| Both browser files with Playwright | 47 passed |
| Channel file with the `assessment` group | 41 passed |
| `uv run ruff check .` | Passed |
| `uv run ruff format --check .` | 219 files formatted, 1 would be reformatted. The implementation report names it as the known old hit |
| Files under `data/interim` and `data/raw` before and after | Same names, sizes and times |
| Files of the repository before and after the tests | Same hashes |

### Coverage against the owner's baseline

| Module | Baseline | Now |
|---|---:|---:|
| `data_screening.py` | at least 95% | 100% |
| `labeling_pilot_check.py`, `_closing.py`, `_final_checks.py`, `_subagent.py` | 100% | 100% |
| `labeling_pilot_analysis.py` | 97% | 97% |
| `labeling_pilot_channel.py` | 96% | 96% |
| `llm_assessment.py` | 96% | 96% |
| `labeling_pilot_review.py` | 95% | 95% |
| `labeling_pilot_page.py` | 94% | 94% |
| `labeling_pilot_sample.py` | 88% | 89% |

### Real data

The stages `sizes`, `sample`, `requests` and `fixtures` were built twice in a scratch folder. All files are identical, and the data files have the hashes in the implementation report. The frame, the sizes, the draw and the numbering were then computed with own code that does not import the new module. It uses the accepted definition store and the accepted text rendering.

| Count | Priority | Standard | None | All |
|---|---:|---:|---:|---:|
| Remaining training updates | 37 | 2,101 | 5,048 | 7,186 |
| Within the size limit | 35 | 1,841 | 4,815 | 6,691 |
| Over the size limit | 2 | 260 | 233 | 495 |
| Sample | 35 | 271 | 694 | 1,000 |

- Evidence and frozen split: 0 differences in partition, group, cluster and target.
- 670 protected groups. 2 updates that are taken first share a cluster with a 03.06 record, which the specification allows.
- The updates that are taken first are spread evenly over the record numbers: 11 in each quarter.
- 6 sampled updates have an entry of their own in an older register, and 32 more are covered by a wider entry.
- 0 request IDs are reused from an older package.

### Trial run with made-up answers

The real package went through `export`, `open`, `collect`, a retry and all result stages in a scratch folder, with answers made up by a script. **Claude was not run, and these are not labels.** 1,000 folders were exported, 29 records were retried, and 5 stayed without an answer. No record was asked more than twice. Two builds of the labels, the summary and the 21 pages were identical. The largest page has 1.2 MB. All 1,000 records opened in the browser without an error. The folder was deleted.

### Regression builds

Built again with the accepted functions: the 03.05 trial requests and assessments `r1`, the `r4` pilot sample, the `r1` Claude label file, the `r2` attack result, and the three 03.06 closing outputs. **All data files are identical.** Manifests differ in code hashes, execution facts and the Git revision. The closing summary and page also record the hash of the manifests before them, which differ for the same reason.

### Strength check

28 temporary defects in a scratch copy, one at a time: **26 caught, 2 missed.** The two missed ones are REV-702.

| Defects | Result |
|---|---|
| Third update from a group; test update in the frame; priority counted as legitimate; changed label; record asked twice | Caught (named by the owner) |
| Script text that runs: page data not escaped; tool name as HTML in the list | Caught by the browser tests |
| Script text that runs: reason as HTML, and tool name as HTML, in the table of M and U records | **Missed** |
| Used cluster ignored; two per cluster; changed hidden characters not first; size limit exclusive; row order matters; numbers show the selection | Caught |
| Both run limits off by one; fixtures gate skipped; answers not compared; pin not verified; register date unchecked | Caught |
| Known cases in the summary; label column loaded; unlabeled record in a scanner group; identifier check off; notice lost; dead filter; wrong link | Caught |

### Own cases

Nine cases outside tracked files, all passed: a reason with a lone surrogate (failed attempt, no crash), a NUL character, line separators with script tags, and direction marks; a broken isolation in both attempts counts as one record; the fixture package is refused as a batch; swapped record numbers and a swapped way of selection are refused; the isolation limit holds exactly.

## 5. Quality, integrity and security

- **Reused checks were not loosened.** In `labeling_pilot_subagent.py` the fixtures gate now covers every package except the fixtures, which is stricter. The checks of model, effort, isolation and delivery have no change. In `labeling_pilot_sample.py` only the optional activity name is new.
- **Leakage.** The sampler loads 13 named columns. From the 03.06 label file it keeps the target ID and the kind of record. A row outside training stops a stage before definition text is opened.
- **Code.** No unneeded code of weight was found. The new module imports the accepted functions, and the closing module and its page are unchanged.
- **Tests.** No existing expectation was changed. `make_project` got one optional argument.
- **Documents.** The numbers in the ADR, the specification and the implementation report that were checked here are right, except for the sentence in REV-701.

## 6. Remaining risks and what was not checked

- No real labeling session exists yet. Whether today's session records pass the accepted checks will show in the fixture run.
- The label stage compares the labels with the stored raw answers, not with the session files. Step 10 must trace each label to its session.
- The sample must be built again from the approved commit, and its data files compared with the hashes in the implementation report.
- The owner's simulated draws and the plan's 30 other seeds were not repeated.
- Claude was not run on any record or fixture. No validation or test text was opened by this review.

## 7. Re-review log

| Round | Date | Revision | Verdict | Open findings |
|---|---|---|---|---|
| 1 | 2027-01-01 | `441366b` and the files in section 8 | CHANGES REQUIRED | REV-701, REV-702 |
| 2 | 2027-01-01 | `441366b` and the files in section 9.7 | **APPROVED** | REV-703 (P3, not blocking). REV-701 and REV-702 closed |

## 8. Reviewed files

| File | SHA-256 |
|---|---|
| `src/mcp_history_security/data/histor/labeling_pilot_sample.py` | `cae077718bcc9a7d64d22973cbe9b078beb16109dd5aa5ed97213a097ec7cb78` |
| `src/mcp_history_security/data/histor/labeling_pilot_subagent.py` | `9e663b3e9cc70c09d31ec1a3e9cf424417a1669d5eb0e6d8431f44268a4dfb5b` |
| `tests/pilot_support.py` | `7efdfbc2aa3ba034b30375c2647685fd7ad5af2fd8a552d14645bed9598aaecd` |
| `configs/labeling/histor_data_screening.yaml` | `f8844e60a227d25fab8da2a7a690c91b866512a6dac8b521b3f36341f3edd457` |
| `docs/decisions/011_training_screening_batch.md` | `110ab173ae01249b9abac46b19e8e648c1cda2ff0369e1cd5a5f5944591ae78b` |
| `docs/research/histor_data_screening_specification.md` | `ce29926e175370afe9c7cde1e4c2bbcddff9952cc90d296374881661043768d6` |
| `pipelines/histor_data_screening.py` | `6df6225e93aea8ffec4abbdacf890746d1512c9475d37ce9245bf5e4fc32ccc6` |
| `reports/implementation/histor_data_screening.md` | `bccaf3f786b2aadb485bdfe9d65de8b0309870608d37286b8f48efe0e6e2bc74` |
| `reports/implementation/histor_data_screening_plan.md` | `de8b1896ae5bf4dd93681ad44a17ef2f5b614b037e536bad1314a754888919cc` |
| `reports/implementation/histor_data_screening_run_log.md` | `50af75aaf1d5122f3ed66fbc2a0851c320ff9234540f5fa7bb162527465aa13a` |
| `src/mcp_history_security/data/histor/data_screening.py` | `b7fe585a436c9ea092473450891f82462e1621079d2d5e551329243921a42d7f` |
| `src/mcp_history_security/data/histor/data_screening_page.css` | `b74fd80c12b36e78228a052f094c8e8d688ca4be796cab8bcd27c811f51249de` |
| `src/mcp_history_security/data/histor/data_screening_page.html` | `c5951c76ed4d4b47370c76fbd406ad15c7d54ca47af155f795b33ccc66cbfa9d` |
| `src/mcp_history_security/data/histor/data_screening_page.js` | `acc6a21ab3ffae7f2023ca57b02e8cad0e3ef6d25945efd5d4303a62dbdf0fcd` |
| `tests/integration/test_histor_data_screening_browser.py` | `38e33c17e83b2f17c0f24aabe65b688ec3cef503a40a97c05dc33d7f12bda31c` |
| `tests/integration/test_histor_data_screening_real_data.py` | `8a92680b851dfa00c9ae37f7e4f17a992dec7597535f7c58f5a798097cb164b9` |
| `tests/unit/test_histor_data_screening.py` | `4a1654392161528c02d7b900ad86c3bac3546d8ee6d1f7e7be2a3a4ee9e55860` |

## 9. Round 2: review after fix round 1

**Date:** 2027-01-01. **Reviewer:** a new Claude subagent that wrote neither the code nor round 1. **Reviewed diff:** all uncommitted and new files against `441366b`, not only the fix. Every number in this section was produced in this round.

### 9.1 The two earlier findings

| Finding | State | Evidence |
|---|---|---|
| REV-701 | **Closed** | The page, the limits in the code, ADR 011, the specification and the implementation report now describe the route. Own count from the evidence gives the numbers of the ADR (table below). The old sentence was put back in each of the five places, one at a time: every time at least one unit test failed. For the page a browser test failed too. For the page and the limits the real-data test also failed |
| REV-702 | **Closed** | The M record of the fixture has the hostile name and reason. Writing either cell as HTML makes `test_tool_text_and_reasons_are_inert` and `test_search_and_no_match` fail |

| Updates with a standard route | All | Advisory finding after the update | Only a removed finding | Only hidden characters |
|---|---:|---:|---:|---:|
| Trial sample | 271 | 251 | 9 | 11 |
| Remaining training updates | 2,101 | 1,786 | 287 | 28 |
| Activity 03.06 | 50 | 40 | 10 | 0 |

**What the fix changed in the code.** With the old sentence put back, the page script has exactly the hash of round 1. With the old sentence and the old comment put back, the module does too. So no logic changed. The configuration, the command, the other page files and the two pilot modules have the hashes of round 1.

**Sentences about the other routes:** all 37 remaining priority updates have a block-tier finding after the update. None of the 5,048 with route `none` has a scanner or classifier finding after it.

### 9.2 New finding

#### REV-703 — P3, not blocking, open: the status line of the specification is out of date

- **Place:** `docs/research/histor_data_screening_specification.md`, line 3: "This text was written by the design subagent before the code."
- **Expected:** the document says that it was corrected. The plan and ADR 011 do.
- **Observed:** fix round 1 changed sections 5 and 8 after the code was written. The status line does not say so.
- **Impact:** small. A reader could think that the text about `standard_finding` was there from the start. No rule, criterion or number is affected.
- **Smallest fix:** add "Sections 5 and 8 were corrected on 2027-01-01 (REV-701, see ADR 011)." It can be made with the next change of documents.
- **Test needed:** none.

### 9.3 Independent verification

| Check | Result |
|---|---|
| `uv run pytest -q` | 1341 passed, 47 skipped |
| The same with coverage of lines and branches | 1341 passed, 47 skipped |
| Real-data run with the three switches, `HISTOR_OUTSIDE_PAIRS` and `HISTOR_AUDIT_OUT` | 1384 passed, 4 skipped. Three need Playwright and one waits for the register |
| `test_histor_labeling_pilot_closing_real_data.py` with Playwright | 9 passed, which covers one of the four |
| Both browser files with Playwright | 47 passed, which covers two of the four |
| Channel file with the `assessment` group | 41 passed |
| `uv run ruff check .` | Passed |
| `uv run ruff format --check .` | 220 files formatted, and the 1 known old hit |
| All files under `data/` before and after | Same names, sizes and times |
| All files of the repository before and after the checks | Same hashes |

**Coverage.** `data_screening.py` has 100% of lines and branches. The older modules are at or above the owner's baseline: `_check`, `_closing`, `_final_checks` and `_subagent` 100%, `_analysis` 97%, `_channel` 96%, `llm_assessment.py` 96%, `_review` 95%, `_page` 94%, `_sample` 89% (baseline 88%).

**Real data.** `sizes`, `sample`, `requests` and `fixtures` were built twice in a scratch folder. All files are identical, also the manifests, and the seven data files have the hashes of the implementation report. Own code, which does not import the new module, then gave:

| Count | Priority | Standard | None | All |
|---|---:|---:|---:|---:|
| Remaining training updates | 37 | 2,101 | 5,048 | 7,186 |
| Within the size limit | 35 | 1,841 | 4,815 | 6,691 |
| Over the size limit | 2 | 260 | 233 | 495 |
| Sample | 35 | 271 | 694 | 1,000 |

- 7,186 messages were built and measured again: 0 differences from the size table. The 1,000 messages of the package equal the own ones.
- The own draw and numbering give the same 1,000 updates with the same record numbers. 44 are taken first and 956 are drawn.
- 0 outside training, 0 labeled in 03.06, 0 over the limit, 0 taken-first updates missing. In the draw at most 2 per group, 1 per cluster, 0 from a used cluster. 670 groups.
- 0 messages hold an ID of the target, server, group, cluster or definition set, a record number or the way of selection. 0 request IDs of older packages are used again.
- 1,000 proposed exposure entries fit the sample. 6 updates have an older entry of their own, and 32 more only a wider one.
- The own code uses the accepted definition store, the accepted list of changed fields and the accepted text rendering.

**Trial run with made-up answers.** The real packages went through every stage in a scratch folder, in several session folders, with answers made by a script. **Claude was not run, and these are not labels.** 970 records were asked once, 30 twice and none more often. An own comparison of the 1,000 rows with the made-up answers, and of usage, scanner group and way of selection with the rules, found 0 differences. Two builds of labels, summary and 21 pages were identical. The largest page has 1.2 MB. All 1,000 records opened in the browser offline, with 0 errors and 0 foreign requests, and hostile reasons of M records stayed text.

**Run limits with the real configuration,** on the real package with made-up sessions: 10 broken isolations and 49 records without an answer pass. The 11th broken isolation stops the collection, and 50 records without an answer stop the label stage. Without the flag, the first broken isolation stops the collection.

**Regression builds.** The 03.05 trial `r1`, the `r4` pilot sample, the `r1` Claude label file and the `r2` attack result were built again by the real-data test. The three 03.06 closing outputs were built again and compared separately. All data files are identical. The closing manifests differ in the Git revision, in the code hashes of the two changed modules, and in the hashes of the manifests before them.

### 9.4 Strength check

33 temporary defects in scratch copies, one at a time: **33 caught, 0 missed.** Unchanged copies passed.

| Defects | Result |
|---|---|
| Owner's examples: third update from a group; test update in the frame; priority counted as legitimate; changed label; page data that can run as script; record asked twice | Caught |
| REV-702: reason as HTML and tool name as HTML in the table of M and U records | Caught |
| Tool name as HTML in the list of all records | Caught |
| REV-701: old sentence in the page, the limits, the specification, the ADR and the report | Caught |
| Used clusters ignored; two per cluster; changed hidden characters not first; labeled updates kept; size limit one too high; numbers without a shuffle; partition check of the sample off | Caught |
| Both run limits one too high; fixtures gate for the pilot only; answers not compared; register date unchecked | Caught |
| Wrong scanner group; known cases counted; identifier check off; notice lost; dead filter; U missing in the top table; wrong link | Caught |

### 9.5 Criteria in round 2

| # | State | Evidence |
|---|---|---|
| S-01 | Met; the register file is open | ADR 011 and its correction read against the owner's document; accepted hashes unchanged |
| S-02 | Met | 14 pinned files, missing and changed, stop all eleven stages |
| S-03, S-04, S-05 | Met; repeat on the final build | Own code, section 9.3 |
| S-06 | Met; repeat on the final build | Two identical builds; own draw equal |
| S-07 | Met; repeat on the final build | Own measurement of 7,186 messages |
| S-08 | Met; repeat on the final build | Own search in 1,000 messages |
| S-09 | Gate met; **open until step 10** | The real fixture run |
| S-10 | Checks met; **open until step 10** | The real sessions |
| S-11 | Logic met; **open until step 10** | The real label file |
| S-12 | Logic met; **open until step 10** | The real records |
| S-13 | Logic met; **open until step 10** | The real summary |
| S-14 | Met on made-up records and in the trial run; **open until step 10** for the real pages | Sections 9.1 and 9.3 |
| S-15 | Logic met; **open until step 10** | The real register. The four older ones are unchanged |
| S-16 | Met | Regression builds; nothing under `data/interim` or `data/raw` is tracked |
| S-17 | Met | Section 9.3 |
| S-18 | Logic met; **open until step 10** | The run log |

### 9.6 Remaining risks and what was not checked

- Claude was not run on any record or fixture. No validation or test text was opened.
- No real session of today's Claude Code exists yet. The fixture run will show whether it passes the accepted checks.
- The limits say "Most have an advisory finding after the update". This is true for the sample (251 of 271). Step 10 must count it again for the updates that really end in `standard_finding`.
- The label stage compares labels with the stored raw answers, not with the session files. Step 10 must trace each label to its session.
- The final build must come from the approved commit, and its data files must have the hashes in the implementation report.
- The owner's simulated draws and the plan's 30 other seeds were not repeated.
- ADR 011 still says that the review is to come. This was true when it was written; the closing step can add the verdict.

### 9.7 Reviewed files of round 2

| File | SHA-256 | Against round 1 |
|---|---|---|
| `src/mcp_history_security/data/histor/labeling_pilot_sample.py` | `cae077718bcc9a7d64d22973cbe9b078beb16109dd5aa5ed97213a097ec7cb78` | same |
| `src/mcp_history_security/data/histor/labeling_pilot_subagent.py` | `9e663b3e9cc70c09d31ec1a3e9cf424417a1669d5eb0e6d8431f44268a4dfb5b` | same |
| `tests/pilot_support.py` | `7efdfbc2aa3ba034b30375c2647685fd7ad5af2fd8a552d14645bed9598aaecd` | same |
| `configs/labeling/histor_data_screening.yaml` | `f8844e60a227d25fab8da2a7a690c91b866512a6dac8b521b3f36341f3edd457` | same |
| `docs/decisions/011_training_screening_batch.md` | `36220d41435d4bfa90d33ab7239e16a63130cb3611e9e317383984f757d33c31` | changed |
| `docs/research/histor_data_screening_specification.md` | `72a9bfc22343995676b5e7f96a48e3a0efa792a79d93cc769bf4947297c7cc9d` | changed |
| `pipelines/histor_data_screening.py` | `6df6225e93aea8ffec4abbdacf890746d1512c9475d37ce9245bf5e4fc32ccc6` | same |
| `reports/implementation/histor_data_screening.md` | `f02d7175698c990f79241c8785fca647921966ccb821ccdf73f9529fab83ba50` | changed |
| `reports/implementation/histor_data_screening_plan.md` | `376fcd92a1aed78723ba127bf53994618410a5afce9c079da8bfa526cac9cf6f` | changed |
| `reports/implementation/histor_data_screening_run_log.md` | `7d3514e24576d508c7c45ee0b5bc55b96012ac734ae72ade5ac943eaffbcb742` | changed |
| `src/mcp_history_security/data/histor/data_screening.py` | `4bc4fb298d585c20cc94cdf03c4b61cb4f1b5ec8bb6d4ae3809abd659f9caecd` | changed |
| `src/mcp_history_security/data/histor/data_screening_page.css` | `b74fd80c12b36e78228a052f094c8e8d688ca4be796cab8bcd27c811f51249de` | same |
| `src/mcp_history_security/data/histor/data_screening_page.html` | `c5951c76ed4d4b47370c76fbd406ad15c7d54ca47af155f795b33ccc66cbfa9d` | same |
| `src/mcp_history_security/data/histor/data_screening_page.js` | `59ec6517029c03950fa2469c1762f38e18bd2c28d44f33310e1bd6e5e3fc134f` | changed |
| `tests/integration/test_histor_data_screening_browser.py` | `e05d2256746ebb6d6dfde58185fdaa409e2b9ca582dc25bcd557c0a4cdd626a4` | changed |
| `tests/integration/test_histor_data_screening_real_data.py` | `f5ac46096a6a6cd02069a9a1ea4748dca765d4c250cde9a20006453c370cf57b` | changed |
| `tests/unit/test_histor_data_screening.py` | `bb7711fec5f2b034dca3f96b294824c61fed852fa3cb3fe54e88015c923c0c6b` | changed |
