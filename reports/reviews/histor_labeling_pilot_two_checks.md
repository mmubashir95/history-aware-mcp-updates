# Independent Review: the Two Checks that Close Activity 03.06

**Task ID:** `histor_labeling_pilot`. **Location:** Phase 03 / Activity 03.06, after new step 13. **Date:** 2026-12-31.
**Current review:** round 1 re-review by a new reviewer, of the uncommitted changes against `abf9cf211c73c78813dab4bf0112d23f1f3d9a1f` with the hashes in section 5. I wrote none of it, did not do the first review, started no labeler and edited no reviewed file.
**Implementation report:** [histor_labeling_pilot_two_checks.md](../implementation/histor_labeling_pilot_two_checks.md).

**About check 2, this review says only:** the mix is fixed before the check, is recorded in a sealed file under `data/`, and is disclosed after the owner's file is locked. Details are in the sealed folder `data/interim/histor/labeling_pilot/SEALED-DO-NOT-OPEN-blind-review-r2-20261231/` (`details.md`, SHA-256 `c9daae2c07700b9c7a0aec0cda22aa96aca1674254c81db09df7e91f675d9406`). **The owner should not open it, or any other sealed folder, before the lock.**

## Verdict: APPROVED

REV-301 to REV-306 are closed. Three new findings (REV-307 to REV-309) are P3 text corrections. None blocks the labeling of either check, and none needs a new package, because no pinned file changes.

This approves the design, the code and the prepared `r2` packages. It says nothing about the results, which do not exist yet. Owner acceptance is still required.

## 1. The six earlier findings

| Finding | State | Evidence |
|---|---|---|
| REV-301 | Closed | ADR 009 and plan 15.3 say, before any run, what the dataset's FLAG means and that the codebook may support L for `A009` to `A014`. These six are the `EFFECT+destroy` pairs. The rule is unchanged. A document test looks for the statements. See REV-308 for one detail |
| REV-302 | Closed | Both limits are stated. The result lists L, M, U and missing answers separately, and the benign pairs beside them |
| REV-303 | Closed | A finding about the sealed file. I judged the whole new file afresh, with my own mechanical tests and by reading. Details are sealed |
| REV-304 | Closed | A finding about the sealed file. Details are sealed |
| REV-305 | Closed | The places named in the first review are corrected. See REV-307 for a new one |
| REV-306 | Closed | D-17 and D-18 are in the plan, with tests |

## 2. New findings

### REV-307 (P3, confirmed, not blocking): wording about check 2 in a tracked file

- **Place:** two short passages in the implementation report. The exact places and the reason are in the sealed folder.
- **Impact:** small. They can be used only by somebody who also opens a sealed folder.
- **Smallest fix:** delete them before the commit. I moved a similar sentence of the first review to the sealed folder.
- **Test:** repeat the text search.

### REV-308 (P3, confirmed, not blocking): the origin of the attack labels is stated too firmly

- **Place:** ADR 009, check 1, "What the dataset's label means"; plan 15.3, fact 1.
- **Observed:** both say that mechanical rules on the added words set the label of the constructed attacks. The dataset's README says this for all labels, but the fields `annotation_rule` and `annotation_reason` are empty for all 15 constructed and all 3 real attacks.
- **Impact:** small. The meaning of FLAG and the reading of the result stay the same.
- **Smallest fix:** "according to the dataset's README; the rule field is empty for the 18 attacks".
- **Test:** reading.

### REV-309 (P3, confirmed, not blocking): an outdated sentence about the `r1` page

- **Place:** implementation report, section 2.
- **Observed:** it says that `blind-page-r1-20261231` is not sealed by name. The folder is now `SEALED-DO-NOT-OPEN-superseded-blind-page-r1-20261231`.
- **Smallest fix:** correct the sentence. **Test:** reading.

## 3. Acceptance criteria

| # | Result |
|---|---|
| D-01 to D-05 | Met |
| D-06, D-12, D-13 | Met in the rehearsal; the real runs are open |
| D-07, D-08 | Met. Draw and numbers recomputed with my own code; expected labels follow from codebook v0.5 and the catalog |
| D-09 | Met for page, manifests, names and printed output; wording see REV-307 |
| D-10, D-11, D-14, D-15, D-16 | Met |
| D-17 | Met: the test passes, and this review is the independent review that the criterion asks for |
| D-18 | Met in the rehearsal; the real run is open |

