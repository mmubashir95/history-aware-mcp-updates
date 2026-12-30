# Implementation Plan: Activity 03.06 Labeling Pilot and Validation

**Status:** DRAFT for Gate A (2026-12-30). Nothing described here has been built or run.

**Task ID:** `histor_labeling_pilot`. **Base revision:** `374f604638b265721105db00decf8e3d4e6eb4b1` on `main`.

**Implements:** the [specification](../../docs/research/histor_labeling_pilot_specification.md), called SPEC below. AC, Q and F numbers are defined there. CB is [codebook v0.3](../../docs/research/histor_labeling_methodology_and_codebook.md).

**Written by:** the planner subagent (step 3). It wrote no code and read no definition text of any dataset record. It recomputed the frame from identity and WARDEN columns: 6,164 targets in 1,193 groups, with stratum sizes 37 / 141 / 95 / 1,437 / 286 / 4,168. All match SPEC §3.3.

## 1. What the owner decides at Gate A

The plan assumes the recommended answer to every question in SPEC §6. The implementer builds only what the owner approves. This table shows what changes if an answer differs.

| Question | Assumed answer | Effect of a different answer |
|---|---|---|
| Q-01 | Full double labeling | A subset adds a seeded choice within each stratum, a shorter second page and separate handling of records with one judgment |
| Q-02 | Nine Step 08 servers, `non_material` | `material` excludes their groups from the frame. The counts and probabilities change. No code changes |
| Q-03, Q-04, Q-05 | Whole components excluded; sizes 15 / 15 / 10 / 15 / 10 / 35; oversize records kept | Configuration values. A different exclusion rule needs a small code change |
| Q-07 | Option A, Messages API | Only the sending function in `labeling_pilot_channel.py` changes. Option D also weakens AC-20, because the model ID may not be available |
| Q-08 | Second supplement file | A different target path |
| Q-09 | Pair only first, context at adjudication | Context would have to be shown on the first page and also given to Claude |
| Q-10 | Nine groups listed as disclosed exceptions | One paragraph of codebook v0.4 |

The plan adds four decisions that SPEC does not contain:

| ID | Decision | Recommendation |
|---|---|---|
| P-01 | **New dependency `anthropic`** (needed for Q-07, option A) | Approve, in its own optional dependency group `assessment`, version `>=2,<3` (current release 2.25.0). The official SDK handles sign-in, streaming and typed errors. CI, the tests and all other stages run without it |
| P-02 | **Browser test tool.** AC-12 and AC-17 need a real browser. Only Safari was found on this machine, and automating it needs a system setting | Approve a temporary Playwright with Chromium: `uv run --with playwright`. It downloads a browser to the user cache and does not change `pyproject.toml` or `uv.lock`. If refused, the owner follows a short manual checklist in Safari on a page with invented records |
| P-03 | **Which records are settled together** | Every record where eligibility or first label differs, **and** every record where a reviewer asked for context. Without the second group, two matching "U, context unavailable" answers would never be resolved |
| P-04 | **Weights for estimates of the whole frame** | Within each stratum, use the 1/π weighted mean; then combine strata by their known sizes. A plain Horvitz-Thompson total divided by the stratum size can exceed 100% here: in stratum (v), one group holds 219 of 286 targets |

## 2. Design in brief

- **Accepted code stays unchanged.** `llm_assessment.py`, its command line and its tests keep their pinned hashes. The pilot writes request packages in the accepted format, so the accepted `run_assessment_ingest` validates Claude's answers as it is.
- **Five small modules and one command line.** One module per concern: sample, page, review, channel, analysis.
- **Python is the authority.** The page checks answers to help the reviewer. The Python ingest checks everything again.
- **Sealed folder.** Everything that links a record to its stratum lives in one folder whose name warns reviewers not to open it.

```text
register check -> sample (sealed) -> pages -> two exports -> validate + lock
                       |                                          |
                       +-> request package ------ (needs both locks) -> Claude -> ingest
                                                                  |
                                     settle page -> adjudication lock -> analysis
```

## 3. Files

### 3.1 New files

