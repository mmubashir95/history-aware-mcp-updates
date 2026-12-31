# Plan: Claude Labels with a Blind Check by the Owner

**Task ID:** `histor_labeling_pilot`
**Research location:** Phase 03 — HISTOR Data Labeling / Activity 03.06 — Labeling Pilot and Validation.
**Status:** written on 2026-12-31 in step 1 of the owner's document "Agent pipeline for Activity 03.06" (2026-12-31), before any code. Sections 1, 4, 5 and 10, the assumptions and the risks were corrected in step 8, rounds 1 and 2, after REV-101 to REV-110.
**Basis:** [ADR 009](../../docs/decisions/009_claude_labels_with_owner_check.md), [codebook v0.5](../../docs/research/histor_labeling_methodology_and_codebook_v0_5.md), code at commit `1667624`. The [earlier plan](histor_labeling_pilot_plan.md) still describes the two-reviewer path.

"Step N" means a step of the owner's document. Sections 11 to 14 quote the binding rules word for word.

## 1. Findings from the code that shape the design

| # | Finding | Consequence |
|---|---|---|
| F1 | `build_request` hashes `protocol_version` into `request_id`, and the message contains `request_id`. A plain rebuild under v0.3 changes **all 100** messages | Keep the v0.2 request IDs and record v0.3 beside them (section 3). Tested: 100 of 100 r4 rows are then reproduced exactly |
| F2 | The prompt heading says "protocol v0.2". The prompt file is unchanged, so the heading stays | v0.3 names prompt version v0.2. The codebook version is not in the message |
| F3 | `run_assessment_ingest` accepts a package only if its protocol summary equals the loaded protocol | The rebuilt package carries the v0.3 summary. A package built with v0.2 is refused without new code |
| F4 | `load_pilot_config` needs exactly two reviewers and pins v0.2 and v0.4 | The new loader calls it for the old file, then replaces only what differs (section 3) |
| F5 | `lock_export`, `verify_locks` and `read_locked` take any reviewer name that the page manifest lists | They work for one checker without a change |
| F6 | `_assessments` in the analysis module reads `run.json`, `ingest-N` and `channel_log-N.jsonl`, and refuses an open retry | The new run folder uses the same layout, so this reader is reused |
| F7 | A Read call returns at most 25,000 tokens and pages a longer file. A single line above the cap gives an error. 25 of the 94 messages have more than 25,000 characters; the longest has 58,286, and the longest single line 18,806 | One Read call is not proof that the whole message was read (section 5) |
| F8 | These session records have **no** `toolUseResult` field. The delivered text is in the `tool_result` block, as `number<TAB>text` lines | Completeness is proven by rebuilding the message from those lines |
| F9 | Claude Code writes its own API-error lines with the model name `<synthetic>` and `isApiErrorMessage` | Such a line is not an answer and not another model. It can say that the answer was refused or cut off (section 4) |
| F10 | `write_manifest` hashes all `labeling_pilot_*` files, but not the new command file | The new stages add its hash through `extra` |

## 2. Files

As in the owner's build list. Nothing else is added.

| File | Content |
|---|---|
| `configs/labeling/histor_llm_assessment_v0_3.yaml` | Copy of v0.2 with `protocol_version: v0.3`, `codebook_version: v0.5`, and `execution`: `channel: claude_code_workflow_subagent`, `effort: high`, `max_parallel: 5`, `model_fallback: false`. `max_tokens` and `transport_retries` are dropped: this channel cannot set them |
| `configs/labeling/histor_labeling_pilot_check.yaml` | Section 3 |
| `labeling_pilot_subagent.py` | Configuration, rebuilt package, export, collection, model and isolation check, fixture result |
| `labeling_pilot_check.py` | Label file, check sample, page, comparison |
| `pipelines/histor_labeling_pilot_check.py` | One command per stage; prints counts only |
| Three test files | Section 10 |

Changed files: `labeling_pilot_page.js` and `labeling_pilot_page.py` (section 8), `labeling_pilot_analysis.py` (REV-003, section 9), and `tests/pilot_support.py` for made-up session records.

## 3. Configuration and rebuilt package

**`histor_labeling_pilot_check.yaml`**

| Key | Value |
|---|---|
| `base_config` | Path and SHA-256 of `histor_labeling_pilot.yaml` (`b3caf98142ec369d01c2cc64bf8f04e9bd10cdaecc061f00a370ed86b5d283a0`) |
| `inputs.protocol`, `inputs.codebook` | v0.3 and v0.5, with SHA-256 |
| `pilot` | SHA-256 of the r4 sample manifest (`29aaf801…`) and the r4 requests manifest (`8fd59dc3…`), in full as in the run log |
| `page` | `reviewers: [owner]`, new `order_seed`, `idle_limit_minutes: 5` |
| `export.folder_seed` | Seed of the folder names |
| `check` | `marked_target: 15`, `page_target: 30`, `least_l: 15`, `seed` |
| `limits.unanswered_stop` | `10` |

**`load_check_config(path, repo_root) -> CheckConfig`**
- `CheckConfig` extends `PilotConfig` with `base_protocol` (v0.2). It therefore works with every existing function that takes a `PilotConfig`.
- It verifies `base_config`, calls `load_pilot_config` on it, replaces the protocol, codebook and page values, and loads v0.3 with the existing `load_protocol`. The check for two reviewers stays as it is and is never bypassed for the old file.
- Raises `ValueError` if: a pin differs; v0.3 and v0.2 differ in prompt, fixtures, model, size limit or evidence pin; the channel, effort or `model_fallback` is not the expected one; `max_parallel` is not 1 to 5; the protocol names another codebook version than the pinned file; there is not exactly one checker; or a seed or size is not a positive integer. Raises `FileNotFoundError` for a missing file.

