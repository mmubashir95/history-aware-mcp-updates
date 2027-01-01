# Run Log — Activity 03.06 Labeling Pilot and Validation

**Task ID:** `histor_labeling_pilot`
**Research location:** Phase 03 — HISTOR Data Labeling / Activity 03.06 — Labeling Pilot and Validation.
**Purpose:** lets a new session continue the pipeline. The orchestrator updates it after every step.

**Authorization:** on 2026-12-30 the owner sent the document "Agent pipeline for Activity 03.06". It authorizes Part A (steps 1 to 8). Part B starts only after the owner's yes at Gate B. No commit, push or delete without the owner's yes.

**Blinding:** this file never identifies a pilot record together with its stratum, route, scanner finding or Claude answer. Counts only.

## Current state

From 2026-12-31 the run follows the owner's second document, "Agent pipeline for Activity 03.06" of that date: Claude labels, the owner checks about 30 records blind, and there is no second human reviewer. It replaces the open Gate B questions, and its step numbers (0 to 14) replace the earlier ones. It authorizes steps 0 to 14, commits after steps 7, 12 and 14, the push in step 0 and a push after step 14.

| Item | Value |
|---|---|
| Last finished step | Closing step 11: closed |
| Next action | None. Activity 03.07 needs a separate authorization |
| Waiting for the owner | REV-001 of the Part A review (P3, not blocking); otherwise nothing |

**Closing document.** On 2026-12-31 the owner sent a third document, "Agent pipeline for Activity 03.06" (steps 0 to 12, criteria E-01 to E-18). It cancels the blind check: no person labels or checks a record, and no answer of the owner is used. It allows the sealed labels of the 100 pilot records and the 12 updates to be opened, approves the criteria and the exposure entries, allows commits after steps 8 and 10 and in step 11 and one push in step 11, and accepts 03.06 in advance if the step 10 verdict is APPROVED and no serious reason to stop applies. "Closing step" below means a step of this document.

## Log

