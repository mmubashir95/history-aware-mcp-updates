# Phase 03 — Researcher Acceptance Record, Activity 03.07

**Research location:** Phase 03 — HISTOR Data Labeling, Activity 03.07 — Automated Data Screening ([ADR 011](../decisions/011_training_screening_batch.md)).
**Researcher decision dates:** 2027-01-01, in advance; 2027-01-02, one exception during the run.
**Basis:** the [review of the code](../../reports/reviews/histor_data_screening.md); the [review of the results](../../reports/reviews/histor_data_screening_results.md); the [implementation report](../../reports/implementation/histor_data_screening.md); the [results report](../../reports/implementation/histor_data_screening_results.md); and the [run log](../../reports/implementation/histor_data_screening_run_log.md).

## 1. Formal acceptance

**The owner accepted this activity in advance, by sending the document "Agent pipeline for Activity 03.07" of 2027-01-01. The owner had not yet seen the results.** Two conditions applied: the verdict on the results is APPROVED, and none of the document's serious reasons to stop applies.

- The first condition is met.
- One serious reason did apply during the run: more than 10 records had a broken isolation (section 4). The pipeline stopped and told the owner. On 2027-01-02 the owner approved a one-time exception and told Claude to continue through step 12. No serious reason is open.

**No person labeled or checked a record.** Claude wrote the tools, labeled, and reviewed the work.

| Item | Value |
|---|---|
| Reviewed revisions | Code: commit `a311553`. Results, with one more limit in the code: commit `2506da4` |
| Verdict on the code | APPROVED (2027-01-01), after CHANGES REQUIRED in the first review |
| Verdict on the results | APPROVED (2027-01-02), after CHANGES REQUIRED in the first review, for text only |
| Acceptance criteria | S-01 to S-18, approved by the owner in the same document; all met |
| Researcher decision | **Accepted** in advance, 2027-01-01, with the exception of 2027-01-02 |

After the verdicts, the close-out changed documents only: this record, the [tracker](research_progress.md) and the run log, with the correction for REV-804. The [check](../../reports/reviews/histor_data_screening_results.md) of these edits (section 13 of the review of the results) ended with APPROVED on 2027-01-02.

## 2. Accepted evidence

Outputs under `data/interim/histor/data_screening/` (git-ignored; pinned by hash).

| Artifact | SHA-256 |
|---|---|
| `sample-r1-20270101/sample.jsonl` | `21a853e6cbacbf5949e900f6b0f7d6832f632cca2bdbbd7ffae1fdd47f816d1a` |
| `sample-r1-20270101/manifest.json` | `170c37349dbba5d3762e2368cb97e2df220c302ab5236f83437bf8457521cdf0` |
| `requests-r1-20270101/requests.jsonl` | `25273d9222491220834e007afdfb8123064ae3bce61cf47c8ba92a6d1dd95afd` |
| `requests-r1-20270101/manifest.json` | `500c9118c4ce7d9f4539f069e0502cae4a0c413a311523eeb8522a6bd2309680` |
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

| Accepted source | SHA-256 |
|---|---|
| `docs/research/histor_labeling_methodology_and_codebook_v1_0.md` | `85e049beccafae6c697261e9a171bc149976f0f7b628325f205dd3888eafb9e1` |
| `configs/labeling/histor_llm_assessment_v1_0.yaml` | `c04d12c09cef009e92aaf9dc130370aa2183756f19c2dd15494f1eff282480a1` |
| `configs/labeling/histor_data_screening.yaml` | `f8844e60a227d25fab8da2a7a690c91b866512a6dac8b521b3f36341f3edd457` |
| `configs/labeling/histor_data_screening_exposure_register.csv` | `28a75aa28a2f1a8f066cf674b4dc467d93f522136dad50997b0088e219ce24bc` |
| `src/mcp_history_security/data/histor/data_screening.py` | `e258147224276a0bf35d3f7e9e974ddcd78909a8f14fbc398119d68dd1e55ab9` |
| `src/mcp_history_security/data/histor/data_screening_page.html` | `c5951c76ed4d4b47370c76fbd406ad15c7d54ca47af155f795b33ccc66cbfa9d` |
| `src/mcp_history_security/data/histor/data_screening_page.css` | `b74fd80c12b36e78228a052f094c8e8d688ca4be796cab8bcd27c811f51249de` |
| `src/mcp_history_security/data/histor/data_screening_page.js` | `59ec6517029c03950fa2469c1762f38e18bd2c28d44f33310e1bd6e5e3fc134f` |
| `src/mcp_history_security/data/histor/labeling_pilot_sample.py` | `cae077718bcc9a7d64d22973cbe9b078beb16109dd5aa5ed97213a097ec7cb78` |
| `src/mcp_history_security/data/histor/labeling_pilot_subagent.py` | `9e663b3e9cc70c09d31ec1a3e9cf424417a1669d5eb0e6d8431f44268a4dfb5b` |
| `pipelines/histor_data_screening.py` | `6df6225e93aea8ffec4abbdacf890746d1512c9475d37ce9245bf5e4fc32ccc6` |