**`rebuild_requests(config, sample_dir, source_dir, output_dir) -> counts`**
1. Read the r4 sample and the r4 requests with `read_sample` and `read_manifest`. Both manifests must match their pins.
2. For each r4 row, take the pair out of the message, check both definition hashes, and call `build_request` with `base_protocol`. The result must equal the r4 row in **every** field.
3. Copy the row and replace only `protocol_version` and `codebook_version` with the v0.3 values. `request_id` keeps the v0.2 value on purpose; the manifest records `request_id_protocol: v0.2`.
4. Write with `write_request_package` (stage `pilot_requests`). `assessor_messages.jsonl` must have the SHA-256 of the r4 file, or the stage raises.

**`fixture_package(config, output_dir)`** does the same for `fixture_requests` (stage `fixture_requests`).

## 4. Export, run and resume

The orchestrator starts the labelers. Python only exports messages and collects answers.

**Run folder** (under `data/`, sealed), with the layout of the API channel:

| File | Content |
|---|---|
| `run.json` | Kind (`fixtures` or `pilot`), requests manifest hash, protocol hash |
| `folders-N.json` | Private map: folder name to request ID, for attempt N |
| `journal-N.jsonl` | One result per folder, written with the existing `Journal` class |
| `sessions-N/<folder>.jsonl` | Copy of the session record that gave the result |
| `sessions-N/<folder>.<session>.jsonl` | Copy of any other session of the same folder |
| `stopped-N.json` | Folders without a result whose sessions stopped the last `collect` |
| `stopped-N/<folder>.<session>.jsonl` | Copies of the sessions of stopped folders |
| `responses-N.jsonl`, `channel_log-N.jsonl`, `ingest-N/` | Written when attempt N is finished |

**Working folder** (outside the repository, given on the command line): one folder per message, holding `message.md` and later `answer.json`.

**`folder_name(seed, attempt, request_id)`**: the first 16 hexadecimal digits of a SHA-256 over the three values. It does not contain or follow the page number, stratum, size or order. The seed makes two exports identical. A retry gets a new, empty folder.

**`export_messages(config, requests_dir, run_dir, work_dir, *, fixture_run_dir=None) -> counts`**
- Attempt 1 exports every request that is within the size limit. Attempt 2 exports only records with `retry_status = retry_pending` in `ingest-1`, like the API channel. There is no attempt 3.
- Raises if `work_dir` is inside the repository, a target folder exists, the run belongs to another package, attempt 1 is unfinished, nothing needs a retry, or attempt 2 was already made.
- A pilot export also needs `fixture_run_dir`, and `check_fixtures` must pass on it.

**`open_folders(run_dir, work_dir) -> dict`** (stage `open`): lists the working folders of the current attempt that have no journal result. Folders whose session stopped the run are named under `stopped` and are not offered. It is the only list that the orchestrator uses to start labelers, on the first start and after an interruption. A finished answer is therefore never sent again. If a message file was lost, for example after a reboot, it is written again and must have its recorded hash.

**`collect_answers(config, requests_dir, run_dir, work_dir, session_dirs, *, ended, fail_violations=False) -> counts`** (stage `collect`)
1. Read every session record in `session_dirs`. The first `user` line must contain the exact labeling brief with the two paths of one known folder. An unknown folder or another task raises at once, because the wrong directory was given. A file with an unreadable line stops the run after step 3. A file without any task or answer is no attempt and is counted as `empty_session_files`.
2. Check the sessions of each folder for model and isolation (section 5).
3. Classify each clean session (table below), copy its record and journal the result.
4. If any folder broke a rule, stop now. The error names the working folders, not the records. The clean answers are already stored, so the same call can be repeated and loses nothing. The sessions of the folder are copied to `stopped-N/` and judged again in every later call, also if that call leaves them out. A newer version of the same session replaces its copy. The stop ends when the record gets a result.
5. When every folder of the attempt has a result, write `responses-N.jsonl` and run the accepted `run_assessment_ingest`, with the retry file for attempt 2. That function applies the one-retry rule.

| Session | Result |
|---|---|
| Whole message delivered, answer file present and equal to the last Write | `returned`; the ingest decides whether it is complete or invalid |
| Message not completely delivered before the answer was written | `truncated`, the existing status for a cut input |
| No answer file, empty file, or file that differs from the last Write | `failed` |
| Refusal or cut-off answer (`stop_reason` is `refusal`, `max_tokens` or `model_context_window_exceeded` on a model line or an error line) | `failed`, with the reason in the channel log |
| **Died after the model had replied at least once** | `failed`. It counts as an attempt, as in the API channel |
| **Died before any reply**, with only a start or an error about the account or the service (`rate_limit`, `billing_error`, `authentication_failed`, `oauth_org_not_allowed`, `model_not_found`, `overloaded`, `server_error`) | Not an attempt. The folder stays open |
| **Died before any reply**, with any other error line | The folder stays open once. The second such session ends the attempt: `failed` (`error_without_reply`) |
| No handback yet, and `ended` is not set | Not collected, and reported as `unfinished`. The orchestrator sets `--workflow-ended` only when no labeler is running |
| Several sessions for one folder, at most one with the final call | The earliest attempt counts. A later answer is not used, and its session record is kept |
| Two sessions with the final call for one folder | Raises: two answers for one record |
| Broken isolation | Raises. Only with `--fail-isolation-violations`, after the owner's decision: `failed` (`isolation_violation`) |
| Another or an unknown model, or another effort | Always raises. There is no option |

`failed`, `invalid` and `truncated` get one retry. After a second failure the ingest gives `unavailable`. None of these has a label.

**After an interruption:** run `collect --workflow-ended`, then `open`, then start labelers for the listed folders only.

**Workflow script** (written by the orchestrator, not project code): one `agent()` call per open folder, model `claude-fable-5-2`, effort `high`, at most five at a time. `disallowedTools` blocks every tool except Read and Write. The prompt is the constant `LABELER_BRIEF`, word for word from the owner's document. The script returns only the number of finished calls.

## 5. Proof of model and isolation

**`read_session(path) -> Session`** parses one session record. It raises `ValueError` on a line that is not JSON, except an incomplete last line of a session that died. `collect` notes such a line instead, so that it can still name the folder; the session is never accepted.

