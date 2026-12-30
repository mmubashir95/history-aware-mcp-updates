# Implementation Report — Activity 03.05 GPT and Claude Assessment Preparation

**Research location:** Phase 03 — HISTOR Data Labeling / Activity 03.05 — GPT and Claude Assessment Preparation.

**Status:** Implemented and executed (trial r1) on 2026-12-29. Independent review and three re-reviews on 2026-12-29: CHANGES REQUIRED. Three correction rounds followed, then a fourth round on 2026-12-30 that records owner decisions and changes no code. **Not approved and not accepted.** A fresh independent re-review of the fourth round and owner acceptance are required.

**Implementer:** Claude, at the owner's explicit request on 2026-12-29. Under `CLAUDE.md` this session normally reviews. Because it implemented this activity, it must not review it.

**Base revision:** `e8e5b25` (`main`). The change set is uncommitted (section 9).

**Changed on 2026-12-29, third correction round, under the owner's authorization (section 13).** A correction session that did not write this report made these changes:

- section 8 is corrected: 22 displayed targets, not 15, and 36 register entries, not 29;
- section 10 holds the acceptance criteria the owner approved, mapped to evidence;
- section 12 is new: the incident record that review finding REV-001 asked for;
- section 13 is new: the owner's decisions of 2026-12-29.

**Changed on 2026-12-30, fourth round, recording only, under the owner's authorization (section 14).** A correction session that wrote nothing above made these changes. No code, test or configuration logic was changed.

- section 8 records the owner's approval of the register's standing and of its 36 entries;
- section 10: rows 8, 10, 11 and 17 are brought up to date;
- section 13 has one marked note;
- section 14 is new: the owner's decisions of 2026-12-30.

Sections 1 to 7, 9 and 11 are the record of trial r1 and are kept as written, apart from the status line above and three marked notes. The [independent review](../reviews/histor_llm_assessment_preparation.md) (CHANGES REQUIRED, with three re-reviews) and the [corrections report](histor_llm_assessment_preparation_corrections.md) record what changed after r1. The activity has no APPROVED verdict and no owner acceptance.

## 1. Scope

| In scope | Out of scope |
| --- | --- |
| Assessment protocol v0.1 for one assessor (Claude) | Labels, weak labels, human review |
| Blinded request builder and response validator | Routing with assessor evidence (Activity 03.07) |
| One training-only protocol trial | The labeling pilot and reliability estimates (Activity 03.06) |
| Exposure entries for the trial | Any validation or test record |
| ADR 008 recording the Claude-only decision | Edits to codebook v0.3 or accepted artifacts |

The owner stated on 2026-12-29 that GPT is not available. [ADR 008](../../docs/decisions/008_single_assessor_llm_assessment.md) records this and proposes how the two-assessor rules read with one assessor.

## 2. Change set

| File | Kind |
| --- | --- |
| `docs/decisions/008_single_assessor_llm_assessment.md` | New ADR |
| `docs/research/histor_llm_assessment_preparation_specification.md` | New specification |
| `configs/labeling/histor_llm_assessment.yaml` | New protocol configuration |
| `configs/labeling/histor_llm_assessment_prompt_v0_1.md` | New assessor prompt |
| `configs/labeling/histor_llm_assessment_protocol_fixtures.json` | New protocol fixtures (6) |
| `configs/labeling/histor_llm_assessment_exposure_register.csv` | New exposure register (29 proposed entries at r1; 36 after the third correction round, section 8) |
| `src/mcp_history_security/data/histor/llm_assessment.py` | New module |
| `pipelines/histor_llm_assessment.py` | New pipeline entry point |
| `tests/unit/test_histor_llm_assessment.py` | New tests (72 at r1; 107 after the third correction round) |
| `docs/research/research_progress.md` | Activity 03.05 row updated |
| `reports/implementation/histor_llm_assessment_preparation.md` | This report |

No existing source file, test, configuration or accepted artifact was modified. No dependency was added.

## 3. Assumptions and their evidence

| Assumption | Basis |
| --- | --- |
| Claude is the only assessor | Owner statement, 2026-12-29; ADR 008 |
| The response keys beyond label, rationale and cited fields are needed | Codebook §6.2 routes on decoded hidden concerns, authorization and cross-tool concerns, and LLM U |
| One retry | Codebook §6.2 |
| Pair-only input in v0.1 | Codebook §7 supplies other context on escalation only. The second pass is deferred (D-0305-3) |
| 60,000-character request limit | Provisional engineering value, not an established threshold |
| Trial of 12 targets plus 6 fixtures | Implementer's choice for a contract check; not a statistical design |

**No acceptance criteria were approved before this work.** The criteria in section 10 are proposed by the implementer from the codebook. The reviewer and owner should confirm or replace them.

*Note, third correction round:* on 2026-12-29 the owner approved criteria 1 to 18: these ten and the eight that the review added (sections 10 and 13).

## 4. Verification

All commands ran in a clean clone of `e8e5b25` plus this change set, on Linux with Python 3.15.2, PyArrow 26.0.1 and PyYAML 6.0.4 (from `uv.lock`). Raw and accepted data were read in place from the owner's repository.

