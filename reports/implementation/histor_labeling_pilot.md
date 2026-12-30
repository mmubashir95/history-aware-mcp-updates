# Implementation Report: Activity 03.06 Labeling Pilot, Part A (Preparation)

**Task ID:** `histor_labeling_pilot`. **Date:** 2026-12-30. **Status:** built and self-tested; independent review and Gate B are pending.

**Base revision:** `374f604638b265721105db00decf8e3d4e6eb4b1` on `main`. Nothing is committed. The review covers the working-tree changes listed in section 2.

**Implements:** the [plan](histor_labeling_pilot_plan.md) for the [specification](../../docs/research/histor_labeling_pilot_specification.md) (SPEC). Owner answers are in the [run log](histor_labeling_pilot_run_log.md).

## 1. Result

- The pilot sample, Claude's request package and two labeling pages exist. The pages are for 100 training records.
- Selection ran twice into different folders and gave identical files.
- No person has labeled a pilot record. No request was sent to Claude. All judgments and answers used in tests are invented and marked as made up.
- **Not run:** the headless Claude Code check, because no `claude` command is installed. The Messages API was tested with stub clients only, not with real Claude.
- Nine deviations from the plan are listed in section 4. The first one needs a decision from the reviewer or the owner.

## 2. Changes

| Area | Files |
|---|---|
| Code, in `src/mcp_history_security/data/histor/` | `labeling_pilot_sample.py`, `labeling_pilot_page.py` with `.html`, `.css` and `.js`, `labeling_pilot_review.py`, `labeling_pilot_channel.py`, `labeling_pilot_analysis.py` |
| Command line | `pipelines/histor_labeling_pilot.py` |
| Settings, in `configs/labeling/` | `histor_labeling_pilot.yaml`, `histor_labeling_pilot_phase_02_files.csv`, `histor_labeling_pilot_practice.json`, `histor_labeling_pilot_exposure_register.csv`, `histor_llm_assessment_v0_2.yaml`, `histor_llm_assessment_prompt_v0_2.md` |
| Documents | Codebook v0.4 (new file), this report, [progress tracker](../../docs/research/research_progress.md) |
| Tests | Five unit test files `tests/unit/test_histor_labeling_pilot_*.py`, `tests/integration/test_histor_labeling_pilot_browser.py`, `tests/integration/test_histor_labeling_pilot_real_data.py`, `tests/pilot_support.py` |
| Dependencies | `pyproject.toml` and `uv.lock`: optional group `assessment` with `anthropic>=2,<3` (P-01) |

Accepted code, codebook v0.3, the frozen split, both accepted registers, the 03.04 dataset and the raw data are unchanged.

## 3. Data results

### 3.1 Exposure check (SPEC §3.2)

| Found | Servers | Compared with SPEC |
|---|---:|---|
| Unregistered, by change ID | 9 | Same nine IDs |
| Unregistered, by cluster ID | 2 | Same two IDs |
| Unregistered, by tool name only | 1 | Not in SPEC |

The extra one is server `19e971410e6564ea` (training). ADR 004, line 44, uses the word `seed`, which is also the name of a tool on that server. It looks like an ordinary word. I did not register it.

### 3.2 Sample reconciliation

| Count | Result | SPEC §3.3 |
|---|---:|---:|
| Training targets | 7,292 | 7,292 |
| Excluded for material exposure | 1,128 in 20 groups | — |
| Frame | 6,164 in 1,193 groups | 6,164 in 1,193 groups |
| Stratum populations, (i) to (vi) | 37 / 141 / 95 / 1,437 / 286 / 4,168 | Same |
| Sampled, (i) to (vi) | 15 / 15 / 10 / 15 / 10 / 35 | Same |
| Different protected groups in the sample | 91 | — |
| Requests above 60,000 characters | 6 of 100 | Kept in the sample (Q-05) |

The six long requests will be labeled by people and stay `not_run` for Claude.

### 3.3 Generated folders

All are under `data/interim/histor/labeling_pilot/`, which Git ignores. **Use only the r3 folders.**

