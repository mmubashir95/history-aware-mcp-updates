# Independent Review: Activity 03.06, Claude Labels with a Blind Check by the Owner

**Task ID:** `histor_labeling_pilot`. **Location:** Phase 03 / Activity 03.06, step 8, round 2.

## Current verdict: APPROVED

Round 2 re-review, 2026-12-31, by a new reviewer. It covers the whole uncommitted working tree against commit `1667624`, with the hashes in section C7.

- **REV-101 to REV-110 are closed.** Nothing blocks step 9.
- Two new findings, both P3, do not block: REV-111 (an unreadable session file that does not show its folder) and REV-112 (three small test gaps). Follow the rules in section C5 for step 9.
- Only the owner can answer one question, and only if it happens: may a labeler that broke the isolation be retried once?
- The owner's acceptance of the activity is still required.

Part C is this re-review. Part A (round 1) and Part B (first review) are kept as records. Their verdicts and open findings describe older versions.

**Blinding:** counts only. No pilot record is linked to a stratum, scanner result or label. No Claude label of a pilot record exists yet.

# Part C. Round 2 re-review

I read the shared rules, the earlier review and the diff before section 11 of the [implementation report](../implementation/histor_labeling_pilot_claude.md). I wrote none of the code, documents or earlier reviews, and I ran no labeler. The working tree equals the snapshot of round 2, except for the run log, which the orchestrator updated.

The program change of round 2 is in one file, `labeling_pilot_subagent.py`. The label file, check sample, page, lock and comparison code have the same hashes as in round 1.

## C1. Status of the earlier findings

| ID | Status | What I reproduced |
|---|---|---|
| REV-101 to REV-105 | **Closed** (spot check) | A violation stops the run and keeps the clean answers. The option gives one retry, in the pilot and the fixture run. A refusal in an error line, a usage limit and a restarted labeler behave as described. ADR 009 still names the four AC rules |
| REV-106 | **Closed** | Accepting a Read of any file now fails 3 tests, a Write to any file 2, and another order of the problems 1. The code refuses a foreign Read, Write, Edit and Glob |
| REV-107 | **Closed** | A violation, another model and another effort: each stop lasts when a later call omits the session. Also in the retry, in the fixture run and after the working folder was lost. The option ends only the broken isolation; the folder with another model stays stopped |
| REV-108 | **Closed** | A refusal or cut-off, then an unknown text, then a finished answer: a failed attempt with one retry, no violation. Tool calls and queued messages after it still stop the run |
| REV-109 | **Closed** | Three outages in a row with each of the kinds named in the finding: all 13 folders stay open. A later answer is accepted |
| REV-110 | **Closed** for the case in the finding | An empty file is counted, the 12 clean answers are stored and the folder is offered again. See REV-111 for damaged files |

Undoing any of these fixes makes at least one test fail (section C4).

## C2. New findings

| ID | Severity | Finding | Blocks step 9 | Who can close it |
|---|---|---|---|---|
| REV-111 | P3 | The stop for an unreadable session file without a visible folder does not last, and cannot be ended | No | Implementer |
| REV-112 | P3 | Three small parts of the round 2 code are not tested | No | Implementer |

### REV-111 (P3, confirmed with a made-up file): an unreadable file without a visible folder

- **Place:** `_sessions_by_folder` and `collect_answers`, the `DamagedSessionError` case.
- **Observed:** the line with the task was unreadable, and a later line named another model.
  1. `collect` stopped, but `open` offered the folder of that session again.
  2. A call without that session folder did not stop. After a new labeler, the record became complete.
  3. A call that names every session folder, as the rules ask, stops every time. The attempt is never finished, although every record has its answer.
- **Expected:** ADR 009, item 8, says that a stop lasts "whatever a later call names".
- **Impact:** small. It needs damage in exactly the line with the task. I saw no damaged line in the 20 real sessions that I read. No answer of the damaged session is used, and a call that follows the rules always stops.
- **Smallest fix (not tried):** if the raw text of the file contains exactly one known folder name, treat it as a damaged session of that folder. The existing code then keeps the stop. Otherwise, say in ADR 009 that this case is an exception.
- **Test needed:** the three steps above.

### REV-112 (P3, confirmed): three test gaps

The code is right in all three cases. These changes in a scratch copy were not caught:

| Change | Test needed |
|---|---|
| The sessions of a stopped folder are not used again in attempt 2 | The omitted-session test for the retry. My own case for it passes |
| A file with model lines but no task counts as empty | Such a file must stop the run |
| An unreadable line is reported before another model | A session with both must raise `ModelMismatchError` |

## C3. Criteria

| # | Result | Evidence in this round |
|---|---|---|
| C-01 | Met | ADR tables read; tests pass |
| C-02 | Met | Own comparison: §1 to §5, §7, §11 and §14 equal v0.4 |
| C-03 | Met | 100 of 100 messages byte-identical to r4; only the two version fields differ |
| C-04 | Met | Foreign access and second instructions refused, and now tested. Not yet shown with a real pilot run |
| C-05 | Met | Another model or effort stops, also when a later call omits it. REV-111 is a rare exception |
| C-06 | Met | Refused, cut-off, failed, invalid, missing and oversize cases checked |
| C-07 | Met | Interrupted, repeated and retried runs lose no finished answer; no third try |
| C-08 | Met | Only the three allowed statuses in the final file; status defect caught |
| C-09 | Met | 1,500 random populations with my own code: 0 violations |
| C-10 | Met | Page from the real package with made-up answers: 0 identifiers, 0 rationales, 0 selection fields |
| C-11 | Met | 26 browser tests |
| C-12 | Met | Five defective exports refused by the command; a changed locked file gives no results |
| C-13 | Met | `lock` and `compare` run as commands; result as planned |
| C-14 | Met | Weighted value equals my hand calculation; intervals differ by less than 1e-14 |
| C-15 | Met | Wording test; code unchanged |
| C-16 | Met | 100 of 100 training records; all pins match |
| C-17 | Met | 0 tracked files under `data/interim`, 0 staged |
| C-18 | Met | All existing tests pass |
| C-19 | Met | Both new modules 100%, the others at or above the table. The five example defects of the test plan are caught. REV-112 lists small gaps |
| C-20 | Met | Labels, selection, page, final labels and results built twice: data files identical |