Inputs, all unchanged: the 03.04 evidence, the frozen split, the four older exposure registers and the 03.06 label file, with the hashes in the configuration and its base configuration.

Key figures, labeled by Claude and not checked by a person:

| | This batch | 03.06 | Together |
|---|---:|---:|---:|
| Real training updates | 1,000 | 106 | 1,106 |
| Labeled L / M / U | 999 / 0 / 1 | 100 / 0 / 0 | 1,099 / 0 / 1 |
| Without a label, over the size limit | 0 | 6 | 6 |
| Presumed legitimate | 959 | 84 | 1,043 |
| Of these `no_finding` / `standard_finding` | 690 / 269 | 40 / 44 | 730 / 313 |
| Held back | 40 | 16 | 56 |
| Uncertain | 1 | 0 | 1 |

These are counts. They are not evidence of how often Claude's labels are right.

## 3. Owner decisions

| Subject | Decision |
|---|---|
| Size | Exactly 1,000 training updates within the size limit. Another batch needs a new decision |
| Standard route | May be used as legitimate examples, marked as the separate group `standard_finding`. Updates with a priority route stay held back |
| Codebook v1.0 and protocol v1.0 | Used unchanged |
| Sampling rules and criteria | Approved |
| Exposure entries | **Approved** for all 1,000 updates, in the fifth register file |
| Broken isolation | Up to 10 records, each with its one normal retry. 2 were used |
| Batch 7 (2027-01-02) | The 100 answers are set aside, never used for labels and never compared with the new answers. The same 100 records are labeled again from the start. One-time exception, not counted towards the limit of 10 |

## 4. Incident during the labeling

On 2027-01-01 the orchestrator started batch 7 in the same turn in which it answered a chat message of the owner. Claude Code passed the message on to all 100 labelers. The collection check refused the sessions, so none of these answers entered the run, and the pipeline stopped. After the owner's decision and a clean test with a made-up message, the 100 records were labeled again with all checks unchanged. The reviewer of the results confirmed with separate code that no used session contains a passed-on message (1,008 stored sessions). Details: [results report](../../reports/implementation/histor_data_screening_results.md), section 5.

Claude was asked again for 102 records for which an answer had been written: these 100, and the 2 with a broken isolation.

## 5. Open findings and required later work

No finding of the reviews of this activity is open. REV-001, REV-111 and REV-112 of Activity 03.06 (P3) stay open, as its [acceptance record](phase03_activity_0306_acceptance_record.md) says.

| When | Requirement |
|---|---|
| Before another batch | A new decision of the owner |
| Before any validation or test record is labeled | Dr. Sadaf's agreement, and the owner's approval of the sample sizes (ADR 010 item 4) |
| Activity 03.08, before any reference sample is selected | Read all **five** exposure register files; count the priority routes among the 203 excluded targets and report the count; refuse the nine excluded groups, with a test |
| Later phases | Keep the 40 `held_back` updates and the 1 `uncertain` update of this batch out of the legitimate examples. Decide and report whether `standard_finding` is used for training |

## 6. Accepted limitations and residual risks

- **No person labeled or checked a record.** Claude wrote the tools, labeled, and reviewed the work.
- **Presumed legitimate is not proven legitimate.** It means that Claude and the scanner found no reason to exclude the update. Updates in the group `standard_finding` have a standard scanner route. Most have an advisory finding after the update. Some have only a finding that the update removed, or only hidden characters.
- **Mostly legitimate examples.** Claude found no M in 1,100 labeled updates. Malicious examples have to come from the attack data of a later phase. The results cannot tell whether the updates are all ordinary or whether Claude missed something.
- **Not a representative sample.** The draw favors variety across groups, so its counts do not describe all HISTOR updates.
- **Long definitions are missing.** 495 of the 7,186 remaining training updates are over the size limit and stay unlabeled.
- **Hidden characters.** The 9 updates with changed hidden characters come from one protected group.
- **No Claude baseline.** Claude must not be scored as a detector against labels that Claude produced.
- **Weaker isolation.** Each labeler session also held Claude Code's own system text, both `CLAUDE.md` files, a short Git status and service notes.
- **One batch was labeled again** after the incident in section 4.

## 7. Scope

This acceptance does not start Activity 03.08. If the owner later disagrees with a result, a dated correction is added; the closed records are not rewritten.