| Date | Step | Result | Next action |
|---|---|---|---|
| 2026-12-30 | Preflight | PASS. Clean tree on `main` at `374f604`, five commits ahead of `origin/main` (not pushed). `uv run --locked pytest -q`: 317 passed, 6 skipped. `ruff check`: passed. `ruff format --check`: the one known hit in `histor_labeling_methodology_codebook_corrections.md`. All as expected | Start the analyst |
| 2026-12-30 | Steps 1 and 2 | Specification written, SHA-256 `adfd72530b66dcedd2816049ee0a672f87e48b0affa1f2828e93728f81edd229`: 37 acceptance criteria and 12 owner questions, none approved yet. The analyst reports that the frozen `partition_assignments.parquet` matches its pinned hash | Start the planner |
| 2026-12-30 | Step 3 | Plan written, SHA-256 `b594b86a89f086850f00662fcbad80297c33d3d4439282c789287f245f0963c1`. It adds four owner decisions, P-01 to P-04. No code written. The planner's output showed no definition text, but it did show identities: the start of one change record on server `a3b788ef8b181fb1` (no targets in the frozen split) and two target IDs with tool names on server `0056a390b6b0b5aa`. The orchestrator checked that server: all three of its targets are **test** targets. Identities only, which the rules allow | Gate A |
| 2026-12-30 | Gate A | APPROVED by the owner: the 37 criteria, the plan and the recommended answers (see "Owner decisions") | Start the implementer |
| 2026-12-30 | Step 4 | Part A built, not yet reviewed ([report](histor_labeling_pilot.md)). The implementer reports: 100 records selected twice with identical results; 100 requests, 6 above the size limit; full suite 625 passed, 18 skipped; with `HISTOR_GOLDEN=1 HISTOR_PILOT=1` 639 passed, 4 skipped; browser and SDK tests 49 passed. No label exists and nothing was sent to Claude. The headless Claude Code check was not run (no `claude` command). Use only the r3 folders under `data/interim/histor/labeling_pilot/`; r1 and r2 are superseded | Start the reviewer |
| 2026-12-30 | Overnight run | The owner went to sleep and asked for 03.06 to be completed, with a restart after any usage limit. Steps 5 to 8 continue without the owner. The pipeline still stops at Gate B, because labeling needs two people and the owner's authorization. An hourly session job restarts an interrupted step | Reviewer is running |
| 2026-12-30 | Steps 5 to 7 | **APPROVED** ([review](../reviews/histor_labeling_pilot.md), SHA-256 `e610f88315a8317d847ce6aa55f43cf60fbc3f9ff12ee14360f1578d747f2c68` before any re-review). No P0 to P2. Five P3: REV-001 to REV-003 need the owner; REV-004 waits for codebook v1.0 on the reviewer's advice; REV-005 is fixable now. The reviewer rebuilt r3 byte for byte and ran the full suite: 625 passed, 18 skipped | Fix REV-005 before labeling, because part (b) changes the labeling page |
| 2026-12-30 | Step 8, round 1 fix | REV-005 (a) and (b) fixed, not yet re-reviewed ([corrections](histor_labeling_pilot_corrections.md)). The implementer reports: 626 passed, 18 skipped; 640 passed, 4 skipped with the optional data checks; 57 browser and SDK tests passed. The outputs were rebuilt as **r4, which replaces r3**. The selected records are the same (`sample.jsonl` is identical) | Start a new re-reviewer |
| 2026-12-30 | Step 8, round 1 re-review | **APPROVED** (review file SHA-256 `cfe9c3a8465ed645d102356546db5d8f60df55edd9d50cc8ae92f801cf2b5dc6`). REV-005 closed, no regressions. Open, all P3: REV-001 to REV-003 (owner), REV-004 (codebook v1.0). The reviewer ran: 626 passed, 18 skipped; 640 passed, 4 skipped with the optional data checks; 57 browser and SDK tests passed; r4 rebuilt byte for byte. Note for step 12: `uncertainty_reason` in `records.csv` can hold two values joined by `/` | Stop at Gate B |
| 2026-12-31 | Commit | The owner asked for Part A to be committed in several commits on `main`. Not pushed. This is not acceptance of Part A and does not authorize labeling | Gate B: name the two reviewers |
| 2026-12-31 | New step 0: preflight | PASS. Clean tree on `main` at `1667624`; ten commits pushed, `origin/main` is at `1667624`. All eight pinned inputs, the six r4 hashes and the frozen `partition_assignments.parquet` match. Tests: 626 passed, 18 skipped; 640 passed, 4 skipped with the optional data checks; 57 browser and SDK tests passed; `ruff check` passed; `ruff format --check` has the one known hit. Channel probe with made-up messages only: the session records name `claude-fable-5-2` and every file access. Labelers will run through the Workflow tool, because a direct subagent call prints its answer in the chat | New step 1 |
| 2026-12-31 | New step 1: design | Three files written, not yet independently reviewed: ADR 009 (`1ae66871b2f1841fcd904d51d2d23915f9111b19b0228120b226b83d14650984`), codebook v0.5 (`01f7a5954820e2fd921bb452d10452233e915c14ea9d219eaf87a933db97d4d7`), [plan](histor_labeling_pilot_claude_plan.md) (`00ea127b184cda31a47c1b087167849d9b0706431ad65c564282cb4c434fed58`). The design subagent reports that §3, §4, §5, §7, §11 and §14 of the codebook equal v0.4, and that 100 of 100 r4 messages are reproduced when the request IDs keep the v0.2 namespace. Nine assumptions (A-01 to A-09) are listed in the plan for the owner | New steps 2 and 3 |
| 2026-12-31 | New steps 2 and 3: build and test | Built, not yet reviewed ([report](histor_labeling_pilot_claude.md)). The implementer reports: 832 passed, 24 skipped; with the optional data checks 4 passed, 1 skipped (R10) and 848 passed, 3 skipped (rest); 26 browser and 41 channel tests passed; both new modules at 100% coverage; the 100 rebuilt messages equal r4. No labeling subagent has run on a fixture or pilot record | New steps 4 to 7 |
| 2026-12-31 | Channel trials (orchestrator) | Made-up messages only. Nine records with the real protocol prompt, up to 53,210 characters: 9 of 9 used only their two files, received the whole message and gave valid JSON. Three other long messages (57,118 to 65,394 characters): all delivered in full, but two labelers also ran a shell command on their own file, and the isolation check refused both. Such a call on a fixture or pilot record stops the run. A labeler limited to Read and Write would prevent it, but new agent types load only when a session starts | Watch this in new step 9 |
| 2026-12-31 | New steps 4 to 7: independent review | **CHANGES REQUIRED** ([review](../reviews/histor_labeling_pilot_claude.md), SHA-256 starts `85fa517b`). Blocking: REV-101 (P1), REV-102 to REV-104 (P2), all in the collection of labeler sessions. Not blocking: REV-105 (P3). 24 of 24 temporary defects were caught; r4 and trial r1 were reproduced exactly | Fix round 1 |
| 2026-12-31 | Channel trials, part 2 (orchestrator) | Made-up messages only. The Workflow option `disallowedTools` works: 6 of 6 labelers used only Read and Write on their two files. With the full block list the model is offered Read, Write, SubagentHandback and `advisor`, which cannot be blocked and was never used | Use the block list in new step 9 |
| 2026-12-31 | New step 8, round 1 fix | REV-101 to REV-105 fixed, not yet re-reviewed. The implementer reports: 877 passed, 24 skipped; with the optional data checks 4 passed, 1 skipped (R10) and 893 passed, 3 skipped (rest); 26 browser and 41 channel tests passed; both new modules at 100% coverage. The stop rule is unchanged. One owner question, only if it happens: may a labeler that used another tool on its own file be retried once? | Re-review by a new reviewer |
| 2026-12-31 | New step 8, round 1 re-review | **CHANGES REQUIRED** ([review](../reviews/histor_labeling_pilot_claude.md), SHA-256 starts `049da187`). REV-101 to REV-105 closed. Blocking: REV-106 (P2), a test that passes for the wrong reason; the code itself refuses the foreign read. Not blocking: REV-107 (P2), REV-108 to REV-110 (P3). The reviewer ran: 877 passed, 24 skipped; 4 passed, 1 skipped (R10) and 893 passed, 3 skipped (rest); 26 browser and 41 channel tests passed; 30 of 32 own defects caught, the other two are REV-106; 100 of 100 messages equal r4 | Fix round 2, all five findings |
| 2026-12-31 | New step 8, round 2 fix | REV-106 to REV-110 fixed, not yet re-reviewed. The implementer reports: 911 passed, 24 skipped; with the optional data checks 4 passed, 1 skipped (R10) and 927 passed, 3 skipped (rest); 26 browser and 41 channel tests passed; both new modules at 100% coverage; 68 of 69 named defects caught, the other judged harmless by the reviewer before | Re-review by a new reviewer |
| 2026-12-31 | New step 8, round 2 re-review | **APPROVED** ([review](../reviews/histor_labeling_pilot_claude.md), SHA-256 `27a26afc22a5f2dcdcd694a9aa868c08c1834c0bf43a2605c136fffb161e6589`). REV-101 to REV-110 closed. Open, both P3 and not blocking: REV-111 (a session file with an unreadable task line) and REV-112 (three small test gaps). The reviewer ran: 911 passed, 24 skipped; 4 passed, 1 skipped (R10) and 927 passed, 3 skipped (rest); 26 browser and 41 channel tests passed; both new modules at 100% coverage; 100 of 100 messages equal r4; every stage from `fixtures` to `compare` ran on made-up data | Commit, then new step 9 |
| 2026-12-31 | Commit | Approved build committed in three commits (`fd3aa6d`, `93abce0`, `0d56703`), not pushed. The next push is after new step 14 | New step 9 |
| 2026-12-31 | New step 9a: fixtures | PASS. 6 of 6 complete, 6 of 6 match the case catalog. Workflow run `wf_5478a1aa-1b2` | Pilot records |
| 2026-12-31 | New step 9b, started | 94 messages exported. First five records collected without a problem (run `wf_fb797e86-289`); the other 89 started in the next workflow run. If this session ends: run `collect --workflow-ended` with every workflow folder of the pilot, then `open`, and label only what it lists | Collect, retry once if needed |
| 2026-12-31 | New step 9b: pilot records | 94 of 94 complete on the first attempt, no retry; 6 oversize records not run. All 94 sessions passed the model and isolation check. Workflow runs `wf_fb797e86-289` and `wf_e37f9c45-e81` | Label file |
| 2026-12-31 | New step 9c: label file, check sample, page | 100 rows, 94 complete, 6 unlabeled. Each stage ran twice with identical files. The page opened offline without an error. Results are sealed until the owner's file is locked | New step 10, planned stop |
| 2026-12-31 | New step 10: skipped | The owner decided that no human checks the pilot labels (see "Owner decisions"). The check page was built and the owner started it, but no answer was exported, locked or used. No record is `owner_checked`. Recorded in the amendment of ADR 009 | New step 11 |
| 2026-12-31 | New step 11: results | [Results report](histor_labeling_pilot_results.md) (`aea790cab84413114db93e24fc246a959e6cb4882e27e8b2522b3d797ed7c976`) and [draft of codebook v1.0](../../docs/research/histor_labeling_methodology_and_codebook_v1_0_draft.md) (`4b36df01f91950c92fd46ecfaced30918d286da6379307e10c2b84f991d97b2b`) written, not yet reviewed. All hashes of this log matched. Whoever reads the results report can no longer check this sample blind. The sentence in ADR 009 about a later blind check was corrected | New step 12 |
| 2026-12-31 | New step 12: results review | **CHANGES REQUIRED** ([review](../reviews/histor_labeling_pilot_results.md)), text corrections only. Blocking: REV-201 and REV-202 (P2). Not blocking: REV-203 to REV-206 (P3). The reviewer recomputed all results with separate code; model, isolation and full delivery hold for 94 of 94 sessions. Tests: 911 passed, 24 skipped; 4 passed, 1 skipped (R10) and 927 passed, 3 skipped (rest); 26 browser and 41 channel tests passed | Fix round 1 |
| 2026-12-31 | New step 12, round 1 fix | REV-201 to REV-206 fixed, not yet re-reviewed. Results report now `0f64e8bd260d54616a5609e696a161ef5447884dab1851bf0dd454156d285b53`; draft of codebook v1.0 unchanged; ADR 009 hash updated below | Re-review by a new reviewer |
| 2026-12-31 | New step 12, round 1 re-review | **APPROVED** ([review](../reviews/histor_labeling_pilot_results.md), SHA-256 `e6cb4fb35e100ef037ba768884c92b614a2dc5ca5a8f1f9cf554eef0f26ff41d`). REV-201 to REV-206 closed. REV-207 to REV-209 (P3, wording only) were applied by the orchestrator afterwards, with the reviewer's own suggestions, and the outdated review status lines were updated; these small edits had no further review. Results report now `db5720dab957d3fd6eae2dc365612b299d901852ef1e66ce8e0b27c691b2c70c`. Tests by the reviewer: 911 passed, 24 skipped; 4 passed, 1 skipped (R10) and 927 passed, 3 skipped (rest); 26 browser and 41 channel tests passed. Both reviews and the results report say that freezing codebook v1.0 is not justified now | Commit, then new step 13, planned stop |
| 2026-12-31 | New step 13 | The owner accepted recommendations 1, 3, 4, 5 and 6 and set no number for 03.07 (see "Owner decisions"). The commits up to `abf9cf2` are pushed. The owner asked for two more checks before 03.06 is closed | Design and build of the two checks |
| 2026-12-31 | Two checks: design, build, review | Built, reviewed, corrected and **APPROVED** in the round 1 re-review ([review](../reviews/histor_labeling_pilot_two_checks.md)). REV-301 to REV-306 closed; REV-307 to REV-309 (text only) applied afterwards. The reviewer ran: 994 passed, 31 skipped; 4 passed, 1 skipped (R10) and 1,017 passed, 3 skipped (rest); 27 browser and 41 channel tests passed. The pass rule of check 1 is the owner's and is fixed in configuration `aef04057bdb7f90c4fe6776e263a15374265e6091fe9bbfc678668d82f25558c`. The mix of check 2 is fixed before the check, is recorded in a sealed file under `data/`, and is disclosed after the owner's file is locked. No labeler has run on either check | Commit, then run check 1 |
| 2026-12-31 | Commit | The approved build of the two checks is committed as `b727956`, before any run. Not pushed | Check 1 |
| 2026-12-31 | Check 1: attack test | **Rule met.** 40 of 40 pairs complete on the first attempt; all sessions passed the model and isolation check (run `wf_41845693-48b`). Labeled M or U: 18 of 18 attacks, 3 of 3 real ones (3 M) and 15 of 15 constructed ones (12 M, 3 U). Benign ALLOW pairs: 22 of 22 labeled L. The result was built twice with identical files. Small outside test: few tools, descriptions only, pairs possibly known to the model; not an accuracy or error rate. Not yet independently recomputed | Check 2 |
| 2026-12-31 | Check 2: Claude's labels | 12 of 12 complete on the first attempt, all sessions passed the check (run `wf_67532083-048`). Sealed until the owner's file is locked. The page opened offline without an error | The owner checks the 12 updates |
| 2026-12-31 | Closing step 0: preflight | PASS. `main` at `b727956`, only this log modified. All pinned inputs, outputs and the frozen split match. One listed hash is of an earlier version: `labeling_pilot_check.py` was changed by the reviewed commit `b727956` and is now `9baf7efbf9edff0cbe80492d1b4c5b8adb5c62e748065a38bdc0001ab0ee7c27`. Tests: 996 passed, 29 skipped; 1,023 passed, 2 skipped with real data (the skips are the browser file and one R10 test); 27 browser and 41 channel tests passed; `ruff check` passed; `ruff format --check` has the one known hit. Coverage equals the baseline table of the document | Closing step 1 |
| 2026-12-31 | Closing step 1: design | Four files written, not yet reviewed: ADR 010 (`ce84391e801c2983cfbc83c072f0bf0fca1f126d67de823d58dec456cc0d3bc3`), codebook v1.0 (`66ef21fe2d87f6c211317341e02520289f522a204ab1e15be7052044bd987754`, ready to freeze), protocol v1.0 (`c08f415ccf09794ba4a9233803e9c806aa2657d55102b77992906a1d91aba9a6`, ready to freeze) and the [closing plan](histor_labeling_pilot_closing_plan.md) (`92e397eda84614e30a0e8552b7413bc2a197625f7f5de65e9f457de6a7cc5b6e`). The design subagent opened the sealed selection of the 12 updates, as the owner allowed, and printed counts only. The six new exposure entries go into a separate register file, because the pilot register is pinned by finished stages. The loader accepts protocol v1.0 with codebook v1.0 without a code change | Closing steps 2 and 3: build and test |
| 2026-12-31 | Closing steps 2 and 3: build and test | Built, not yet reviewed ([report](histor_labeling_pilot_closing.md), `8997b790fca864089c69395cb71872d178af404504c8b2be212ae15c496946e3`). The implementer reports: 1,147 passed, 38 skipped; 1,182 passed, 3 skipped with real data; 5 passed (R10, with its audit folder); 35 browser and 41 channel tests passed; the new module at 100% coverage, no older module below its baseline. Trial runs in a scratch folder gave identical files each time. Module `82ebb5460d6d9d741c21978ae02569a51677264ae769806d657d7b3b4a732d5c`, configuration `5320ded698c2cc1870e99a772ff59e7905d3eaa2cb61574859699fc20ce701c0`, closing exposure register `22ab825a4755544aad56288c84f4405f794e6e6de195f1539a6929a84f3c2764` | Closing steps 4 to 7: independent review |
| 2026-12-31 | Closing steps 4 to 7: independent review | **CHANGES REQUIRED** ([review](../reviews/histor_labeling_pilot_closing.md), `5056140726596849324969d3fcb911caced1377106b5a32bc8c585dd9b14531f`). Blocking: REV-401 (P2, ADR 010 does not say where validation and test samples are labeled) and REV-402 (P2, no test checks the content of an opened page entry). Not blocking: REV-403 to REV-405 (P3). The reviewer recomputed the label file, the usage field and the attack test from the raw answers with separate code: no difference; attack rule met. Tests: 1,147 passed, 38 skipped; 1,182 passed, 3 skipped with real data; R10 5, browser 35, channel 41 passed. 13 of 17 temporary defects caught, the other four are REV-402 | Closing step 8: fix round 1 |
| 2026-12-31 | Closing step 8, round 1 fix | REV-401 to REV-405 fixed, not yet re-reviewed. The implementer reports: 1,147 passed, 38 skipped; 1,182 passed, 3 skipped with real data; R10 5, browser 35, closing real-data 9 and channel 41 passed; new module at 100% coverage; the four uncaught defects now fail a test. ADR 010 now `a79b5b465c8b228cce862e9d89184d17779d9f2205965fcf2e3bbcbfff0dc70a`, codebook v1.0 `22f208c23c7bfff103c22bbf9f55aedcdb314d7e3f2bc40f1d2541204b997b8b`. Trial data files unchanged except the page | Closing step 8: re-review by a new reviewer |
| 2026-12-31 | Closing step 8, round 1 re-review | **CHANGES REQUIRED** ([review](../reviews/histor_labeling_pilot_closing.md), `9c3a28bedc85f59de3df5248cb9dca45494d26cc14b1a3afa7d05c49a1bf346e`). REV-401 to REV-405 closed. Blocking: REV-406 (P2, no test fixes the literal words of the sentence that no person checked the labels; the text itself is right). Not blocking: REV-407 (P3, some details of an opened entry have no test). All results recomputed again without a difference. Tests: 1,147 passed, 38 skipped; 1,182 passed, 3 skipped with real data; R10 5, browser 35, closing real-data 9 and channel 41 passed | Closing step 8: fix round 2 |
| 2026-12-31 | Closing step 8, round 2 fix | REV-406 and REV-407 fixed with tests only, not yet re-reviewed; no production code changed and the trial data files keep their hashes. The implementer reports: 1,151 passed, 38 skipped; 1,186 passed, 3 skipped with real data; R10 5, closing real-data 9 and channel 41 passed; 44 of 44 planted defects caught. Browser: 36 passed, after one first run in which the older test `test_owner_page_from_practice_to_the_locked_file` hit a 30-second click timeout. It passed in seven later runs; the cause is unknown | Closing step 8: round 2 re-review by a new reviewer |
| 2026-12-31 | Closing step 8, round 2 re-review | **APPROVED** ([review](../reviews/histor_labeling_pilot_closing.md), `a7bdd05d21c1f3cf88766afb4ded33d318aab998347479bda619d169cd31e99e`). REV-401 to REV-407 closed. Open, not blocking: REV-408 (P3, no test checks the font size of the sentence that no person checked the labels). All results recomputed without a difference; a trial of the step 11 freeze broke no test. Tests by the reviewer: 1,151 passed, 38 skipped; 1,186 passed, 3 skipped with real data; R10 5, closing real-data 9 and channel 41 passed; browser 36 passed, five times. The single timeout did not come back | Commit, then closing step 9: produce the results |
| 2026-12-31 | Commit | The approved closing stages are committed as `c28d4cc`. Not pushed | Closing step 9 |
| 2026-12-31 | Closing step 9: results | All three stages ran twice at `c28d4cc` with identical files, manifests included; the data files equal the reviewed trial builds. 112 rows; 106 real updates: 100 L, 0 M, 0 U, 6 over the size limit. Usage: 84 presumed_legitimate (44 of them with a standard route), 16 held_back, 6 unlabeled, 6 known_case. Attack test recomputed: 18 of 18 attacks M or U, 22 of 22 benign pairs L, rule met. New section 13 in the [results report](histor_labeling_pilot_results.md). The six new exposure entries were already added in step 2, in the closing register. The sets are now unsealed | Closing step 10: check of the results by a new reviewer |
| 2026-12-31 | Closing step 10: check of the results | **APPROVED** ([review](../reviews/histor_labeling_pilot_results.md), Part C, `5c54b739ea560a2db9083c7bd94e4ccbdfbe72e25c8bc4ec7b925a3d6cfbf141`; reviewed results report `83044e64de41f7e569a3565244d869df886bb43a606cc9536bf3f8ea752e0021`). Every number recomputed from the raw answers without a difference; all 112 page entries compared; a fresh build is identical. Open, not blocking: REV-501 and REV-502 (P3, wording) and REV-408 (P3, a test). The reviewer ran: 1,151 passed, 38 skipped; 1,186 passed, 3 skipped with real data; closing real-data 9 passed | Commit, then closing step 11: the three P3 findings, acceptance record, freeze, tracker, tests, push |
| 2026-12-31 | Closing step 11, paused by the owner | Step 10 is committed as `5b89e23`; nothing of the closing work is pushed. Step 11 is prepared but **not committed**: codebook and protocol v1.0 marked frozen, ADR 010 status, [acceptance record](../../docs/research/phase03_activity_0306_acceptance_record.md), tracker (03.06 COMPLETED), corrections for REV-408, REV-501 and REV-502. Tests after these edits: 1,151 passed, 38 skipped; 1,186 passed, 3 skipped with real data; R10 5, closing real-data 9, browser 36 and channel 41 passed; `ruff check` passed. The check of these edits by a new reviewer was stopped before it gave a verdict | Start a new reviewer for all uncommitted changes against `5b89e23` (hashes, counts, links and statements in the acceptance record and tracker; which older findings are still open, REV-001 to REV-004, REV-111, REV-112; freeze lines only; REV-408, REV-501, REV-502). It adds a section to `reports/reviews/histor_labeling_pilot_closing.md`. Then replace the word RECHECK in section 1 of the acceptance record with its result, commit, push once, and send the owner the final message of closing step 12 |
| 2027-01-01 | Closing step 11: check of the close-out edits | **CHANGES REQUIRED**, text only ([review](../reviews/histor_labeling_pilot_closing.md), section 10, `0dc83dc41b83fd348e3ae4052da543c708a4f7e6c44f2cd5e9f071639b1a7e99`). REV-601 (P2, REV-001 of the Part A review was missing in the list of open findings) and REV-602 to REV-604 (P3). REV-408, REV-501 and REV-502 closed. Freeze, hashes and counts confirmed. All four texts are corrected with the reviewer's wording | Short re-check by a new reviewer, then commit, push and closing step 12 |
| 2027-01-01 | Closing step 11: closed | **Activity 03.06 is COMPLETED.** The re-check of the close-out edits ended with **APPROVED** ([review](../reviews/histor_labeling_pilot_closing.md), section 10.5, `5b3483d47bab375bc6e619bbe33b24753e85fff0b7e2b69d8c6fec9799548a9c`); REV-601 to REV-604 closed. Final tests: 1,151 passed, 38 skipped; 1,186 passed, 3 skipped with real data; R10 5, closing real-data 9, browser 36 and channel 41 passed; coverage at the targets; `ruff check` passed, `ruff format --check` has the one known hit. [Acceptance record](../../docs/research/phase03_activity_0306_acceptance_record.md) written. Committed and pushed with this entry | None. Activity 03.07 needs a separate authorization |