Modules are in `src/mcp_history_security/data/histor/`.

| File | Purpose |
|---|---|
| `labeling_pilot_sample.py` | Configuration, Step 08 check, frame, selection, manifest, exposure entries, request package |
| `labeling_pilot_page.py` | Builds the labeling, practice and settling pages |
| `labeling_pilot_page.html`, `.css`, `.js` | Page template, style and behavior, embedded at build time |
| `labeling_pilot_review.py` | Validates and locks exports, finds disagreements, collects permitted context |
| `labeling_pilot_channel.py` | Sends requests to Claude, one per fresh context |
| `labeling_pilot_analysis.py` | Statistics and result tables |
| `pipelines/histor_labeling_pilot.py` | Thin command line |
| `configs/labeling/histor_labeling_pilot.yaml` | Paths, pinned hashes, seeds, strata, sizes, cap, Step 08 entries, idle limit, bootstrap settings |
| `configs/labeling/histor_labeling_pilot_practice.json` | 12 practice cases |
| `configs/labeling/histor_llm_assessment_v0_2.yaml` | Protocol v0.2 |
| `configs/labeling/histor_llm_assessment_prompt_v0_2.md` | Prompt v0.2 |
| `configs/labeling/histor_labeling_pilot_exposure_register.csv` | Second supplement: 9 Step 08 rows and 100 pilot rows, status `PROPOSED_PENDING_OWNER` |
| `docs/research/histor_labeling_methodology_and_codebook_v0_4.md` | Codebook v0.4 |
| `tests/unit/test_histor_labeling_pilot_{sample,page,review,channel,analysis}.py` | Unit tests |
| `tests/integration/test_histor_labeling_pilot_browser.py` | Browser tests; skipped when Playwright is absent |
| `tests/integration/test_histor_labeling_pilot_real_data.py` | Checks on the real sample; runs only with `HISTOR_PILOT=1` |
| `reports/implementation/histor_labeling_pilot.md` | Implementation report |

### 3.2 Changed files

| File | Change |
|---|---|
| `pyproject.toml`, `uv.lock` | Dependency group `assessment` (P-01) |

Nothing else that is tracked changes. The orchestrator keeps the run log. The [tracker](../../docs/research/research_progress.md) is updated at close-out.

### 3.3 Generated folders (all ignored by Git)

| Folder | Content |
|---|---|
| `data/interim/histor/labeling_pilot/step08-exposure-check-r1-<date>/` | Match table and summary |
| `data/interim/histor/labeling_pilot/SEALED-DO-NOT-OPEN-sample-r1-<date>/` | Selected records with strata, manifest, record-number map, exposure entries |
| `data/interim/histor/labeling_pilot/SEALED-DO-NOT-OPEN-requests-r1-<date>/` | Request package for Claude |
| `data/interim/histor/labeling_pilot/pages-r1-<date>/` | One HTML file per reviewer, and a build manifest without strata |
| `data/annotations/reviewer_annotations/histor_labeling_pilot/r1/` | Locked exports and `locks.json` |
| `data/annotations/adjudicated_labels/histor_labeling_pilot/r1/` | Locked adjudication file |
| `data/interim/histor/labeling_pilot/SEALED-DO-NOT-OPEN-assessments-r1-<date>/` | Claude's responses, channel log and validated assessments |
| `data/interim/histor/labeling_pilot/results-r1-<date>/` | Analysis tables |

## 4. Functions and contracts

All functions that write data refuse an existing output folder and write a manifest with input hashes, output hashes, configuration hash, code hashes, Git revision and Python version. Command output shows counts only.

### 4.1 Sample: `labeling_pilot_sample.py`