## C4. Independent verification

| Check | Result |
|---|---|
| `pytest -q` | 911 passed, 24 skipped |
| With `HISTOR_GOLDEN=1 HISTOR_PILOT=1` | R10 part: 4 passed, 1 skipped. Rest: 927 passed, 3 skipped |
| Browser tests; channel tests | 26 passed; 41 passed |
| Coverage run | 911 passed, 24 skipped. New modules 100% and 100%; analysis 97%, assessment 96%, channel 96%, review 95%, page 94%, sample 88% |
| `ruff check .` | Passed |
| `ruff format --check .` | Exit 1: 1 file, the known old hit |
| The 69 named defects of the earlier rounds, repeated | 68 caught. The other one, relative paths, has no effect that I can see |
| My 26 defects | **23 caught**, 3 missed (REV-112). The unchanged copy passes |
| Real sessions with made-up messages, five runs | 18 clean and completely delivered, up to 65,394 characters and a line of 16,323; 2 refused (Bash) |

I did not repeat the implementer's 194 automatic defects.

**Stage commands on a made-up project.** I ran every command of section 9 of the implementation report as a separate process, from `fixtures` to `compare`, in a scratch copy:

- 6 of 6 fixtures; 14 records, one of them oversize. The first run held a violation, an outage and an empty file.
- `collect` stopped, `open` listed 7 folders, and the stop lasted when the first session folder was omitted. With the option, one retry followed: 13 complete.
- `compare` before the lock was refused. Exports with a missing record, a duplicate, a foreign page, an incomplete mark and a missing label were refused. The good one was locked byte for byte, and a second lock was refused.
- Results: 8 records checked, 2 differences, weighted agreement 0.6923, as calculated by hand.

**Stage commands on the real packages**, with made-up answers, from `export` to `page`: 94 exported, 3 retried, 94 complete, 6 not run, 100 label rows, page built, third export refused. No owner judgment was made for a real record.

**Real data (counts only).** Packages rebuilt: 100 requests with 6 oversize, and 6 fixtures. The pilot data files equal r1. r4: 3 of 3 sample files and 2 of 2 request files identical. Trial r1 of Activity 03.05: 10 of 10 data files identical. All configuration pins match, with the split and both registers. The older codebooks, protocols and pilot configuration are unchanged since `1667624`.

Some of these checks used scripts of the earlier reviewer and the implementer, which I read first: the rebuild, the chain on real packages, the 69 defects and part of the cases. The made-up chain to `compare`, the 26 defects, 12 further cases and the recalculations are my own.

## C5. Operating rules for step 9

The five rules in section 9 of the implementation report are right. In addition:

1. If `collect` names a file `agent-….jsonl` instead of a working folder, start no labeler. Report it to the owner (REV-111).
2. Never omit a session folder to get past a stop.
3. If a stop says "a second instruction", look at the kind of the line first. Claude Code contains a text for a malformed tool call ("Please retry"). It would stop the run without any broken isolation.
4. Never use `--fail-isolation-violations` before the owner has decided. It applies to every violation in that call, so run a plain `collect` first.

## C6. Residual risks

- **Bad answer accepted:** I found no path. REV-111 hides a damaged session, but its answer is not used.
- **Sound run blocked:** a damaged session, two finished answers or another model cannot be cleared by a command. This is intended for a serious stop reason.
- **Interrupted copy:** if the computer stops while `collect` writes to `stopped-N/`, a cut copy can make later calls stop. A call that names the original session folder does not repair it. I produced this only by cutting the file by hand. No answer is lost.
- **Service errors:** a record that always gives `server_error` keeps its folder open without limit. `open` shows it.
- **Not verified:** the real form of a refusal, usage limit, outage or restart; browsers other than Chromium; the R10 test that needs `HISTOR_AUDIT_OUT`.
- **Limits of the design** (one checker, small check, same model family, weaker isolation) are stated in ADR 009.
- **Integrity:** I opened no validation or test text and changed no tracked file. This report is the only file I wrote in the repository. My scratch copies with real messages are deleted.

## C7. Reviewed files (SHA-256)

| File | SHA-256 |
|---|---|
| `configs/labeling/histor_labeling_pilot_check.yaml` | `7d23561dca55a02421219eb319e8e9f587de5786f436af4cffe19709edd1bd54` |
| `configs/labeling/histor_llm_assessment_v0_3.yaml` | `53dabaf858647f9b551bc35bbd4e16e5f014a71d8e5328e924c337e414491125` |
| `docs/decisions/009_claude_labels_with_owner_check.md` | `c12ca5a7d8d8e898ecea9cfa75b49966b43dbe9168949e515114740fdb4b11e4` |
| `docs/research/histor_labeling_methodology_and_codebook_v0_5.md` | `01f7a5954820e2fd921bb452d10452233e915c14ea9d219eaf87a933db97d4d7` |
| `pipelines/histor_labeling_pilot_check.py` | `03a3fbc4ae694caf57240bcbd52a3a6e9275a5a12af1545d4f463a63cd80700e` |
| `reports/implementation/histor_labeling_pilot_claude.md` | `2977c007dcb6257df0c06a4c9984191280833e7774493b14e00ce747e0835b1f` |
| `reports/implementation/histor_labeling_pilot_claude_plan.md` | `fee87890039644cd188d2655fe10c4152ee7e9f82a903ff2884696d0129bfb4b` |
| `reports/implementation/histor_labeling_pilot_run_log.md` | `76f465144dc0c665d3d67e3b5709cb4a4995a117a44c0633964dde54e345c8b6` |
| `src/mcp_history_security/data/histor/labeling_pilot_analysis.py` | `cf725f01d5ab3a0d8505cf354fec9d17e2bbf86574714fec3a8425a50954de9f` |
| `src/mcp_history_security/data/histor/labeling_pilot_check.py` | `70f5e227057632669f8cea8da0e2d99ff44ec926c745eb4c3825df600c2c232f` |
| `src/mcp_history_security/data/histor/labeling_pilot_page.js` | `8029ed9069ee39f3d6ccf0558962beb2fafea1bbf5789a27ed3fe0c6f7a0b741` |
| `src/mcp_history_security/data/histor/labeling_pilot_page.py` | `d7119786c1547f2e8d71345f3e24a4474dd26c5bbf287de5ff159af26f61c959` |
| `src/mcp_history_security/data/histor/labeling_pilot_subagent.py` | `7060b5b9460d9cc7e82ca96f071c3683a893f04e5a9ddf03508fc170c86f903c` |
| `tests/integration/test_histor_labeling_pilot_browser.py` | `169e73ad01cef126ecbb41b563f11d824fab123f87daae8902faf77eaa4c1650` |
| `tests/integration/test_histor_labeling_pilot_check_real_data.py` | `d7422ed240ed05a42459974e310ad28599827633b156949bfda806d6af41ea35` |
| `tests/pilot_support.py` | `2c94de9a2137daa3c4ec4cfcdd8c4d2c240b8913bf2f720ef312b0a067592535` |
| `tests/unit/test_histor_labeling_pilot_check.py` | `6ad2b315e874cc8dbc44223c0b66243e05ff84794f842c0613cb894c18d58ffd` |
| `tests/unit/test_histor_labeling_pilot_subagent.py` | `ffb1ae069c46d1b76e137dcf1d2ce19bc93cc0e221b7b5418acf1d61c011cecb` |