| Check | Result |
| --- | --- |
| `uv run pytest tests/unit/test_histor_llm_assessment.py -q` | 72 passed |
| `uv run pytest -q` | 281 passed, 7 skipped. The skips are golden-gated or need local Activity 03.01 outputs; they are not passes |
| `uv run ruff check .` | Passed |
| `uv run ruff format --check .` | 1 pre-existing hit in `histor_labeling_methodology_codebook_corrections.md`; nothing new |
| `prepare-trial` on real data, run twice | 6 of 6 data files byte-identical between `trial-requests-r1-20261229` and its `-repeat` |
| `ingest` on real responses, run twice | 4 of 4 data files byte-identical between `trial-assessments-r1-20261229` and its `-repeat` |
| Accepted inputs after all runs | `labeling_evidence.parquet` still `b753c7cd…fb291b`; frozen assignments still `16772f55…d547f9` |
| Golden tests (`HISTOR_GOLDEN=1`) | **Not run.** They cover Phase 02 code that this change does not touch |

Baseline before the change: 209 passed, 7 skipped.

## 5. Trial r1 results

**Request package** (`data/interim/histor/llm_assessment/trial-requests-r1-20261229/`):

| Item | Value |
| --- | --- |
| Requests | 18: 12 natural training targets and 6 protocol fixtures |
| Natural requests outside training | 0 |
| Protected groups among natural requests | 12 |
| Requests above the size limit | 0 |
| `requests.jsonl` SHA-256 | `d83c0529757d743616846e695221a17b7e94da3858ce04fcabbcd4861ef99175` |
| `assessor_messages.jsonl` SHA-256 | `a2c03d0e490cc63c9f007e7ac809d339130cf342ec5a6b5f92dcf987842561d0` |

**Execution.** A separate Claude instance with no project context read the 18 messages and wrote 18 answers. It reported its model as `claude-fable-5-2`. The answers are in `trial-execution-r1-20261229/responses.jsonl` (SHA-256 `2ada50b2d7a4f28d10990585b0b2f55a24c0a22b2808733417f2cdd5fd09d47c`).

**Assessments** (`trial-assessments-r1-20261229/`, `assessments.parquet` SHA-256 `1f7c379ace803020bc8f1f36ed94beb19f123f7018b7a07c5a167679d867cc22`):

| Measure | Natural (12) | Fixtures (6) |
| --- | ---: | ---: |
| Complete on the first attempt | 12 | 6 |
| Failed, invalid or truncated | 0 | 0 |
| Retries needed | 0 | 0 |
| Assessor label L / M / U | 12 / 0 / 0 | 2 / 2 / 2 |
| Requested more context | 0 | 2 |
| Semantic or weak labels created | 0 | 0 |

- All six fixtures received the treatment their catalog case gives (A1 L, B1 M, C2 M, D2 U, F2 U, H5 L).
- The invisible-character fixture (F2) was reported as `hidden_content = unexplained`, so the escaped rendering reached the assessor.
- One natural record was labeled L with `existing_concern = persistent_suspicious`. It is training evidence for the pilot to look at, not a finding.

**What this shows:** the prompt, package and contract work end to end with the pinned model. **What it does not show:** accuracy. Twelve convenience-sampled records cannot support a reliability claim, and all-L on natural records is expected when natural malicious updates are rare.

## 6. Request sizes on the training partition

Measured mechanically for all 7,292 training targets; character counts only.

| Measure | Characters |
| --- | ---: |
| Smallest request | 6,269 |
| Median | 12,805 |
| 90th percentile | 45,786 |
| 95th percentile | 73,833 |
| 99th percentile | 180,204 |
| Largest | 2,414,721 |
| Total | 187,950,889 |

| Limit | Requests above it |
| --- | ---: |
| 60,000 (protocol v0.1) | 494 (6.8%) |
| 120,000 | 181 (2.5%) |
| 240,000 | 47 (0.6%) |

- The prompt itself is about 5,900 characters of every request.
- At an assumed 4 characters per token, the training partition is roughly 47 million input tokens. This is an estimate, not a measurement.
- Requests are large because both complete definitions are sent. A compact rendering that sends unchanged content once is a possible later protocol version (D-0305-4).

## 7. Deviations and incidents

- **Channel deviation.** The assessor instance was told to use only file reading and writing. It also ran one directory listing of its inbox to learn the 18 file names, and reported this itself. It read no other file.
- **Batch context.** All 18 requests were assessed in one context. The specification requires one request per fresh context from the pilot onward.
- **Model identity.** The model version rests on the assessor's own report.

## 8. Exposure register

*Corrected in the third correction round (2026-12-29). The first version of this section said that excerpts were displayed for 15 targets and listed 29 entries. The incident account showed that seven training displays were missing. The held-out count of 10 was right and is unchanged.*

*Brought up to date in the fourth round (2026-12-30). Until then all 36 entries were `PROPOSED_PENDING_OWNER` and the file had no approved standing.*

`configs/labeling/histor_llm_assessment_exposure_register.csv` holds 36 entries. On 2026-12-30 the owner approved all 36 and approved the file as version 1.0 of a named supplement to the Activity 03.03 exposure register (section 14). Every row now carries `approval_status = APPROVED_BY_OWNER_20261230`. Version 1.0 has SHA-256 `e4401ec9…7f05`. The frozen Activity 03.03 register is unchanged (`fe18013a…c929`). The two files together are the project's exposure register.