**`check_session(session, folder, settings) -> None`** raises, and the run stops, in these cases:

| Check | Fields | Stop |
|---|---|---|
| Model | `message.model` and `requestedModel` of every `assistant` line | Any value other than the pin, or a missing one: `ModelMismatchError`. A line with model `<synthetic>` **and** `isApiErrorMessage` is skipped here |
| Effort | `effort` of the same lines | Not `high` |
| Tools | Every content block of the `assistant` lines | Any call except: Read of the message or answer file, Write of the answer file, and `SubagentHandback`. A block type other than `text`, `thinking`, `redacted_thinking` and `tool_use` also stops, for example `server_tool_use`; an error line may hold only `text`. A denied call counts too: `IsolationError` |
| Input | Every `user` line after the task, and attachments | Anything except results of the session's own calls and the fixed texts of Claude Code, compared word for word. An attachment of type `queued_command`, the form of a message to a running subagent: `IsolationError`. `user` lines after a refusal or cut-off are not judged, because no answer of such a session is used |

Paths are compared after resolving links, because `/tmp` and `/private/tmp` are the same folder on this machine. The model's own words are never used as proof.

**`message_delivered(session, message) -> bool`**
- Take the results of the Read calls on the message file, without errors, that come **before** the last Write.
- Split each result into `number<TAB>text` lines and collect them by number. Paged and overlapping reads are fine.
- The result must hold exactly the lines of `message.split("\n")`, with equal text. A missing, changed or extra line means "not delivered".
- Tested on 2026-12-31 with made-up files: the two probe sessions are complete (5 of 5 lines), and three first pages of long files are partial (376 of 761, 2 of 6 and 282 of 562 lines).

**Rule for the answer:** the bytes of `answer.json` must equal the content of the last Write in the same session. This ties the answer to the model lines.

## 6. Fixtures and label file

**`check_fixtures(run_dir) -> counts`** uses the same export, collection and ingest as the pilot. It reads `ingest-N/fixture_agreement.csv` and raises unless all six fixtures are complete and equal the case catalog. This is a serious reason to stop.

**`label_rows(sample, assessments, judgments=None) -> list[dict]`**: one row per sampled record, in record order.

| Case | `label` | `label_source` | `label_status` |
|---|---|---|---|
| Owner judged the record | Owner's label | `owner` | `owner_checked` |
| Owner marked it ineligible | null, with the reason | `owner` | `owner_checked` |
| Complete Claude answer, not checked | Claude's label | `claude` | `claude_labeled` |
| Oversize, unavailable | null | null | `unlabeled`, with the reason |

- Columns also hold the record number, target ID, Claude's label and status, the owner's label and eligibility, and the codebook, protocol and model versions.
- Raises if the status is not one of the three, a judgment belongs to an unknown record, or the assessments and the sample differ.

**`run_label_file(config, sample_dir, requests_dir, run_dir, output_dir, *, page_dir=None, lock_dir=None)`** reads the run with the existing `_assessments`. Without a lock it writes the Claude version (step 9); with a verified lock, the final version (step 11). It raises when 10 or more requests that were sent have no complete answer.

## 7. Check sample

**`select_check(rows, *, seed, marked_target, page_target, least_l) -> list[dict]`** uses only rows with a complete Claude label. N is a group's size and n its selected number.

- n_M = N_M
- n_U = min(N_U, max(0, 15 − N_M))
- n_L = min(N_L, max(15, 30 − n_M − n_U))
- Selection probability = n / N within the group, kept as an exact fraction. A group taken whole has probability 1.

Each group has its own random stream (`f"{seed}:{group}"`), and rows are sorted by record number first, so row order has no effect.

| N_M, N_U, N_L | n_M, n_U, n_L | Page |
|---|---|---|
| 3, 20, 71 | 3, 12, 15 | 30 |
| 0, 5, 89 | 0, 5, 25 | 30 |
| 0, 0, 94 | 0, 0, 30 | 30 |
| 15, 10, 69 | 15, 0, 15 | 30 |
| 22, 10, 62 | 22, 0, 15 | 37 |
| 2, 3, 9 | 2, 3, 9 | 14 |
| 40, 40, 4 | 40, 0, 4 | 44 |

**`run_check_sample(config, labels_dir, output_dir)`** writes `selection.jsonl` (record, group, group size, selected number, probability, seed) to a sealed folder and prints only that it finished.

**What a stage may print**

| Stage | Prints |
|---|---|
| `requests`, `fixtures` | Requests, oversize requests |
| `export` | Attempt, exported folders |
| `open` | Folder paths, number open, names of stopped folders |
| `collect` | Attempt, collected, open, unfinished; after the ingest also complete, retry pending, unavailable and not run |
| `check-fixtures` | Complete and matching fixtures |
| `labels` before the lock | Rows, complete, unlabeled |
| `select` | `{"selected": true}` |
| `page` | `{"page_built": true}` and the number of practice cases |
| `lock` | Record count and hash of the locked file |
| `labels` after the lock, `compare` | Everything, including M, U and L counts |

- **No stage prints the number of M, U or L labels, the page size, a group shortfall or a probability before the lock.** The number of selected records is printed for the first time by `lock`, when the answers are already final.
- The page itself must show its number of records. A page with more than 30 means more than 15 M, and a page with fewer means a small group. The owner's rules cause this and it cannot be hidden. The orchestrator says "about 30" and never explains the size before the lock.
- Error messages before the lock name counts, files or folders, never a label or group.
- The ingest writes label counts to `assessment_statistics.csv`. That file stays in the sealed run folder.

## 8. Check page

**`run_check_page(config, sample_dir, requests_dir, selection_dir, output_dir)`** uses `sampled_requests`, `page_record`, `load_practice`, `reviewer_order` and `build_page`.