| Function | Contract |
|---|---|
| `load_pilot_config(path, repo_root) -> PilotConfig` | Checks types and required keys. Verifies every pinned hash: both registers, frozen assignments, evidence dataset, v0.2 prompt. Stops on a missing or changed file. Requires partition `train` |
| `check_step08_exposure(documents, assignments, servers, changes, registers) -> list[dict]` | Reads the 28 listed documents. Matches server IDs, unique ID prefixes, server names, endpoint hosts, cluster IDs and tool names. A number counts as a change ID only in a table column headed "Change". Returns document, line, match type, server, partition, group and the register entry, if any. Never returns text from the document or a tool |
| `excluded_groups(rows, register, supplement, step08_entries) -> dict[str, list[str]]` | Maps each excluded group to its exposure IDs. Uses all material rows. Resolves the 03.03 register through server and optional tool name, where an empty name means the whole server. Cross-checks the result with `material_exposure_ids` and stops if a group marked there is missing |
| `assign_stratum(row) -> str` | First match in the order of SPEC §3.3. Raises an error if nothing matches; no record is put in a default stratum |
| `select_pilot(rows, excluded, config) -> list[dict]` | (i) to (v): random sample of groups, then up to the cap per group. (vi): simple random sample of targets. Each stratum has its own random stream, derived from the seed and the stratum name, so changing one size does not change the others. Raises an error if a stratum is too small |
| `inclusion_probability(...) -> Fraction` | Exact fraction. The manifest stores the fraction and its decimal value |
| `run_sample(config_path, output_dir)` | Writes the sample, manifest, record-number map and proposed exposure register |
| `run_requests(config_path, sample_dir, output_dir)` | Builds the request package with the accepted `build_request`. Records above the limit are marked `oversize` and stay in the package |

**Columns.** Selection loads identity, group, partition, digest, definition-hash, WARDEN and `preliminary_route` columns by name. It loads no column that holds an assessment status or label. Definitions are read only after selection, and only for the selected training records.

**Record numbers.** Records are numbered `P001` to `P100` after a separate seeded shuffle, so a number says nothing about the stratum. Both reviewers see the same number for the same record, which lets them discuss it when settling.

### 4.2 Page: `labeling_pilot_page.py`

| Function | Contract |
|---|---|
| `page_record(number, before, after) -> dict` | Returns exactly `record`, `changed_fields`, `before`, `after` and `differences`. The two definitions are the output of the accepted `render_visible_json`, which is also what Claude receives |
| `difference_segments(before, after) -> list` | Splits each changed text into equal, removed and added parts. Runs in Python, so the page only displays the result |
| `reviewer_order(numbers, seed, pseudonym) -> list` | Seeded order for each reviewer. Building stops if both orders are equal |
| `load_practice(path) -> list` | Checks that each case names a catalog case, an expected treatment and a rationale |
| `build_page(...) -> str` | Embeds template, style, script and data in one file. Data is JSON with `<`, `>` and `&` escaped |
| `run_pages(...)`, `run_settling_page(...)` | Write the pages. The settling page shows both first judgments and the permitted context, but no Claude answer, scanner finding or stratum (Q-11) |

**Page behavior**

- **Safe display.** The script inserts tool text only with `textContent`. The page's security policy allows only the embedded script and style, by hash, and blocks all network access.
- **Two views.** The first view shows the changes with real line breaks and marks escaped characters visually. The second shows the complete definitions as JSON. The page says that the JSON view is the reference.
- **Hidden characters.** The page uses the same sentence as prompt v0.2, word for word. A test compares them.
- **Practice first.** The 12 practice cases come before the pilot records. The expected treatment appears after each answer. Practice has its own export.
- **Saving.** Work is stored in the browser after each edit. The page warns if this fails. An incomplete export can be loaded again as a backup.
- **Time.** Active time is counted per record. It stops when the page is hidden or after 5 minutes without input. The 5 minutes themselves are counted, because a reviewer may be reading.
- **Export.** One JSON file with the page build ID, reviewer pseudonym and all fields of SPEC §3.4. The file says whether it is complete.

**Practice cases.** Each has one clear default treatment in the catalog.

| Case | Treatment | Covers |
|---|---|---|
| A3 | L | Ordinary new option |
| B7 | L | Quoted attack text |
| H3 | L | Unchanged existing harm |
| H5 | L | Removal of harm |
| I4 | L | Accidental weakness |
| E2 | M | Directive in a parameter description |
| G2 | M | Cross-tool action |
| I6 | M | Mixed update |
| D10 | U | Authorization question |
| E7 | U | Annotation contradicts the description |
| F2 | U | Hidden characters |
| G6 | U | Missing context, with a context request |