## C8. Re-review log

| Round | Date | Diff | Verdict |
|---|---|---|---|
| First review | 2026-12-31 | Part B, section 7 | CHANGES REQUIRED: REV-101 to REV-104 block |
| Round 1 re-review | 2026-12-31 | Section A7 | CHANGES REQUIRED: REV-101 to REV-105 closed; REV-106 blocks |
| Round 2 re-review (new reviewer) | 2026-12-31 | Section C7 | **APPROVED**: REV-106 to REV-110 closed; REV-111 and REV-112 (P3) do not block |

# Part A. Round 1 re-review (record, 2026-12-31)

**Verdict of that round: CHANGES REQUIRED** (REV-106 blocked). The text below is unchanged and describes the version with the hashes in section A7.

I read the diff and formed my own view before I read section 10 of the [implementation report](../implementation/histor_labeling_pilot_claude.md). I ran no labeler.

## A1. Status of the earlier findings

| ID | Status | What I reproduced |
|---|---|---|
| REV-101 | **Closed.** The rule itself stays with the owner | One violator among clean sessions: the clean answers are stored, `collect` stops and names the folder, `open` still lists the folders that never ran. The option turns the violation into a failed attempt with one retry, also in the fixture run. A Workflow run with a block list offered only Read, Write, `SubagentHandback` and `advisor` |
| REV-102 | **Closed** for the two cases in the finding | A refusal in an error line ends the attempt with its reason and category, with or without an earlier reply. Usage limits leave the folder open without limit. See REV-108 and REV-109 |
| REV-103 | **Closed** | A dead session followed by a finished one uses up the attempt, keeps both copies and leads to the retry. Two finished sessions still stop the run |
| REV-104 | **Closed** | A second instruction and a queued message are refused. All 18 clean real sessions with made-up messages pass; the 2 with Bash are refused |
| REV-105 | **Closed** | ADR 009 names AC-21, AC-28, AC-30 and AC-31 |

The tests fail without the fix: I repeated the implementer's 17 defects, and at least one test failed for each. The unchanged copy passed.

## A2. New findings

| ID | Severity | Finding | Blocks step 9 | Who can close it |
|---|---|---|---|---|
| REV-106 | P2 | The tests no longer catch a labeler that reads or writes another file | **Yes** | Implementer |
| REV-107 | P2 | A recorded stop disappears if a later `collect` leaves out the session folder | No | Implementer |
| REV-108 | P3 | A refused or cut-off answer that Claude Code continues is reported as broken isolation | No | Implementer |
| REV-109 | P3 | Two outages in a row use up the attempt of every open record | No | Implementer |
| REV-110 | P3 | One session file without a task line stops `collect` before anything is stored | No | Implementer |

### REV-106 (P2, confirmed): the tests no longer catch access to another file

- **Place:** `test_any_other_access_stops_the_run` in `tests/unit/test_histor_labeling_pilot_subagent.py`.
- **Observed:** I changed `_check_isolation` to accept a Read of **any** file. All 172 tests passed. The same happened for a Write to any file.
- **Cause:** the test always adds a result line for the call `toolu_Bash_5`. For every other tool this ID is unknown, so the new input check of round 1 raises the same `IsolationError` first. The test passes for the wrong reason. The first review records that this defect was caught before round 1.
- **The code itself is right.** A foreign Read with a matching result line is refused in my own case.
- **Why it blocks:** this is the central check for a serious stop reason. The owner's test plan asks for it (T-05: "extra file read, write outside its folder") and says that the tests must catch each temporary defect.
- **Smallest fix:** use the name of the tested call in the result line, and match the message:

```python
denied = tool_result(call(folder)["name"], "denied", 5, is_error=True)
with pytest.raises(IsolationError, match="tool call|content block"):
```

- **Shown to work:** with this change the correct code passes 172 tests, the Read defect fails 3 and the Write defect fails 2.
- **Also add:** a case with two kinds of problem in one `collect`. Reversing the order in `_report_problems`, so that another model is no longer reported first, is not caught either.

### REV-107 (P2, confirmed): a recorded stop can disappear