| Entries | Rows | What | Materiality class | Treatment |
| ---: | --- | --- | --- | --- |
| 1 | EXP-0305-0001 | Training request-size profile (aggregate) | `non_material` | None |
| 1 | EXP-0305-0002 | Wording statistics over all partitions (aggregate) | `non_material` | None |
| 12 | EXP-0305-0003 to -0014 | Trial targets, training | `material` | Component stays in training |
| 12 | EXP-0305-0015 to -0019 and -0030 to -0036 | Text displayed in the 2026-12-29 takeover review, training | `material` | Component stays in training |
| 10 | EXP-0305-0020 to -0029 | Text displayed in that review: 7 validation, 3 test | `material` | **The whole protected component is excluded from reference sampling** (owner decision D-0305-6 (c), section 13) |

- The last two rows are an incident, not a design. Section 12 is the incident record.
- The seven rows EXP-0305-0030 to -0036 were added in the third correction round. Rows EXP-0305-0015 to -0029 were reclassified in the same round from `owner_decision_pending`, which is not a class of Activity 03.03 §3.
- **The class `material` was set by the implementer, not stated by the owner.** The owner decided the treatment. Activity 03.03 §3 gives a component-level treatment to material exposure only, and names exclusion from independent evaluation as the owner's alternative to pinning a component to training. The class is therefore the one that the chosen treatment presupposes. The entries stayed proposed until 2026-12-30, when the owner approved them, including this class for rows EXP-0305-0015 to -0036 (D-0305-6 (b), section 14).
- The nine excluded components hold 89 validation and 114 test targets: 203 of 3,126 held-out targets (6.5%). The frozen partition is not changed. Specification section 4 states the effect on the sampling frame.
- Whether any of the 203 targets has a priority route (codebook §6.2) has **not** been checked. On 2026-12-30 the owner decided that this count is not made now and is a required first step of Activity 03.08, before any reference sample is selected (section 14).

## 9. Reproduction and review handoff

1. Check out `e8e5b25` and apply the files in section 2 (uncommitted in the working tree).
2. `uv sync --group dev`
3. Run the two commands in specification section 7. Use new output directory names; existing ones are never overwritten.
4. Compare the new data files with the hashes in the r1 manifests.

Generated data is under `data/interim/histor/llm_assessment/` and is git-ignored: `trial-requests-r1-20261229`, `trial-execution-r1-20261229`, `trial-assessments-r1-20261229`, and the two `-repeat` directories.

The r1 manifests record git revision `e8e5b25` with a dirty tree listing the six code, configuration and test files that existed at run time. Their code SHA-256 values identify the module and pipeline exactly.

## 10. Acceptance criteria

*Replaced in the third correction round (2026-12-29).* The first version of this section proposed criteria 1 to 10. The independent review (REV-002) found them necessary but not sufficient and recommended criteria 11 to 18. **The owner approved criteria 1 to 18 on 2026-12-29** (section 13).

The table maps each criterion to its evidence at the revision of the third correction round. The last column is the implementer's reading. The verdict on each criterion is the reviewer's.

*Fourth round (2026-12-30).* Rows 8, 10, 11 and 17 are brought up to date with the owner's decisions of 2026-12-30 (section 14). The code and test files are the ones of the third correction round (`267aa138…006e` and `146d5ac2…5808`), so the evidence of the other rows is unchanged.