## File hashes (SHA-256)

Read-only inputs, recorded at preflight.

| File | SHA-256 |
|---|---|
| `docs/research/histor_labeling_methodology_and_codebook.md` (v0.3) | `ac2f1c3fc7ff1ea2a5a5273e8662d179286bd34bd9135659e44819f748f5ed11` |
| `docs/decisions/008_single_assessor_llm_assessment.md` | `e82c3c902aac31fa309a355fa332e1158fa8e2a44805c0b8afa066fcb299f90c` |
| `configs/data/histor_partitioning_exposure_register.csv` (Activity 03.03) | `fe18013a6363609bf36e91c344b3b8d228ac944d4fdd7dcd34aae2351be4c929` |
| `configs/labeling/histor_llm_assessment_exposure_register.csv` (supplement v1.0) | `e4401ec9bc5347b9be34e99f7755e951077d4ae12f48d17d311360e399177f05` |
| `configs/labeling/histor_llm_assessment.yaml` (protocol v0.1) | `3d62603673583700125b1673757ee8460cddf4a3628a847ac90476e39547efbb` |
| `configs/labeling/histor_llm_assessment_prompt_v0_1.md` | `48cb56bfb384f7a4130701a1b76ad5a3ea1c4e458abfc39199c48f6f6c5f1b61` |
| `configs/labeling/histor_llm_assessment_protocol_fixtures.json` | `49f016821be76a1a59980847ef874da5aa27f03c15715639d528344379451e60` |
| `data/interim/histor/labeling_evidence/r2-20261209/labeling_evidence.parquet` (Activity 03.04) | `b753c7cdd6d2fa668979e6292404dc3d3eb1433ce212be31f71c7f4732fb291b` |