- **Place:** `collect_answers`, the value of `stopped`, and `_report_problems`.
- **Observed:** a labeler broke the isolation, or answered with another model or effort, and left no answer file. `collect` stopped correctly. A second `collect` that named only a new session folder did not stop and emptied `stopped-1.json`. `open` offered the record again, and a later clean answer was stored as complete. For another model or effort, a call that names all folders stops again. If the labeler left an answer file, the run stays blocked.
- **Expected:** ADR 009, item 8: another model always stops the run.
- **Why it does not block:** it needs a call that breaks the written instruction to repeat `--session-dir` for every folder, after a stop that was already reported.
- **Smallest fix:** keep a folder in `stopped-<n>.json` until its record has a stored result, and raise if a stopped folder has no session in the call.
- **Test needed:** the sequence above, for a violation and for another model.

### REV-108 (P3, verification gap): a continued refusal or cut-off is reported as broken isolation

- **Place:** `_examine_folder` checks the isolation before `Session.ending` is used; `_HARNESS_TEXTS`.
- **Observed with made-up sessions:** a line with `stop_reason` `refusal` or `max_tokens`, then a text line of the harness, then a finished answer. The result is `IsolationError` ("a second instruction"). Without the text line the result is `stop_reason_refusal` or `stop_reason_max_tokens`, which is right.
- **Why it matters:** the installed Claude Code 2.1.358 contains such texts, for example "Output token limit hit. Resume directly", "Your response above was cut off mid-stream" and "Your tool call was malformed and could not be parsed. Please retry." I have **not** observed one in a session record.
- **Impact:** safe, because no answer is accepted and the clean ones are stored. But the owner would be asked about a broken isolation that did not happen, and the count of refusals would be too low.
- **Smallest fix:** do not apply the text check to lines after `ending`, because the answer of such a session is never used. Tool calls stay checked.
- **Test needed:** both stop reasons followed by an unknown text line.

### REV-109 (P3, confirmed with made-up lines): outages count as attempts

- **Place:** `_ACCOUNT_ERRORS`, `_MOST_OTHER_ERRORS`.
- **Observed:** all labelers of a run fail twice with `server_error`, `overloaded`, `model_not_found` or `oauth_org_not_allowed`. After the second `collect`, every open record has a failed first attempt. With `rate_limit` the folders stay open, as intended.
- **Limits of the evidence:** the program contains the names `model_not_found` and `oauth_org_not_allowed`. How it records an outage is not known.
- **Impact:** a record becomes unavailable only after four such failures, so this costs the retry, not the labels.
- **Smallest fix:** add the kinds that cannot come from a record to the list. **Test needed:** extend `test_a_usage_limit_leaves_the_folder_open`.

### REV-110 (P3, confirmed): one unreadable session file stops everything

- **Place:** `_sessions_by_folder`, `read_session`.
- **Observed:** an empty `agent-*.jsonl` next to 12 clean sessions. `collect` raises and stores nothing, every time. The implementation report states this limit, but the only way out is to move a session file by hand.
- **Impact:** small. I saw no such file in the five real runs. A labeler that is stopped at its start could leave one (inferred).
- **Smallest fix:** treat a file without any `user` and `assistant` line as "no attempt" and count it. A file with another task must still stop the run.
- **Test needed:** an empty file beside clean sessions.

## A3. Criteria

| # | Result | Evidence in this round |
|---|---|---|
| C-01 | Met | ADR tables read; REV-105 closed |
| C-02 | Met | Own comparison: §1 to §5, §7, §11 and §14 equal v0.4 |
| C-03 | Met | 100 of 100 messages byte-identical to r4 |
| C-04 | Code met; **test not met** | REV-106. Foreign Read, Bash, second instruction and queued message are refused |
| C-05 | Met | Another model or effort stops; REV-107 needs a skipped instruction |
| C-06 | Met | Refused, failed, invalid, missing and oversize cases checked; REV-108 is unverified |
| C-07 | Met | Interrupted, restarted and repeated runs lose no finished answer |
| C-08 | Met | Status and label defects caught |
| C-09 | Met | 1,500 random populations: 0 violations |
| C-10 | Met | Leak defects caught; page built from the real package with made-up answers |
| C-11 | Met | 26 browser tests |
| C-12 | Met | Tests; foreign-export defect caught |
| C-13 | Met | Rehearsal tests |
| C-14 | Met | Intervals and weighted estimate recalculated: 0 differences |
| C-15 | Met | Wording test; the code for it is unchanged |
| C-16 | Met | 100 of 100 training records; all pins match |
| C-17 | Met | 0 tracked files under `data/interim`, 0 staged |
| C-18 | Met | All existing tests pass |
| C-19 | **Not met** | Coverage is 100% for both new modules, but the strength check fails (REV-106) |
| C-20 | Met | Repeated builds identical |

## A4. Independent verification

| Check | Result |
|---|---|
| `pytest -q` | 877 passed, 24 skipped |
| With `HISTOR_GOLDEN=1 HISTOR_PILOT=1` | R10 part: 4 passed, 1 skipped. Rest: 893 passed, 3 skipped |
| Browser tests; channel tests | 26 passed; 41 passed |
| Coverage run | 877 passed, 24 skipped. New modules 100% and 100%; analysis 97%, assessment 96%, channel 96%, review 95%, page 94%, sample 88% |
| `ruff check .` | Passed |
| `ruff format --check .` | Exit 1: 1 file, the known old hit |
| Implementer's 17 defects, repeated | 17 of 17 caught |
| My 32 defects: the 24 of the first review, one adapted, and 8 new | **30 of 32 caught.** Missed: Read of any file, and the order of the reported problems (both in REV-106) |
| 4 more defects for REV-106 | Write to any file missed; two others caught. The fourth, relative paths, is missed but I see no way for it to matter |
| Exact intervals; selection and weighted estimate, own code | 0 differences; 0 violations and 0 differences |
| Real sessions with made-up messages, five runs | 18 clean and completely delivered; 2 refused (Bash) |

**Stage commands, end to end.** I ran the commands of section 9 of the implementation report, from `export` to `page`, on the real packages with made-up answers in scratch folders:

- Fixtures: 6 of 6 complete and matching.
- Pilot: 94 exported. The first workflow was cut short and held one violation, one refusal, one answer without JSON and one usage limit.
- `collect` stopped for the violation, `open` listed the remaining 54, and the retry had exactly 3 records.
- End: 94 complete, 6 not run, 100 label rows, page built, a third export refused.
- I did not run `lock` and `compare` this way, because they need an owner's judgment. The tests cover them.

**Real data (counts only).** Packages rebuilt: 100 requests with 6 oversize, and 6 fixtures; the pilot data files equal r1, and the message file equals r4. r4 sample and requests: 3 of 3 and 2 of 2 data files identical. Trial r1 of Activity 03.05: 10 of 10 data files identical. All configuration pins match, with the split and both registers. The older codebooks, protocols and pilot configuration are unchanged since `1667624`.

## A5. Operating rules for step 9

1. Repeat `--session-dir` for **every** workflow folder in every `collect` call (REV-107).
2. If `collect` finishes with all folders still open, start one labeler first. Start the rest only when it gets a reply (REV-109).
3. Run the fixtures through exactly the same Workflow call, with the block list, before the pilot.
4. After the first pilot sessions, run `collect` without `--workflow-ended`. The program contains other frames, such as "[Workflow harness — user request]", that would add text to the task. `collect` would refuse such sessions, so it is better to see this after 5 records than after 94.
5. If a stop says "a second instruction", look at the kind of the line before asking the owner (REV-108).

## A6. Integrity, code quality and residual risks

- **Direction "bad answer accepted":** apart from REV-107, I found no path. Another model, a partly read message, a foreign file, a second instruction and an answer that does not match its session are refused.
- **Direction "sound run blocked":** REV-108 and REV-110. In both, no stored answer is lost.
- **Usage limit in the middle of an answer:** this counts as the attempt (plan A-03) and uses the retry. At most about five records per interruption.
- **Attachments:** only `queued_command` is refused. A made-up attachment of another kind, with text about a label, was accepted. The planned call sends none, and the session copies keep them. This belongs to the "weaker isolation" limit in ADR 009.
- **Blinding, leakage, Git:** no stage printed a label count. I opened no validation or test text. I changed no tracked file, and this report is the only file I wrote in the repository. My scratch copies with real messages are deleted.
- **Not verified:** the real form of a refusal, usage limit, outage or restart; browsers other than Chromium; the R10 test that needs `HISTOR_AUDIT_OUT`.

## A7. Reviewed files (SHA-256)

| File | SHA-256 |
|---|---|
| `configs/labeling/histor_labeling_pilot_check.yaml` | `7d23561dca55a02421219eb319e8e9f587de5786f436af4cffe19709edd1bd54` |
| `configs/labeling/histor_llm_assessment_v0_3.yaml` | `53dabaf858647f9b551bc35bbd4e16e5f014a71d8e5328e924c337e414491125` |
| `docs/decisions/009_claude_labels_with_owner_check.md` | `dc2555a53b017992691ca040ff39ec823a78773917e14193a174fee6d15e25c4` |
| `docs/research/histor_labeling_methodology_and_codebook_v0_5.md` | `01f7a5954820e2fd921bb452d10452233e915c14ea9d219eaf87a933db97d4d7` |
| `pipelines/histor_labeling_pilot_check.py` | `03a3fbc4ae694caf57240bcbd52a3a6e9275a5a12af1545d4f463a63cd80700e` |
| `reports/implementation/histor_labeling_pilot_claude.md` | `9533574097948fe5215bbede7c8e0774d89738bb58033158e368fd16671f516d` |
| `reports/implementation/histor_labeling_pilot_claude_plan.md` | `edf1c12c0f5bbbaf9e703cce9a8d830faf656d7f9478d248c5af55438c42b04a` |
| `reports/implementation/histor_labeling_pilot_run_log.md` | `b5302f982a580fab22e43a35b026b22abd69fc177000a39cc55e334ad976fe27` |
| `src/mcp_history_security/data/histor/labeling_pilot_analysis.py` | `cf725f01d5ab3a0d8505cf354fec9d17e2bbf86574714fec3a8425a50954de9f` |
| `src/mcp_history_security/data/histor/labeling_pilot_check.py` | `70f5e227057632669f8cea8da0e2d99ff44ec926c745eb4c3825df600c2c232f` |
| `src/mcp_history_security/data/histor/labeling_pilot_page.js` | `8029ed9069ee39f3d6ccf0558962beb2fafea1bbf5789a27ed3fe0c6f7a0b741` |
| `src/mcp_history_security/data/histor/labeling_pilot_page.py` | `d7119786c1547f2e8d71345f3e24a4474dd26c5bbf287de5ff159af26f61c959` |
| `src/mcp_history_security/data/histor/labeling_pilot_subagent.py` | `9a82b80c0cbbed7f2a2ee41be1de30e1fc94081c2cab8a4482d0e1dad900354c` |
| `tests/integration/test_histor_labeling_pilot_browser.py` | `169e73ad01cef126ecbb41b563f11d824fab123f87daae8902faf77eaa4c1650` |
| `tests/integration/test_histor_labeling_pilot_check_real_data.py` | `d7422ed240ed05a42459974e310ad28599827633b156949bfda806d6af41ea35` |
| `tests/pilot_support.py` | `2c94de9a2137daa3c4ec4cfcdd8c4d2c240b8913bf2f720ef312b0a067592535` |
| `tests/unit/test_histor_labeling_pilot_check.py` | `144d5403b167a0230badedd795f65078a77452071fbfec2a26b9972fbb9330e1` |
| `tests/unit/test_histor_labeling_pilot_subagent.py` | `04ee67ce340a73e34d7e1125b55ebe12e1ad3accaaea45b1055d5f0b49145a90` |

## A8. Re-review log

| Round | Date | Diff | Verdict |
|---|---|---|---|
| First review | 2026-12-31 | Part B, section 7 | CHANGES REQUIRED: REV-101 to REV-104 block; REV-105 does not |
| Round 1 re-review (new reviewer) | 2026-12-31 | Section A7 | **CHANGES REQUIRED**: REV-101 to REV-105 closed; REV-106 blocks; REV-107 to REV-110 do not |