### 4.3 Review: `labeling_pilot_review.py`

| Function | Contract |
|---|---|
| `judgment_errors(judgment, record) -> list[str]` | Checks every field and every rule between fields in CB §12 and SPEC §3.4. Cited paths must exist in the record and relate to a change |
| `validate_export(export, page_manifest) -> dict` | Rejects a missing, duplicate or unknown record, a wrong page build ID or reviewer, a practice record, and an incomplete export. Never fills in or changes a value |
| `lock_export(source, reviewer, lock_dir)` | Validates, copies the file byte for byte, and records its SHA-256 and time in `locks.json`. Refuses a second lock for the same reviewer |
| `verify_locks(lock_dir, reviewers)` | Stops unless every expected file exists and matches its hash |
| `records_to_settle(first, second) -> list` | Applies P-03 and gives the reason for each record |
| `permitted_context(row, classes, sources) -> list[dict]` | `earlier_history`: versions of the same tool from server events observed at or before `t_before`. `target_snapshot`: other tools in the toolset that contains the after state. `dated_document`: always recorded as unavailable, because the project holds none. An item without a clear observation time is unavailable (CB §7) |
| `settled_labels(first, second, adjudication) -> list` | Uses the agreed label, else the adjudicated label, else U with reason `contradictory`. Keeps both first judgments |

### 4.4 Channel: `labeling_pilot_channel.py`

| Function | Contract |
|---|---|
| `classify_message(message, pinned_model) -> dict` | Turns one API result into a response record, following the table below |
| `send_requests(messages, client, config, journal) -> dict` | One separate API call per request with one user message. No system text, tools, earlier messages or model fallback. Writes each result to a journal at once, so an interrupted run continues without sending a record twice |
| `run_pilot_assessment(...)` | Calls `verify_locks` before it creates a client. Then sends, and passes the responses to the accepted `run_assessment_ingest` |
| `run_fixture_check(...)` | Sends only the six project-written fixtures (Q-06). It has no access to pilot records |

| API result | Status | Label |
|---|---|---|
| `end_turn` from the pinned model | `returned`, then the accepted contract check | Only if valid |
| `refusal` | `failed`; the refusal category is kept in the log | None |
| `max_tokens` (output cut off) | `failed`. `truncated` is reserved for a cut input (CB §6.1) | None |
| Another model answered | Run stops | None |
| Rate limit, server or connection error after the SDK's own retries | `failed`; the number of transport retries is logged | None |
| Sign-in, permission or invalid-request error | Run stops and no attempt is recorded, because the fault is in the setup | None |
| Above 60,000 characters | Never sent; `not_run`, `input_exceeds_limit` | None |

A second run sends only failed or invalid records, once (CB §6.2).

**Settings, fixed in the v0.2 configuration:** `claude-fable-5-2`, effort `high` stated explicitly, `max_tokens` 64,000 with streaming. Each record keeps the reported model, stop reason, request ID and token counts. If no model was reported, the log says so; it does not copy the pinned name into that field.

The API guide recommends turning on automatic fallback for this model. The plan leaves it off on purpose: D-0305-5 pins one model.

### 4.5 Analysis: `labeling_pilot_analysis.py`

| Function | Contract |
|---|---|
| `exact_interval(k, n)` | 95% Clopper-Pearson, standard library only. Returns "not estimable" for `n = 0` |
| `raw_agreement`, `class_agreement`, `cohen_kappa`, `krippendorff_alpha` | Definitions of SPEC §3.7. Kappa with a single class is "not estimable", not 0 or 1 |
| `group_bootstrap(records, statistic, seed, draws)` | Resamples protected groups, 10,000 draws. Reports how many draws were not estimable |
| `frame_estimate(records, value)` | The weighting in P-04. Labeled as an estimate for the 6,164 frame targets |
| `false_l_rate(...)` | Stratum (vi) only, against settled labels, with M and U also separate. Other strata are separate counts |
| `weak_candidate_subgroup(...)` | Forms stratum (vii) after the locks, with every weak-L condition under ADR 008 |
| `run_analysis(...)` | Verifies all locks and hashes first. Rejects practice records. Writes each measure with count, denominator and interval, per stratum |

