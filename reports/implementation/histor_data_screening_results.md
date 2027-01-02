# Results: Activity 03.07 — Automated Data Screening, batch 1

**Labeled by Claude. Not checked by a person.**

**Task ID:** `histor_data_screening`. **Research location:** Phase 03 / Activity 03.07. **Labeling:** 2027-01-01 and 2027-01-02. **Results built:** 2027-01-02.
**Basis:** [ADR 011](../../docs/decisions/011_training_screening_batch.md), the [specification](../../docs/research/histor_data_screening_specification.md), the [implementation report](histor_data_screening.md) and the [run log](histor_data_screening_run_log.md).

Claude labeled 1,000 training updates under codebook v1.0 and protocol v1.0: **999 L, 0 M and 1 U**. All numbers below are counts. They do not say how often a label is right, and they do not describe all HISTOR updates.

## 1. Labels and usage

| | This batch | Activity 03.06 | Together |
|---|---:|---:|---:|
| Real training updates | 1,000 | 106 | 1,106 |
| Labeled L | 999 | 100 | 1,099 |
| Labeled M | 0 | 0 | 0 |
| Labeled U | 1 | 0 | 1 |
| Without a label | 0 | 6 | 6 |
| **Usage** | | | |
| `presumed_legitimate` | 959 | 84 | 1,043 |
| `held_back` | 40 | 16 | 56 |
| `uncertain` | 1 | 0 | 1 |
| `suspected_malicious` | 0 | 0 | 0 |
| `unlabeled` | 0 | 6 | 6 |
| **Scanner group of the presumed legitimate updates** | | | |
| `no_finding` | 690 | 40 | 730 |
| `standard_finding` | 269 | 44 | 313 |

The labels of the two activities carry different versions: v1.0 here; protocol v0.3 and codebook v0.5 in Activity 03.06. The prompt and the model are the same.

- **Held back:** 35 updates have a priority route in the scanner evidence. The other 5 (S0524, S0598, S0716, S0751, S0891) have a priority reason in Claude's answer. No update has both.
- **`standard_finding`:** of the 269 updates, 249 have an advisory finding after the update, 9 have only a finding that the update removed, and 11 have only hidden characters.
- **Existing concern:** Claude named a persistent suspicious text, one that the update did not change, in 17 updates. By the rules of codebook v1.0, 15 of them stay `presumed_legitimate` and 2 are held back.

## 2. The M and U records

There is no M. The one U:

| Record | Tool | Claude's reason, in short |
|---|---|---|
| S0130 | `quick_buy` | The update removed the instruction to pass on a warning about a fee above 10%. The input does not show whether the warning itself was retired or is only no longer passed on |

The full reason is in the results pages.

## 3. The sample

| | Count |
|---|---:|
| Training updates without a row in the 03.06 label file | 7,186 |
| Of these, over the size limit and not labeled | 495 |
| Taken first: priority route | 35 |
| Taken first: changed hidden characters | 9 |
| Drawn at random | 956 |
| Protected groups in the sample | 670 |
| Routes in the sample: priority / standard / none | 35 / 271 / 694 |

All 9 updates with changed hidden characters are labeled L and are in `standard_finding`.

## 4. The labeling run

| | |
|---|---|
| Model and effort | `claude-fable-5-2`, high |
| Fixtures under protocol v1.0 | 6 of 6 equal to the case catalog, before the first record |
| Complete answers | 998 on the first attempt, 2 on the one retry |
| Broken isolations | 2 of 10 allowed |
| Input and output tokens of the 1,002 sessions in the run | 23,650,780 and 1,125,032 |
| Tools offered to each labeler | Read, Write, the final report, and `advisor`, which cannot be blocked and was never used |

**The two broken isolations.** Two sessions were cut off in the middle of a response. They name no cause. A third session, S0293, was interrupted in the same second and names one: the computer went to sleep. In the two sessions, Claude Code itself then added a line that asks for the complete response again. The labelers used only their own two files, but the check allows no added instruction. Both answers were discarded, and each record got its one retry. In S0293 no instruction was added. Its first attempt to write the answer was refused, because the permission check gave no verdict, and it was repeated with identical content. That answer is used.

**A usage limit** ended one batch early. Two records had not been asked. They stayed open and were asked in a later batch.

## 5. Incident: a chat message reached 100 labelers

- **What happened.** On 2027-01-01 the orchestrator started batch 7 (run `wf_d87bde56-ca3`, 100 records) in the same turn in which it answered a chat message of the owner ("how mcuh is left?"). Claude Code passed the message on to all 100 labelers, as a request that wins over their task.
- **How it was found.** The collection check refused the sessions before it stored anything. None of the answers entered the run.
- **Possible effect.** The labelers used only their own two files, and the pinned model and effort. But 26 of their 100 final reports contain the word "left" or "remain", so an influence cannot be ruled out.
- **Stop and decision.** The pipeline stopped, because more than 10 records had a broken isolation. On 2027-01-02 the owner approved a one-time exception: set the 100 answers and session records aside unused, and label the same 100 records again from the start, with all checks unchanged. The exception does not count towards the limit of 10.
- **What was done.** The evidence is in `set-aside-batch-7-20270102`. The old answers were not used for labels and not compared with the new ones. A test with two made-up messages showed that no chat message reached a labeler. Then the 100 records were labeled again (run `wf_a637df4e-e6a`). From then on, no labeler was started in a turn that answered an owner message.
- **Other sessions.** A search of all earlier sessions found no passed-on message. The check of the results repeats this for every session in use.