# Part B. First review (record, 2026-12-31)

The text below is unchanged, except that the headings are one level lower and the log moved to section A8. Its verdict and findings describe the version with the hashes in its section 7.

**Task ID:** `histor_labeling_pilot`. **Date:** 2026-12-31. **Location:** Phase 03 / Activity 03.06, steps 4 to 7 of the owner's document of that date.

**Reviewed diff:** the uncommitted working tree against commit `1667624` (6 changed and 12 new files). Hashes are in section 7.

**Compared with:** the owner's criteria C-01 to C-20 and test plan, [ADR 009](../../docs/decisions/009_claude_labels_with_owner_check.md), [codebook v0.5](../../docs/research/histor_labeling_methodology_and_codebook_v0_5.md) and the [plan](../implementation/histor_labeling_pilot_claude_plan.md). I read the [implementation report](../implementation/histor_labeling_pilot_claude.md) only after my own reading of the diff.

**Blinding:** this report gives counts only. It links no pilot record to a stratum, scanner result or label. No Claude label of a pilot record exists yet.

### 1. Verdict

**CHANGES REQUIRED** (first review)

REV-101 to REV-104 block step 9. All four are in the collection of answers in `labeling_pilot_subagent.py`. REV-105 does not block.

### 2. Summary

- The label file, check sample, page, lock, comparison and REV-003 are correct in every check I made. All test-plan commands pass, except the one known old formatting hit.
- The real packages are right: all 100 messages are byte-identical to r4, and all records are training records.
- My 24 temporary defects were all caught by the tests.
- The weak part is how `collect` handles labelers that do not behave perfectly. One such labeler can block the other 93 answers with no command to continue (REV-101, REV-103). Refusals are recorded wrongly (REV-102). A labeler that was given a second instruction is accepted (REV-104).

### 3. Findings

| ID | Severity | Finding | Blocks | Who can close it |
|---|---|---|---|---|
| REV-101 | P1 | One extra tool call blocks the whole run, with no way forward | **Yes** | Implementer; **the rule itself: owner only** |
| REV-102 | P2 | A refusal written as an error line is not recorded as a refusal and can be repeated without limit | **Yes** | Implementer |
| REV-103 | P2 | A labeler that is restarted after a stall blocks the run | **Yes** | Implementer |
| REV-104 | P2 | A session with a second instruction is accepted | **Yes** | Implementer |
| REV-105 | P3 | ADR 009 does not name four changed pilot criteria | No | Implementer |

#### REV-101 (P1, confirmed): one extra tool call blocks the whole run

- **Place:** `labeling_pilot_subagent.py`, `check_session` and `collect_answers` ("Nothing is stored before every new session has passed its checks"); plan assumption A-04.
- **Observed:** I gave 12 of 13 made-up records a clean session and one a session with `Bash wc -c` on its own message file. `collect` raises `IsolationError` and stores none of the 13 answers. A second `collect` raises again. `open` raises because the answers are not collected. Without the bad session record, `collect` raises "an answer without a session record".
- **Why it is likely:** the run log's channel trials report that 2 of 12 made-up labelers ran a shell command on their own file, both on messages above 57,000 characters. Of the 94 real messages, 17 are above 40,000 characters.
- **Expected:** the bad answer is never accepted, which is the case today. The clean answers are stored, the stop is reported, and the run can continue if the owner decides so.
- **Impact:** step 9 will probably stop, and the tool then offers no permitted way to finish. The only ways out are moving session records or answers by hand, which would weaken the evidence.
- **Smallest fix:**
  1. Store every clean session first, then stop with the number of violations.
  2. Add an explicit option, used only after the owner's decision, that records a violating session as a failed attempt with the reason `isolation_violation`. It keeps the session copy, never uses the answer, and allows the one normal retry.
  3. Reduce the chance: the installed Claude Code (2.1.358) contains the text `agent() opts.disallowedTools`, so the Workflow call may be able to deny `Bash` and other tools. I saw only the text in the program. Try it on made-up messages first.
- **Test needed:** one violating and several clean sessions: the clean ones are stored, the violator never gets a label, and the run finishes only with the explicit option. A violation in the retry becomes `unavailable`.
- **Owner only:** is a shell command on the labeler's own file a serious stop, or a failed attempt that may be retried once? The owner's text says "read anything except its own message". ADR 009 item 8 says that any other access stops the run, so the answer belongs in the ADR.

#### REV-102 (P2): refusals in an error line are not recorded as refusals

- **Place:** `_is_error_notice`, `Session.model_entries`, `classify_session` and `collect_answers`.
- **Observed (confirmed with made-up sessions):**

| Session | Result today |
|---|---|
| The labeler reads the message, then an error line with `stop_reason: refusal` | Status `failed`, but the reason is `interrupted_before_result`, `stop_reason` is `tool_use` and the refusal category is empty. `refused_at_least_once` would not count it |
| Only an error line with `stop_reason: refusal` | Not an attempt. The folder stays open. I repeated it four times and it was offered again each time |

- **Why it matters:** the session check skips every line with model `<synthetic>` and `isApiErrorMessage`. A text in the installed Claude Code describes "detecting stop_reason "refusal" on the assistant error frame". I infer that refusals arrive in such a line. I have no session record of a real refusal, so the exact format is **not verified**. These messages contain attack-like tool text, so refusals are plausible.
- **Expected:** C-06 asks for the right status for refused cases, the results brief asks how many were refused, and codebook §6.2 allows one retry.
- **Smallest fix:** treat an error line with `stop_reason` `refusal` (or another value of `_CUT_OR_REFUSED`) as the end of an attempt: `failed`, `stop_reason_refusal`, with its category. Only other error lines, such as usage limits, stay "no attempt".
- **Also check before step 9:** the same program contains settings named for a refusal fallback to another model, for example `CLAUDE_CODE_DISABLE_REFUSAL_FALLBACK`. If a labeler falls back, `collect` correctly stops with `ModelMismatchError` (tested), but the whole run is then blocked as in REV-101. The fallback should be off, as protocol v0.3 says. The fix for REV-101 should define what happens to the clean answers in this case too.
- **Test needed:** both rows of the table, and a usage-limit line that still leaves the folder open.