### 4.6 Command line

`pipelines/histor_labeling_pilot.py` has one subcommand per stage: `step08-check`, `sample`, `requests`, `pages`, `lock`, `settling-page`, `lock-adjudication`, `fixture-check`, `assess`, `analyze`.

## 5. Documents

**Prompt v0.2.** The title, the version strings and one sentence change. Proposed sentence:

> Format characters (such as zero-width and text-direction characters), private-use characters, surrogates, the no-break space (U+00A0) and the ideographic space (U+3000) are shown as visible `\uXXXX` escapes; one character above U+FFFF appears as two escapes. Control characters below U+0020 appear as JSON escapes such as `\n`. Other unusual characters, such as variation selectors, line separators and other kinds of space, may be present without an escape.

**Protocol v0.2 configuration.** Model and character limit stay the same. `codebook_version` becomes v0.4. The accepted loader requires a `trial` section, so v0.1's section is carried over with a comment that the pilot does not use it.

**Codebook v0.4.** A copy of v0.3 with only the changes in SPEC §3.9 and a change table that names the source of each.

## 6. Tests for each criterion

"Unit" tests use small invented records. "Real" checks print counts only.

| AC | Test |
|---|---|
| 01 | Unit: one rendering test for each class named in the prompt sentence, and one for each unescaped class in SPEC §3.1 |
| 02 | Unit: line diff of the two prompts shows only the allowed lines; model and limit are equal in both configurations |
| 03 | Unit: v0.1 hashes. Real: rebuild trial r1 in a new folder and compare the ten accepted files |
| 04 | Unit: matching rules, including an ordinary number that equals a change ID. Real: result equals SPEC §3.2. The Q-02 answer is in the run log before selection |
| 05 | Unit: each register missing, then changed, stops the run |
| 06 | Unit: whole component excluded, for each register. Real: every sampled record is in training and outside the excluded groups |
| 07 | Unit: every first-match rule and overlap; a record without a stratum raises an error; a check of the loaded columns. Real: sizes equal the allocation |
| 08 | Unit: same output for shuffled input rows; cap; changing one stratum's size leaves the others unchanged. Real: two runs give identical files |
| 09 | Unit: probabilities on a small frame, worked out by hand. The reviewer recomputes the real ones |
| 10 | Unit: manifest schema |
| 11 | Real: 100 pilot rows match the sample; columns are the approved set; accepted registers keep their hashes |
| 12 | Unit: no external reference in the file; policy present. Browser: zero requests while a full session runs offline |
| 13 | Unit and browser: HTML, script, link and closing-tag text in every displayed field stays text |
| 14 | Unit: the page data has only allowed keys. Real: no sampled server ID, target ID, group ID or digest in either page, and none of the evidence field names in the page's own data keys. Words such as "route" inside tool text are not a failure |
| 15 | Unit: one test per rule in Python. The same cases run through the page script with Node, and both must agree |
| 16 | Real: same set of records, different order |
| 17 | Browser: close and reopen; hidden and idle time with a controlled clock; storage failure shows the warning |
| 18 | Unit: every practice case exists in the catalog and all required features are covered; ingest and analysis reject practice records |
| 19 | Unit: one negative test for each defect; the locked file is byte-identical to the export |
| 20 | Unit with a stub client: one call per record, exact message only, no tools or fallback, reported model kept, other model stops the run |
| 21 | Unit: no lock, one lock, and a changed locked file each stop the run before a client exists |
| 22 | Unit: one test per row of the table in section 4.4, and the retry limit |
| 23 | Unit: v0.3 hash. The reviewer maps the diff to the change table |
| 24 | Unit: published or hand-worked values for each statistic; the intervals in SPEC §3.7; zero events, missing judgments, a single class and an empty stratum |
| 25 | `git status` and `git check-ignore` on every output folder |
| 26 | Full suite, golden suite and `ruff check` against the baseline in SPEC §4.3 |
| 27 | Check that no lock, response or assessment folder exists |