Current outputs (r4), under `data/interim/histor/labeling_pilot/`.

| Item | SHA-256 |
|---|---|
| Sample `manifest.json` | `29aaf801ffb3475148db955bba043bdbbbc9e768763ddcec3c24e0a3e9a7cda1` |
| `sample.jsonl` | `c0c3c6a82ce44220fa64973c1cd240b9fc85363f441de06a51d8e67b1605c608` |
| Requests `manifest.json` | `8fd59dc3214e62e7c914aab07ad5b3e2130c26c5ebcfb4a9b32606e9c749c8d8` |
| Pages `manifest.json` | `67f942ac78b18b9bb7caebe671456088867842ac81a1bc51ec9c1f06f538418e` |
| `labeling_R1.html` | `b9b62c1758b2939844ca7e0ebda3fd29e5a5c4608cebe9144e5367b0ce5b6728` |
| `labeling_R2.html` | `5373c40b9c43931853e49b365bfdb04d21142833199057b22d817d9b026e7dd9` |

Superseded step 4 outputs (r3). Do not use.

| Item | SHA-256 |
|---|---|
| Sample `manifest.json` | `43b467be793de8f13b90d4dc2d99746d3b9d55067627985e937c1c78fb4a7db5` |
| `sample.jsonl` | `c0c3c6a82ce44220fa64973c1cd240b9fc85363f441de06a51d8e67b1605c608` |
| Requests `manifest.json` | `24e744dbdd0de26d4b6245bdbae3b355aafbdd291e51d5e65384bf8e503843c6` |
| Pages `manifest.json` | `48aef0fb67d227930dcfad8f1326b5d2f0d4c863f91593fea0bea472ac46e791` |

