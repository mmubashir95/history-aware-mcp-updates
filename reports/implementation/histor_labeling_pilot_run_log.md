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
| Last finished step | New step 8 (APPROVED in the round 2 re-review) |
| Next action | New step 9: run the six fixtures, then the 94 records, with the commands and rules in section 9 of the implementation report and section C5 of the review |
| Waiting for the owner | Nothing until new step 10 |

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
| `docs/decisions/009_claude_labels_with_owner_check.md` | `c12ca5a7d8d8e898ecea9cfa75b49966b43dbe9168949e515114740fdb4b11e4` |
| `docs/research/histor_labeling_methodology_and_codebook_v0_5.md` | `01f7a5954820e2fd921bb452d10452233e915c14ea9d219eaf87a933db97d4d7` |
| `configs/labeling/histor_llm_assessment_v0_3.yaml` | `53dabaf858647f9b551bc35bbd4e16e5f014a71d8e5328e924c337e414491125` |
| `configs/labeling/histor_labeling_pilot_check.yaml` | `7d23561dca55a02421219eb319e8e9f587de5786f436af4cffe19709edd1bd54` |
| `src/mcp_history_security/data/histor/labeling_pilot_subagent.py` | `7060b5b9460d9cc7e82ca96f071c3683a893f04e5a9ddf03508fc170c86f903c` |
| `src/mcp_history_security/data/histor/labeling_pilot_check.py` | `70f5e227057632669f8cea8da0e2d99ff44ec926c745eb4c3825df600c2c232f` |
| `pipelines/histor_labeling_pilot_check.py` | `03a3fbc4ae694caf57240bcbd52a3a6e9275a5a12af1545d4f463a63cd80700e` |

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