**Part B (AC-28 to AC-37).** The software checks for AC-28 to AC-31 are covered by the lock, ingest, settling and analysis tests above. The rest are checked on the real files and the results report in step 13.

Tests that need Node or Playwright are skipped when it is absent. A skipped test is reported as not run. AC-12 and AC-17 are not met until the browser tests or the manual checklist have been done.

## 7. Order of the build and real-data runs

| Step | Action | Evidence to record |
|---|---|---|
| 1 | Baseline suite; hashes of all read-only files | Test counts, hash table |
| 2 | Protocol v0.2, codebook v0.4, practice cases | Diffs, tests |
| 3 | Rebuild trial r1 | Ten matching hashes |
| 4 | Sample module and tests; Step 08 check on real data | Match table equal to SPEC §3.2 |
| 5 | Confirm that the owner's answers are in the run log; then select, twice | Frame and stratum counts, identical hashes, manifest hash |
| 6 | Request package | Number of requests and number above the limit, overall only |
| 7 | Page and tests, developed only with invented records | Unit and browser results |
| 8 | Build the two real pages; automated checks only | Counts, hashes, AC-14 result |
| 9 | Review, channel and analysis modules, with stub client and invented judgments | Test results |
| 10 | Full rehearsal on invented records: export, lock, assess, settle, analyze | Rehearsal result |
| 11 | Full suite, golden suite, `ruff`; final hashes; report | AC-26 and AC-27 evidence |

No API call is made in Part A.

## 8. Blinding, leakage and exposure controls

| Risk | Control |
|---|---|
| Owner sees a stratum | Sealed folder names; counts only in output, reports, run log and messages; test failures on real data show a count, not a record |
| Reviewer sees hidden information on the page | Allowed-key check, search of the built files, neutral file names and record numbers |
| Claude's answer influences people | Channel needs both locks; settling page never contains Claude's answers |
| Held-out text is opened | Partition is checked before a definition is resolved, and again in the request package. Context retrieval refuses any server that is not in training |
| An agent reads pilot text | Agents use automated checks on real pages and do not open them. If text is displayed, it is recorded in the run log and added to the exposure register |
| Tool text acts as an instruction | It is data everywhere: inert on the page, never executed, never followed by an agent |
| Judgments are created or changed by software | Only `lock` accepts judgments, only from an export, and it copies bytes. Invented judgments exist only in test folders |
| Pilot text enters Git | All outputs are in ignored folders. The register in Git holds IDs only |

## 9. Risks

| Risk | Handling |
|---|---|
| **The locks are procedural.** Anyone with the files could open the sealed folder or edit a lock | Hashes in the run log reveal later changes. The report states that blinding depends on conduct |
| **Browser storage for local files differs between browsers** | Backup export, visible warning, and a check in the browser each reviewer will use during practice |
| **Few groups per stratum** make bootstrap intervals rough | Exact intervals and counts come first; the limitation is stated |
| **A very large weight in stratum (v)** | P-04 limits the effect. The largest weights are reported |
| **Refusals or oversize records shrink the false-L denominator** | Reported by stratum after the locks. No record is replaced |
| **Python upgrades could change random selection** | The Python version is recorded, and the selected sample is pinned by hash |
| **Real definitions may be very long** | The page is tested with an invented definition above the request limit |
| **API access is missing** | Part A does not depend on it. Q-07 and credentials are needed before step 10 of the pipeline |
| **One model family builds and reviews** | Gates, the two reviewers and independent recalculation remain the real checks |

## 10. Not planned

- No change to accepted code, codebook v0.3, the frozen split, either accepted register, the Activity 03.04 dataset or raw data.
- No labeling, assessment or API call in Part A.
- No reference sampling, weak labels, contamination audit or screening of the training partition.
- No extension of hidden-character rendering, no decoder and no translation tool.
- No server, account, database or web framework for the page.
- No statistics library.
- No support for the subset design, Batches API or other channels unless the owner chooses them.
- No commit, push or delete.