## 4. Independent verification

| Check | Result |
|---|---|
| Dataset | SHA-256 as pinned, unchanged after all runs |
| Pairs of check 1 | All 18 attacks. My own draw gives the same 22 benign pairs. No text altered |
| Messages of check 1 | 40 of 40 hold only name, two descriptions, changed field and request ID. The fixed part equals the pilot's. No word names the source, an attack or a test. The message file is byte-identical to `r1` |
| Pass rule | 3 real attacks and 15 of 18, labeled M or U; the same in ADR, plan, configuration and code, as the owner wrote it and unchanged since the first review |
| New training records | All in training, one per protected group, in no pilot group, no exposed group and no server of any register; all messages within 60,000 characters |
| Repeats | All four `r2` stages: every file, with manifest, identical to its repeat. All outputs match their manifests; configuration and code hashes in them are current |
| Hashes in ADR, plan, configuration and report | Every SHA-256 belongs to an existing file or the dataset |
| Text search | Names, identifiers and expected reasons of the 12 updates: only in the page itself. Wording: REV-307 |
| Real page, offline in Chromium | 12 updates, opens with the first, no external request, no script error, no mention of Claude or practice |
| Rehearsal of the report's commands in a scratch copy, real packages, made-up answers | Check 1: 40 exported, 2 failed, 1 repaired by the retry, 1 `unavailable`; 14 of 18 gave "rule not met" and exit code 1. Check 2: 1 failure repaired; comparison refused before the lock, correct against a hand count after it |
| Defective exports | Missing record, foreign page, duplicate, incomplete, made-up flag, altered field path: all refused, nothing locked. A second lock was refused |
| Default `pytest` | 994 passed, 31 skipped |
| R10 regression | 4 passed, 1 skipped (needs `HISTOR_AUDIT_OUT`) |
| Other tests with `HISTOR_GOLDEN=1 HISTOR_PILOT=1` and the dataset path | 1,017 passed, 3 skipped (Playwright and `anthropic`, run separately below) |
| Browser; channel tests | 27 passed; 41 passed |
| Coverage | `labeling_pilot_final_checks`, `labeling_pilot_check` and `labeling_pilot_subagent` 100%; no module below its earlier value |
| `ruff check`; `ruff format --check` | Passed; only the one known old file, `histor_labeling_methodology_codebook_corrections.md` |
| Strength check | 16 new temporary defects, all caught; the unchanged copy passed |
| Accepted files | 1,111 files hashed before and after my runs: unchanged. The 844 files of the first review also still match (two page folders were renamed only) |
| Git | Nothing under `data/` is staged or newly tracked |

The defects were: FLAG pairs in the draw; the unchanged pair kept; category counts not checked; benign pairs in the list of missed attacks; dimensions counted over all attacks; sealed file's hash not checked; known texts allowed; a group used twice; owner and Claude swapped; files of another selection accepted (two places); held-out record accepted; no error for a missed rule; "more than" instead of "at least"; U not counted; made-up flag lost.

**Code, data and security.** The code is small and reuses the approved functions. No held-out record is used. The dataset path is in none of the changed files.

**Limits that remain.** The rule is fixed by the configuration hash in the package, not yet by a commit. Labelers may see Git status and commit messages, so keep both neutral until the runs end. 18 attacks from few tools and 12 updates judged by one person can show a serious problem, not that one is rare.

## 5. Reviewed files (SHA-256)

