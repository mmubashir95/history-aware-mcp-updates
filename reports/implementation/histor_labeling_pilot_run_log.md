# Run Log — Activity 03.06 Labeling Pilot and Validation

**Task ID:** `histor_labeling_pilot`
**Research location:** Phase 03 — HISTOR Data Labeling / Activity 03.06 — Labeling Pilot and Validation.
**Purpose:** lets a new session continue the pipeline. The orchestrator updates it after every step.

**Authorization:** on 2026-12-30 the owner sent the document "Agent pipeline for Activity 03.06". It authorizes Part A (steps 1 to 8). Part B starts only after the owner's yes at Gate B. No commit, push or delete without the owner's yes.

**Blinding:** this file never identifies a pilot record together with its stratum, route, scanner finding or Claude answer. Counts only.

## Current state

| Item | Value |
|---|---|
| Last finished step | Step 8, round 1 re-review (APPROVED). Part A is ready for Gate B |
| Next action | Gate B. Labeling starts only after the owner's yes. Reviewers use only their own file from `pages-r4-20261230` |
| Waiting for the owner | Gate B: two reviewers (pseudonyms), Claude channel with credentials and 30-day retention, codebook v0.4, REV-001 to REV-003, the added page rules, Q-06, Q-11, Q-12, acceptance of Part A, commit |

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