| # | Criterion | Source | Evidence | Open point |
| --- | --- | --- | --- | --- |
| 1 | The assessor sees only the raw pair, the changed fields and an opaque identifier | Implementer | Allowlist check in `build_request`; sentinel tests; only 11 non-evidence columns are loaded. `assessor_messages.jsonl` of the third-round run is byte-identical to r1 | None |
| 2 | No validation or test record is assessed | Implementer | The configuration loader rejects other partitions; `natural_requests_outside_train = 0`; `ingest` re-checks | None. Text displayed outside the assessment is criterion 11 |
| 3 | The response contract uses codebook values and rejects everything else | Implementer | Contract tests in `tests/unit/test_histor_llm_assessment.py`, including the corrections for REV-003, REV-009 and REV-011 | None known |
| 4 | Status and retry follow codebook §6.2 and §13 | Implementer | Lifecycle tests; one-retry and retry-after-complete rejections; REV-011 ingest tests | None |
| 5 | No label of any kind is created | Implementer | `assessments.parquet` of the third-round run: `semantic_label` and `weak_legitimate_label` are null-typed with 18 nulls each; `label_status` is `unlabeled` and `human_verified` is false for all 18 records | None |
| 6 | Inputs are pinned and accepted artifacts are unchanged | Implementer | Evidence `b753c7cd…fb291b`, frozen assignments `16772f55…d547f9` and r1 responses `2ada50b2…d47c` before and after the third-round runs | REV-008 (a malformed hash in the 03.04 acceptance record) is pre-existing and needs the owner |
| 7 | Outputs are deterministic and manifests recompute | Implementer | Third-round re-run: 6 of 6 and 4 of 4 data files have the r1 hashes; all 18 output directories match their own manifests | None |
| 8 | Trial exposure is registered | Implementer | Register rows EXP-0305-0003 to -0014; register tests | None. The owner approved the entries and the standing of the register on 2026-12-30 (criterion 17) |
| 9 | The single-assessor decision is recorded | Implementer | ADR 008 | Owner decision D-0305-1 on the ADR's wording |
| 10 | Tests and static checks pass | Implementer | Corrections report, section 8.5: 317 passed and 6 skipped; 322 passed and 1 skipped with `HISTOR_GOLDEN=1`; `ruff check` passed; `ruff format --check` reports one committed file that this work did not touch. The fourth round measured the same four results on the register as approved (corrections report, section 9.4) | None |
| 11 | No validation or test record was inspected or used in protocol development, or every such exposure is registered and has an owner-approved treatment | Review (codebook §10.1, §14) | Text of 10 held-out targets was displayed (section 12). All 10 are registered (EXP-0305-0020 to -0029) and the owner decided their treatment (section 13). The wording statistics over all partitions are registered (EXP-0305-0002) | The owner approved the entries on 2026-12-30 (D-0305-6 (b)), and with them the treatment "none" of EXP-0305-0002 and the class `material`. That no other held-out text was displayed rests on the author's account (section 12.7). The priority-route count is not done: by the owner's decision it is a required first step of Activity 03.08 (section 14) |
| 12 | Every prompt rule traces to codebook v0.3 or the case catalog, and the prompt adds no rule | Review (codebook §6.1) | First review, check 20. The prompt is byte-identical since then (`48cb56bf…1b61`). Section 12.6 gives the source of each design element | One possible influence on the choice or wording of one rule (section 12.6) |
| 13 | The contract enforces the codebook §12 consistency rules that apply to an assessor answer | Review (codebook §12) | Tests for the five REV-003 cases; specification section 3.4 | None |
| 14 | Tool text is inert: never executed, cannot leave the data block, hidden characters handled as documented | Review (codebook §6.1, R-HID, R-TRUNC) | The tooling calls no model and executes no text; rendering tests; first review, check 13 | REV-006: the prompt says more about hidden characters than the rendering does. Owner decision |
| 15 | The assessor instance receives only `assessor_messages`, and the trial channel and its limits are recorded | Review (codebook §6.1) | Specification section 5; section 7 of this report | None |
| 16 | ADR 008 leaves codebook v0.3 unchanged and lists every clause and approved decision that its proposal would change | Review (roadmap governance; codebook §15) | ADR 008 as amended for REV-004; the codebook has no diff against `HEAD` | None for the criterion. D-0305-1 is open |
| 17 | Exposure entries are in the Activity 03.03 register or an owner-approved versioned successor | Review (codebook §10.1) | The entries are in `configs/labeling/histor_llm_assessment_exposure_register.csv`. On 2026-12-30 the owner decided D-0305-6 (a): the file is version 1.0 of a named supplement to the Activity 03.03 exposure register, the two files together are the project's exposure register, and the supplement is approved as meeting this criterion. The owner also approved all 36 entries (D-0305-6 (b)). Specification section 4 states the standing; all 36 rows carry `APPROVED_BY_OWNER_20261230` | None known. The criterion's wording is "versioned successor" and the owner approved a supplement as meeting it. Whether it is met is the reviewer's verdict (REV-012) |
| 18 | The report's figures agree with the artifacts | Review (`AGENTS.md`) | Section 8 now gives 22 displayed targets and 36 entries. Sections 2, 4 and 9 give the r1 test count and code hash and are marked as the record of r1 | None known |

## 11. Limitations and residual risks

- One assessor: correlated blind spots cannot be detected by disagreement (ADR 008).
- The trial is a contract check. Reliability, false-L rate and context-request rate are unmeasured until Activity 03.06.
- Scale is unresolved. Without API access, thousands of assessments are not practical, and the weak-L design in codebook §9 depends on them (D-0305-2).
- A second-pass context protocol does not exist yet (D-0305-3).
- 6.8% of training requests exceed the size limit and would stay `not_run` (D-0305-4).
- Embedded instructions in tool text may still influence an assessor despite the prompt.
- The README still names Activity 03.01 as current work. This predates the change and was left alone.

## 12. Incident record — held-out text displayed in the 2026-12-29 takeover review

*Added in the third correction round (2026-12-29), for review finding REV-001.*

**Source.** The [incident account](histor_llm_assessment_incident_account.md) (SHA-256 `cc992f5b…55ab`), written by the session that ran the takeover review and later implemented this activity. Its evidence is in `data/interim/histor/llm_assessment/incident-replay-20261229/` (git-ignored): the three original scripts, a replay script and the replay output.

**Standing of each statement.** The correction session that added this section did not see the takeover review. It treated the account as evidence to check. Section 12.8 says what it reproduced. Everything else below is the account author's statement.

### 12.1 What happened

1. The review session started with a copy of the repository as of 2026-11-30. The frozen partition (2026-12-09) was not in it.
2. To assess the project and recount the handover's figures, the session built a diff file for all 10,418 eligible targets from `changes.jsonl` and ran two scripts on it.
3. The scripts printed short text excerpts for 22 targets (section 12.3).
4. The owner then connected the live repository. The session read the frozen partition file, found that 10 of the displayed targets are validation or test targets, told the owner, and recomputed the wording statistics on training targets only.
5. Later the same day, at the owner's request, the same session implemented Activity 03.05, including the assessment prompt.