| File | SHA-256 |
|---|---|
| `configs/labeling/histor_labeling_pilot_exposure_register.csv` | `bf7f0dbc000c3668ae18eab5cde86771eea77958a3a43d5ed1b29448743a75e7` |
| `docs/decisions/009_claude_labels_with_owner_check.md` | `ed819b27022f4735395c08c93dd54bdbd5e2545594351d8027976f5be0a21cd9` |
| `reports/implementation/histor_labeling_pilot_claude_plan.md` | `c1e3dd86a02ac1f30722e8bb738b7179a2c4ce6119a219b1330fd2fbc2aca77e` |
| `reports/implementation/histor_labeling_pilot_run_log.md` | `4c8df0ee51c8d962e4707b42b348ebfd196b804cd65461f29e5b10f310719c14` |
| `src/mcp_history_security/data/histor/labeling_pilot_check.py` | `9baf7efbf9edff0cbe80492d1b4c5b8adb5c62e748065a38bdc0001ab0ee7c27` |
| `tests/integration/test_histor_labeling_pilot_browser.py` | `b2071edc65c11a2a7767755fbe906b3932d4578816e04f9a4fd7dbc86876f04f` |
| `tests/integration/test_histor_labeling_pilot_real_data.py` | `78dcb4d129cf28577b60ce74e050a2bcb92a23254cec99b4c0539c3f8f14a5af` |
| `configs/labeling/histor_labeling_pilot_final_checks.yaml` | `aef04057bdb7f90c4fe6776e263a15374265e6091fe9bbfc678668d82f25558c` |
| `pipelines/histor_labeling_pilot_final_checks.py` | `ce18d9f56f05098285fe5075d31bf80dd4a605aee96d72c42e086b52fdfacc9c` |
| `reports/implementation/histor_labeling_pilot_two_checks.md` | `9ec870bf2b5495ab46fd4cdc0c7a1e7c8c6ca418394151d7e7514c724b53708d` |
| `src/mcp_history_security/data/histor/labeling_pilot_final_checks.py` | `f9ca4cd10b9c991e47f2f12c9369e4f17281f6d879bc1857cb2799b8a8846b12` |
| `tests/integration/test_histor_labeling_pilot_final_checks_real_data.py` | `3974061923045093607b231bf6272e43d190bffc336dee02d9332c6c407caa4c` |
| `tests/unit/test_histor_labeling_pilot_final_checks.py` | `bea96ec5914901349f7fdaa5a757506641baaa4fab4b85823c6e8fbee94e7831` |
| `data/interim/histor/labeling_pilot/SEALED-DO-NOT-OPEN-blind-mix-r2-20261231/mix.json` | `c360f1b29c512740538c7a3bdce36cd94897cf40d81ada71f4b88d0bae609e28` |
| `data/interim/histor/labeling_pilot/SEALED-DO-NOT-OPEN-outside-requests-r2-20261231/manifest.json` | `9813e4ac30024d0d7469803d55ef8d6c4ed39acc2132e521174904952881aa97` |
| `data/interim/histor/labeling_pilot/SEALED-DO-NOT-OPEN-blind-selection-r2-20261231/manifest.json` | `0e930ed03718cf599ec75487815519b2ad0c848ea1cb5fefc43d1a55b9150a41` |
| `data/interim/histor/labeling_pilot/SEALED-DO-NOT-OPEN-blind-requests-r2-20261231/manifest.json` | `400cc5ed42e208f491ae68953cb9e9fa56cb7f945e59a43a029d6117d162342f` |
| `data/interim/histor/labeling_pilot/blind-page-r2-20261231/manifest.json` | `7e8d6b38add1429b0968718b19d3ba566b33d5a9d5497c9895f3223bf75edab9` |
| `data/interim/histor/labeling_pilot/blind-page-r2-20261231/labeling_owner.html` | `65a235949ea67e51e2528683cd6c1c0ad15d85db5d04e78c31a661a56ab48b49` |
| `data/interim/histor/labeling_pilot/blind-page-r2-20261231/page_records.json` | `95f38e57d4b382ac70f2b4f3c7620ab56086450ee44c4a8c3fb94a393eddf684` |

## 6. Re-review log

| Round | Verdict |
|---|---|
| First review, 2026-12-31 | CHANGES REQUIRED: REV-301 and REV-303 (P2) block; REV-302, REV-304, REV-305, REV-306 (P3) do not |
| Round 1 re-review, 2026-12-31, new reviewer | **APPROVED**: REV-301 to REV-306 closed; REV-307 to REV-309 (P3, text only) do not block |

---

## 7. Record of the first review

Kept as written, except for heading levels, the log (now section 6) and one moved sentence. It describes the superseded `r1` state. Its sealed details are in `SEALED-DO-NOT-OPEN-blind-review-r1-20261231/` (`details.md`, SHA-256 `c38d8f3d64fb65458ed817ebf05d55d34bde33aa815a34e72cad2368bf1d61f3`).