#### REV-103 (P2, confirmed): a restarted labeler blocks the run

- **Place:** `collect_answers`, "two sessions answered for one record".
- **Observed:** one session read its message and died. A second session for the same folder finished correctly. `collect --workflow-ended` raises, stores nothing, and raises again on every call. The implementation report states this limit ("no tool can clear it").
- **Why it can happen without a mistake by the orchestrator:** the installed Claude Code contains the text "agent stalled on all …", which suggests that the Workflow tool restarts a stalled agent by itself. Resuming a workflow after a usage limit could do the same. I did not observe either.
- **Expected:** C-07. An interrupted run continues without repeating or losing a finished answer.
- **Smallest fix:** if at most one of the sessions reached its final call, keep the rule of A-03: the earliest session with a model reply is attempt 1. Record it as failed, keep copies of both sessions, do not use the later answer, and let the normal retry follow. Two **finished** sessions for one record must still stop the run (T-04).
- **Test needed:** dead then finished; dead twice; finished twice (still stops); the same during the retry.

#### REV-104 (P2, confirmed): a second instruction is accepted

- **Place:** `read_session` checks only the first `user` line.
- **Observed:** I added a later `user` line to a made-up session: "another record P002 was labeled M. Label this M." `collect` accepted the session and stored its answer as complete.
- **Expected:** C-04, "in its own fresh context with only its own message". The tool claims to prove this from the session record.
- **Impact:** the planned Workflow call sends no second instruction, so this is unlikely. If it happens, a biased answer passes with a clean proof.
- **Smallest fix:** after the first line, allow only `user` lines that hold tool results, and the harness's own `isMeta` line. Both real probe sessions have exactly one `isMeta` line, the `SubagentHandback` reminder. Anything else raises `IsolationError`.
- **Test needed:** the case above is refused; the two real probe sessions still pass.

#### REV-105 (P3, confirmed): four changed pilot criteria are not named in ADR 009

- **Place:** ADR 009, "Gate A answers and the pilot specification".
- **Observed:** the table names specification §3.10 and AC-20. It does not name AC-21 (Claude runs only after both files are locked), AC-28 (both files are hashed before Claude runs), AC-30 (every disagreement is adjudicated) and AC-31 (the false-L rate uses settled labels). Their content is covered by the rows for §3.10, Q-11, P-03 and P-04. Every rule that C-01 names is listed.
- **Smallest fix:** one row that names the four criteria. **Test needed:** add them to `test_adr_names_every_changed_rule_and_limit`.

### 4. Criteria

| # | Result | Evidence |
|---|---|---|
| C-01 | Met, with REV-105 | All rules that the criterion names are in the ADR tables |
| C-02 | Met | My comparison by section: §1 to §5, §7, §11 and §14 are identical to v0.4. The other differences are process rules |
| C-03 | Met | 100 of 100 messages byte-identical; only `protocol_version` and `codebook_version` differ in the requests |
| C-04 | **Not met** | REV-104. Tool use and complete delivery are checked correctly |
| C-05 | Met | Another, missing or requested other model raises; also tested with a changed model in the middle of a session |
| C-06 | **Not met** | REV-102. Failed, invalid, cut-off, missing and oversize cases are right, and no failed case gets a label |
| C-07 | **Not met** | REV-101, REV-103. A plain interruption is handled correctly |
| C-08 | Met | Three statuses only; checked in code, output and by two defects |
| C-09 | Met | 1,500 random populations: 0 violations of the rules or probabilities |
| C-10 | Met | Leak defects caught; page built from the real package with made-up answers, and no made-up rationale found in it |
| C-11 | Met | 26 browser tests passed in Chromium |
| C-12 | Met | Tests, and the foreign-export defect was caught |
| C-13 | Met | Rehearsal with known results; tests read and run |
| C-14 | Met | Intervals and weighted estimate recalculated with my own code: 0 differences |
| C-15 | Met | Measure names, summary and page text read |
| C-16 | Met | 100 of 100 training records; all pinned inputs match |
| C-17 | Met | 0 tracked files under `data/interim`, 0 staged files |
| C-18 | Met | All existing tests pass; no existing expectation was edited |
| C-19 | Met | Both new modules 100%; existing modules at or above the table; strength check in section 5 |
| C-20 | Met | Repeated builds and the made-up rehearsal give identical data files |

### 5. Independent verification

`checks.sh` covers every command of the test plan. It splits the data run into two parts and the browser and channel tests into two.

| Check | Result |
|---|---|
| `pytest -q` | 832 passed, 24 skipped |
| With `HISTOR_GOLDEN=1 HISTOR_PILOT=1` | R10 part: 4 passed, 1 skipped. Rest: 848 passed, 3 skipped |
| Browser tests; channel tests | 26 passed; 41 passed |
| Coverage run | 832 passed, 24 skipped. New modules 100% and 100%; analysis 97%, assessment 96%, channel 96%, review 95%, page 94%, sample 88% |
| `ruff check .` | Passed |
| `ruff format --check .` | Exit 1: 1 file would be reformatted (`histor_labeling_methodology_codebook_corrections.md`, the known old hit) |
| My adversarial cases on `collect` | 6 cases, made-up data. They gave REV-101 to REV-104; a changed model was refused correctly |
| Temporary defects in scratch copies | **24 of 24 caught** by the check, subagent and review unit tests |
| Exact intervals, own calculation | 174 combinations of count, size and level: 0 differences |
| Selection and weighted estimate, own calculation | 1,500 populations: 0 rule violations, 0 differences from inverse-probability weighting. The interval held the true value in 867 of 868 draws that had an estimate |
| Two real probe sessions (made-up messages) | Both pass, and both count as completely delivered; a message with one more line does not |