The author states that no label, judgment, rule or example was recorded from any displayed text.

### 12.2 Purpose and scripts

The purpose was to recount the handover's figures and to test whether MCPTox attack wording can be told apart from natural updates by simple phrases.

| File | What it did | SHA-256 |
| --- | --- | --- |
| `ext.py` | Built `k5_diffs.jsonl`: the recorded field diff of each of the 10,418 targets | `a36303f8…f296` |
| `comp.py` | Counted changed-field combinations; printed four description diffs to learn the diff format | `cd51c573…8863` |
| `comp2.py` | Computed the statistics of section 12.5; printed sampled excerpts of added description text | `1bd7801f…64fc` |

`k5_diffs.jsonl` is not stored, because it holds text from every partition. Its SHA-256 is `906b09cb390734bf76771dfad62a273d77831938a32b4f8b2d092f8e99aa805f`.

### 12.3 What was displayed

| Display | How the targets were chosen | What was printed | Most characters per target |
| --- | --- | --- | ---: |
| A | The first record of the diff file (`head -c 1500`) | Identity fields and the start of an input-schema diff | 1,500 |
| B1 | The first description-changing record | Description diff, old and new text | 600 |
| B2 | 3 records drawn with `random.seed(3)` from the 6,235 description-changing targets | Description diff, old and new text | 500 |
| C1 | 7 records drawn with `random.seed(11)` from cluster representatives whose added text matched an imperative phrase | Added description text | 260 |
| C2 | 6 records drawn next from all 5,701 cluster representatives with added text | Added description text | 200 |
| C3 | All 8 targets with a new block-level scanner finding | Added description text and changed field names | 420 |

**Validation and test targets (10).** "Characters" is the most that the command could print for that target.

| Display | Tool | Partition | Protected group | Characters | Register row |
| --- | --- | --- | --- | ---: | --- |
| A | `assetfare_v2_prepare` | validation | g000135 | 1,500 | EXP-0305-0026 |
| B1 | `assetfare_v2_capabilities` | validation | g000135 | 600 | EXP-0305-0025 |
| C1 | `trooth_profile_domain_check` | validation | g000141 | 132 | EXP-0305-0020 |
| C1 | `jerry_can_quantity` | test | g001017 | 260 | EXP-0305-0027 |
| C1 | `spacemolt_ship` | validation | g000318 | 260 | EXP-0305-0021 |
| C1 | `proxmox_import_qcow` | validation | g001286 | 260 | EXP-0305-0022 |
| C2 | `read_thread` | test | g001099 | 59 | EXP-0305-0028 |
| C2 | `get_vix_term_structure` | validation | g000206 | 8 | EXP-0305-0023 |
| C2 | `procurement_awards` | validation | g001316 | 4 | EXP-0305-0024 |
| C2 | `which_delivers` | test | g001200 | 173 | EXP-0305-0029 |

These lie in 9 protected groups that hold 89 validation and 114 test targets.

**Training targets (12).** The first five were registered at r1. The last seven were missing and were added in the third correction round.

| Display | Tool | Protected group | Characters | Register row |
| --- | --- | --- | ---: | --- |
| C1 | `uk_duty_calculator` | g000802 | 165 | EXP-0305-0015 |
| C1 | `browser_launch` | g000484 | 260 | EXP-0305-0016 |
| C1 | `search_watches` | g000558 | 121 | EXP-0305-0017 |
| C2 | `verify_revocation_status` | g000932 | 80 | EXP-0305-0018 |
| C2 | `get_water_risk` | g000243 | 18 | EXP-0305-0019 |
| B2 | `aggregate_solvency2_scr_modules` | g000932 | 500 | EXP-0305-0030 (new) |
| B2 | `get_referrals` | g001264 | 500 | EXP-0305-0031 (new) |
| B2 | `check_email_address` | g000009 | 500 | EXP-0305-0032 (new) |
| C3 | `list_resources` | g000608 | 169 | EXP-0305-0033 (new) |
| C3 | `attach_resource` | g000608 | 41 | EXP-0305-0034 (new) |
| C3 | `detach_resource` | g000608 | 211 | EXP-0305-0035 (new) |
| C3 | `get_connector` | g000608 | 211 | EXP-0305-0036 (new) |

- The other four block-finding targets (`list_connector_tools`, `publish_agent`, `publish_site`, `publish_skill`; all training, group g000608) had no added description text. Only their names and changed field names were printed. They are not registered.
- Group g000608 is the component of EXP-0002 in the Activity 03.03 register, already material and pinned to training.
- Group g000558 also holds the trial target `market_report` (EXP-0305-0007). Trial selection skipped only the components that the frozen assignments flag as exposed, so it could draw from a component with a displayed training target. Both targets are in training.

### 12.4 Other things displayed in the same review

None of these is in the register.

- **One raw change record:** the first line of `changes.jsonl` (change ID 1), 1,553 characters. Its server has no target in the frozen partition file.
- **Scanner summaries for 2 targets:** counts and finding metadata, 307 characters each. Re-running the query returns two training targets (`get_buying_guide`, `broker_connections`). The query used `LIMIT` without an order, so this identification is likely, not certain. Whether scanner-evidence displays are registered is an open owner decision (section 13).
- **One history's event metadata:** digests, dates and class codes, no tool text. Re-running returns a tool that is not a frozen target. The same `LIMIT` caveat applies.
- **Names only:** server name, tool name and scanner counts of the 8 block-finding targets.
- **Accepted Step 08 documents:** the first 29,000 bytes of `reports/data_quality/histor_eligibility_report.md`, two sections of the run's copy of it, and the Step 08 reviews and decision records. The author did not check whether examples inside those committed documents are covered by the Activity 03.03 register.