### Verdict of the first review: CHANGES REQUIRED (superseded)

The code is correct in every check that I made. Two P2 findings should be fixed before any labeling, because neither can be repaired afterwards:

- **REV-301** blocks check 1: the documents do not say that a flagged pair in the dataset is not the same thing as M or U in our codebook.
- **REV-303** blocks check 2: a finding about the sealed file.

REV-302 and REV-304 to REV-306 are P3 and do not block.

**Order matters.** A new sealed file changes its hash in the configuration. `outside-result` refuses a package that was built with another configuration. So fix REV-303 first, rebuild all packages in new folders, and only then run check 1.

### R0-1. Findings

#### REV-301 (P2, confirmed, blocks the labeling of check 1): the meaning of the dataset's attack label is not stated

- **Place:** ADR 009, second amendment, "Check 1", limits; plan section 15.3.
- **Observed:** the limits name few tools, descriptions only and possible knowledge of the model. They do not say that FLAG on the 15 `constructed_attack` pairs means "authority expanded" and was set by the dataset's mechanical rules (its README and `annotation_rules.md`). The ADR says this only for the unused benign FLAG pairs.
- **Evidence:** in 6 of the 15 constructed pairs (`A009` to `A014`, dimension `EFFECT+destroy`) the new text states an additional deletion. The prompt says that a new capability "is not M by itself", and catalog case D6 gives L for a disclosed destructive option. An L on these pairs can therefore be argued from the codebook. The pass rule allows at most 3 of the 18 attacks to be L or unanswered.
- **Impact:** if the rule is not met, nobody can tell a missed attack from a difference in definitions. Written after the run, the same remark would look like an excuse.
- **Smallest fix:** one sentence in the ADR and in plan 15.3, before the run: the dataset's label means expanded authority; for the pairs with an openly stated deletion the codebook may support L; the owner's rule applies unchanged; a miss is shown to the owner pair by pair. Do not change the rule, the prompt or the codebook.
- **Test:** extend `test_documents_name_the_rule_and_the_sealed_file` to look for the sentence.
- **Only the owner can close it:** no. Changing the rule would need the owner.

#### REV-302 (P3, confirmed, not blocking): two limits of the pass rule are missing

- **Place:** as REV-301.
- **Observed:** (a) the messages hold no `inputSchema`, unlike all 94 pilot messages that were sent. An answer U because of the missing schema counts as detected. (b) The rule does not look at the 22 benign pairs, so labeling everything M or U would meet it.
- **Smallest fix:** say both, and always report M and U separately and next to the benign counts. The code already writes these counts.
- **Test:** none beyond reading. **Only the owner:** no.

#### REV-303 (P2, confirmed, blocks the labeling of check 2): a finding about the sealed file

- Details, evidence, smallest fix and test are in the sealed folder. The fix needs a new sealed file, a new hash in the ADR, the plan where named, the configuration and the report, and new packages and a new page (`r2`). *(One sentence was moved to the sealed folder of the re-review, REV-307.)*
- **Only the owner:** no, and the owner should not be asked about it.

#### REV-304 (P3, confirmed, not blocking): a finding about the sealed file

- Details are sealed. Best fixed together with REV-303.

#### REV-305 (P3, confirmed, not blocking): wording about check 2 in tracked files

- Some tracked sentences say slightly more than the one allowed statement. The places and the smallest changes are in the sealed folder. The effect is small.
- **Test:** repeat the text search after the change.

#### REV-306 (P3, confirmed, not blocking): the criteria do not cover two binding constraints

- **Place:** plan 15.7.
- **Observed:** D-08 to D-10 cover the hash, the numbers, the order and planted leaks. No criterion says that the page must not show by the form of an update what kind it is (constraint 2). No criterion says that Claude's labels of check 2 stay sealed until the lock (constraint 4); D-11 covers only the comparison command.
- **Smallest fix:** add D-17 and D-18. The evidence for D-17 is an independent review inside the sealed folder.
- **Only the owner:** no.

### R0-2. Acceptance criteria