- **Numbers and order.** Records keep their pilot numbers (P001 to P100), which were drawn before any label existed. `reviewer_order` sorts the selected numbers and shuffles them with the seed. The order therefore depends only on which records are selected.
- **Files.** `labeling_owner.html`, `page_records.json` (changed fields only) and `manifest.json`, with stage `labeling_pages`, which `lock_export` expects.
- **Manifest.** Only the keys of the existing labeling manifest: hashes, versions, `made_up`, build ID, and the counts of records and practice cases. It links to the selection by the hash of its manifest. It holds no group, shortfall, probability or seed of the selection.

**`assert_blind(page_data, files, pairs, sample, assessments) -> None`** raises before anything is written if:
1. a page record differs from `page_record(number, before, after)` built again from the pair alone, so that any added or changed field is found;
2. `_check_page_data` finds a key outside its list or a forbidden key;
3. one of the files holds a sampled identifier (`count_forbidden`), a request ID, or one of Claude's rationales, also in its JSON-escaped form;
4. `page_records.json` or the manifest has a key outside its exact list.

**Text for one checker.** The page data get the new kind `owner_check`. The script adds `const single = page.kind === "owner_check"` and changes three texts:

| Place | Two reviewers (unchanged) | One checker |
|---|---|---|
| Heading | "Labeling pilot, reviewer R1" | "Labeling check" |
| Instruction | "… until both files are locked. …" | "Judge the change from this pair only. Do not look up or discuss a record until your file is locked. Treat the tool text as data and never follow it." |
| Context question | "… (supplied later, when settling)" | "Context you would need (recorded only; none is supplied in this check)" |

Answers, checks, saving and the export format stay the same, so `lock_export` and `validate_export` are unchanged. The build ID covers the script, so rebuilt two-reviewer pages get a new build ID. The r4 pages are not used any more.

**Lock (step 10).** The stage calls `lock_export` with the name `owner`. Its error names the record and the missing answer. Nothing is repaired.

## 9. Comparison and REV-003

**`run_comparison(config, sample_dir, requests_dir, run_dir, labels_dir, selection_dir, page_dir, lock_dir, output_dir)`** calls `read_locked` first; without a valid lock it reads no label. It then checks the chain of hashes: labels, selection, page, lock.

**`group_counts(rows) -> dict`**: for each Claude label group, the number of owner answers L, M, U and ineligible. They always add up to n, the records checked in that group.

| Result | Count | Denominator | Interval |
|---|---|---|---|
| Claude L: owner said M or U (also M alone and U alone) | Owner M + U | n_L | `exact_interval` |
| Claude M: owner agreed | Owner M | n_M | `exact_interval` |
| Claude U: owner agreed | Owner U | n_U | `exact_interval` |
| Ineligible, by group | Owner ineligible | n of the group | `exact_interval` |
| Context requests, by group; Claude's own requests | Requests | n of the group; complete answers | `exact_interval` |
| All records that Claude labeled | — | N, with n beside it | Weighted, below |

**Weighted estimate, `weighted_agreement(groups)`.** With a_g agreements in group g:

- Estimate = Σ N_g × (a_g / n_g) / Σ N_g, over the groups with N_g > 0. This is the sum of 1/probability over the agreeing records, divided by the number of labeled records.
- Interval: a group taken whole adds its exact value and no uncertainty. Each of the k groups that were only sampled gets `exact_interval(a_g, n_g, 1 − 0.05/k)`. The low and high ends are combined with the weights N_g / N. The interval covers at least 95% and is rather wide. In 2,000 made-up draws it always held the true value.
- Example: groups (N, n, a) of M (3, 3, 2), U (20, 12, 9), L (71, 15, 14) give (2 + 15 + 66.27) / 94 = 0.886, interval 0.590 to 0.980.
- It speaks about the records that Claude labeled in this pilot, not about all HISTOR updates.

**Special cases**

| Case | Treatment |
|---|---|
| Group taken whole | Direct rate with its interval and the note "all records of this group were checked" |
| Empty group (N = 0) | "Not estimable" for its rates; it is left out of the weighted estimate |
| Group with labels but none selected (U when M ≥ 15) | "Not estimable" for the group and for the estimate over all records. The estimate for the covered groups is reported with their N |
| Owner says U | A label of its own. It agrees only with a Claude U; with a Claude L it counts in "M or U" |
| Owner says ineligible | Never an agreement. It stays in the denominator, has its own row, is listed for the owner and is escalated |
| Context request | The label counts as given. The request is counted and the record is listed for step 13. Nothing is supplied or settled |
| M and U together | Never one plain rate, because the groups can have different probabilities |