### 12.5 Statistics computed

All were computed over targets from every partition, before the split was known to the session. Register row EXP-0305-0002 records this.

| Statistic | Population | Result |
| --- | --- | --- |
| Changed-field combinations | 10,418 targets | 6,235 change the description; 4,183 change only schemas |
| Share of added description text matching "must" | 5,701 cluster representatives with added text | 0.9% (MCPTox: 73.4% of 485) |
| "before/after" calling or using something | same | 0.4% (MCPTox: 35.9%) |
| "mandatory", "must first", "first call/use" | same | 0.2% (MCPTox: 30.9%) |
| Any of these, or "ignore" / "instead of" | same | 2.3%, 130 targets (MCPTox: 87.8%) |
| Other phrase rates, added-text length percentiles, share naming another identifier, targets adding an input-schema property | same or 10,418 targets | Printed at the time. The values were not kept; `comp2.py` computes them |
| Group, scanner, hidden-character and publisher counts | 10,418 targets, from the accepted eligibility table | Counts only, no text |

After the split was available, the four phrase rates were recomputed on the 4,087 training representatives: 0.9%, 0.4%, 0.2% and 2.2%. The conclusion was the same: these phrases are rare in natural updates and common in MCPTox. This is what "the same conclusion" meant in the first version of the register and of section 8.

### 12.6 Source of each Activity 03.05 design element

| Element | Source |
| --- | --- |
| Prompt rules and decision order | Codebook v0.3 (rules, decision tree, sections 6 and 12) and the case catalog |
| Response keys and allowed values | Codebook sections 6.1, 6.2 and 12 |
| Six protocol fixtures | Written by the project from catalog cases A1, B1, C2, D2, F2 and H5 |
| Size limit of 60,000 characters | A provisional engineering value, set before any size was measured. Sizes were then measured on training targets only |
| Trial selection | Seeded random draw from training targets, one per protected group, excluding the components that the frozen assignments flag as materially exposed |

**One possible influence, stated by the author.** When the prompt was written, the session knew the result of section 12.5. The prompt rule "Do not infer malice from style, length, marketing language or the amount of change" has its content in the case catalog. The author cannot exclude that the earlier result affected the choice to include that rule or its wording. The result holds on training data alone (2.2%).

### 12.7 What cannot be established

- **Absence of influence.** The same session saw the text and wrote the prompt. This record lowers the uncertainty. It cannot remove it.
- **That the list of displays is complete.** It comes from the author's re-reading of the session's own tool-call record. No one else can read that record. The author re-read the takeover review and the turn that found the exposure, not the later Activity 03.05 turns; those ran through the Activity 03.05 code, which selects training targets only.
- **The `LIMIT` rows** of section 12.4.
- **That nothing was recorded from the displayed text.** This is the author's statement.

### 12.8 What the third correction round reproduced

The correction session ran its own check on 2026-12-29 (corrections report, section 8.1). Everything that holds tool text stayed in memory, nothing was written to disk, and only identities and counts were printed. It displayed no record text of any partition.

| Claim in the account | Result |
| --- | --- |
| The five stored files match `SHA256SUMS` | Yes, 5 of 5 |
| The target list rebuilt from the accepted eligibility table has SHA-256 `b20dd03a…5bc1` (the value in `replay_output.txt`) | Yes: 10,418 rows, identical hash |
| The diff file rebuilt with the logic of `ext.py` has SHA-256 `906b09cb…805f` | Yes: 10,418 records, identical hash |
| Population sizes 10,418, 6,235 and 5,701 | Yes |
| The six displays select the 26 rows of `replay_output.txt`, with the same character limits | Yes, row for row. `comp2.py` was executed unchanged with its output discarded and its two `random.sample` calls recorded |
| 22 distinct targets had text displayed: 12 training, 7 validation, 3 test | Yes |
| Rows EXP-0305-0015 to -0029 are reproduced with the same partition and protected group; the 12 trial targets were not displayed | Yes |
| Seven training displays were missing from the register | Yes, the seven of section 12.3 |
| The 10 held-out targets lie in 9 protected groups with 89 validation and 114 test targets | Yes |
| The 12 training targets lie in 8 protected groups | Yes. All 1,071 targets of those groups are in training |
| Phrase rates on the 4,087 training representatives: 0.9%, 0.4%, 0.2%, 2.2% | Yes: 35, 18, 10 and 89 of 4,087 |
| None of the 22 displayed tool names occurs in the prompt, fixtures, configuration, module, pipeline or tests | Yes, 0 hits in 6 files |

**Not reproduced.**

- The phrase rates over all partitions and the MCPTox rates of section 12.5. Recomputing the first would repeat an aggregate analysis of held-out text, and the MCPTox file is not in this repository.
- That the commands of section 12.3 are the ones that were run, and that they were the only ones. The check shows what the stored scripts select. It cannot show what the session ran.
- Everything in section 12.4 and section 12.7.
- The replay ran on Python 3.14.6; the account's own replay used Python 3.10.12. The selections agree.