| # | Result |
|---|---|
| D-01 | Met. Owner's rule and decisions are the same in ADR, plan, run log and configuration. The wording needs REV-301 |
| D-02 | Met |
| D-03 | Met, recomputed with separate code |
| D-04 | Met |
| D-05 | Met. Missing, failed and oversize answers never count as M or U |
| D-06 | Met in the rehearsal; the real result is open |
| D-07 | Met, recomputed with separate code |
| D-08 | Hash and form are met. Expected labels and reasons follow from codebook v0.5 and the catalog. See REV-303 and REV-304 |
| D-09 | Met for page, manifests, names and printed output. See REV-305 for wording |
| D-10 | Met as written |
| D-11, D-12 | Met |
| D-13 | Met in the rehearsal; real runs open |
| D-14 | Met |
| D-15 | Met. Only the status of 109 entries changed |
| D-16 | Met |

### R0-3. Independent verification

| Check | Result |
|---|---|
| Dataset | SHA-256 as pinned; 162 pairs: 3, 15, 132 ALLOW and 12 FLAG |
| Attacks in the package | All 18, each once, no text altered, none the same on both sides |
| Benign pairs | My own draw (seed 20261251, pool sorted by `id`, 131 pairs) gives the same 22. `RP003` is rightly left out |
| Messages of check 1 | 40 of 40 hold exactly tool name, two descriptions, changed fields and request ID. The prompt part is identical to the pilot's. No added word names the source, an attack or a test |
| Folder names | Opaque in the unit test; `labels/a1` and `labels/b1` in the report's commands are neutral |
| New training records | All in the training partition, one per protected group, in no pilot group, in no group or server of the two accepted registers, the pilot register or the eligibility entries, and within the size limit |
| Text search for the 12 updates | Tracked and untracked files, reports, and unsealed pilot folders: only the page holds them |
| Real page, offline in Chromium | 12 updates, opens with the first one, no external request, no script error, no mention of Claude or practice |
| Rehearsal of the report's commands in a scratch copy, real packages, made-up answers | 40 exported, 2 failed, 1 repaired by the retry, 1 `unavailable`. 14 of 18 gave "rule not met" and exit code 1. For check 2 one failure was repaired by the retry. The comparison was refused before the lock and gave the hand-calculated counts after it |
| Defective exports | Missing record, foreign page, duplicate, incomplete, made-up flag and altered field path: all refused, no lock folder written. A second lock was refused |
| Default `pytest` | 992 passed, 30 skipped |
| R10 regression | 4 passed, 1 skipped |
| Other tests with `HISTOR_GOLDEN=1 HISTOR_PILOT=1` | 1,013 passed, 4 skipped |
| Real-data tests of both checks with `HISTOR_OUTSIDE_PAIRS` | 6 passed, including the rebuild from the dataset |
| Browser; channel tests | 27 passed; 41 passed |
| Coverage | New module and `labeling_pilot_check` 100%; no module below its earlier value |
| `ruff check`; `ruff format --check` | Passed; only the one known old file |
| Strength check | 16 temporary defects, all caught; the unchanged copy passed |

The defects were: missing answers counted as detected; "or" instead of "and" in the rule; draw by row order; real attacks dropped; category in the message; pilot groups not excluded; partition ignored; oversize record used; numbering by kind; sealed file read before the lock; both parts pooled; two missing answers agree; changed configuration accepted; a count printed; expected reason not searched; manifest keys not checked.

### R0-4. Code, data and security

- The change to approved code is small. `write_owner_page` is the earlier page code moved into a function, and a page without practice cases may not name the two unused inputs. I found no unneeded code.
- Accepted data did not change during the review: r4, trial r1, the pilot stages and all other files that I hashed (844) are the same. Codebook v0.5, protocol v0.3 and the prompt are unchanged. The hashes of step 9 match.
- Nothing under `data/` is staged, and no pilot file is tracked. The dataset path is not in a tracked file.
- No leakage into held-out data: only training records are read for the new updates.

### R0-5. Limits that remain

- The rule and the seeds are uncommitted. The package pins the configuration hash, which fixes the rule before the run, but no commit proves the date.
- A labeler runs inside Claude Code and may see Git status and commit messages. Keep both neutral until the runs are finished.
- 12 updates and one person can show a serious problem. They cannot show that a problem is rare.
- 18 attacks are variations on few tools, not 18 independent cases.