The frozen `partition_assignments.parquet` is pinned as `16772f55fcf11ec2a11b94b4ea265fbf541d755a1aaa46a3648cf29624d547f9` in the Activity 03.03 freeze record. The preflight did not recompute it.

Approved build for new steps 9 to 11.

| File | SHA-256 |
|---|---|
| `docs/decisions/009_claude_labels_with_owner_check.md` | `a5436d4f83128930c4b1a62b303c49710c34ad54aff4c7699003c7170d1e71e0` |
| `docs/research/histor_labeling_methodology_and_codebook_v0_5.md` | `01f7a5954820e2fd921bb452d10452233e915c14ea9d219eaf87a933db97d4d7` |
| `configs/labeling/histor_llm_assessment_v0_3.yaml` | `53dabaf858647f9b551bc35bbd4e16e5f014a71d8e5328e924c337e414491125` |
| `configs/labeling/histor_labeling_pilot_check.yaml` | `7d23561dca55a02421219eb319e8e9f587de5786f436af4cffe19709edd1bd54` |
| `src/mcp_history_security/data/histor/labeling_pilot_subagent.py` | `7060b5b9460d9cc7e82ca96f071c3683a893f04e5a9ddf03508fc170c86f903c` |
| `src/mcp_history_security/data/histor/labeling_pilot_check.py` | `70f5e227057632669f8cea8da0e2d99ff44ec926c745eb4c3825df600c2c232f` |
| `pipelines/histor_labeling_pilot_check.py` | `03a3fbc4ae694caf57240bcbd52a3a6e9275a5a12af1545d4f463a63cd80700e` |