| Folder | SHA-256 of `manifest.json` |
|---|---|
| `SEALED-DO-NOT-OPEN-sample-r3-20261230` | `43b467be793de8f13b90d4dc2d99746d3b9d55067627985e937c1c78fb4a7db5` |
| `SEALED-DO-NOT-OPEN-requests-r3-20261230` | `24e744dbdd0de26d4b6245bdbae3b355aafbdd291e51d5e65384bf8e503843c6` |
| `pages-r3-20261230` | `48aef0fb67d227930dcfad8f1326b5d2f0d4c863f91593fea0bea472ac46e791` |
| `eligibility-exposure-check-r3-20261230` | `1be1804772eeda0557824925d53293a5ff012b0e4871f98cfbd99c1a8bff41a9` |

- `sample.jsonl` has SHA-256 `c0c3c6a82ce44220fa64973c1cd240b9fc85363f441de06a51d8e67b1605c608`.
- r1 and r2 were made with earlier code. In r1 the exposure check missed a table that is indented inside a list, so it found no change IDs. The parser was fixed and has a test. r3 followed the renaming in deviation 1.
- The selected records are byte-identical in r1, r2 and r3. The old folders remain because deleting was not allowed.
- `trial-r1-rebuild-*` holds the rebuild for AC-03.

## 4. Deviations from the plan

1. **Names of historical files.** An existing test forbids legacy Step names in active code and YAML. Its list of exceptions needs owner approval, so I did not change it. My code says "eligibility" instead, and the command is `eligibility-check`, not `step08-check`. The paths of the 28 documents and the definition index are in a pinned CSV file. That test does not scan CSV files, and the accepted registers cite historical paths in the same way. *If the owner prefers these paths in the YAML file, two or more exception entries need approval.*
2. **Change IDs.** The plan matches numbers in columns headed "Change". Other tables use this heading for ordinary counts, so the code also requires a tool name in backticks after the number.
3. **Settling page.** `run_settling_page` is in the review module, not the page module, to avoid a circular import.
4. **Cited fields.** Reviewers can cite only listed changed fields. Claude's accepted contract also allows related paths.
5. **Rules added where CB §12 is silent.** At least one behavior is required. An ordinary change has the category `not_applicable`. An ineligible record must be escalated. `none` cannot be combined with a weakness. Reason `context_unavailable` needs a context request, as in Claude's contract.
6. **Rule R-EV is not shown on the page**, because it is about automated evidence that reviewers must not see.
7. **Agreement over all 100 records.** SPEC forbids pooling strata without weights. The tables give each stratum, a weighted frame estimate, and an unweighted row marked "describes the sampled records only". The false-L and uncertain rates have no unweighted row.
8. **Tracker.** Updated now, as the task asked. The plan had it at close-out.
9. **Shared test helper.** `tests/pilot_support.py` was not in the plan.

## 5. Verification

| Check | Result |
|---|---|
| Baseline, `uv run --locked pytest -q` | 317 passed, 6 skipped |
| Now, same command | **625 passed, 18 skipped** |
| Baseline, `HISTOR_GOLDEN=1` | 322 passed, 1 skipped |
| Now, `HISTOR_GOLDEN=1 HISTOR_PILOT=1` | **639 passed, 4 skipped** |
| Channel tests with the real SDK 2.25.0, and browser tests with Chromium | 49 passed |
| `ruff check .` | Passed |
| `ruff format --check .` | 1 known hit, the same file as in the baseline |
| 13 read-only files | All hashes unchanged |
| Trial r1 rebuilt | 10 of 10 data files identical |
| Two selections, `diff -r` | Identical |
| Real pages in an offline browser, automated, counts only | 100 records each, 0 requests, 0 script errors, 0 active elements from tool text |
| Context rule on all 100 records, counts only | No item dated after its target |
| Rehearsal on invented records: export, lock, assess, retry, settle, analyze | Gave the known result |
| Headless Claude Code (`claude --help`, fresh context, leaks, model ID) | **NOT RUN**: no `claude` command |
| Six fixtures through real Claude (Q-06) | **NOT RUN**: waits for Gate B |

The four remaining skips are the browser file and two SDK tests, which passed in the separate run above, and one older test that needs `HISTOR_AUDIT_OUT`.

The SDK tests use the real client with an invented server inside the test process. They confirm the exact request body, the streamed answer, the reported model and the request ID. They do not show how the real service behaves.

## 6. Acceptance criteria

These are my own results. The reviewer decides whether each criterion is met.