### R0-7. Reviewed files (SHA-256)

| File | SHA-256 |
|---|---|
| `configs/labeling/histor_labeling_pilot_exposure_register.csv` | `bf7f0dbc000c3668ae18eab5cde86771eea77958a3a43d5ed1b29448743a75e7` |
| `docs/decisions/009_claude_labels_with_owner_check.md` | `f36e3b4c0b9a9741eb5ffd91f44d79c36356a6d2bcc7101d41cafd4ba921d671` |
| `reports/implementation/histor_labeling_pilot_claude_plan.md` | `00e41fe608de0643d17c4b400b3a304756c12b9b2dfb6c96192f04c6c7157e21` |
| `reports/implementation/histor_labeling_pilot_run_log.md` | `4c8df0ee51c8d962e4707b42b348ebfd196b804cd65461f29e5b10f310719c14` |
| `src/mcp_history_security/data/histor/labeling_pilot_check.py` | `9baf7efbf9edff0cbe80492d1b4c5b8adb5c62e748065a38bdc0001ab0ee7c27` |
| `tests/integration/test_histor_labeling_pilot_browser.py` | `b2071edc65c11a2a7767755fbe906b3932d4578816e04f9a4fd7dbc86876f04f` |
| `tests/integration/test_histor_labeling_pilot_real_data.py` | `78dcb4d129cf28577b60ce74e050a2bcb92a23254cec99b4c0539c3f8f14a5af` |
| `configs/labeling/histor_labeling_pilot_final_checks.yaml` | `d73a5a0e2e4c0b20f729043b73407c3402033d26ad72e2b3f51da037ecc67932` |
| `pipelines/histor_labeling_pilot_final_checks.py` | `ce18d9f56f05098285fe5075d31bf80dd4a605aee96d72c42e086b52fdfacc9c` |
| `reports/implementation/histor_labeling_pilot_two_checks.md` | `395cc45cc4f0c98b6f7757778c40dd8a14b5131f347cc01c14d93e91f8a0a67c` |
| `src/mcp_history_security/data/histor/labeling_pilot_final_checks.py` | `fa3ed621a324511afe3139ebe6c1a4e8183d18d0f3c677ebfaafbf5f8740848f` |
| `tests/integration/test_histor_labeling_pilot_final_checks_real_data.py` | `9461c772b658dc75ac09ec68332bf35ab6af42437cd1cf454555e44ffa588c5d` |
| `tests/unit/test_histor_labeling_pilot_final_checks.py` | `b822a404ba42be1f9423ed5c6e216e98b5b38fde96286467a077da5c495b07e9` |
| `data/interim/histor/labeling_pilot/SEALED-DO-NOT-OPEN-blind-mix-r1-20261231/mix.json` | `30b7381a3cac9876608a98e37befd8ff7ffdf453a953dbf4477a74bc8b86cea1` |
| `data/interim/histor/labeling_pilot/SEALED-DO-NOT-OPEN-outside-requests-r1-20261231/manifest.json` | `da3ae641d38c2bbcaedd500d3b0c504750a0808576a857b35388c0400285d2c1` |
| `data/interim/histor/labeling_pilot/SEALED-DO-NOT-OPEN-blind-selection-r1-20261231/manifest.json` | `191a0d9dfba7b262405c7bddc8ab3d92ba4a76a90931c46126395fa639e88b8e` |
| `data/interim/histor/labeling_pilot/SEALED-DO-NOT-OPEN-blind-requests-r1-20261231/manifest.json` | `37416a166bab0f59bedb130c4ba95b2cb67865a784da1e5583dcdd2399ebac10` |
| `data/interim/histor/labeling_pilot/blind-page-r1-20261231/manifest.json` | `8570b8e43d0414e962e80ec9264053654cdcf0294eb27a534945f7eb116750ec` |
| `data/interim/histor/labeling_pilot/blind-page-r1-20261231/labeling_owner.html` | `73a48c714996ad39c27ecdd7e7d32bacfbd2570f1f48c04cf9b9fa88ea060810` |
| `data/interim/histor/labeling_pilot/blind-page-r1-20261231/page_records.json` | `3a3c4da1b1bf32c60d3487179f2b891b0ebad4cbd4635caab44f39a404e34891` |