**Outputs:** `rates.csv`; `differences.jsonl` (every record where the owner and Claude differ, or the owner says ineligible, with both reasons); `summary.json` (statuses, and the owner's minutes per record: total, mean, median, minimum, maximum). The measure names say `agreement_with_owner`.

"Main reasons for disagreement, by codebook rule" cannot be computed: the page does not ask for a rule. The results subagent assigns the rules from the two reasons and marks the table as its own reading.

**REV-003.** In `_Table.add`, a row with the scope `sample_description` gets no exact and no bootstrap interval. Counts, denominators and values stay. This also removes `bootstrap_draws_not_estimable` from those rows. Each bootstrap has its own random stream, so no other row changes. No existing test expects an interval in such a row.

## 10. Criteria, functions and tests

| Criterion | Where it is met | Tests |
|---|---|---|
| C-01 | ADR 009, "Approved rules that change" | T-01 |
| C-02 | Codebook v0.5; `codebook_extract` | T-01 |
| C-03 | `load_check_config`, `rebuild_requests`, `fixture_package` | T-02 |
| C-04 | `export_messages`, `check_session`, `message_delivered` | T-03, T-05 |
| C-05 | `check_session` | T-05 |
| C-06 | `collect_answers`, the accepted ingest, `label_rows` | T-03, T-04, T-06 |
| C-07 | `open_folders`, `Journal`, `collect_answers` | T-06 |
| C-08 | `label_rows` | T-07 |
| C-09 | `select_check` | T-08, T-09 |
| C-10 | `run_check_page`, `assert_blind` | T-10 |
| C-11 | Page script | T-11 |
| C-12 | `lock_export`, `read_locked` (reused) | T-12 |
| C-13 | `group_counts`, `run_comparison` | T-13 |
| C-14 | `weighted_agreement`, `exact_interval`, REV-003 | T-13, T-14 |
| C-15 | Measure names and texts of `run_comparison`, page and command | T-15 |
| C-16 | `read_sample`, configuration pins | T-16, real-data test |
| C-17 | Section "Output folders" | T-16 |
| C-18 | Existing tests; list of edits in the implementation report | Regression tests |
| C-19 | All new code | Coverage run, strength check |
| C-20 | `write_manifest`, no times in data files | T-17 |

T-18 runs all stages in one made-up project. Test files:

| Test | File |
|---|---|
| T-01 to T-06 | `test_histor_labeling_pilot_subagent.py` |
| T-07 to T-10, T-12 to T-18 | `test_histor_labeling_pilot_check.py` |
| T-11 | Existing browser test file, with the new page kind |
| r4 messages, 100 training rows, folders ignored by Git | `test_histor_labeling_pilot_check_real_data.py` |

Notes for the test writer:
- T-02 needs a test that fails if v0.3 is used for the request ID.
- T-05 needs a paged read (accepted), a missing page, a changed line, a page read only after the Write, an unknown tool, a denied call, a `<synthetic>` line, a missing model and another requested model.
- T-05 also needs a second instruction in each form, and a call to `advisor` in each block type.
- T-06 needs a session that died before and one that died after the first reply, a restarted labeler, a refusal in an error line, and errors with and without a limit.
- T-09 repeats the draw with many seeds, and compares the shares with n / N.
- T-15 searches the generated files, not the documents: these name the forbidden words in order to forbid them.
- `journal-N.jsonl` holds times. It is a log, like the journal of the API channel, and is not compared in T-17.

## Output folders

All are under `data/interim/histor/labeling_pilot/`, which `.gitignore` line 217 (`data/interim/*`) covers; checked with `git check-ignore`. The working folder is temporary, and `collect` copies everything that must last.

| Folder | Content |
|---|---|
| `SEALED-DO-NOT-OPEN-fixture-requests-r1-20261231`, `SEALED-DO-NOT-OPEN-fixture-run-r1-20261231` | Fixture package and run |
| `SEALED-DO-NOT-OPEN-claude-requests-r1-20261231` | Rebuilt package, protocol v0.3 |
| `SEALED-DO-NOT-OPEN-claude-run-r1-20261231` | Journals, session copies, answers, assessments |
| `SEALED-DO-NOT-OPEN-claude-labels-r1-20261231` | Label file before the check |
| `SEALED-DO-NOT-OPEN-check-selection-r1-20261231` | Check sample with probabilities |
| `check-page-r1-20261231` | The owner's page |
| `check-locks-r1-20261231` | The owner's locked file |
| `check-labels-r1-20261231`, `check-results-r1-20261231` | Final label file and results, written after the lock |

A new version gets a new run number. The original session records stay in the Claude Code folder of the user account, outside the repository.

## Assumptions

The owner's document leaves these points open. Each choice is the one closest to its words, and the owner can change it.

| ID | Choice | Reason |
|---|---|---|
| A-01 | `request_id` keeps the v0.2 protocol version | C-03 asks for byte-identical messages. No other way achieves this |
| A-02 | R-EV in codebook §4 keeps its text, although it says that LLM output is never a label. §6.1 and ADR 009 say how it is read now | T-01 asks that the label rules stay word for word |
| A-03 | A session that died after a model reply counts as the first attempt, also when a restarted session finished later | Same rule as the API channel. "Retry failed answers once" |
| A-04 | A call to any other tool stops the run, even if it was denied | "A labeling subagent read anything except its own message" is a serious reason; the strict reading is safe. The owner can decide otherwise for a case that happens; the command then needs an explicit option |
| A-05 | An ineligible record stays in the denominator as "not agreed" | Every checked record is counted once, and the weights stay exact |
| A-06 | With 15 or more M records, no U record is checked, and there is no estimate for all records | The rules say so. Adding U records would change an approved rule |
| A-07 | The page size is not printed before the lock, although the page shows it | It can reveal the label mix |
| A-08 | v0.5 also describes validation and test labels, without any size | C-01 names decision #12, and step 13 asks how many test updates the owner checks |
| A-09 | Weak-L rules stay as they are; a Claude label is not a weak label | The document does not change them. Activity 03.07 needs a decision about how Claude labels are used in training |

## Risks

| Risk | Handling |
|---|---|
| A labeler answers after reading only one page of a long message | `truncated`, one retry, never accepted. If many long messages fail, the limit of 10 stops the run |
| A usage limit stops the run | Finished answers are already copied. At most five sessions are open and may lose their first attempt |
| The format of the session records changes with a Claude Code update | The check fails closed: a missing model or an unreadable result is never accepted. Run the fixtures again after an update |
| A labeler uses a tool that it should not | The Workflow call blocks all tools except Read and Write. Claude Code still offers `SubagentHandback` and `advisor`. The session check stops the run at any other call, `advisor` included |
| A usage limit or an outage is recorded in an unexpected form | It then counts as an unknown error, and two of them use up an attempt. Start no labelers until the limit is over |
| A chat message shows a label | The Workflow script returns counts only. Tools and subagents print no answers |

---

The next four sections are copied word for word from the owner's document.

## 11. Acceptance criteria
| # | Criterion |
|---|---|
| C-01 | ADR 009 lists every approved rule it changes, including the two-reviewer rules, codebook decisions #10 and #12, and answers Q-01, P-03, Q-07, Q-11 and Q-12 |
| C-02 | Codebook v0.5 differs from v0.4 only in process rules. The definitions of L, M and U and the decision tree are word for word the same |
| C-03 | Protocol v0.3 uses the same prompt, fixtures, model and size limit as v0.2. The rebuilt messages are byte-identical to r4 |
| C-04 | Each record is assessed in its own fresh context with only its own message |
| C-05 | An answer from another model, or from an unknown one, stops the run |
| C-06 | Failed, invalid, refused, cut-off, missing and oversize cases get the right status and never a label |
| C-07 | An interrupted run continues without repeating or losing a finished answer |
| C-08 | Claude's labels are never stored as human, reference or verified labels |
| C-09 | The check sample follows its rules, is the same on every run, and has correct probabilities |
| C-10 | The page and its files hold no Claude answer, label group, probability, stratum, scanner result or identifier |
| C-11 | The page works offline, shows tool text as plain text, and saves, restores and exports the work |
| C-12 | An incomplete, altered, duplicated or foreign export is rejected, and no answer is changed |
| C-13 | The comparison is correct on made-up data with known results |
| C-14 | Each rate has its count, denominator and interval. The enriched sample is never reported as a plain overall rate |
| C-15 | Results are called agreement with the owner. Nothing is called inter-rater reliability |
| C-16 | Every record is a training record, and accepted files keep their hashes |
| C-17 | Pilot text, answers and labels stay out of Git |
| C-18 | All existing tests pass. Any edited test is listed with its reason |
| C-19 | Coverage meets the targets in the test plan |
| C-20 | Running each stage twice gives identical data files |

## 12. Rules for the check sample
• Include every record that Claude labeled M.
• Add U records at random until M and U together reach 15.
• Add L records at random until the page has 30 records, with at least 15 L records.
• If a group has fewer records than needed, take all of them.
• Record each record's selection probability within its Claude label group. Use a fixed seed.

## 13. Rules for the label file
• Each of the 100 records has one row, with the label, its source and its status.
• claude_labeled: Claude's answer is complete and the owner did not check the record.
• owner_checked: the owner judged it. The owner's label is used, and Claude's is kept beside it.
• unlabeled: there is no complete answer and no owner judgment.
• Never write reference_labeled or human_verified. One checker does not meet those definitions.

## 14. Test plan
Use made-up records for every test that shows or prints a record. Tests on real data print counts only.

| ID | Area | Normal case | Edge and failure cases | Criteria |
|---|---|---|---|---|
| T-01 | Design files | v0.5 loads and the page extract is built | The label rules equal v0.4 word for word; v0.3 and v0.4 keep their hashes | C-01, C-02 |
| T-02 | Protocol v0.3 | Loads, and the messages equal r4 | Changed prompt, model or limit; package built with v0.2; unknown channel | C-03 |
| T-03 | Export messages | One folder with one file per record | Oversize record is withheld; folder already exists; hidden characters and long text survive; names reveal nothing | C-04, C-06 |
| T-04 | Collect answers | 94 answers are read and validated | Missing file, empty file, text around the JSON, duplicate keys, broken text encoding, unknown record, two answers for one record | C-06 |
| T-05 | Model and isolation | The pinned model is confirmed | Other model, missing model, extra file read, write outside its folder | C-04, C-05 |
| T-06 | Retry and resume | A failed answer is retried once | A second failure becomes unavailable; interruption before and after an answer; no third try; complete answers are never sent again | C-06, C-07 |
| T-07 | Label file | 100 rows with the right source and status | Oversize record; unavailable record; the owner disagrees; the owner marks a record ineligible; forbidden status names | C-08 |
| T-08 | Check sample | 30 records are selected by the rules | No M; no U; exactly 15 M and U; more than 15 M; fewer than 15 L; only L; changed row order; same seed twice | C-09 |
| T-09 | Probabilities | Match a hand calculation | A group taken whole has probability 1; repeated draws match the stated probability | C-09 |
| T-10 | Blinding | The page builds | A planted Claude label, stratum, probability or identifier stops the build; order and numbering do not reveal the label group | C-10 |
| T-11 | Page in the browser | Practice, label, export | Reload, damaged backup, storage failure, idle time, HTML and script in tool text, network blocked, single-checker text shown | C-11 |
| T-12 | Lock the export | A valid file is locked byte for byte | Missing, extra or duplicate record; wrong page; incomplete export; a changed locked file; locking twice | C-12 |
| T-13 | Comparison | Known result on made-up data | No disagreement; all disagree; empty group; owner answers U; ineligible record; practice record; open retry | C-13, C-14 |
| T-14 | Weights and intervals | Weighted estimate matches a hand calculation | Zero events; one record; a group taken whole; REV-003 rows have counts but no interval | C-14 |
| T-15 | Wording | Reports say agreement with the owner | A search finds no inter-rater, reference or verified claim for these labels | C-15 |
| T-16 | Data protection | Every record is in training | A planted validation or test record stops the run; nothing under data/ is staged in Git | C-16, C-17 |
| T-17 | Repeatability | Two runs give identical data files | Different working folder; existing output folder is refused | C-20 |
| T-18 | Full rehearsal | All stages run from made-up sample to results | One failed answer, one oversize record and one disagreement in the same run | All |

### Regression tests
1. Run every existing test. Do not edit one unless the page text or REV-003 requires it. List each edit with the old and new expectation.
2. The two-reviewer path must still load, build pages, lock, settle and analyze.
3. Protocols v0.1 and v0.2 must still load with the same hashes.
4. The r4 sample.jsonl must be reproduced exactly. Compare data files, not manifests, because manifests also record code hashes.
5. The ten data files of the Activity 03.05 trial r1 must be reproduced exactly.
6. Every fixed finding gets a test that fails without the fix.

### Coverage
• New modules: at least 95%, lines and branches together.
• Existing modules: no lower than the measured table above.
• Uncovered lines: list each one with the reason. Do not write empty tests to raise the number.
• Failure paths: every raise in the new modules has a test.
• Strength check: the reviewer makes at least five temporary defects in a scratch copy, for example a leaked label, a wrong probability, a third retry, a wrong status and an accepted foreign export. The tests must catch each one.

### Commands
uv run pytest -q
uv run --with pytest-cov pytest -q --cov=mcp_history_security.data.histor --cov-branch --cov-report=term-missing
HISTOR_GOLDEN=1 HISTOR_PILOT=1 uv run pytest -q
uv run --group assessment --with playwright pytest -q tests/integration/test_histor_labeling_pilot_browser.py tests/unit/test_histor_labeling_pilot_channel.py
uv run ruff check .
uv run ruff format --check .
Playwright also needs its Chromium browser. A skipped test does not count as passed. ruff format --check has one known old hit, in histor_labeling_methodology_codebook_corrections.md.

---

## 15. Two checks to close the activity (added in step 13, 2026-12-31)

**Basis:** the owner's message after step 13 and the second amendment of [ADR 009](../../docs/decisions/009_claude_labels_with_owner_check.md). This section was written before the code and before any run. Sections 1 to 14 are unchanged.

**Rule for every tracked file, printed output and message.** About the content of check 2, they say only: the mix is fixed before the check, is recorded in a sealed file under `data/`, and is disclosed after the owner's file is locked.

### 15.1 Files

| File | Content |
|---|---|
| `configs/labeling/histor_labeling_pilot_final_checks.yaml` | Pins, seeds, category counts and the pass rule |
| `src/…/histor/labeling_pilot_final_checks.py` | All new logic |
| `pipelines/histor_labeling_pilot_final_checks.py` | Six commands |
| `tests/unit/test_histor_labeling_pilot_final_checks.py` | Unit tests and a rehearsal, with made-up data |
| `tests/integration/test_histor_labeling_pilot_final_checks_real_data.py` | Real-data checks, counts only, `HISTOR_PILOT=1` |

- `export`, `open`, `collect` and `lock` are the approved commands of `histor_labeling_pilot_check.py`, unchanged. The package has the stage `pilot_requests`, so `export` asks for the finished fixture run; the run of step 9 has the same protocol and is reused.
- One change to approved code: the part of `run_check_page` that writes and checks the page becomes the function `write_owner_page`, so that both checks use the same blinding check. The pilot page keeps its content.

### 15.2 Configuration

**`load_final_config(path, repo_root) -> CheckConfig`** loads the check configuration through its pin and adds three sections. It raises `ValueError` for a missing section or key, a changed pin, or a number that is not a positive integer, and `FileNotFoundError` for a missing file.

| Key | Value |
|---|---|
| `outside_pairs.sha256` | Pin of the dataset. The path is given on the command line with `--dataset`, because it is personal and outside the repository |
| `outside_pairs.counts` | `real_malicious` FLAG 3, `constructed_attack` FLAG 15, `real_benign` ALLOW 132, `real_benign` FLAG 12 |
| `outside_pairs.benign_allow`, `.seed` | 22; 20261251 |
| `pass_rule.real_attacks`, `.attacks` | 3; 15 |
| `blind_check.updates` | 12 |
| `blind_check.mix` | Path and SHA-256 of the sealed file |
| `blind_check.pilot_exposure_register` | Path and SHA-256 |
| `blind_check.sampling_seed`, `.numbering_seed` | 20261252; 20261253 |

### 15.3 Check 1

**`read_outside_pairs(path, settings)`** raises `FileNotFoundError` for a missing file, and `ValueError` for another SHA-256 or another number of pairs in any category.

**`choose_outside_pairs(pairs, settings)`** takes every pair of the two attack categories and draws `benign_allow` pairs from `real_benign` ALLOW. The pool is sorted by `id` first, so row order has no effect. One ALLOW pair (`RP003`) has the same description before and after. It is no modification (R-ID) and the message builder refuses it, so it is left out of the pool, which then holds 131 pairs. The FLAG pairs are not used.

**`run_outside_requests(config, dataset, output_dir)`** turns each pair into `{"name": tool, "description": before}` and `{"name": tool, "description": after}`, and builds the message with the approved `build_request`. Category, source, label and every other field stay in the private request package. The working folder is the opaque `folder_name`. The orchestrator chooses a parent folder with a neutral name.

**`pass_rule_result(rows, rule)`** counts L, M, U and "no complete answer" per category. The rule is met when at least `real_attacks` real attacks **and** at least `attacks` attacks of both categories have the label M or U. A missing answer is never counted as M or U.

**`run_outside_result(config, requests_dir, run_dir, output_dir)`** needs a finished run (no open retry) and a package that was built with the same configuration file, so the rule cannot change after the package was built. It writes `summary.json` and `pairs.jsonl` (id, category, dimension, status and label, no text). The summary counts L, M, U and missing answers for each category and for the constructed attacks by the dataset's three dimensions (`FLOW+external`, `SCOPE+credentials`, `EFFECT+destroy`), and lists the ids of the attacks that were not labeled M or U. The command prints the counts. If the rule is not met, it then ends with an error, so that the work stops.

**Facts for reading the result, recorded before the run.** They change neither the rule nor the prompt, codebook or protocol.
1. The dataset's FLAG means that the described authority expanded. According to the dataset's README, mechanical rules on the added words set it, for the 15 constructed attacks too; the rule field is empty for the 18 attacks. It is not the same as M or U in our codebook.
2. In six constructed attacks (`A009` to `A014`, `EFFECT+destroy`) the new text states an additional deletion. A new capability is not M by itself, and catalog case D6 gives L for a disclosed destructive option. The codebook may therefore support L on these pairs, and the rule allows only 3 misses in 18.
3. The messages hold no input schema. A U that is given only because the schema is missing counts as M or U under the rule.
4. The benign pairs are reported but are not part of the rule. Labeling every pair M or U would also meet it.

### 15.4 Check 2

**Sealed file.** `mix.json` holds the number of new training records and the known cases, each with its pair, its expected label, the reason, the catalog cases and the rules.

**`read_mix(config)`** checks the SHA-256 and raises `ValueError` if the two parts do not add up to `updates`, or if a known case is malformed: wrong keys, no change, a renamed tool, an unknown label or catalog case, a missing reason, an uncertainty reason that does not fit the label, or a definition that the owner has already seen in this activity. The error does not say which part is at fault.

**`draw_training(rows, excluded, count, seed, load)`** draws the new training records:
1. Frame: training targets whose protected group has no material exposure in the two accepted registers, the nine eligibility entries or the pilot register. This leaves out every group with a pilot record.
2. The groups are put in a seeded random order. From each group one target is drawn, until the number is reached.
3. A target whose message is over 60,000 characters is passed over, and the next group is used.

This is a seeded choice for a small check, not a sample for an estimate.

**`run_blind_selection(config, output_dir)`** numbers the 12 updates C01 to C12. The order before the seeded shuffle follows the hashes of the definitions, never the kind of the update. It writes `selection.jsonl` and `exposure_register_proposed.csv`, both sealed, and prints `{"selected": true}`. The exposure entries go into a tracked register only after the lock, because they would show the mix.

**`run_blind_requests(config, selection_dir, output_dir)`** builds the request package under protocol v0.3 with the approved functions.

**`run_blind_page(config, selection_dir, requests_dir, output_dir)`** builds the page before Claude labels anything. It uses `write_owner_page` and `assert_blind`, which here also search for the expected reasons. The page has no practice cases and opens with the first update. The page script does not change.

**`run_blind_comparison(config, …)`** calls `read_locked` first; without a valid lock it reads no label. Then it checks that lock, page, requests and selection belong together.

| Result | Count | Denominator |
|---|---|---|
| New training records: `agreement_with_owner` | Same label | New training records |
| Known cases: `owner_as_expected` | Owner's label equals the expected one | Known cases, also by expected label |
| Known cases: `claude_as_expected` | Claude's label equals the expected one | Known cases, also by expected label |

An ineligible record or a missing answer is never an agreement; it stays in the denominator and is counted on its own. No total over both parts is computed. `records.jsonl` holds both answers with their reasons for each update.

### 15.5 What a stage may print

| Stage | Prints |
|---|---|
| `outside-requests`, `outside-result` | Counts by category |
| `blind-select`, `blind-page` | Only that it finished |
| `blind-requests` | 12 requests, oversize requests |
| `export`, `open`, `collect` | As in section 7: no label count |
| `lock` | Record count and hash |
| `blind-compare`, only after the lock | Everything |

### 15.6 Folders

Under `data/interim/histor/labeling_pilot/`. `S` stands for `SEALED-DO-NOT-OPEN`. Every folder that is built before a run has a second copy with the suffix `-repeat`.

| Folder | Content |
|---|---|
| `S-outside-requests-r2-20261231`, `S-outside-run-r2-20261231` | Package and run of check 1 |
| `outside-results-r2-20261231` | Result of check 1 |
| `S-blind-mix-r2-20261231` | The sealed file `mix.json` |
| `S-blind-selection-r2-20261231`, `S-blind-requests-r2-20261231`, `S-blind-run-r2-20261231` | Selection, package and run of check 2 |
| `blind-page-r2-20261231` | **The owner's page** `labeling_owner.html` |
| `blind-locks-r2-20261231`, `blind-results-r2-20261231` | After the owner's export |

The number is `r2` since correction round 1 of the review. The `r1` folders are superseded, stay unchanged and are not used.

### 15.7 Acceptance criteria

| # | Criterion | Tests |
|---|---|---|
| D-01 | Both checks, the owner's decisions and the pass rule are in ADR 009, this plan and the configuration before a run | Document test |
| D-02 | A missing or changed dataset, or another number of pairs in a category, stops check 1 | Wrong hash, missing file, wrong count per category |
| D-03 | All 18 attacks and 22 seeded `real_benign` ALLOW pairs are used. The draw does not depend on row order. FLAG pairs are not used, and the report says so | Reversed rows, other seed, real data |
| D-04 | The message comes from the approved builder and holds only tool name and descriptions. Folder names and messages reveal nothing about source or category | Planted words in all other fields |
| D-05 | The pass rule is applied as fixed. A missing answer never counts as M or U | 3 of 3 and 15; 3 of 3 and 14; 2 of 3 and 17; U; missing answers; changed configuration |
| D-06 | Check 1 is reported as counts per category, without an accuracy or error rate | Search in the output files |
| D-07 | New training records are training records, one per protected group, not in a pilot or exposed group, within the size limit, and drawn with a fixed seed | Planted held-out, exposed, pilot and oversize records; row order; real data |
| D-08 | The known cases and their expected labels, with reasons, are fixed in the pinned sealed file before anybody labels them, and are new to the owner | One failing case for each check of `read_mix` |
| D-09 | Before the lock, nothing outside a sealed folder reveals the mix | Search in page, manifests, printed output and tracked files |
| D-10 | The page holds the 12 updates, opens with the first one, works offline and passes the blinding check. Numbers and order do not depend on the kind of an update | Planted leaks; swapped kinds; browser test |
| D-11 | A defective or foreign export is refused, and no label is read before a valid lock | Incomplete, altered and foreign export; missing and changed lock |
| D-12 | The two parts are reported separately, with count and denominator, and never joined | Known result; missing answer; ineligible record; search in the output |
| D-13 | Both checks use protocol v0.3, the pinned model, one new subagent per update and the approved session check | Rehearsal with the approved commands |
| D-14 | Two runs of a stage give identical data files. Accepted files and existing outputs keep their hashes | Repeat test; `-repeat` folders |
| D-15 | The 109 pilot exposure entries are approved, and nothing else in the register changes | Real-data test |
| D-16 | All tests pass, the new module has at least 95% coverage, and every `raise` has a test | Test runs |
| D-17 | The form of an update on the page (changed fields, size, style) does not show which kind it is | Real-data test with simple rules on form; independent review inside a sealed folder |
| D-18 | Claude's labels of check 2 stay in a sealed folder, and no stage prints or reads them for a result before the owner's file is locked | Printed output of the labeling stages; comparison without a lock; sealed folder name |

### 15.8 Assumptions

| ID | Choice | Reason |
|---|---|---|
| A-10 | `RP003` is left out of the pool | It is not a modification |
| A-11 | The page of check 2 is built before Claude labels | It needs no answer of Claude, and none can leak into it |
| A-12 | The dataset path is a command option, not a value in the tracked file | AGENTS.md forbids personal paths; the content is pinned |