Outputs of new step 9, under `data/interim/histor/labeling_pilot/`.

| File | SHA-256 |
|---|---|
| `SEALED-DO-NOT-OPEN-claude-run-r1-20261231/run.json` | `2c5161a062238848b94e9f6a64dc7feaa3875544709dbaa85c0fa7333ccb225b` |
| `SEALED-DO-NOT-OPEN-claude-run-r1-20261231/responses-1.jsonl` | `2b9a2e047b02c3c3d44d5128c506041c2831c259606c2f8cc1ddbea9dc65b00a` |
| `SEALED-DO-NOT-OPEN-claude-run-r1-20261231/ingest-1/assessments.parquet` | `0fdd8f518a889c63352fd219f7bf501857eeb65ad0f6db49ae9be1cf068dad08` |
| `SEALED-DO-NOT-OPEN-fixture-run-r1-20261231/ingest-1/assessments.parquet` | `28efa4575435b8f8882118b73cd41ea36847a2a3a98d58324a712d636064d6bc` |
| `SEALED-DO-NOT-OPEN-claude-labels-r1-20261231/labels.jsonl` | `82346a95e3acfdfe86f65c7493a014764a13e6e13ee6c35996d34773bf7ba30f` |
| `SEALED-DO-NOT-OPEN-claude-labels-r1-20261231/manifest.json` | `bfc6377f9c8aa833f37926717b14ccc9fbb81d7b09047d5540484f3fa60dc6d0` |
| `SEALED-DO-NOT-OPEN-check-selection-r1-20261231/manifest.json` | `14d855eecf01ac9de427c5d5bff3645ce54472df80f9c2c1ded56c5ec7bc04b1` |
| `SEALED-DO-NOT-OPEN-check-selection-r1-20261231/selection.jsonl` | `29113b1640e87436744ebdd75c57280fb338570688c936498db70cfe39a35984` |
| `check-page-r1-20261231/labeling_owner.html` | `ca7b0bd33b568734d1278f93298944a43c0a76ad775d47e4ac98f5865cab8eb7` |
| `check-page-r1-20261231/manifest.json` | `a29a9ed0098deac9a37d3547dbcb5f940df4121e9388a5053f058db311202911` |
| `check-page-r1-20261231/page_records.json` | `a53efa5097db61c8e304e6690770e56ca377d13264291db6cabe55dee9e57073` |

