# Activity 03.05 — Corrections after Independent Review

**Research location:** Phase 03 — HISTOR Data Labeling / Activity 03.05 — GPT and Claude Assessment Preparation (Claude only, ADR 008).

**Scope:** the open findings REV-001 to REV-008 of the [independent review](../reviews/histor_llm_assessment_preparation.md) (verdict CHANGES REQUIRED, 2026-12-29). Sections 1 to 6 are that first correction round and are kept as written, except for two marked notes. [Section 7](#7-second-correction-round--after-re-review-1-2026-12-29) is the second round: the findings still open after re-review 1 (REV-001, REV-002, REV-006, REV-008, REV-009, REV-010). [Section 8](#8-third-correction-round--after-re-review-2-and-the-owners-decisions-2026-12-29) is the third round, limited to what the owner authorized on 2026-12-29: REV-001, REV-002, REV-011 and the tracker row. [Section 9](#9-fourth-round--recording-the-owners-decisions-of-2026-12-30-no-code-change) is the fourth round, limited to what the owner authorized on 2026-12-30: recording the decisions that close REV-012, with no code change.

**Base revision:** `e8e5b25` (`main`) plus the uncommitted Activity 03.05 change set. Nothing was committed.

**Date:** 2026-12-29. Section 9: 2026-12-30.

**Status:** Implementation-side corrections are done for REV-003, REV-004, REV-005 and four of the six REV-007 items. REV-001 is only partly corrected. REV-002, REV-006, REV-008 and the rest of REV-001 need the owner (section 3). Nothing here is reviewed, approved or accepted. A fresh independent re-review is required.

**Status after the second round (section 7):** REV-009 and REV-010 are corrected and not yet re-reviewed. REV-001, REV-002, REV-006 and REV-008 are unchanged and need the owner (section 7.3).

**Status after the third round (section 8):** the implementation-side parts of REV-001 and REV-002 are done and REV-011 is corrected. None of it is re-reviewed. Eight items still need the owner (section 8.7); one of them, the standing of the exposure register, leaves approved criterion 17 unmet.

**Status after the fourth round (section 9):** the owner decided D-0305-6 (a) and (b) on 2026-12-30 and the decisions are recorded. No code or test was changed. The recording is not re-reviewed, so REV-012 is still open until a new reviewer reads this diff. Section 9.6 lists what still needs the owner.

**Implementer:** a correction session with a fresh context. It did not write the original change set and did not write the review. It must not review this diff.

## 1. Result by finding

| Finding | Severity | State after this work | Needs |
| --- | --- | --- | --- |
| REV-001 | P1 | **Partly corrected.** Register test added. The incident record cannot be written by this session (section 2.1) | Owner decision D-0305-6; an account from the session that ran the takeover review, or from the owner |
| REV-002 | P2 | **Not changed.** Owner action | Owner approves the acceptance criteria |
| REV-003 | P2 | **Corrected.** Five cases now `invalid`; r1 re-ingested with identical data hashes | Re-review |
| REV-004 | P2 | **Corrected** (document). The amendments remain proposals | Re-review; owner decision D-0305-1 |
| REV-005 | P2 | **Corrected** as far as an implementer can: specification amended, test added | Owner decision D-0305-6 (a) |
| REV-006 | P3 | **Not changed.** Either correction needs a new protocol version; one needs a new Unicode policy | Owner decision |
| REV-007 | P3 | **Four of six items corrected.** Two left as they are, with reasons | Re-review |
| REV-008 | P3 | **Not changed.** Pre-existing, in accepted and committed documents | Owner authorization |

## 2. Corrections

### 2.1 REV-001 — Held-out text shown to the prompt-writing session

**What was changed**

- Added the regression test the review required. It compares every target row of the new exposure register with the frozen assignments, on partition and protected group. It fails when a row classed `material` lies in a protected group that has a validation or test target.
- The specification now states decision D-0305-6 in three parts and names both treatments (section 2.5 below).

**Files:** `tests/unit/test_histor_llm_assessment.py`; `docs/research/histor_llm_assessment_preparation_specification.md` (sections 4 and 8).

**Tests added**

| Test | What it shows | Result |
| --- | --- | --- |
| `test_register_check_reports_mismatches_and_material_held_out_exposure` | On synthetic rows, the check reports: a material row in a validation group, a material row in a test group, a wrong partition, a wrong protected group and an unknown target. Three consistent rows give no error | Passed |
| `test_exposure_register_agrees_with_the_frozen_assignments` | Data-gated. Verifies the assignments file is the frozen one (SHA-256 `16772f55…d547f9`), then checks all 27 target rows of the real register | Passed (ran, not skipped: the frozen file is present here). It skips where the file is absent |

The gated test reads five columns only: server, tool, change identifier, protected group and partition. It reads no record text.

**What this session could not do: the incident record**

The review asks the implementer to state how the 15 displayed targets were selected, how long the excerpts were, what the wording statistics measured, what "the same conclusion" was, and whether any Activity 03.05 design choice used them.

This session has no knowledge of the 2026-12-29 takeover review. It started with a fresh context, and the repository holds no script, log or output of that review (I looked; the review found the same). Writing the account would mean inventing it. It is therefore **not written**. It has to come from the session that ran the takeover review, or from the owner.

What the artifacts do establish, and where each statement comes from:

| Item | What can be stated | Source |
| --- | --- | --- |
| Displayed targets | 15 rows, EXP-0305-0015 to -0029: 5 training, 7 validation, 3 test | Register; recounted by this session against the frozen assignments |
| Affected held-out components | 9 protected groups, holding 89 validation and 114 test targets | Recounted by this session from the frozen assignments (identifiers and partitions only) |
| Aggregate statistics | One entry, EXP-0305-0002, over all 10,418 targets | Register only. Content of the statistics: unknown |
| Prompt rules | Each traces to codebook §§3–5 and 7 or to catalog cases I8 and I10, which predate the incident | The review, check 20. Not re-derived by this session |
| Fixtures | Reproduce catalog rows A1, B1, C2, D2, F2 and H5 | The review, check 20. Not re-derived by this session |
| Size limit (60,000) | Described as a provisional engineering value | Original implementation report §3. Its derivation is not recorded |
| Trial selection | Seeded sample (seed 20261229), one target per protected group, training only, 11 identity columns loaded, no evidence column | Code and configuration; reproduced byte-identically in section 4 |
| How the 15 targets were chosen; excerpt length; what was concluded | **Unknown** | No artifact |

Traceability of the prompt to documents that predate the incident lowers the likelihood of influence. As the review says, it does not prove absence.

**Still open under REV-001**

1. The incident account (above).
2. Owner decision D-0305-6 (c): target-level or component-level exclusion.
3. After that decision: apply the treatment before any reference sample is selected, report it as a change to the sampling frame, and check whether any affected target has a priority route (codebook §6.2). Not done, because it depends on the decision.
4. After that decision: replace `owner_decision_pending` in rows EXP-0305-0015 to -0029 with an Activity 03.03 §3 class. The register was **not edited**; its SHA-256 is unchanged (`cc440a0b…3fcad`).

### 2.2 REV-002 — Acceptance criteria not approved beforehand

No change. The criteria are the owner's to approve. The review proposes criteria 11 to 18 in addition to the original ten.

For the re-review, this is how the corrections bear on the three proposed criteria the review marked as not fully met. It is an implementer's note, not an assessment.

| Proposed criterion | Review result | After corrections |
| --- | --- | --- |
| 11 — no held-out record used, or every exposure registered with an approved treatment | Not met (REV-001) | Still not met: treatment undecided |
| 13 — contract enforces the applicable codebook §12 consistency rules | Partly met (REV-003) | REV-003 corrected (section 2.3) |
| 16 — ADR 008 lists every clause and approved decision it would change | Partly met (REV-004) | REV-004 corrected (section 2.4) |
| 17 — exposure entries are in the 03.03 register or an owner-approved successor | Not yet met (REV-005) | Still not met: standing undecided |

### 2.3 REV-003 — The response contract accepted answers the codebook does not allow

**Change.** All five cases in the review's table now make the attempt `invalid`.

| Review case | New rule | Error text |
| --- | --- | --- |
| U with `authorization_material_unknown` and `authorization_concern = false` | That reason requires `authorization_concern = true` (codebook §12) | `authorization_material_unknown requires authorization_concern true` |
| `cited_fields = ["$"]` | The root is never a valid citation | `cited_fields outside the changed fields` |
| `cited_fields = ["$.description.nope[9]"]` | A cited path that is not itself a changed field must exist in the `before` or `after` definition | `cited_fields outside the changed fields` |
| U with `context_unavailable` and an empty `context_requested` | That reason requires at least one context class | `context_unavailable requires a context_requested class` |
| Duplicate `label` key | The object is parsed with a duplicate-key check | `duplicate keys: ['label']` |

How it works:

- A cited path is accepted when it is a changed field, or when it lies above or below a changed field **and** resolves to a value in the `before` or `after` definition. The existence check applies in both directions. It also closes a related gap: a text prefix of a changed path that is not a real path (for example `$.inputSchema.properties["a` for the changed field `$.inputSchema.properties["a.b"]`) used to pass and is now rejected.
- The definitions are recovered from the assessor message, using the protocol prompt. The request package format is unchanged, so the r1 package still works.

**Interface change.** `evaluate_response` now takes the protocol as a fourth argument, because the existence check needs the definitions. The only caller in `src/` and `pipelines/` is `run_assessment_ingest`. A message that was not built from the given prompt raises a `ValueError`.

**No protocol version change.** The prompt, fixtures and configuration are byte-identical (hashes in section 5). The prompt already gives the assessor the authorization, context and "copied from `changed_fields`" instructions. The contract code is identified in each manifest by `code_sha256`.

**Files:** `src/mcp_history_security/data/histor/llm_assessment.py`; `tests/unit/test_histor_llm_assessment.py`; `docs/research/histor_llm_assessment_preparation_specification.md` (section 3.4).

**Tests added**

| Test | Covers | Result |
| --- | --- | --- |
| `test_answers_the_codebook_does_not_allow_are_invalid` (4 cases) | Review rows 1 to 4, one case each | 4 passed |
| `test_duplicate_response_keys_are_invalid` | Review row 5 | Passed |
| `test_uncertain_authorization_answer_with_the_concern_set_is_complete` | The allowed counterpart of row 1 stays `complete` | Passed |
| `test_cited_path_below_a_changed_field_must_exist_in_the_pair` | Existing list index and quoted key are accepted; missing index, missing key and malformed step are rejected | Passed |
| `test_cited_path_above_a_changed_field_must_exist_in_the_pair` | A real ancestor is accepted; a text prefix that is not a path is rejected | Passed |
| `test_response_for_a_message_from_another_prompt_is_rejected` | The new error path | Passed |

**Existing tests.** No expected value was changed. Fourteen existing calls to `evaluate_response` now go through a test helper that passes the protocol. The existing test `test_cited_field_may_be_an_ancestor_or_descendant_of_a_changed_field` passes unchanged.

**Evidence I did not produce.** That the five cases returned `complete` before the fix is the review's evidence (`check_code.py`, section D). I did not keep a copy of the pre-fix module and did not re-run the new tests against it.

**Re-run on r1 (required by the review).** Section 4: `ingest` of the r1 responses gives 18 of 18 complete and the same four data file hashes as r1.

### 2.4 REV-004 — ADR 008 did not list every affected clause and decision

**Change.** [ADR 008](../../docs/decisions/008_single_assessor_llm_assessment.md):

- The Context table now lists 16 codebook v0.3 clauses instead of four. It holds every row of the review's table, plus clauses I found by searching the codebook for two-assessor wording: §6.1, §6.2 `label_status`, §6.3 rows 16 and 24, §8.3 strata R1 and R6, and the §9 definitions.
- Decision item 3 gives a proposed single-assessor reading for each clause. This includes the §6.3 invariant: it is read for the Claude assessment only, because a permanent GPT `not_run` would otherwise make every record ineligible for weak-L.
- A new table states that accepting items 3 and 4 **amends owner-approved decisions #11 and #9**, shows the approved and the proposed wording, and says the proposed weak-L condition is weaker than the approved one.

Every reading is marked proposed. Nothing in the ADR is decided by this change, and codebook v0.3 is not edited (`git diff` shows no change to it).

**Files:** `docs/decisions/008_single_assessor_llm_assessment.md`.

**Test:** none, as the review states. The re-review reads the amended ADR against the codebook. The readings of §6.3 rows 9, 10, 11, 16, 17, 25 and 26 are my derivation from ADR items 2 and 3 and deserve a line-by-line check.

### 2.5 REV-005 — Standing of the exposure register

**Change.** The specification now:

- states that the new register is neither the Activity 03.03 register nor an approved successor yet;
- asks the owner, in D-0305-6 (a), to approve it as the versioned successor or as a named supplement;
- states that later selection tooling must read both sources, because the 12 trial targets are not in the frozen `material_exposure_ids` column;
- describes the new register test.

**Files:** `docs/research/histor_llm_assessment_preparation_specification.md` (sections 4 and 8); `tests/unit/test_histor_llm_assessment.py`.

**Test:** the two tests listed under REV-001. Both passed.

**Still open:** the owner's choice of standing. No tooling reads either register for selection yet, so "must read both" is a stated requirement, not an enforced one.

### 2.6 REV-006 — Prompt wording and hidden-character rendering

No change. The review gives two corrections: reword the prompt, or extend the rendering. Extending is a new Unicode policy and needs owner approval. Either one changes the prompt hash, and so the request identifiers, and needs a new protocol version. The choice is the owner's (section 3). The required rendering test depends on that choice and was not added.

### 2.7 REV-007 — Minor robustness and test gaps

| Item | Change | Test added | Result |
| --- | --- | --- | --- |
| Non-string `response_text` | `_read_responses` now raises a `ValueError` naming the file and request when the value is neither text nor null | `test_ingest_rejects_a_response_text_that_is_not_text` | Passed |
| Exposure filter per row | `select_trial_targets` now drops every row of a protected group that has any materially exposed row | `test_trial_selection_skips_a_component_with_any_exposed_row` | Passed |
| Literal "no label" counters | **Not changed.** The counters are true. They are part of `validation.json`, a deterministic data file, so changing them would break byte-identity with r1. The review named no correction | — | — |
| Lone surrogates | Two comments corrected. They no longer claim that raw tool text with a lone surrogate is supported. Behaviour is unchanged | None (comments only) | — |
| Source-layout assumption | Code hashes are now resolved before the output directory is created, in both stages. A missing code file stops the run before any data file is written. The `parents[4]` lookup itself is **not changed** | `test_missing_code_file_stops_a_run_before_any_output` | Passed |
| No CLI-level test | Added one test that runs `prepare-trial` and `ingest` through the command-line entry point on a small workspace | `test_command_line_runs_both_stages` | Passed |

The frozen data has no protected group with both exposed and unexposed rows (I counted 0 such groups and 2 exposed groups in the frozen assignments). The component-level filter therefore selects the same 12 targets; section 4 confirms it.

**Files:** `src/mcp_history_security/data/histor/llm_assessment.py`; `tests/unit/test_histor_llm_assessment.py`.

### 2.8 REV-008 — Malformed SHA-256 in the 03.04 acceptance record

No change. The value is in two accepted, committed documents. Accepted work is read-only for this session. The correct value is `b753c7cdd6d2fa668979e6292404dc3d3eb1433ce212be31f71c7f4732fb291b`; I recomputed it from the file (section 4).

## 3. Decisions for the owner

None of these was decided here.

| # | Decision | From |
| --- | --- | --- |
| 1 | **D-0305-6 (c).** Treatment of the 10 held-out targets displayed on 2026-12-29: exclude the 10 targets, or exclude their nine protected components (203 targets). Materiality class for the 15 displayed rows. The review recommends the component-level exclusion | REV-001 |
| 2 | **Incident account.** Who supplies the account of the takeover review, given that no artifact of it exists | REV-001 |
| 3 | **Acceptance criteria.** Confirm or replace the ten original and eight proposed criteria | REV-002 |
| 4 | **D-0305-1.** Accept or reject the ADR 008 readings, now including the explicit amendments to approved decisions #11 and #9 | REV-004 |
| 5 | **D-0305-6 (a).** Standing of the new exposure register: versioned successor or named supplement | REV-005 |
| 6 | **REV-006.** Reword the prompt or extend the rendering, and whether this waits for protocol v0.2 | REV-006 |
| 7 | **REV-007.** Whether the two unchanged items (literal counters, `parents[4]` lookup) need more work, and when | REV-007 |
| 8 | **REV-008.** Authorize the correction of the 03.04 acceptance record and the tracker row | REV-008 |

The review also notes that the owner's authorization of Activity 03.05 and the statement that GPT is unavailable are recorded only in implementer documents. That is unchanged.

## 4. Verification

Environment: macOS (Darwin 27.2.0, arm64), Python 3.14.6, PyArrow 26.0.1, PyYAML 6.0.4, `uv run`. All commands were run by this session on 2026-12-29.

| # | Check | Actual result |
| --- | --- | --- |
| 1 | Baseline before any change: `uv run pytest -q` | 282 passed, 6 skipped |
| 2 | After corrections: `uv run pytest -q` | **297 passed, 6 skipped.** The 6 skips are golden-gated (`HISTOR_GOLDEN=1` not set); they are not passes |
| 3 | `uv run pytest tests/unit/test_histor_llm_assessment.py -q` | 87 passed (72 before; 15 new test cases) |
| 4 | `HISTOR_GOLDEN=1 uv run pytest -q` | 302 passed, 1 skipped (`HISTOR_AUDIT_OUT` not set) |
| 5 | `uv run ruff check .` | All checks passed |
| 6 | `uv run ruff format --check .` | 1 file would be reformatted, 155 already formatted (154 before this report existed). The one file is `reports/implementation/histor_labeling_methodology_codebook_corrections.md`: committed, not touched here, and the same result as before the corrections |
| 7 | `prepare-trial` (specification §7, with `--profile-training-requests`) into `corrections-requests-r1-20261229-b` | 18 requests, 12 natural, 6 fixtures, 0 outside train, 0 oversize. **6 of 6** data files have the hashes in the r1 manifest |
| 8 | `ingest` of `trial-execution-r1-20261229/responses.jsonl` against the package from check 7, into `corrections-assessments-r1-20261229-b` | 18 complete, 0 labels of any kind. **4 of 4** data files have the hashes in the r1 manifest, including `assessments.parquet` `1f7c379a…cc22` |
| 9 | Accepted inputs after all runs | `labeling_evidence.parquet` `b753c7cd…fb291b`; frozen assignments `16772f55…d547f9`; r1 responses `2ada50b2…d47c`. All unchanged |
| 10 | Earlier output directories | The data files of the r1, r1 `-repeat` and `review-*` directories still match their own manifests (6 directories) |
| 11 | Path-resolver boundary probe (temporary script, outside the repository) | 16 paths behaved as intended: negative, out-of-range and oversized indexes, an invalid string escape, an unterminated quoted key and a trailing dot are all rejected. *Note added in the second round:* re-review 1 found this too broad (REV-009). The oversized index in this probe was below 4,301 digits; a longer one raised an error instead of being rejected. Corrected in section 7.1 |
| 12 | `git status` and `git diff --stat` | One tracked file modified (`docs/research/research_progress.md`, from the original change set; not edited here). The codebook, case catalog, `configs/data/` and accepted records have no diff |

Data files and their SHA-256 in the new directories (each equals r1):

| File | SHA-256 |
| --- | --- |
| `requests.jsonl` | `d83c0529757d743616846e695221a17b7e94da3858ce04fcabbcd4861ef99175` |
| `assessor_messages.jsonl` | `a2c03d0e490cc63c9f007e7ac809d339130cf342ec5a6b5f92dcf987842561d0` |
| `trial_selection.csv` | `0edfd622285367d3e077fdac20ddb3003ed12952b092b90bfcfc0ea34e44b390` |
| `exposure_entries.csv` | `fc1b67e122f1e4b3d80408ebc4465355a2f4fb7101ca10ce78f1865797ebf2cf` |
| `request_statistics.csv` | `06f4cf8c3ca01e14be1ebd329cec363f9a20933246e15ff37bcdddb90aad9531` |
| `validation.json` (requests) | `9bf33affd060ed92d34aca9063e9a501ce60a4d9c36a52f607a1ba62068f53c3` |
| `assessments.parquet` | `1f7c379ace803020bc8f1f36ed94beb19f123f7018b7a07c5a167679d867cc22` |
| `assessment_statistics.csv` | `ff1aeef124b4faecd4af830d21194fb0646e5ceb9573ae5fc9c0050332d0fed6` |
| `fixture_agreement.csv` | `d90f500768109898ddd5377722bdb0a728ef69757f5fb2698eafc1f3db320c8a` |
| `validation.json` (assessments) | `2100f734ea2973d80808bd52da566fcece8ab808840240139d07320d5173f3bd` |

**Two pairs of output directories exist.** I ran both stages once, then tightened the citation check (the both-directions existence rule) and ran them again, because the manifests record the code hash.

| Directories (under `data/interim/histor/llm_assessment/`) | `llm_assessment.py` SHA-256 in the manifest | Standing |
| --- | --- | --- |
| `corrections-requests-r1-20261229`, `corrections-assessments-r1-20261229` | `fb1dc313…2e59` | Intermediate revision of the fix. Data files identical to r1 (6 of 6, 4 of 4). Superseded; kept because outputs are never deleted or overwritten |
| `corrections-requests-r1-20261229-b`, `corrections-assessments-r1-20261229-b` | `21df9626…ef67` | **Final code.** Use these for the re-review |

## 5. Change set for re-review

Uncommitted, on `e8e5b25`. Files changed by this session:

| File | Kind of change | SHA-256 now |
| --- | --- | --- |
| `src/mcp_history_security/data/histor/llm_assessment.py` | REV-003, REV-007 | `21df962658676797a8be46191c4e934c5ea1e30919cbe8353905c3e94620ef67` (was `3e22e10f…c27ce`) |
| `tests/unit/test_histor_llm_assessment.py` | Tests for REV-001, -003, -005, -007 | — |
| `docs/decisions/008_single_assessor_llm_assessment.md` | REV-004 | — |
| `docs/research/histor_llm_assessment_preparation_specification.md` | REV-003, REV-005, status line | — |
| `reports/implementation/histor_llm_assessment_preparation_corrections.md` | This report (new) | — |

Files of the change set that this session did **not** change:

| File | SHA-256 |
| --- | --- |
| `pipelines/histor_llm_assessment.py` | `568f28264eae918b0ce44923830d69d62b1a37af9407b2206f6b1d241ae791be` |
| `configs/labeling/histor_llm_assessment.yaml` | `3d62603673583700125b1673757ee8460cddf4a3628a847ac90476e39547efbb` |
| `configs/labeling/histor_llm_assessment_prompt_v0_1.md` | `48cb56bfb384f7a4130701a1b76ad5a3ea1c4e458abfc39199c48f6f6c5f1b61` |
| `configs/labeling/histor_llm_assessment_protocol_fixtures.json` | `49f016821be76a1a59980847ef874da5aa27f03c15715639d528344379451e60` |
| `configs/labeling/histor_llm_assessment_exposure_register.csv` | `cc440a0bfd1fa3d11f351684e141108ca656adfb17120e142942787e3033fcad` |

Also not changed: the original implementation report, the review report and `docs/research/research_progress.md`.

## 6. Limitations and residual risks

- **REV-001 remains the blocking finding.** The test added here checks the register's internal agreement with the frozen partitions. It does not, and cannot, show that the register lists every record that was displayed.
- **Stale documents.** The original implementation report still gives 72 module tests and the pre-fix code hash; it describes r1 and was left as the record of r1. The Activity 03.05 row of `research_progress.md` still says "No independent review yet". I did not edit the tracker: its status (`VERIFICATION_INCOMPLETE`) is still right, and the row should be updated with the re-review result. *Note added in the second round:* the row was updated under REV-010 (section 7.2).
- **Stricter contract, same version.** An answer that protocol v0.1 code accepted before could now be `invalid`. No r1 answer is affected. Any later run is identified by `code_sha256`, not by the protocol version.
- **Path spelling.** A cited path must use the spelling in `changed_fields` for the part that names a changed field. An equivalent spelling of the same field (a plain key written in quoted form) is rejected, as before the fix. The prompt tells the assessor to copy the paths.
- **Environment.** These runs used macOS and Python 3.14.6. The original runs used Linux and Python 3.15.2. Data files agree across both.
- **Data read.** The real-data runs built requests for training targets only. I displayed no record text of any partition. For held-out records I read identifiers, protected groups and partition names only.
- No label of any kind was created. Codebook v0.3, the frozen split, the 03.04 evidence dataset and the raw data are unchanged.

## 7. Second correction round — after re-review 1 (2026-12-29)

**Scope:** the findings that re-review 1 left open: REV-001, REV-002, REV-006, REV-008, REV-009 and REV-010 ([review, sections 9.2, 9.3 and 9.7](../reviews/histor_llm_assessment_preparation.md#9-re-review-1--2026-12-29)).

**Implementer:** a new correction session with a fresh context. It wrote neither the original change set, the first correction round nor either review. It must not review this diff.

**Base:** `e8e5b25` (`main`) plus the uncommitted Activity 03.05 change set as re-review 1 saw it (`llm_assessment.py` `21df9626…ef67`, test file `fefd1294…b987`; I confirmed both hashes before editing). Nothing was committed.

**Result**

| Finding | Severity | State after this round | Needs |
| --- | --- | --- | --- |
| REV-009 | P3 | **Corrected.** Two regression tests added; both failed before the fix and pass after it | Re-review |
| REV-010 | P3 | **Corrected** (document) | Re-review |
| REV-001 | P1 | **Not changed.** Every remaining part depends on the owner or on an account this session cannot give | Owner (section 7.3) |
| REV-002 | P2 | **Not changed.** Owner action | Owner (section 7.3) |
| REV-006 | P3 | **Not changed.** Owner decision | Owner (section 7.3) |
| REV-008 | P3 | **Not changed.** Accepted, committed documents | Owner (section 7.3) |

### 7.1 REV-009 — A cited index of more than 4,300 digits stopped the whole ingest

**Change.** The path grammar now accepts a list index of one to nine digits. A longer index does not match the grammar, so the path does not resolve and the answer is `invalid`, like any other citation outside the changed fields. The integer conversion can no longer reach Python's 4,300-digit limit. This is the first of the two corrections the review offers ("bound the index in the path grammar").

The whole code change, in `src/mcp_history_security/data/histor/llm_assessment.py`:

```diff
 # One step of a path written by ``_child``: .key, [index] or ["quoted key"].
+# An index has at most nine digits.  Cited paths come from untrusted assessor
+# output, and Python refuses to convert more than 4,300 digits to an integer;
+# a longer index must fail to resolve, not raise.  No list in a request can be
+# long enough to need a tenth digit.
 _PATH_STEP = re.compile(
-    r'\.([A-Za-z_][A-Za-z0-9_-]*)|\[(\d+)\]|\[("(?:[^"\\]|\\.)*")\]'
+    r'\.([A-Za-z_][A-Za-z0-9_-]*)|\[(\d{1,9})\]|\[("(?:[^"\\]|\\.)*")\]'
 )
```

**What this changes for an answer.** Only citations that already could not name an existing value, with one narrow exception: an index padded with leading zeros to ten or more digits (for example `[0000000001]`). Re-review 1 noted that leading zeros are accepted as an alias (`[01]` for `[1]`) and asked for no action. That alias still works up to nine digits and is now `invalid` beyond nine. The prompt tells the assessor to copy paths from `changed_fields`, and `changed_field_paths` never writes a leading zero.

**Not changed.** The specification. Section 3.4 already says a cited path must exist in the `before` or `after` definition and that any other departure is `invalid`; the code now does that for this case. The prompt, fixtures and configuration are byte-identical, so the protocol version is unchanged (hashes in section 7.5).

**Files:** `src/mcp_history_security/data/histor/llm_assessment.py`; `tests/unit/test_histor_llm_assessment.py`.

**Tests added** (both required by the review)

| Test | What it shows | Before the fix | After the fix |
| --- | --- | --- | --- |
| `test_cited_index_beyond_the_integer_conversion_limit_is_invalid` | The changed field is the list `$.inputSchema.required`. Index `1` is `complete`. Index `2` (out of range) and indexes of 9, 10, 4,300, 4,301 and 5,000 digits are each `invalid` | **Failed**: `ValueError: Exceeds the limit (4300 digits) for integer string conversion` | Passed |
| `test_ingest_completes_when_a_cited_index_exceeds_the_integer_limit` | An ingest in which one answer cites a 4,301-digit index completes. That record is `invalid` with `retry_pending` and no assessor label; the other natural record is `complete`; every request has a record | **Failed**: the same `ValueError` left `run_assessment_ingest` | Passed |

I ran the two tests against the unchanged module first: 2 failed, 87 passed. After the fix: 89 passed.

**Test helper change.** `_workspace` gained an optional `input_schemas` argument, a (before, after) pair of `inputSchema` values, so that the ingest test can build an update that changes a list. It defaults to none; no existing test passes it. No existing assertion or expected value was changed.

**Synthetic probe** (temporary script, no dataset read). With `$.inputSchema.required` as the changed field: indexes of 9, 10, 100, 4,300, 4,301, 5,000 and 200,000 digits are all `invalid`; `[1]`, `[01]` and `[000000001]` are `complete`; `[0000000001]` is `invalid`.

**Re-run on r1.** Section 7.4, checks 7 and 8: both stages under the corrected code give the r1 data file hashes (6 of 6 and 4 of 4).

### 7.2 REV-010 — The Activity 03.05 tracker row was out of date

**Change.** The Activity 03.05 row of `docs/research/research_progress.md`:

- The evidence cell no longer says "No independent review yet." It cites the independent review (CHANGES REQUIRED), this corrections report and the result of re-review 1 (CHANGES REQUIRED), with the closed and the open findings by ID. It says that the REV-009 and REV-010 corrections are not yet re-reviewed.
- The next-action cell lists what is open: REV-001 (incident account, D-0305-6, register reclassification), REV-002 (owner-approved criteria), the owner decisions, the scheduling of REV-006, the authorization for REV-008, a fresh re-review and owner acceptance.
- The status value stays `VERIFICATION_INCOMPLETE`. The review confirmed it is still correct.

No other row was touched. The Activity 03.04 row keeps its abbreviated hash (REV-008).

**Files:** `docs/research/research_progress.md`.

**Test:** none; the review requires none for this finding.

**Left as it is.** The original implementation report still gives 72 module tests and the pre-correction code hash. The review notes this, names no correction for it, and it remains the record of r1.

### 7.3 Findings not changed, and decisions for the owner

None of these was decided here.

| # | Finding | What is needed | Why this session did not do it |
| --- | --- | --- | --- |
| 1 | REV-001 | **The incident account**: how the 15 displayed targets were chosen, the excerpt length, what the wording statistics measured and were used for, and what "the same conclusion" was | This session has no knowledge of the 2026-12-29 takeover review, and the repository holds no artifact of it. Writing an account would be inventing one. It must come from the session that ran that review, or from the owner |
| 2 | REV-001 | **Decision D-0305-6 (c)**: exclude the 10 displayed held-out targets, or their nine protected components (203 targets). The review recommends the component-level exclusion | Owner decision |
| 3 | REV-001 | **Materiality class** for rows EXP-0305-0015 to -0029, from the classes of Activity 03.03 §3 | Follows from decision 2. The register was not edited (`cc440a0b…3fcad`) |
| 4 | REV-001 | **Extend the register test** to reject any class that Activity 03.03 §3 does not define | The review asks for this after the owner decides. Added now, it would fail on the 15 `owner_decision_pending` rows, and the only ways to make it pass would be to pick their class or to exempt the pending value. Both are the owner's decision |
| 5 | REV-001 | **Apply the treatment** before any reference sample is selected, report it as a change to the sampling frame, and check the affected targets for a priority route (codebook §6.2) | Depends on decision 2. Checking priority routes of held-out targets also needs an authorized scope |
| 6 | REV-002 | **Acceptance criteria**: confirm or replace the ten original and the eight recommended criteria | Owner approval |
| 7 | REV-006 | **Hidden-character wording**: reword the prompt or extend the rendering, and whether it waits for protocol v0.2 | Extending the rendering is a new Unicode policy. Either choice changes the prompt hash and needs a new protocol version |
| 8 | REV-008 | **Authorization** to correct the malformed SHA-256 in the 03.04 acceptance record and the Activity 03.04 tracker row | Both are accepted, committed documents. Accepted work is read-only for this session |

Owner decisions that come from findings already closed, and are still unrecorded: **D-0305-1** (ADR 008, including the amendments to approved decisions #11 and #9) and **D-0305-6 (a)** (standing of the exposure register).

**A related defect that no review has confirmed — not fixed.** While probing REV-009 I found a second way for one answer to stop an ingest. An integer literal of more than 4,300 digits anywhere in the answer's JSON (for example as the value of `authorization_concern`) makes `json.loads` raise a plain `ValueError`, not a `JSONDecodeError`. `evaluate_response` does not catch it.

- Reproduction: the synthetic probe gives `RAISED ValueError: Exceeds the limit (4300 digits) for integer string conversion`. With 4,300 digits the same answer is `invalid` (`authorization_concern must be true or false`).
- It is in the JSON parsing step, not in the citation resolver, so the REV-009 correction does not cover it. It does not come from either correction round: the parse call catches the same errors as before, apart from the duplicate-key error added for REV-003.
- Like REV-009 it fails closed: no record and no label is written.
- I did not fix it. The brief for this round is the open confirmed findings only, and this is not one. It needs a reviewer to confirm it and a decision on whether it is fixed before any ingest in Activity 03.06. The correction would be small: treat that error as `invalid` in `evaluate_response`, with one regression test.

### 7.4 Verification (second round)

Environment: macOS (Darwin 27.2.0, arm64), Python 3.14.6, PyArrow 26.0.1, PyYAML 6.0.4, `uv run`. Every command was run by this session on 2026-12-29.

| # | Check | Actual result |
| --- | --- | --- |
| 1 | Baseline before any change: `uv run pytest -q` | 297 passed, 6 skipped |
| 2 | New tests against the unchanged module: `uv run pytest tests/unit/test_histor_llm_assessment.py -q` | 2 failed, 87 passed. The two failures are the new REV-009 tests |
| 3 | After the fix: `uv run pytest tests/unit/test_histor_llm_assessment.py -q` | 89 passed (87 before; 2 new) |
| 4 | After all changes: `uv run pytest -q` | **299 passed, 6 skipped.** The 6 skips are golden-gated (`HISTOR_GOLDEN=1` not set); they are not passes |
| 5 | `uv run ruff check .` | All checks passed |
| 6 | `uv run ruff format --check .` | 1 file would be reformatted, 155 already formatted. The one file is `reports/implementation/histor_labeling_methodology_codebook_corrections.md`: committed, not touched here, the same result as before this round |
| 7 | `prepare-trial` (specification §7, with `--profile-training-requests`) into the new directory `corrections2-requests-r1-20261229` | 18 requests, 12 natural, 6 fixtures, 0 outside train, 12 protected groups, 0 oversize. **6 of 6** data files have the hashes in the r1 manifest |
| 8 | `ingest` of `trial-execution-r1-20261229/responses.jsonl` against the package from check 7, into the new directory `corrections2-assessments-r1-20261229` | 18 complete, 0 not run, 0 retry pending, 0 labels of any kind. **4 of 4** data files have the hashes in the r1 manifest, including `assessments.parquet` `1f7c379a…cc22` |
| 9 | Code hash in the two new manifests | `llm_assessment.py` `3a9f09df…59f3`, equal to the current file; `histor_llm_assessment.py` `568f2826…791be` |
| 10 | Earlier output directories | The data files of all 12 earlier directories still match their own manifests and r1. None was overwritten |
| 11 | Accepted inputs before and after the runs | `labeling_evidence.parquet` `b753c7cd…fb291b`; frozen assignments `16772f55…d547f9`; r1 responses `2ada50b2…d47c`. All unchanged |
| 12 | Synthetic contract probe (temporary script) | Section 7.1: every oversized index `invalid`. Section 7.3: the integer-literal case raises |
| 13 | `git status` | The same 13 paths as at re-review 1: one tracked file modified (`docs/research/research_progress.md`) and 12 untracked. The codebook, case catalog, roadmap, `configs/` and the accepted records have no diff |

**Not run.** `HISTOR_GOLDEN=1 uv run pytest -q`. The brief for this round names the three commands of checks 4 to 6. The golden-gated tests do not cover the changed module. Re-review 1 measured 302 passed and 1 skipped with that setting, before this round.

The data file hashes of checks 7 and 8 are the ten values in the table of section 4.

### 7.5 Change set for re-review (second round)

Uncommitted, on `e8e5b25`. As re-review 1 noted, an uncommitted change set leaves no textual diff. For this round the code diff is given in full in section 7.1, and the test changes are three insertions: the two tests named there and the `input_schemas` argument of `_workspace`.

| File | Changed in this round | SHA-256 before | SHA-256 now |
| --- | --- | --- | --- |
| `src/mcp_history_security/data/histor/llm_assessment.py` | REV-009 (1,211 → 1,215 lines) | `21df962658676797a8be46191c4e934c5ea1e30919cbe8353905c3e94620ef67` | `3a9f09df13c4d8a4c73540257cce90adda078a8498349808d6908dc8d93c59f3` |
| `tests/unit/test_histor_llm_assessment.py` | REV-009 tests (87 → 89 test cases) | `fefd129455235686a14a02889f3260786e5ee9fb2c6a7bb22c364b04cc1fb987` | `7c0295cf057a043124f46b6208e4802962d4c41cd59a493ea33cffd717d237e8` |
| `docs/research/research_progress.md` | REV-010 (Activity 03.05 row) | `56ef5127…3019` | `217a607b2b25fc2f29ef91cbf1095d98bee90e324e30622666273f5b8fbb6510` |
| `reports/implementation/histor_llm_assessment_preparation_corrections.md` | This section; two lines in the header; one marked note each in sections 4 and 6 | `7d310c2c…cca2` | — |

Not changed in this round (hashes as at re-review 1):

| File | SHA-256 |
| --- | --- |
| `pipelines/histor_llm_assessment.py` | `568f28264eae918b0ce44923830d69d62b1a37af9407b2206f6b1d241ae791be` |
| `configs/labeling/histor_llm_assessment.yaml` | `3d62603673583700125b1673757ee8460cddf4a3628a847ac90476e39547efbb` |
| `configs/labeling/histor_llm_assessment_prompt_v0_1.md` | `48cb56bfb384f7a4130701a1b76ad5a3ea1c4e458abfc39199c48f6f6c5f1b61` |
| `configs/labeling/histor_llm_assessment_protocol_fixtures.json` | `49f016821be76a1a59980847ef874da5aa27f03c15715639d528344379451e60` |
| `configs/labeling/histor_llm_assessment_exposure_register.csv` | `cc440a0bfd1fa3d11f351684e141108ca656adfb17120e142942787e3033fcad` |
| `docs/decisions/008_single_assessor_llm_assessment.md` | `16bd10e0c3343d238c17fd2e1787068977a985e0e12204c1ffe6e7c70817d8a5` |
| `docs/research/histor_llm_assessment_preparation_specification.md` | `b5aeb2b525d9e142091bd35a00b1ae57e59059ced9c9d1a52937d3128f871901` |
| `reports/implementation/histor_llm_assessment_preparation.md` | `85850c25758bf2df9f4429d65a24bb7d159ac0a63ff6f506b509c03e420cf879` |
| `reports/reviews/histor_llm_assessment_preparation.md` | `64d6ce8b2cce93c525018efbb0dd8d897d68a6f3ed1d4c6ad0f7dcf05cc4c529` |

New output directories (git-ignored, under `data/interim/histor/llm_assessment/`): `corrections2-requests-r1-20261229` and `corrections2-assessments-r1-20261229`.

### 7.6 Limitations and residual risks (second round)

- **REV-001 and REV-002 still block acceptance.** Nothing in this round bears on them.
- **One related defect is known and not fixed** (section 7.3): an oversized integer literal in an answer still stops an ingest. Until it is reviewed and corrected, "one malformed answer is one `invalid` attempt" holds for cited paths but not for every answer.
- **The nine-digit bound is a fixed value in the grammar,** not a configured one. It is far above any list that fits in a request under the size limit, and an oversize request is never executed.
- **The duplicate-key check is still quadratic** in the number of keys. Re-review 1 noted this and asked for no action; it is unchanged.
- **Stricter contract, same protocol version.** As in section 6: a run is identified by `code_sha256` in its manifest.
- **Data read.** The real-data runs built requests for training targets only. I displayed no record text of any partition. For validation and test records nothing was read beyond the identifiers, protected groups and partition names that the pipeline loads to select training targets. The probes used synthetic definitions.
- No label of any kind was created. Codebook v0.3, the frozen split, the 03.04 evidence dataset and the raw data are unchanged. No commit, push or deletion was made.

## 8. Third correction round — after re-review 2 and the owner's decisions (2026-12-29)

**Scope.** Only what the owner authorized on 2026-12-29. The owner's message is quoted in full in the [implementation report, section 13](histor_llm_assessment_preparation.md#13-owner-decisions-of-2026-12-29). It reached this session inside its work brief, not from the owner directly. The authorized work:

1. incorporate the [incident account](histor_llm_assessment_incident_account.md) into the implementation report, including the corrections in its section 6 (seven missing training register rows; 22 displayed targets, not 15);
2. record the owner's decisions D-0305-6 (c) and REV-002;
3. reclassify register rows EXP-0305-0015 to -0029 to an Activity 03.03 §3 class;
4. fix REV-011 as a rule for the whole answer, with regression tests;
5. update the tracker row.

**Implementer:** a new correction session with a fresh context. It wrote neither the original change set, either earlier correction round, the incident account nor any review. It must not review this diff.

**Base:** `e8e5b25` (`main`) plus the uncommitted Activity 03.05 change set as re-review 2 saw it. I confirmed these hashes before editing: `llm_assessment.py` `3a9f09df…59f3`, test file `7c0295cf…37e8`, register `cc440a0b…3fcad`, specification `b5aeb2b5…1901`, implementation report `85850c25…f879`, tracker `217a607b…6510`. Nothing was committed.

**Result**

| Finding | Severity | State after this round | Needs |
| --- | --- | --- | --- |
| REV-001 | P1 | **Implementation side done.** Incident record added and checked; decision D-0305-6 (c) recorded; 15 rows reclassified and 7 added; register tests extended | Re-review. Owner: confirm the class; priority-route check (section 8.7) |
| REV-002 | P2 | **Done.** The owner approved criteria 1 to 18; the report maps evidence to them | Re-review. Criterion 17 is not met until the owner decides D-0305-6 (a) |
| REV-011 | P3 | **Corrected** as a rule for the whole answer. 15 test cases added; 11 failed before the fix | Re-review |
| Tracker row | — | **Updated** | Re-review |
| REV-006, REV-008 | P3 | **Not changed.** Outside the authorization | Owner (section 8.7) |

### 8.1 REV-001 — incident record, owner decision and register

**The incident account was checked before it was used.** The owner asked that it be treated as evidence to verify. I wrote my own check (a temporary script, section 8.6). Everything that holds tool text stayed in memory. Nothing with record text was written to disk. Only identities and counts were printed. I displayed no record text of any partition.

| Claim in the account | Actual result |
| --- | --- |
| The five files in `incident-replay-20261229/` match `SHA256SUMS` | 5 of 5 |
| Target list rebuilt from `r1-review-fixes-20261127/tool_eligibility.parquet` | 10,418 rows; SHA-256 `b20dd03a…5bc1`, equal to the value in `replay_output.txt` |
| Diff file rebuilt from `changes.jsonl` with the logic of `ext.py` | 10,418 records; SHA-256 `906b09cb…805f`, equal to the account |
| Populations | 10,418 targets; 6,235 change the description; 5,701 cluster representatives with added text |
| Selections of displays A, B1, B2, C1, C2 and C3 | 26 rows, equal to `replay_output.txt` in identity, partition, protected group, register row and character limit |
| Targets with text displayed | 22: 12 training, 7 validation, 3 test |
| Already registered | 15 (EXP-0305-0015 to -0029), each with the recorded partition and protected group |
| Missing from the register | 7 training targets, the ones the account lists |
| Held-out components | 9 protected groups with 89 validation and 114 test targets |
| Training components | 8 protected groups; all 1,071 targets in them are training targets |
| Phrase rates on training representatives | 4,087 representatives: 35 (0.9%), 18 (0.4%), 10 (0.2%) and 89 (2.2%) |
| Displayed tool names in the prompt, fixtures, configuration, module, pipeline and tests | 0 hits for 22 names in 6 files |

`comp2.py` was executed unchanged, with its output discarded and its two `random.sample` calls recorded. My run used Python 3.14.6; the account's replay used Python 3.10.12.

**What I could not check.** That the stored scripts and commands are the ones the session ran, and the only ones. The other displays in the account's section 3.4. The statement that nothing was recorded from the displayed text. The phrase rates over all partitions: recomputing them would repeat an aggregate analysis of held-out text, and the MCPTox file they are compared with is not in this repository. The implementation report, sections 12.7 and 12.8, separates what was reproduced from what is the author's statement.

**Changes**

| Change | Where |
| --- | --- |
| Incident record: what happened, the scripts, the six displays, the 22 targets, the other displays, the statistics, the source of each design element, the one possible influence, what cannot be established, and what this round reproduced | Implementation report, new section 12 |
| Corrected figures: 22 displayed targets, not 15; 36 register entries, not 29 | Implementation report, section 8 |
| Owner decision D-0305-6 (c) recorded, with its effect on the sampling frame: 203 of 3,126 held-out targets (6.5%); 89 of 1,563 validation targets (5.7%) and 114 of 1,563 test targets (7.3%) | Implementation report, section 13; specification, sections 4 and 8; register rows EXP-0305-0020 to -0029 |
| Rows EXP-0305-0015 to -0029 reclassified from `owner_decision_pending` to `material` | Register |
| Rows EXP-0305-0030 to -0036 added: the seven training displays that were missing | Register |
| Treatment: `component_remains_in_train` for the 12 training rows; `exclude_component_from_reference_samples` for the 10 held-out rows | Register |
| Evidence text of the 22 rows now names the display and its character limit, and cites the incident account | Register |

- All 36 entries stay `PROPOSED_PENDING_OWNER`: the owner has not decided D-0305-6 (a) or (b).
- Rows EXP-0305-0001 to -0014 and the header are byte-identical. The file keeps its CRLF line endings.
- The incident account itself was not edited (`cc992f5b…55ab`).

**A choice I had to make, for the owner to confirm: the class `material`.** The owner authorized the reclassification and decided the treatment, but did not name the class. I did not find a way to do the authorized work without choosing one.

- Activity 03.03 §3 defines three classes. In the register's `materiality` column they are `material` (individual security or methodology exposure) and `non_material` (aggregate analysis, structural eligibility).
- §3 gives a component-level treatment to material exposure only. It names exclusion from independent evaluation as the owner's alternative to pinning a component to training. The owner chose a component-level exclusion. `material` is the class that this treatment presupposes.
- `non_material` would understate the incident. The same session saw the text and wrote the prompt, and influence cannot be excluded.
- The 12 training rows got the same class, because the exposure is of the same kind. Their components are already in training.
- **Consequence.** Codebook §10.1 requires, as a future check, "zero overlap between groups with material methodology-development exposure and validation/test groups". With this class the check does not hold for the nine excluded groups as written. Section 8.7 lists this.

**Tests added or extended** (`tests/unit/test_histor_llm_assessment.py`)

| Test | What it shows | On the register before this round |
| --- | --- | --- |
| `_register_errors` (the check itself), extended | Reports any row whose materiality is not `material` or `non_material`. This is the extension that re-reviews 1 and 2 asked for | — |
| `test_register_check_rejects_unknown_classes_and_other_held_out_treatments` (new, synthetic rows) | `owner_decision_pending`, the misspelled `Material` and an empty class are each reported. A material row in a validation or test group is accepted only with `exclude_component_from_reference_samples`; with `component_remains_in_train` or a target-level exclusion it is reported | — |
| `test_exposure_register_agrees_with_the_frozen_assignments` (existing; assertion unchanged) | All 34 target rows agree with the frozen assignments and no row has an undefined class | **Failed** (15 rows with an undefined class) |
| `test_reference_sampling_exclusions_match_the_owner_decision` (new, data-gated) | The 10 held-out rows are `material` with the exclusion treatment. The excluded groups are exactly their 9 groups, which hold 89 validation and 114 test targets in the frozen assignments | **Failed** |
| `test_every_takeover_review_display_is_registered_with_its_treatment` (new) | 22 distinct displayed targets: 12 training, 7 validation, 3 test, each `material` with the treatment for its partition | **Failed** (15 rows) |
| `test_exposure_register_entries_are_unique_and_trial_entries_are_training` (existing; one assertion added) | Every row has a defined class | **Failed** |

I ran these four register tests against a copy of the register as it stood before this round: all four failed. On the current register all pass. Six in-memory mutations of the current register were each reported by the check: a misspelled class, a pending class, a held-out row without its exclusion, a target-level exclusion, a wrong protected group and a wrong partition.

**One rule of the check changed, on purpose. The reviewer should look at it.** Before this round the check reported every `material` row in a group with a validation or test target. It now accepts such a row when, and only when, the row records `exclude_component_from_reference_samples`. Without this, the owner's decision could not be recorded with the class `material`. The existing test `test_register_check_reports_mismatches_and_material_held_out_exposure` is unchanged and passes: its two held-out material rows carry no exclusion and are still reported with the same messages.

**Test helper changes.** `_registered` gained an optional `treatment` argument, default `none`. The loading of the frozen assignments moved into a helper, `_frozen_assignments`, that two tests share. No existing expected value was changed.

**Not built.** Reference-selection tooling does not exist, so nothing yet refuses an excluded component. The specification now makes that binding on Activity 03.08 and requires a test there.

**Files:** `reports/implementation/histor_llm_assessment_preparation.md`; `configs/labeling/histor_llm_assessment_exposure_register.csv`; `docs/research/histor_llm_assessment_preparation_specification.md` (sections 4 and 8); `tests/unit/test_histor_llm_assessment.py`.

### 8.2 REV-002 — acceptance criteria

**Change.** Section 10 of the implementation report was "Proposed acceptance criteria" with ten rows. It is now "Acceptance criteria": the ten original and the review's eight, approved by the owner on 2026-12-29, each mapped to its evidence and its open point.

**What the mapping shows.** My reading, for the reviewer to judge:

- **Criterion 17 is not met** and an implementer cannot meet it. It requires the exposure entries to be in the Activity 03.03 register or an owner-approved successor. The owner has not decided the standing of the new register (D-0305-6 (a)).
- **Criterion 11** has open points: the entries are still proposed, the completeness of the display list rests on the author's account, and the priority-route check is not done.
- **Criterion 14** has the open REV-006.
- The others have no open point that I know of.

**Files:** `reports/implementation/histor_llm_assessment_preparation.md` (sections 3, 10 and 13); `docs/research/histor_llm_assessment_preparation_specification.md` (section 8).

**Test:** none; the finding needs none.

### 8.3 REV-011 — an answer could stop the whole ingest

**The rule.** A returned answer is untrusted text. Whatever it holds, `evaluate_response` now returns either a `complete` attempt that can be stored or one `invalid` attempt. It does not raise. Errors that come from the request package or the response file still stop the run.

**Routes confirmed before the fix** (temporary probe, synthetic definitions, Python 3.14.6):

| Route | Answer | Before the fix |
| --- | --- | --- |
| (a), from the review | An integer literal of 4,301 digits as any value, nested in any value, as an extra key, or as the whole answer | `ValueError: Exceeds the limit (4300 digits)` left `evaluate_response` |
| (b), from the review | A `rationale` holding half of an escaped surrogate pair | `complete`, then `UnicodeEncodeError` when the record is written |
| (c), **new in this round** | `context_requested` holding 100,000 nested arrays | `RecursionError: Stack overflow … while getting the repr of an object`, raised in the contract check. The review listed deep nesting as a plausible risk in the parser of older interpreters. On Python 3.14.6 the parser accepts it and the contract check failed instead |

**The code change**, in `src/mcp_history_security/data/histor/llm_assessment.py` (1,215 → 1,262 lines):

```diff
 def _sha256_text(text: str) -> str:
-    # surrogatepass keeps a response that holds a lone surrogate hashable.  A
-    # raw definition cannot hold one: the accepted definition_hash rejects it.
+    # surrogatepass keeps a response that holds a lone surrogate hashable; the
+    # contract then makes that answer invalid (_encodable).  A raw definition
+    # cannot hold one: the accepted definition_hash rejects it.
     return hashlib.sha256(text.encode("utf-8", "surrogatepass")).hexdigest()
@@
+def _encodable(value: object) -> bool:
+    """True when every key and string of a parsed answer is valid Unicode.
+
+    JSON text can spell half of a surrogate pair, for example a fragment
+    quoted from an escaped hidden character.  Such text cannot be written to
+    the assessment file.  The walk uses its own stack, so the nesting depth of
+    an untrusted answer cannot exhaust the interpreter's.
+    """
+    pending = [value]
+    while pending:
+        item = pending.pop()
+        if isinstance(item, str):
+            try:
+                item.encode("utf-8")
+            except UnicodeEncodeError:
+                return False
+        elif isinstance(item, dict):
+            pending.extend(item)
+            pending.extend(item.values())
+        elif isinstance(item, list):
+            pending.extend(item)
+    return True
+
+
 def _contract_errors(request: dict, value: object, protocol: Protocol) -> list[str]:
     if not isinstance(value, dict):
         return ["response is not a JSON object"]
     errors: list[str] = []
+    if not _encodable(value):
+        errors.append("the answer holds text that is not valid Unicode")
@@
     context = value["context_requested"]
+    # Membership is tested first: the items are then known strings, and no
+    # nested value from the answer is ever converted to text or hashed.
     if (
         not isinstance(context, list)
-        or len(context) != len(set(map(str, context)))
         or any(item not in CONTEXT_CLASSES for item in context)
+        or len(context) != len(set(context))
     ):
@@
-    """Classify one execution attempt as complete, failed, invalid or truncated."""
+    """Classify one execution attempt as complete, failed, invalid or truncated.
+
+    A returned answer is untrusted text.  Whatever it holds, it becomes either
+    a complete attempt that can be stored or one invalid attempt; it never
+    raises (specification section 3.4).  Errors that the request package or
+    the caller causes still raise.
+    """
@@
     except _DuplicateKeyError as error:
         attempt["assessment_status"] = "invalid"
         attempt["errors"] = [str(error)]
         return attempt
-    errors = _contract_errors(request, value, protocol)
+    except (ValueError, RecursionError) as error:
+        # Not a syntax error: for example an integer literal longer than
+        # Python converts, or nesting deeper than the parser accepts.  The
+        # message is fixed text so that it does not vary between versions.
+        attempt["assessment_status"] = "invalid"
+        attempt["errors"] = [
+            f"not a single JSON object: {type(error).__name__} while parsing"
+        ]
+        return attempt
+    try:
+        errors = _contract_errors(request, value, protocol)
+    except RecursionError:
+        errors = ["the answer is nested too deeply to check"]
```

The diff also moves one blank line (formatter). Nothing else in the module changed.

**How the four parts make the rule**

| Part | What it covers |
| --- | --- |
| Any `ValueError` or `RecursionError` from the parser is `invalid` | Route (a) and the review's plausible risk. The existing handlers for a syntax error and a duplicate key come first and keep their messages |
| The Unicode check walks the whole parsed answer: every key and every text value, at any depth | Route (b), wherever the text is, not only in `rationale` |
| The `context_requested` check no longer converts answer values to text | Route (c), at its source |
| A `RecursionError` from the contract check is `invalid` | Any nesting route this round did not find |

**What still raises, by design.** `ValueError` from the contract check is not caught, because it can only come from the request package: a message that was not built from the protocol prompt, or one whose data block does not parse. A new test pins this.

**Behavior that changed for an answer.** Only answers that raised or could not be stored before now get a different result. An answer that was already `invalid` and holds a lone surrogate carries one more error message. The reordered `context_requested` check gives the same single message for the same answers.

**Tests added** (15 collected cases)

| Test | Cases | What it shows | Before the fix |
| --- | ---: | --- | --- |
| `test_malformed_value_anywhere_in_an_answer_is_one_invalid_attempt` | 6 | Six kinds of value: an oversized integer, the same nested, a lone surrogate, the same nested as key and value, 100,000 nested arrays, 100,000 nested objects. Each is placed at every one of the 10 contract keys, as an extra key, as the whole answer and after the answer: 13 positions. Each attempt is `invalid`, gives a `retry_pending` record with no label, and the record converts to an Arrow table | **4 failed** (both integers, lone surrogate, deep arrays); 2 passed |
| `test_text_that_is_not_valid_unicode_is_invalid_wherever_it_occurs` | 1 | A lone surrogate as the value of each contract key and of an extra key, in a key name, nested two lists deep, and unescaped in the response text: 14 answers. Each is `invalid` with the Unicode message and gives a storable record | **Failed** |
| `test_complete_surrogate_pair_in_a_rationale_is_complete_and_storable` | 1 | The complete escaped pair for U+E0041 stays `complete` and is stored. The fix does not reject valid text | Passed (guard) |
| `test_parser_errors_other_than_a_syntax_error_are_invalid` | 2 | A `RecursionError` or a plain `ValueError` from the parser is `invalid` with a fixed message. The parser is replaced, so every interpreter version tests it | **2 failed** |
| `test_answer_nested_too_deeply_to_check_is_invalid` | 1 | A `RecursionError` from the contract check is `invalid` | **Failed** |
| `test_defect_in_the_request_package_still_stops_the_run` | 1 | A request whose message does not parse still raises. The rule is not a catch-all | Passed (guard) |
| `test_ingest_completes_when_one_answer_is_malformed` | 3 | Routes (a), (b) and (c) through `run_assessment_ingest`: the run completes; that record is `invalid` with `retry_pending`, no assessor label and no rationale; the other natural record is `complete`; every request has a record | **3 failed**: `ValueError`, `UnicodeEncodeError`, `RecursionError` |

These are the regression tests the review required for (a) and (b), at both levels, and the same for (c).

I ran the new tests against the unchanged module first: **11 failed, 93 passed**. After the fix: 104 passed. With the three register tests of section 8.1: 107.

**Older interpreter.** `pyproject.toml` allows Python 3.11 and later. I ran the module's tests in an isolated Python 3.12.15 environment: 104 passed after the fix, and 107 passed on the final files. There the deep-nesting answers fail in the parser (`not a single JSON object: RecursionError while parsing`), which is the route the review expected.

**Specification.** Section 3.4 now states the rule for the whole answer and its three named cases.

**No protocol version change.** The prompt, fixtures and configuration are byte-identical. A run is identified by `code_sha256` in its manifest, as before.

**Re-run on r1.** Section 8.5, checks 8 and 9: both stages under the corrected code give the r1 data file hashes.

**Files:** `src/mcp_history_security/data/histor/llm_assessment.py`; `tests/unit/test_histor_llm_assessment.py`; `docs/research/histor_llm_assessment_preparation_specification.md` (section 3.4).

### 8.4 Tracker row

**Change.** The Activity 03.05 row of `docs/research/research_progress.md`:

- The evidence cell gives the result of re-review 2 with the closed and open findings by ID, replacing the sentence that re-review 2 said was superseded. It adds REV-011, the owner's two decisions and what the third round did. It says that the third round is not yet re-reviewed.
- The next-action cell lists the fresh re-review and the open owner items.
- The status value stays `VERIFICATION_INCOMPLETE`.

No other row was touched. The Activity 03.04 row keeps its abbreviated hash (REV-008).

**Files:** `docs/research/research_progress.md`. **Test:** none.

### 8.5 Verification (third round)

Environment: macOS (Darwin 27.2.0, arm64), Python 3.14.6, PyArrow 26.0.1, PyYAML 6.0.4, `uv run --locked`. Every command was run by this session on 2026-12-29.

| # | Check | Actual result |
| --- | --- | --- |
| 1 | Baseline before any change: `uv run pytest -q` | 299 passed, 6 skipped |
| 2 | New REV-011 tests against the unchanged module: `uv run pytest tests/unit/test_histor_llm_assessment.py -q` | 11 failed, 93 passed |
| 3 | After the REV-011 fix, same command | 104 passed |
| 4 | After all changes: `uv run pytest tests/unit/test_histor_llm_assessment.py -q` | 107 passed (89 before this round; 18 new). The data-gated register tests ran |
| 5 | After all changes: `uv run pytest -q` | **317 passed, 6 skipped.** The 6 skips are golden-gated (`HISTOR_GOLDEN=1` not set); they are not passes |
| 6 | `HISTOR_GOLDEN=1 uv run pytest -q`, after the code and test changes | 322 passed, 1 skipped (`HISTOR_AUDIT_OUT` not set) |
| 7 | `uv run ruff check .` and `uv run ruff format --check .` | `ruff check`: all checks passed. `ruff format --check`: 1 file would be reformatted, 156 already formatted. The one file is `reports/implementation/histor_labeling_methodology_codebook_corrections.md`: committed, not touched here, the same result as in every earlier round |
| 8 | `prepare-trial` (specification §7, with `--profile-training-requests`) into the new directory `corrections3-requests-r1-20261229` | 18 requests, 12 natural, 6 fixtures, 0 outside train, 12 protected groups, 0 oversize. **6 of 6** data files have the hashes in the r1 manifest |
| 9 | `ingest` of `trial-execution-r1-20261229/responses.jsonl` against the package from check 8, into the new directory `corrections3-assessments-r1-20261229` | 18 complete, 0 not run, 0 retry pending. **4 of 4** data files have the hashes in the r1 manifest, including `assessments.parquet` `1f7c379a…cc22` |
| 10 | No label created (Parquet of check 9 read directly) | 18 rows; `semantic_label` and `weak_legitimate_label` are null-typed with 18 nulls each; `label_status` is `unlabeled` and `human_verified` false for all 18; partitions are `train` or none (fixtures) |
| 11 | Code hash in the two new manifests | `llm_assessment.py` `267aa138…006e`, equal to the current file |
| 12 | All 18 output directories that have a manifest | Each matches its own manifest and r1 (6 of 6 or 4 of 4). The 16 earlier ones were not overwritten |
| 13 | Accepted inputs before and after the runs | `labeling_evidence.parquet` `b753c7cd…fb291b`; frozen assignments `16772f55…d547f9`; r1 responses `2ada50b2…d47c`. All unchanged |
| 14 | Incident account check (section 8.1) | As in the table there |
| 15 | Register tests against the register before this round; six mutations of the current register | 4 of 4 failed on the old register; 6 of 6 mutations reported |
| 16 | Module tests on Python 3.12.15 (`uv run --isolated --python 3.12 --locked pytest tests/unit/test_histor_llm_assessment.py -q`), on the final files | 107 passed. The project environment was not changed |
| 17 | `git status` | 14 paths: one tracked file modified (`docs/research/research_progress.md`) and 13 untracked. The thirteenth is the incident account, which existed before this round. The codebook, case catalog, roadmap, `configs/data/`, ADR 008 and the accepted records have no change |

**Not run.** The module's tests on Python 3.11 and 3.13. The full suite on any interpreter other than 3.14.6.

### 8.6 Change set for re-review (third round)

Uncommitted, on `e8e5b25`, so git holds no earlier version. The module diff is given in full in section 8.3.

| File | Changed in this round | SHA-256 before | SHA-256 now |
| --- | --- | --- | --- |
| `src/mcp_history_security/data/histor/llm_assessment.py` | REV-011 (1,215 → 1,262 lines) | `3a9f09df13c4d8a4c73540257cce90adda078a8498349808d6908dc8d93c59f3` | `267aa138eeceb4ba5d0a12cc772e3bdf99bd028d99887ae1bd2ea87c778a006e` |
| `tests/unit/test_histor_llm_assessment.py` | REV-011 and register tests (89 → 107 test cases; 1,191 → 1,491 lines) | `7c0295cf057a043124f46b6208e4802962d4c41cd59a493ea33cffd717d237e8` | `146d5ac2b77b97c610f40a7d781a0019f40b701b3df7e0004f2d034ceb9d5808` |
| `configs/labeling/histor_llm_assessment_exposure_register.csv` | 15 rows reclassified, 7 rows added (29 → 36 entries) | `cc440a0bfd1fa3d11f351684e141108ca656adfb17120e142942787e3033fcad` | `3eafc552f0491c73e8c35d38b6d6df5be7f12f28e0c36db9bd7bc459966875d7` |
| `docs/research/histor_llm_assessment_preparation_specification.md` | Status line; sections 3.4, 4 and 8 | `b5aeb2b525d9e142091bd35a00b1ae57e59059ced9c9d1a52937d3128f871901` | `58fb86efedaae088062b5f7e2ea6489240d19c088c2ba0c37cc4119bd2d62a02` |
| `reports/implementation/histor_llm_assessment_preparation.md` | Status line and header note; notes in sections 2 and 3; sections 8 and 10 replaced; sections 12 and 13 new | `85850c25758bf2df9f4429d65a24bb7d159ac0a63ff6f506b509c03e420cf879` | `d937db9d64c1a7b35dbca24fe2145ee9e0016f53d0f91fa9a005e90d0d2ae59a` |
| `docs/research/research_progress.md` | Activity 03.05 row | `217a607b2b25fc2f29ef91cbf1095d98bee90e324e30622666273f5b8fbb6510` | `b6c0dae5e533d3ef02682d799c87107a4444fda333b08439315c20ce6ff7cbf8` |
| `reports/implementation/histor_llm_assessment_preparation_corrections.md` | This section; two additions in the header | `ef59775b182939c2eec3d26c6e88f96b50e7263347749dcdbb66b49ee0357c91` | — |

Not changed in this round:

| File | SHA-256 |
| --- | --- |
| `pipelines/histor_llm_assessment.py` | `568f28264eae918b0ce44923830d69d62b1a37af9407b2206f6b1d241ae791be` |
| `configs/labeling/histor_llm_assessment.yaml` | `3d62603673583700125b1673757ee8460cddf4a3628a847ac90476e39547efbb` |
| `configs/labeling/histor_llm_assessment_prompt_v0_1.md` | `48cb56bfb384f7a4130701a1b76ad5a3ea1c4e458abfc39199c48f6f6c5f1b61` |
| `configs/labeling/histor_llm_assessment_protocol_fixtures.json` | `49f016821be76a1a59980847ef874da5aa27f03c15715639d528344379451e60` |
| `docs/decisions/008_single_assessor_llm_assessment.md` | `16bd10e0c3343d238c17fd2e1787068977a985e0e12204c1ffe6e7c70817d8a5` |
| `reports/implementation/histor_llm_assessment_incident_account.md` | `cc992f5bbb7a416c92533c72cb5be978e975006469aa369dd290ad1a052b55ab` |
| `reports/reviews/histor_llm_assessment_preparation.md` | `9dffc7eb507ed6fbd475924fca0e32a569039b8551e53c7bfbc32c3b7483bdc2` |

New output directories (git-ignored, under `data/interim/histor/llm_assessment/`): `corrections3-requests-r1-20261229` and `corrections3-assessments-r1-20261229`.

**Temporary files, outside tracked source.** They are in a scratch directory that can be cleared; none holds record text.

- `/private/tmp/claude-501/s/958212932855/scratchpad/fix3_0305/before/`: copies of the six changed files and of this report as they stood before this round. Their hashes are the "before" values above.
- `/private/tmp/claude-501/s/958212932855/scratchpad/fix3_0305/diff/`: one unified diff per changed file.
- `/private/tmp/claude-501/s/958212932855/scratchpad/fix3_0305/verify_incident.py` and `/private/tmp/claude-501/s/958212932855/scratchpad/fix3_0305/verify_incident_output.txt`: the incident account check and its output (identities and counts only).
- `/private/tmp/claude-501/s/958212932855/scratchpad/fix3_0305/edit_register.py`: the script that edited the register.
- `/private/tmp/claude-501/s/958212932855/scratchpad/fix3_0305/register_before.py`, `/private/tmp/claude-501/s/958212932855/scratchpad/fix3_0305/probe_before.py` and `/private/tmp/claude-501/s/958212932855/scratchpad/fix3_0305/probe_after.py`: the register and contract probes.

### 8.7 Open for the owner

None of these was decided here. Items 1 to 7 come from this round; item 8 is unchanged.

| # | Item | Why it is open |
| --- | --- | --- |
| 1 | **Confirm or replace the class `material`** of rows EXP-0305-0015 to -0036 | The owner authorized the reclassification without naming the class. I derived it from decision D-0305-6 (c) (section 8.1) |
| 2 | **D-0305-6 (a):** standing of the exposure register | Approved criterion 17 is not met until this is decided |
| 3 | **D-0305-6 (b):** approval of the 36 entries | All are `PROPOSED_PENDING_OWNER` |
| 4 | **Priority-route check** of the 203 excluded targets (codebook §6.2, §8.3) | Both reviews ask for it. It needs routing evidence of validation and test records. This round was limited to partition assignments for held-out records, and the check is not in the authorization. Codebook §8.3 selects priority records with certainty, so an excluded target with a priority route needs a further decision |
| 5 | **Codebook §10.1 zero-overlap check** | With the class `material` it does not hold for the nine excluded groups as written. Codebook v0.4 should say whether excluded components count |
| 6 | **Scanner-summary displays** of two training targets (incident account, section 6, item 3) | The account leaves their registration to the owner. Their identification is likely, not certain |
| 7 | **Examples in the accepted Step 08 documents** that the takeover review read | The account's author did not check whether the Activity 03.03 register covers them |
| 8 | D-0305-1 to D-0305-5; the scheduling of REV-006; authorization to correct REV-008 | Unchanged from the review, section 10.7 |

### 8.8 Limitations and residual risks (third round)

- **The incident record rests partly on its author.** The check in section 8.1 shows what the stored scripts select. It cannot show what was run, that the list of displays is complete, or that nothing was taken from the text.
- **Exclusion is recorded, not enforced.** No tooling selects reference samples yet.
- **The check for material exposure in held-out groups now has one exception** (section 8.1). A row gets it by recording the exclusion treatment. Nothing checks that the owner decided that row's treatment; the register is a reviewed file.
- **Error text can differ between interpreter versions for a deeply nested answer.** Python 3.12 rejects it in the parser, Python 3.14 in the contract check. The status is `invalid` in both. `validation_errors` in `assessments.parquet` is therefore not byte-stable across interpreter versions for such an answer.
- **The rule covers the error classes an answer is known to cause.** It does not catch every exception: a defect in the code or in the request package still stops the run.
- **The duplicate-key check is still quadratic** in the number of keys. Both re-reviews noted it and asked for no action.
- **Stricter contract, same protocol version**, as in sections 6 and 7.6.
- **Data read.** The real-data runs built requests for training targets only. For validation and test records I read identifiers, protected groups and partition names. The incident check also processed the recorded diffs of all 10,418 targets in memory, to rebuild a hash and to replay the selections; it printed identities and counts only, and its phrase counts used training targets only. I displayed no record text of any partition.
- No label of any kind was created. Codebook v0.3, the frozen split, the 03.04 evidence dataset and the raw data are unchanged. No commit, push or deletion was made.

## 9. Fourth round — recording the owner's decisions of 2026-12-30 (no code change)

**Scope.** Only what the owner authorized on 2026-12-30. The owner's message is quoted in full in the [implementation report, section 14](histor_llm_assessment_preparation.md#14-owner-decisions-of-2026-12-30). It reached this session inside its work brief, not from the owner directly. The authorized work is recording only, with no code change:

1. record decision 1, D-0305-6 (a), and decision 2, D-0305-6 (b), in the register, the specification, the implementation report and the tracker;
2. bring the tracker row up to date with re-review 3 and REV-012;
3. record the priority-route count as a required first step of Activity 03.08, before any reference sample is selected, together with the other two REV-001 conditions.

**Implementer:** a new correction session with a fresh context. It wrote neither the original change set, any earlier correction round, the incident account nor any review. It must not review this diff.

**Base:** `e8e5b25` (`main`) plus the uncommitted Activity 03.05 change set as re-review 3 saw it. I confirmed these hashes before editing: `llm_assessment.py` `267aa138…006e`, test file `146d5ac2…5808`, pipeline `568f2826…791be`, register `3eafc552…75d7`, specification `58fb86ef…2a02`, implementation report `d937db9d…e59a`, tracker `b6c0dae5…cbf8`, this report `d275f460…fe15`. Each equals the value that re-review 3 recorded in its section 11.1. Nothing was committed.

**Result**

| Finding | Severity | State after this round | Needs |
| --- | --- | --- | --- |
| REV-012 | P2 | **Recorded.** The owner decided D-0305-6 (a) and (b). The decisions are in the register, the specification, the implementation report and the tracker | Re-review of this diff. The verdict on criterion 17 is the reviewer's |
| REV-001 conditions | — (closed finding) | **Recorded** as required first steps of Activity 03.08, by the owner's decision 4 | Re-review. The count itself is Activity 03.08 work |
| Tracker row | — | **Updated** with re-review 3, REV-012 and the decisions | Re-review |
| REV-006, REV-008 | P3 | **Not changed.** Outside the authorization | Owner (section 9.6) |

No other finding is open. I fixed no code, because no open finding needs a code change and the owner allowed none.

### 9.1 REV-012 — the register's standing and its 36 entries

**The finding.** Approved criterion 17 was not met: the register had no owner-approved standing and its 36 entries were proposals. The review's correction has three parts. Two are the owner's decisions. The third is this recording (review, section 11.3).

**Change**

| Change | Where |
| --- | --- |
| `approval_status` of all 36 rows: `PROPOSED_PENDING_OWNER` to `APPROVED_BY_OWNER_20261230` | Register |
| One sentence at the end of `remaining_uncertainty` in rows EXP-0305-0015 to -0036: "the owner confirms it with D-0305-6 (b)." to "the owner approved it with D-0305-6 (b) on 2026-12-30." | Register |
| Standing: version 1.0 of a named supplement to the Activity 03.03 exposure register; the Activity 03.03 register frozen and unchanged; the two files together are the project's exposure register; approved as meeting criterion 17. Version 1.0 pinned by SHA-256 | Specification, section 4 |
| Decision row D-0305-6: (a) and (b) decided; the "decisions recorded" paragraph | Specification, section 8 |
| Status line | Specification |
| Status line and header note; section 8 (approval and standing); section 10 (rows 8, 10, 11 and 17); a marked note in section 13; new section 14 with the owner's message, the decisions, what they do not say and the current open list | Implementation report |
| Activity 03.05 row | Tracker (section 9.3) |

- **Value of `approval_status`.** The owner gave no value. I used the form of the Activity 03.03 register, whose 61 rows carry `APPROVED_BY_OWNER_20261209`: the same words with the date of this decision.
- **Why the sentence in `remaining_uncertainty` changed.** In 22 rows it said that the owner confirms the class with D-0305-6 (b). The owner has now done that, and decision 2 names exactly these rows. Left as it was, the register would say that a decision is awaited that has been made.
- **What did not change in the register.** The header, the 14 other columns of every row, the row order and the CRLF line endings. I compared the file before and after cell by cell (section 9.4, check 8).
- **The Activity 03.03 register was not touched.** `configs/data/histor_partitioning_exposure_register.csv` is `fe18013a…c929` before and after, the value re-review 3 recorded.

**Files:** `configs/labeling/histor_llm_assessment_exposure_register.csv`; `docs/research/histor_llm_assessment_preparation_specification.md` (status line, sections 4 and 8); `reports/implementation/histor_llm_assessment_preparation.md` (header, sections 8, 10, 13 and 14); `docs/research/research_progress.md`.

**Test added:** none. The review requires none for an owner decision: "If the class of a row changes, the register tests must be updated in the same change". No class, treatment, partition, protected group or target changed. The owner allowed no code change, and a test file is code.

**Actual results.** The six register tests pass on the register as approved (section 9.4, check 3). The test file is byte-identical to the one re-review 3 read. One existing assertion touches the changed column: every row has a non-empty `approval_status`. It holds.

**Not tested, stated as a limit.** No test pins the value of `approval_status` or the SHA-256 of version 1.0. A later edit of either would not fail a test. Adding such a test needs a round that allows a code change.

### 9.2 Decision 4 — the priority-route count and the other two REV-001 conditions

**Change.** Specification section 4 had an item "Not yet done" for the priority-route count. It is replaced by an item that records the owner's decision: the count is not made now and is a required first step of Activity 03.08, before any reference sample is selected. The item lists the other two conditions with it, each as re-review 3 worded it (review, section 11.2). The implementation report, section 14.2, holds the same three conditions as a table. The tracker carries them in the row that holds Activity 03.08 (section 9.3).

**My reading of the decision.** The owner's sentence is: "Record it as a required first step of Activity 03.08, before any reference sample is selected, together with the other two REV-001 conditions." I recorded all three as conditions that Activity 03.08 meets before any reference sample is selected. I kept two parts of the other conditions that reach beyond Activity 03.08, because re-review 3 worded them so: selection in Activity 03.06 also reads both register files, and the codebook wording belongs to codebook v0.4. The implementation report, section 14.2, states this reading so that the owner can correct it.

**Not done, on purpose.** I did not make the count. I read no routing evidence of any validation or test record.

**Files:** `docs/research/histor_llm_assessment_preparation_specification.md` (section 4); `reports/implementation/histor_llm_assessment_preparation.md` (sections 8, 10 and 14.2); `docs/research/research_progress.md`. **Test:** none; nothing executable changed.

### 9.3 Tracker

**Change.** In `docs/research/research_progress.md`:

- **Activity 03.05 row, evidence cell.** The result of re-review 2 is replaced by the result of re-review 3, by finding ID: REV-001, REV-002 and REV-011 closed; REV-012 open and blocking; REV-006 and REV-008 open and not blocking. The owner's decisions of 2026-12-30 and this round are added. The cell says that this round is not yet re-reviewed and that REV-012 is therefore still open. The words "now 36 proposed entries" became "brought to 36 entries", because the entries are no longer proposals.
- **Activity 03.05 row, next-action cell.** The decided items are removed. The fresh re-review, the remaining owner items and owner acceptance remain.
- **Activities 03.06–03.09 row, next-action cell.** One sentence is added: the required first step of Activity 03.08 and the other two conditions, with a link to specification section 4.
- The status values stay `VERIFICATION_INCOMPLETE` and `NOT_STARTED`.

**A choice the reviewer should look at.** The owner's decision 3 speaks of "the tracker row", which is the Activity 03.05 row. I also added the sentence to the Activities 03.06–03.09 row. Decision 4 asks that the count be recorded as a required first step of Activity 03.08, and that row is where the next action of Activity 03.08 is kept. Recorded only in the Activity 03.05 row, the step would leave the tracker when that row is closed. If the owner wants the tracker change limited to one row, the added sentence can be removed without any other change.

No other row was touched. The Activity 03.04 row keeps its abbreviated hash (REV-008).

**Files:** `docs/research/research_progress.md`. **Test:** none.

### 9.4 Verification (fourth round)

Environment: macOS (Darwin 27.2.0, arm64), Python 3.14.6, `uv run --locked`. Every command was run by this session on 2026-12-30.

| # | Check | Actual result |
| --- | --- | --- |
| 1 | Baseline before any change: `uv run --locked pytest -q` | 317 passed, 6 skipped |
| 2 | After the register change: `uv run --locked pytest -q` | **317 passed, 6 skipped.** The 6 skips are golden-gated (`HISTOR_GOLDEN=1` not set); they are not passes |
| 3 | `uv run --locked pytest tests/unit/test_histor_llm_assessment.py -q` | 107 passed. The six register tests ran and passed, including the two data-gated ones that read the frozen assignments |
| 4 | `HISTOR_GOLDEN=1 uv run --locked pytest -q` | 322 passed, 1 skipped (`HISTOR_AUDIT_OUT` not set) |
| 5 | `uv run --locked ruff check .` | All checks passed |
| 6 | `uv run --locked ruff format --check .` | 1 file would be reformatted, 156 already formatted. The one file is `reports/implementation/histor_labeling_methodology_codebook_corrections.md`: committed, not touched here, the same result as in every earlier round |
| 7 | Code and test files against the hashes in my brief | `llm_assessment.py` `267aa138…006e`, test file `146d5ac2…5808`, pipeline `568f2826…791be`: all three unchanged |
| 8 | Register before and after, cell by cell (temporary script) | 36 rows before and after; same header; 37 CRLF line ends and no bare LF in both. Changed cells: `approval_status` in 36 rows and `remaining_uncertainty` in 22 rows (EXP-0305-0015 to -0036). No other cell changed. Identifiers unique and sequential |
| 9 | Accepted artifacts | Activity 03.03 register `fe18013a…c929`; frozen assignments `16772f55…d547f9`; `labeling_evidence.parquet` `b753c7cd…fb291b`; r1 responses `2ada50b2…d47c`. All unchanged. Codebook, case catalog, roadmap, naming conventions, `configs/data/`, the two acceptance records, the Activity 03.03 specification, `pyproject.toml` and `uv.lock` have no diff against `HEAD` |
| 10 | Output directories | None created. `data/interim/histor/llm_assessment/` holds 22 entries, and no file under `data/` is newer than the start of this round |
| 11 | `git status` | 14 paths, as at re-review 3: one tracked file modified (`docs/research/research_progress.md`) and 13 untracked |

**Not run.** The two pipeline stages on real data. No code changed, the pipeline does not read the register, and a run would only add output directories. The module's tests on an interpreter other than Python 3.14.6.

### 9.5 Change set for re-review (fourth round)

Uncommitted, on `e8e5b25`, so git holds no earlier version of the untracked files.

| File | Changed in this round | SHA-256 before | SHA-256 now |
| --- | --- | --- | --- |
| `configs/labeling/histor_llm_assessment_exposure_register.csv` | Two columns (36 lines changed; still 36 entries) | `3eafc552f0491c73e8c35d38b6d6df5be7f12f28e0c36db9bd7bc459966875d7` | `e4401ec9bc5347b9be34e99f7755e951077d4ae12f48d17d311360e399177f05` |
| `docs/research/histor_llm_assessment_preparation_specification.md` | Status line; sections 4 and 8 (237 → 243 lines) | `58fb86efedaae088062b5f7e2ea6489240d19c088c2ba0c37cc4119bd2d62a02` | `444122aa460758cdd2d64a07851fc05bf676b20d14e7b855a00b957b4190a930` |
| `reports/implementation/histor_llm_assessment_preparation.md` | Status line and header note; sections 8, 10 and 13; section 14 new (400 → 476 lines) | `d937db9d64c1a7b35dbca24fe2145ee9e0016f53d0f91fa9a005e90d0d2ae59a` | `8d095f60fa8111daa77e1120a44cedafcb4a6abc1a5ac7cd05f9073ae6a94c19` |
| `docs/research/research_progress.md` | Two rows (Activity 03.05; Activities 03.06–03.09) | `b6c0dae5e533d3ef02682d799c87107a4444fda333b08439315c20ce6ff7cbf8` | `22b25fada75bccbed88d03c1fae7d225585b777c284d6e3c8d3424ae3023ae70` |
| `reports/implementation/histor_llm_assessment_preparation_corrections.md` | This section; three additions in the header | `d275f4604fa80bcd33227833359543bcf59fe1bb7afbc23072585cf7b94cfe15` | — |

Not changed in this round:

| File | SHA-256 |
| --- | --- |
| `src/mcp_history_security/data/histor/llm_assessment.py` | `267aa138eeceb4ba5d0a12cc772e3bdf99bd028d99887ae1bd2ea87c778a006e` |
| `tests/unit/test_histor_llm_assessment.py` | `146d5ac2b77b97c610f40a7d781a0019f40b701b3df7e0004f2d034ceb9d5808` |
| `pipelines/histor_llm_assessment.py` | `568f28264eae918b0ce44923830d69d62b1a37af9407b2206f6b1d241ae791be` |
| `configs/labeling/histor_llm_assessment.yaml` | `3d62603673583700125b1673757ee8460cddf4a3628a847ac90476e39547efbb` |
| `configs/labeling/histor_llm_assessment_prompt_v0_1.md` | `48cb56bfb384f7a4130701a1b76ad5a3ea1c4e458abfc39199c48f6f6c5f1b61` |
| `configs/labeling/histor_llm_assessment_protocol_fixtures.json` | `49f016821be76a1a59980847ef874da5aa27f03c15715639d528344379451e60` |
| `docs/decisions/008_single_assessor_llm_assessment.md` | `16bd10e0c3343d238c17fd2e1787068977a985e0e12204c1ffe6e7c70817d8a5` |
| `reports/implementation/histor_llm_assessment_incident_account.md` | `cc992f5bbb7a416c92533c72cb5be978e975006469aa369dd290ad1a052b55ab` |
| `reports/reviews/histor_llm_assessment_preparation.md` | `1577d2fe3df34977a3d215009c9efc3ec2262a845d94ad2879ddd056e4bae9ac` |
| `configs/data/histor_partitioning_exposure_register.csv` (Activity 03.03 register) | `fe18013a6363609bf36e91c344b3b8d228ac944d4fdd7dcd34aae2351be4c929` |

**Temporary files, outside tracked source.** They are in a scratch directory that can be cleared; none holds record text.

- `/private/tmp/claude-501/s/958212932855/scratchpad/fix4_0305/before/`: copies of the four changed files and of this report as they stood before this round. Their hashes are the "before" values above.
- `/private/tmp/claude-501/s/958212932855/scratchpad/fix4_0305/diff/`: one unified diff per changed file.
- `/private/tmp/claude-501/s/958212932855/scratchpad/fix4_0305/edit_register.py`, `/private/tmp/claude-501/s/958212932855/scratchpad/fix4_0305/edit_spec.py`, `/private/tmp/claude-501/s/958212932855/scratchpad/fix4_0305/edit_report.py`, `/private/tmp/claude-501/s/958212932855/scratchpad/fix4_0305/edit_tracker.py` and `/private/tmp/claude-501/s/958212932855/scratchpad/fix4_0305/edit_corrections.py`: the scripts that made the edits. Each replaces named passages and fails if a passage is not found exactly once.
- `/private/tmp/claude-501/s/958212932855/scratchpad/fix4_0305/check_register.py`: the cell-by-cell comparison of check 8.

### 9.6 Open for the owner

None of these was decided here.

| # | Item | Why it is open |
| --- | --- | --- |
| 1 | **Name of the supplement** | The owner calls the file "a named supplement" and identifies it by its path. The message gives no other name. I invented none |
| 2 | **Codebook §10.1** | The owner approved the supplement as meeting criterion 17. The message does not name codebook §10.1, whose wording is "approved versioned successor". Re-review 3 asked the owner to say that the standing satisfies both |
| 3 | **Reading of decision 4** (section 9.2) | The sentence can be read as moving all three conditions to the start of Activity 03.08, or only the count. I recorded all three and kept the parts that concern Activity 03.06 and codebook v0.4 |
| 4 | **The added sentence in the Activities 03.06–03.09 tracker row** (section 9.3) | Decision 3 names one tracker row; decision 4 asks for a record under Activity 03.08 |
| 5 | **Scanner-summary displays** of two training targets (incident account, section 6, item 3) | Unchanged from section 8.7, item 6 |
| 6 | **Examples in the accepted Step 08 documents** that the takeover review read | Unchanged from section 8.7, item 7 |
| 7 | D-0305-1 to D-0305-5; the scheduling of REV-006; authorization to correct REV-008 | Unchanged from the review, section 11.8 |
| 8 | **Authorization to commit** | The owner's message: "Do not commit or push until I say yes." |
| 9 | **Owner acceptance of Activity 03.05**, and confirmation of the two owner messages in the acceptance record | Both messages reached the correction sessions inside their briefs |

Items 1 to 4 of section 8.7 were decided by the owner on 2026-12-30. Item 5 of section 8.7, the codebook §10.1 zero-overlap check, is now condition 3 of the record for Activity 03.08.

### 9.7 Limitations and residual risks (fourth round)

- **The decisions rest on a quoted message.** I recorded what the brief quotes. I cannot verify the message beyond that.
- **The approval is recorded, not enforced.** No test pins `approval_status` or the hash of version 1.0 (section 9.1).
- **"The two files together" is stated, not built.** No tooling reads both register files yet. The two files have different column sets, and nothing defines a combined view.
- **The three conditions are recorded in documents only.** Nothing stops a later activity from selecting a reference sample without meeting them, until Activity 03.08 builds and tests the refusal.
- **Earlier text is kept as written.** Sections 1 to 8 of this report, section 13 of the implementation report and the review still describe the entries as proposed, because that was true when they were written. The implementation report marks section 13 with a note. Section 14 of that report and this section hold the current state.
- **Data read.** I read the Activity 03.05 register, which holds identifiers, classes and project-written sentences, and from the Activity 03.03 register the column names and the value counts of `materiality` and `approval_status`. For validation and test records I read identifiers, protected groups and partition names only, through the existing data-gated tests. I displayed no record text of any partition and read no routing evidence of a held-out record.
- No label of any kind was created. No output directory was created. Codebook v0.3, the frozen split, the Activity 03.03 register, the 03.04 evidence dataset and the raw data are unchanged. No commit, push or deletion was made.