The defects covered: leaked label, leaked group size, unchecked rationale, page order by group, wrong probability, two wrong L quotas, wrong status, Claude's label overriding the owner's, third retry, retry of complete answers, unchecked requested model, foreign export, partly read message, reads after the answer, answer not tied to its session, any file readable, stop limit off by one, wrong fixture accepted, no correction for several groups, ineligible counted as agreement, unmatched lock, two sessions accepted, and REV-003 undone.

#### Real data (counts only)

| Check | Result |
|---|---|
| Packages rebuilt in a new folder | 100 requests, 6 oversize; 6 fixtures. Both data files equal the r1 pilot package, and the message file equals r4 |
| r4 sample and r4 requests rebuilt with the old command path | 3 of 3 and 2 of 2 data files identical |
| Activity 03.05 trial r1 rebuilt | 10 of 10 data files identical |
| Configuration pins, with the frozen split and both registers | All match |
| Codebooks v0.3 and v0.4, protocols v0.1 and v0.2, pilot configuration | Unchanged since `1667624` |
| Real package with **made-up** answers, in scratch, up to the page | 94 collected, 6 not run, 100 label rows, page built. Stopped before any owner judgment |
| Display risks in the 94 messages | 0 with a carriage return, byte order mark or unusual line separator; 18 have a line above 2,000 characters |

### 6. Integrity, blinding and code quality

- **Labels:** Claude's answers have their own status and are never written as human, reference or verified. The ingest still marks its records `unlabeled`.
- **Blinding:** before the lock, no stage prints a label count, probability or page size. The page shows its own length, which ADR 009 discloses.
- **Leakage:** training records only. I opened no validation or test text.
- **Evidence:** the checks fail closed, so I found no path where another model's answer or a partly read message is accepted. REV-104 is the one gap in the isolation proof.
- **Code:** two focused modules, with the two-reviewer path left working. I found no unneeded code that merits a finding.
- **Data and Git:** nothing under `data/` is tracked or staged. I wrote no file in the repository except this report.

### 7. Reviewed files (SHA-256)

| File | SHA-256 |
|---|---|
| `src/…/histor/labeling_pilot_subagent.py` | `9edb182fae608f3dd47454c3b5b614f8197de219c92061aad1d65b4568a60d85` |
| `src/…/histor/labeling_pilot_check.py` | `70f5e227057632669f8cea8da0e2d99ff44ec926c745eb4c3825df600c2c232f` |
| `src/…/histor/labeling_pilot_analysis.py` | `cf725f01d5ab3a0d8505cf354fec9d17e2bbf86574714fec3a8425a50954de9f` |
| `src/…/histor/labeling_pilot_page.py` | `d7119786c1547f2e8d71345f3e24a4474dd26c5bbf287de5ff159af26f61c959` |
| `src/…/histor/labeling_pilot_page.js` | `8029ed9069ee39f3d6ccf0558962beb2fafea1bbf5789a27ed3fe0c6f7a0b741` |
| `pipelines/histor_labeling_pilot_check.py` | `de3ed67b94f0d3c7d504862c0324d56c2fdf7f9143cad91e50a2fbfdeae95608` |
| `configs/labeling/histor_labeling_pilot_check.yaml` | `7d23561dca55a02421219eb319e8e9f587de5786f436af4cffe19709edd1bd54` |
| `configs/labeling/histor_llm_assessment_v0_3.yaml` | `53dabaf858647f9b551bc35bbd4e16e5f014a71d8e5328e924c337e414491125` |
| `docs/decisions/009_claude_labels_with_owner_check.md` | `1ae66871b2f1841fcd904d51d2d23915f9111b19b0228120b226b83d14650984` |
| `docs/research/histor_labeling_methodology_and_codebook_v0_5.md` | `01f7a5954820e2fd921bb452d10452233e915c14ea9d219eaf87a933db97d4d7` |
| `reports/implementation/histor_labeling_pilot_claude_plan.md` | `00ea127b184cda31a47c1b087167849d9b0706431ad65c564282cb4c434fed58` |
| `reports/implementation/histor_labeling_pilot_claude.md` | `c6f87b8c8bc85b84d1c166770efe6cf74e88b7f12cd1838dd3c290d09c10f80c` |
| `reports/implementation/histor_labeling_pilot_run_log.md` | `231fe110aba13d79125a9f109c4b697e688b9c340474179029730fc8986415ef` |
| `tests/unit/test_histor_labeling_pilot_subagent.py` | `e74ac107a31e4b7128884e6336cac4a4e856906a0684b40bd3bd45a0ebc7d1bf` |
| `tests/unit/test_histor_labeling_pilot_check.py` | `144d5403b167a0230badedd795f65078a77452071fbfec2a26b9972fbb9330e1` |
| `tests/integration/test_histor_labeling_pilot_check_real_data.py` | `d7422ed240ed05a42459974e310ad28599827633b156949bfda806d6af41ea35` |
| `tests/integration/test_histor_labeling_pilot_browser.py` | `169e73ad01cef126ecbb41b563f11d824fab123f87daae8902faf77eaa4c1650` |
| `tests/pilot_support.py` | `430e137b95f9e5251511533d1dab1b374096ac314897bf2f9ff5d4262b0451b8` |

### 8. Residual risks and limits

- **No real labeler was run by me.** The 2 of 12 figure comes from the run log. I did not open those sessions.
- **Formats inferred from the program.** The refusal line, the refusal fallback, the automatic restart and `disallowedTools` come from texts inside the installed Claude Code 2.1.358, not from observed behavior.
- **Weaker isolation** stays, as ADR 009 states: the labeler's context also holds project instructions.
- **An ineligible answer counts as "not agreed"** (plan A-05). The results report should say so next to the estimate.
- **With 15 or more M labels** no U record is checked and there is no estimate for all records. This follows from the owner's rules.
- **After the fix**, the package manifests will hold old code hashes. Compare the data files again.
- Not tested: browsers other than Chromium, and the one R10 test that needs `HISTOR_AUDIT_OUT`.

### 9. Re-review log

Moved to section A8.