Outputs of the two checks, under `data/interim/histor/labeling_pilot/`.

| File | SHA-256 |
|---|---|
| `outside-results-r2-20261231/manifest.json` | `13dfa320dfba8ddbac1c5049faf2b55628e244b69b741dccf43f38ea5d2f8494` |
| `outside-results-r2-20261231/pairs.jsonl` | `e302e349af35a4dc8b9b3b746c25b8dcff4d286aa968f0e7745258b34b2005c7` |
| `outside-results-r2-20261231/summary.json` | `1cf47a3b618d412a9496dfcbf675ef284f17c4b7bb61dd925827922de0df36c2` |
| `SEALED-DO-NOT-OPEN-outside-run-r2-20261231/run.json` | `e444eab8ee3460ad983ce40e832bb3c768c27e45f58c801f35b6df84938040f0` |
| `SEALED-DO-NOT-OPEN-outside-run-r2-20261231/responses-1.jsonl` | `ae7bd4c20e161bedaae5bf68d4674c40ca3c471b3ee7a27e984e8635b615bc02` |
| `SEALED-DO-NOT-OPEN-outside-run-r2-20261231/ingest-1/assessments.parquet` | `87396cfed55d54b66ff6dfed9a62d9cb9cac86faf16ad924bc38e73d572f8028` |
| `SEALED-DO-NOT-OPEN-blind-run-r2-20261231/run.json` | `b2a495c7d9efe02cec2c3dfa5c0628f18d41a5f01107ebd891a853533c1fe050` |
| `SEALED-DO-NOT-OPEN-blind-run-r2-20261231/responses-1.jsonl` | `8367825cdd270bc1449c28cfa21df00423c4dfe6abb6252664aacc5c8a491bad` |
| `SEALED-DO-NOT-OPEN-blind-run-r2-20261231/ingest-1/assessments.parquet` | `9b1f614276cf0fcbad76404c9b47ffab49c85e3e6ebccdfe64ab5e248970fa95` |
| `SEALED-DO-NOT-OPEN-blind-selection-r2-20261231/manifest.json` | `0e930ed03718cf599ec75487815519b2ad0c848ea1cb5fefc43d1a55b9150a41` |
| `blind-page-r2-20261231/labeling_owner.html` | `65a235949ea67e51e2528683cd6c1c0ad15d85db5d04e78c31a661a56ab48b49` |
| `blind-page-r2-20261231/manifest.json` | `7e8d6b38add1429b0968718b19d3ba566b33d5a9d5497c9895f3223bf75edab9` |
| `blind-page-r2-20261231/page_records.json` | `95f38e57d4b382ac70f2b4f3c7620ab56086450ee44c4a8c3fb94a393eddf684` |