| AC | Evidence | State |
|---|---|---|
| 01, 02 | Rendering test for each character class; prompt diff shows the title and one sentence | Done |
| 03 | Hash tests; trial r1 rebuild | Done |
| 04 | Section 3.1. The Q-02 answer was in the run log before selection | Done |
| 05 | Missing and changed register, for both files | Done |
| 06, 07, 09 | Unit tests; real-data tests against the frozen split and both registers | Done |
| 08 | Identical runs; cap, row order and stratum independence tests | Done |
| 10 | Manifest test | Done |
| 11 | 100 pilot rows and 9 eligibility rows; join, columns and hashes tested | Done; rows are `PROPOSED_PENDING_OWNER` |
| 12, 13, 17 | Browser tests | Done in Chromium only |
| 14, 16 | Search of the real pages; order test | Done |
| 15 | One case per rule, run in Python and in the page script with equal results | Done |
| 18 | Practice cases checked against the catalog; practice files rejected by lock and analysis | Done |
| 19 | One negative test for each defect; locked copy is byte-identical | Done |
| 20 | Stub client and real SDK with an invented server | Done except the fixture run at Gate B |
| 21, 22 | No client before both locks; one test per result type | Done |
| 23 | v0.3 hash; change table V04-01 to V04-12 | Done; reviewer maps the diff |
| 24 | Known values, SPEC §3.7 intervals, two published alpha examples, empty and one-class cases | Done |
| 25 | `git check-ignore` on all r3 folders and both annotation folders | Done |
| 26 | Section 5 | Done |
| 27 | No lock, response or assessment folder for the pilot exists | Done |

## 7. Limitations and open points

- **The locks and sealed folders depend on conduct.** Anyone with the files can open them. Record the hashes in the run log.
- **Reviewers should open only their page file.** The proposed register in Git lists the 100 sampled targets, without strata.
- **Other browsers are untested.** Each reviewer should check saving and export during practice.
- **Second register file.** Codebook v0.4 does not mention the pilot's own register file, because SPEC §3.9 limits its changes. This belongs in v1.0.
- **R1 and R2 are placeholders** until Gate B names the people. Changing the names means building the pages again.
- **The accepted ingest names Activity 03.05** in its manifests, because that code is unchanged. The pilot also imports its private helper `_protocol_summary`.
- **Small groups make bootstrap intervals rough.** The exact interval is the main one when no error is seen.
- **Model identity.** The run stops if another model answers. If the service reports no model, the log says so.
- **Seen by the implementer.** Line 143 of the hand-check table, with a tool name and a price fragment, was displayed during the document work. One failed test printed the hashes and digests of one sampled record, without its stratum, name or text. Test output now hides records. No definition text of a pilot, validation or test record was displayed.
- **Left on the computer.** Chromium for Playwright is in the user cache, `~/Library/Caches/ms-playwright`.

**For Gate B:** independent review; the two reviewers; approval of the 109 register rows; API access and the 30-day data retention; approval of the fixture run (Q-06); Q-11 and Q-12.

## 8. Reproduce

Use new output folders; existing ones are refused.

```bash
P=data/interim/histor/labeling_pilot
RUN="uv run --locked python pipelines/histor_labeling_pilot.py"
$RUN eligibility-check --output-dir $P/<new-check>
$RUN sample --output-dir $P/SEALED-DO-NOT-OPEN-<new-sample>
$RUN requests --sample-dir <sample> --output-dir $P/SEALED-DO-NOT-OPEN-<new-requests>
$RUN pages --sample-dir <sample> --requests-dir <requests> --output-dir $P/<new-pages>

uv run --locked pytest -q
HISTOR_GOLDEN=1 HISTOR_PILOT=1 uv run --locked pytest -q
# In a separate environment, so that the project environment stays unchanged:
UV_PROJECT_ENVIRONMENT=/tmp/pilot-venv uv run --locked --group assessment --with playwright \
  sh -c "playwright install chromium && pytest -q \
  tests/unit/test_histor_labeling_pilot_channel.py \
  tests/integration/test_histor_labeling_pilot_browser.py"
```

In zsh, `$RUN` needs `${=RUN}`. The commands print counts only. `fixture-check` and `assess` contact Claude and cost money; do not run them before Gate B.