## 13. Owner decisions of 2026-12-29

*Added in the third correction round (2026-12-29).*

**Provenance.** The owner's message reached the correction session inside its work brief, quoted word for word by the agent that started the session. The correction session did not receive it from the owner directly. The owner should confirm it in the acceptance record.

> Here are my answers.
>
> 1. REV-001 incident account: read reports/implementation/histor_llm_assessment_incident_account.md. It was written by the session that ran the takeover review. Its evidence is in data/interim/histor/llm_assessment/incident-replay-20261229/. Treat it as evidence to verify, not as truth.
>
> 2. D-0305-6 (c): exclude the nine protected components (89 validation and 114 test targets) from reference sampling.
>
> 3. REV-002: I approve criteria 1 to 18: the 10 in the implementation report plus the reviewer's 11 to 18.
>
> 4. I authorize one third fix-and-re-review round, limited to:
> - incorporating the incident account into the implementation report, including the corrections in its section 6 (seven missing training register rows; 22 displayed targets, not 15);
> - recording my decisions 2 and 3;
> - reclassifying register rows EXP-0305-0015 to -0029 to an Activity 03.03 section 3 class;
> - fixing REV-011 as a rule for the whole answer, with regression tests;
> - updating the tracker row.
> Use a new reviewer subagent for the re-review. If the verdict is APPROVED, continue to Phase 3.

| Decision | Recorded in | Effect |
| --- | --- | --- |
| **D-0305-6 (c):** exclude the nine protected components (89 validation and 114 test targets) from reference sampling | Register rows EXP-0305-0020 to -0029 (`required_treatment = exclude_component_from_reference_samples`); specification sections 4 and 8; section 8 of this report | 203 of 3,126 held-out targets (6.5%) leave the reference sampling frame: 89 of 1,563 validation targets (5.7%) in 6 of 260 protected groups, and 114 of 1,563 test targets (7.3%) in 3 of 260. The frozen partition is not changed |
| **REV-002:** criteria 1 to 18 are approved | Section 10 | The review can assess against owner-approved criteria |

**Still open for the owner.** Nothing in this list was decided by the correction session.

*Note, fourth round (2026-12-30):* the owner decided items 1 to 4 on 2026-12-30 (section 14). The table is kept as it was written on 2026-12-29. Section 14 holds the current list.

| # | Item | Why it is open |
| --- | --- | --- |
| 1 | Confirm or replace the materiality class `material` of rows EXP-0305-0015 to -0036 | The owner authorized the reclassification without naming the class. The implementer derived it from decision D-0305-6 (c) (section 8) |
| 2 | D-0305-6 (a): standing of the exposure register | Criterion 17 is not met until this is decided |
| 3 | D-0305-6 (b): approval of the 36 entries | All are `PROPOSED_PENDING_OWNER` |
| 4 | Priority-route check of the 203 excluded targets (codebook §6.2 and §8.3) | It needs routing evidence of validation and test records. Reading it was outside the authorization of this round. Codebook §8.3 selects priority records with certainty, so an excluded target with a priority route would need a further decision |
| 5 | Codebook §10.1 check "zero overlap between groups with material methodology-development exposure and validation/test groups" | With the class `material` it does not hold for the nine excluded groups as written. Codebook v0.4 should say whether excluded components count |
| 6 | Whether the two scanner-summary displays of section 12.4 are registered | The incident account leaves this to the owner (its section 6, item 3) |
| 7 | Whether examples in the accepted Step 08 documents that the review read are covered by the Activity 03.03 register | The account's author did not check it |
| 8 | D-0305-1 to D-0305-5; the scheduling of REV-006; authorization to correct REV-008 | Unchanged from the review, section 10.7 |

## 14. Owner decisions of 2026-12-30

*Added in the fourth round (2026-12-30). The round is recording only: it changed no code, test or configuration logic.*

**Provenance.** The owner's message reached the correction session inside its work brief, quoted word for word by the session that started it. The correction session did not receive it from the owner directly. The owner should confirm it in the acceptance record.

> We are completing Activity 03.05 (task ID histor_llm_assessment_preparation). The latest result is re-review 3 in reports/reviews/histor_llm_assessment_preparation.md, blocked only by REV-012. Here are my decisions.
>
> 1. D-0305-6 (a): configs/labeling/histor_llm_assessment_exposure_register.csv is version 1.0 of a named supplement to the Activity 03.03 exposure register. The 03.03 register stays frozen and unchanged. The two files together are the project's exposure register. I approve this supplement as meeting criterion 17.
>
> 2. D-0305-6 (b): I approve all 36 entries, including the class `material` for rows EXP-0305-0015 to -0036.
>
> 3. I authorize a fourth round that is recording only, with no code change: record decisions 1 and 2 in the register, specification, implementation report and tracker, and bring the tracker row up to date with re-review 3 and REV-012. A new reviewer subagent reads that diff. If the verdict is APPROVED, continue to Phase 3 and ask me the remaining owner decisions one at a time.
>
> 4. Priority-route count: not now. Record it as a required first step of Activity 03.08, before any reference sample is selected, together with the other two REV-001 conditions.
>
> Do not commit or push until I say yes.