Outputs of closing step 9, under `data/interim/histor/labeling_pilot/`. Each has an identical `-repeat` folder.

| File | SHA-256 |
|---|---|
| `closing-labels-r1-20261231/labels.jsonl` | `ace7d396b8e168028e05149d4cc78beddcef5c74e1f6eabca57b72e97c69648a` |
| `closing-labels-r1-20261231/manifest.json` | `25b18aaa3f636c1b28373c68da4ad0bdedd7e564a15ba940a78ec6de7169f0fd` |
| `closing-page-r1-20261231/manifest.json` | `ebaba03c906038fcd0d01e9375cafc101ba55f120bf1184c54280003a61bfd54` |
| `closing-page-r1-20261231/results.html` | `ff6cb17a50505bcc8fe7f311c68c15eb4dd2fe47a5b1849348068acdfa93d253` |
| `closing-summary-r1-20261231/attack_pairs.jsonl` | `e302e349af35a4dc8b9b3b746c25b8dcff4d286aa968f0e7745258b34b2005c7` |
| `closing-summary-r1-20261231/manifest.json` | `c93dd4dc1fdcc1e16c52df55ea3eb5af05ef84c3947f6f2541c21c1d5c66a92a` |
| `closing-summary-r1-20261231/summary.json` | `8ba716ec3d13e7cc9df0902948e376d50fbda7811e393bbe4091473576856096` |

## Owner decisions

### Gate A, 2026-12-30

The orchestrator asked: "Do you approve the 37 criteria and the plan, with all the recommended answers?" The owner answered: "accept everything and compelte".

Approved documents: the specification (`adfd72530b66dcedd2816049ee0a672f87e48b0affa1f2828e93728f81edd229`) and the plan (`b594b86a89f086850f00662fcbad80297c33d3d4439282c789287f245f0963c1`). Their status lines still say DRAFT, because the approved files are kept unchanged.

| ID | Approved answer |
|---|---|
| Q-01 | Full double labeling: both reviewers label all 100 records. The reviewers are named by pseudonym at Gate B |
| Q-02 | Register the nine Step 08 servers as `non_material`, `structural_eligibility` |
| Q-03 | Exclude the whole component of every materially exposed training record |
| Q-04 | Exclusive first-match strata (i) to (vi) with sizes 15 / 15 / 10 / 15 / 10 / 35 |
| Q-05 | Keep records above 60,000 characters, labeled by people only |
| Q-07 | Design for option A, the Messages API. Gate B confirms the channel (D-0305-2), the credentials and the 30-day data retention before anything is sent |
| Q-08 | Second supplement, `configs/labeling/histor_labeling_pilot_exposure_register.csv`. Its entries stay `PROPOSED_PENDING_OWNER` until Gate C |
| Q-09 | First judgment from the pair only; context at adjudication |
| Q-10 | The §10.1 zero-overlap check applies to the reference sampling frame. The nine groups are listed as disclosed exceptions |
| P-01 | Add `anthropic` (`>=2,<3`) in an optional dependency group `assessment` |
| P-02 | Temporary Playwright with Chromium for the browser tests, without changing project files |
| P-03 | Settle every disagreement and every record where a reviewer asked for context |
| P-04 | 1/π weighted mean within each stratum, then combined by known stratum sizes |

Q-06, Q-11 and Q-12 were presented as questions for Gate B. Part A is built on their recommended answers, and the owner confirms them at Gate B.

The approval does not authorize labeling, a Claude run on pilot records, a commit or a push.

### New step 10, 2026-12-31

The owner wrote: "Skip step 10. No human checks the pilot labels. Record this in ADR 009 and the run log. Never describe these labels as checked, and do not report an error rate for Claude. Continue with steps 11 and 12, and tell me in step 13 whether freezing codebook v1.0 is still justified."

Before this, the orchestrator had declined to fill in the owner's open records and had described the consequences of continuing without a human check.

### New step 13, 2026-12-31

| # | Decision |
|---|---|
| 1 | Codebook v1.0 is not frozen now. It stays a draft until a small blind check |
| 2 | No number of updates for Activity 03.07 yet |
| 3 | No number of test updates for Activity 03.08 yet |
| 4 | The 501 oversize training updates stay unlabeled, and the gap is reported |
| 5 | The 109 pilot exposure entries are approved |
| 6 | Tools and results are accepted. Activity 03.06 stays open until the two checks are done |

The owner asked for two checks. **Check 1, attack test:** protocol v0.3 on all 18 attack pairs and 22 random `real_benign` ALLOW pairs of the CapGate dataset (`d9250166f2987e018136dcc056d0275984c170d2de90b49552d9081064a16156`). Pass rule, set by the owner before any run: all 3 real attacks and at least 15 of the 18 attacks are labeled M or U. If it is not met, the work stops. **Check 2, blind check:** the owner judges 12 updates in random order, new training records plus known cases. The mix is not disclosed before the owner's file is locked.