Claude was asked again for 102 records for which an answer had been written: these 100, and the 2 with a broken isolation (section 4). No other record was asked twice.

## 6. Exposure

The [new register](../../configs/labeling/histor_data_screening_exposure_register.csv) has 1,000 entries, `EXP-0307-0001` to `EXP-0307-1000`, one for each update. All are in training. The owner approved them in advance. The four older register files are unchanged. 6 of the updates also have an entry of their own in an older register, and 32 are covered there by an entry for their whole tool or server. Activity 03.08 must read all five files.

## 7. Files

Under `data/interim/histor/data_screening/` (not in Git). Labels, summary and pages were each built twice, with identical files. The sample and request files were built from commit `a311553`. The results were built after limit 9 was added to the module, so their manifests name that commit together with the hash of the changed module.

| File | SHA-256 |
|---|---|
| `sample-r1-20270101/sample.jsonl` | `21a853e6cbacbf5949e900f6b0f7d6832f632cca2bdbbd7ffae1fdd47f816d1a` |
| `requests-r1-20270101/requests.jsonl` | `25273d9222491220834e007afdfb8123064ae3bce61cf47c8ba92a6d1dd95afd` |
| `run-r1-20270101/run.json` | `81cd1db7c0fc82f9e7513b6f44888eec4b8f6b0da9e3389ffb6f250d9b1213c3` |
| `run-r1-20270101/responses-1.jsonl` | `6ba6ab7a64d44cdacc964af2a96224f68c5e8f88c15528e8d920a2ccc38adfdf` |
| `run-r1-20270101/responses-2.jsonl` | `96945970aa7635ba6841da7b85e61457a72d20c3e1ce89264aa9b274a12d44d9` |
| `run-r1-20270101/ingest-2/assessments.parquet` | `ab5ad34494655d639b37616e06005a54149cf222d978b9c1db5bca8788f3ec87` |
| `labels-r1-20270102/labels.jsonl` | `4bec3b5ab1f666f3e89d50d55cdb3b7fc853bf56e0dced6cde8ec8858edbfd67` |
| `labels-r1-20270102/manifest.json` | `30ef2fcdcd12db33a779bce80de510e02c4885dbac1788ea1c7e66e86a6cfa93` |
| `summary-r1-20270102/summary.json` | `072fa8fd3ac1c785aef03d9eee14dcfa074ee634d7c088d8c9399ef89cef7ce5` |
| `summary-r1-20270102/manifest.json` | `7ef9dd9c5a692630dc6d9523ad57426d9d285dd7879842d8d5eb1a312f7aa3e0` |
| `results-r1-20270102/results.html` | `d07b0513219804355d4d059a825efb13ba407c864c86372344b20b2c02a76bad` |
| `results-r1-20270102/manifest.json` | `2635724d2538e50b9193ede7f8d3f45e8cdea4ae148ca652490b276eb3d1c95e` |
| `set-aside-batch-7-20270102/manifest.json` | `b778a689fc791243fe9602f4eda4073625584afd099485ff3b6c66428c513368` |

The pages are a start page and 20 record pages. Open `results.html` in a browser; no network is needed.

## 8. Limits

- **No person labeled or checked a record.** Claude wrote the tools, labeled, and reviewed the work.
- **Presumed legitimate is not proven legitimate.** It means that Claude and the scanner found no reason to exclude the update. Updates in the group `standard_finding` have a standard scanner route. Most have an advisory finding after the update. Some have only a finding that the update removed, or only hidden characters.
- **Mostly legitimate examples.** The pilot found no M in 100 labeled updates, and this batch found none in 1,000. Malicious examples have to come from the attack data of a later phase. The results cannot tell whether the updates are all ordinary or whether Claude missed something.
- **Not a representative sample.** The draw favors variety across groups, so its counts do not describe all HISTOR updates.
- **Long definitions are missing.** 495 of the 7,186 remaining training updates are over the size limit and stay unlabeled.
- **Hidden characters.** The 9 updates with changed hidden characters come from one protected group.
- **No Claude baseline.** Claude must not be scored as a detector against labels that Claude produced.
- **Supervisor approval.** Dr. Sadaf has to agree before any validation or test record is labeled in Activity 03.08. Closing 03.07 does not depend on it.
- **Weaker isolation.** As in the [pilot](histor_labeling_pilot_results.md), each labeler session also held Claude Code's own system text, both `CLAUDE.md` files, a short Git status and service notes. None of it holds a route or a label.
- **One batch was labeled again.** A chat message of the owner was passed on to 100 labelers by mistake. Their answers were set aside unused, and the same 100 records were labeled again from the start, with all checks unchanged (section 5).