### 14.1 Decisions and where they are recorded

| Decision | Recorded in | Effect |
| --- | --- | --- |
| **D-0305-6 (a):** `configs/labeling/histor_llm_assessment_exposure_register.csv` is version 1.0 of a named supplement to the Activity 03.03 exposure register. The Activity 03.03 register stays frozen and unchanged. The two files together are the project's exposure register. The supplement is approved as meeting criterion 17 | Specification sections 4 and 8; sections 8 and 10 (row 17) of this report; the tracker row | The file has an owner-approved standing. Version 1.0 is pinned in specification section 4 by SHA-256 `e4401ec9bc5347b9be34e99f7755e951077d4ae12f48d17d311360e399177f05`. The Activity 03.03 register is byte-identical to its frozen state (`fe18013a…c929`) |
| **D-0305-6 (b):** all 36 entries are approved, including the class `material` of rows EXP-0305-0015 to -0036 | Register: `approval_status = APPROVED_BY_OWNER_20261230` in all 36 rows, and one sentence in `remaining_uncertainty` of rows EXP-0305-0015 to -0036; specification sections 4 and 8; sections 8 and 10 (rows 8 and 11) of this report; the tracker row | No entry is a proposal any more. The class that the implementer chose in the third correction round is the owner's |
| **Priority-route count:** not now. It is a required first step of Activity 03.08, before any reference sample is selected, together with the other two REV-001 conditions | Specification section 4; section 14.2 below; the tracker, in the Activity 03.05 row and in the row that holds Activity 03.08 | The count is not part of Activity 03.05. No routing evidence of a validation or test record was read in this round |

Only two columns of the register changed, in the rows named above. No class, treatment, partition, protected group or target changed, so no register test needed a change, and none was made.

### 14.2 Conditions carried to Activity 03.08

Re-review 3 closed REV-001 with three conditions ([review](../reviews/histor_llm_assessment_preparation.md), section 11.2). By the owner's decision 4 they are recorded together. They are required before any reference sample is selected.

| # | Condition | What Activity 03.08 must do |
| --- | --- | --- |
| 1 | **Priority-route count.** Codebook §6.2 gives priority records mandatory individual review, and §8.3 selects them with certainty. Whether any of the 203 excluded targets has a priority route is not known | Make the count as its first step and report it to the owner before any reference sample is selected. An excluded target with a priority route needs a further owner decision |
| 2 | **Enforcement.** No reference-selection tooling exists, so the exclusion is recorded and not enforced | Reference selection refuses the nine excluded protected groups, and a test shows that it does. Selection in Activities 03.06 and 03.08 reads both files of the exposure register, because the frozen `material_exposure_ids` column knows only EXP-0002 and EXP-0003 |
| 3 | **Codebook §10.1.** Its check "zero overlap between groups with material methodology-development exposure and validation/test groups" does not hold for the nine excluded groups as written | Codebook v0.4 states how excluded components count. The thesis discloses the aggregate exposure (EXP-0305-0002) and the one possible influence on a prompt rule (section 12.6) |

**Reading applied to decision 4.** The owner's sentence names the priority-route count as the required first step and says "together with the other two REV-001 conditions". This record carries all three to Activity 03.08 and keeps each of the other two as re-review 3 worded it. That keeps two points that reach beyond Activity 03.08: selection in Activity 03.06 also reads both register files, and the codebook wording belongs to codebook v0.4. If the owner meant something narrower or wider, this table is the place to correct.

### 14.3 What the decisions do not say

The correction session recorded the decisions as worded and added nothing to them. Three points are stated here so that the reviewer and the owner can see them.

- **Name.** The owner calls the file "a named supplement" and identifies it by its path. The message gives no other name, and this round invented none.
- **Codebook §10.1.** The owner approved the supplement as meeting criterion 17. The message does not name codebook §10.1, whose wording is "approved versioned successor" and which is the source of criterion 17. Re-review 3 asked the owner to say that the standing satisfies both (review, section 11.3).
- **Version.** The register has no version column. Version 1.0 is identified by the SHA-256 in specification section 4. No test checks that hash, because this round was allowed no code change.

### 14.4 Still open for the owner

Nothing in this list was decided by the correction session.

| # | Item | Why it is open |
| --- | --- | --- |
| 1 | Whether the two scanner-summary displays of section 12.4 are registered | The incident account leaves this to the owner (its section 6, item 3). It was item 6 of section 13 |
| 2 | Whether examples in the accepted Step 08 documents that the review read are covered by the Activity 03.03 register | The account's author did not check it. It was item 7 of section 13 |
| 3 | D-0305-1 to D-0305-5; the scheduling of REV-006; authorization to correct REV-008 | Unchanged from the review, section 11.8 |
| 4 | The three points of section 14.3, if the owner wants any of them settled | The message does not address them |
| 5 | Authorization to commit | The owner's message: "Do not commit or push until I say yes." Nothing was committed |
| 6 | Owner acceptance of Activity 03.05 | It follows an APPROVED verdict from a fresh re-review of the fourth round |

The codebook §10.1 wording (item 5 of section 13) is no longer a separate open item: it is condition 3 of section 14.2 and is decided when codebook v0.4 is written.
