# Corrections Report: Activity 03.06 Labeling Pilot, Part A

**Task ID:** `histor_labeling_pilot`. **Date:** 2026-12-30. **Location:** Phase 03 / Activity 03.06, Part A.

**Base:** uncommitted change set on `374f604638b265721105db00decf8e3d4e6eb4b1`. **Answers:** the [review](../reviews/histor_labeling_pilot.md) (APPROVED, five P3 findings).

**Status:** REV-005 is corrected and self-tested. It needs a new independent review. The earlier approval covers the code before this change.

## 1. Round 1

| Finding | Action |
|---|---|
| REV-005 (a), (b) | Corrected |
| REV-001, REV-002, REV-003 | **Not changed.** Each needs an owner decision |
| REV-004 | **Not changed.** Waits for codebook v1.0, as the reviewer recommends |

### REV-005 (a): reason for an agreed U

- **Change:** when both reviewers say U for different reasons, `settled_labels` now stores both reasons, first reviewer first, for example `insufficient_evidence/equivalence_unclear`. The `first_labels` column of `records.csv` uses the same separator. Equal reasons are stored once, as before.
- **Effect:** only the `uncertainty_reason` column. The label, the basis and all rates stay the same. The two reasons do not send the record to settling, because P-03 does not ask for that.
- **For readers of `records.csv`:** this column can now hold two codebook values.
- **Test:** `test_agreed_uncertain_labels_keep_two_different_reasons`, with different and with equal reasons.

### REV-005 (b): loading a damaged backup

- **Change:** `loadFile` checks the form of the file before it uses it. A wrong form gives the existing message "This file is not a valid export." and leaves the answers as they are.
- **What is checked:** the file is an object with `export_type` and a list of `judgments`; each judgment is an object with a number of minutes; its list fields are lists. This goes a little beyond the two reproduced cases, because a damaged judgment inside the list caused the same kind of failure. Incomplete backups still load.
- **Test:** `test_damaged_backup_is_refused_with_a_message`, eight damaged files, including `null` and an export without `judgments`. It checks the message, the kept answer and that no script error occurs.

### Files

All other files that the review pinned are unchanged.

| File | Change | SHA-256 |
|---|---|---|
| `src/mcp_history_security/data/histor/labeling_pilot_review.py` | Part (a) | `5f3579f49562cb2f0a5c1da72fef55d97def75374034770351d8124976334de0` |
| `src/mcp_history_security/data/histor/labeling_pilot_page.js` | Part (b) | `1d91d09874e5b741841857b8b44e328b22236f52fac64311d1df66cc4d6ee395` |
| `tests/unit/test_histor_labeling_pilot_review.py` | One test added | `2801d91d064d91302e4e26038d2187d3102d2219b8aafcf292fae41414de8ceb` |
| `tests/integration/test_histor_labeling_pilot_browser.py` | One test added | `1822f303eb09620fa296d34c570fc8120f5dd05303a6e9bc1d02b3c3eaead484` |
| `tests/integration/test_histor_labeling_pilot_real_data.py` | Reads r4 instead of r3; no expected value changed | `35af5b0c3ca2a9b6bfb6a17a797f0c4501ef4be679e66e5e940c98bfdf216628` |

## 2. Rebuilt outputs (r4)

The page script is part of both pages, so they changed. Every manifest also records the hashes of the pilot code, so all r3 folders were rebuilt as one consistent set.

All folders are under `data/interim/histor/labeling_pilot/`. **r4 replaces r3. Never mix the two:** the commands reject files that belong to another sample manifest.

| Folder | SHA-256 of `manifest.json` |
|---|---|
| `SEALED-DO-NOT-OPEN-sample-r4-20261230` | `29aaf801ffb3475148db955bba043bdbbbc9e768763ddcec3c24e0a3e9a7cda1` |
| `SEALED-DO-NOT-OPEN-sample-r4-20261230-repeat` | `29aaf801ffb3475148db955bba043bdbbbc9e768763ddcec3c24e0a3e9a7cda1` |
| `SEALED-DO-NOT-OPEN-requests-r4-20261230` | `8fd59dc3214e62e7c914aab07ad5b3e2130c26c5ebcfb4a9b32606e9c749c8d8` |
| `pages-r4-20261230` | `67f942ac78b18b9bb7caebe671456088867842ac81a1bc51ec9c1f06f538418e` |
| `eligibility-exposure-check-r4-20261230` | `7f41775ec809c4a7fc2fe4b926d7e39f1afb0a8ab9c5e69e4e2f6aa5e3c92090` |

| Page file in `pages-r4-20261230` | SHA-256 |
|---|---|
| `labeling_R1.html` | `b9b62c1758b2939844ca7e0ebda3fd29e5a5c4608cebe9144e5367b0ce5b6728` |
| `labeling_R2.html` | `5373c40b9c43931853e49b365bfdb04d21142833199057b22d817d9b026e7dd9` |
| `page_records.json` | `7d7ee8c2b2d813e0ad35c5e6b9ce48fb30219e433f8b0b45b79edb9251c5bef2` (same as r3) |

**Comparison with r3**

- The same 100 records are selected. `sample.jsonl` is byte-identical (`c0c3c6a82ce44220fa64973c1cd240b9fc85363f441de06a51d8e67b1605c608`).
- Every other data file is byte-identical, including the requests. Only the manifests and the two HTML files differ.
- The manifests differ only in code hashes, and in the hashes and page build IDs that follow from them. The code hashes that differ are those of the two changed source files.
- The data inside each page, including the record order, equals r3 except for the page build ID.
- The proposed register still equals `configs/labeling/histor_labeling_pilot_exposure_register.csv`.

### Which folder each later step uses

| Step | Folders |
|---|---|
| Reviewer R1 or R2 labels | Only the own file, `labeling_R1.html` or `labeling_R2.html`, in `pages-r4-20261230` |
| `lock` | `--page-dir pages-r4-20261230` |
| `settling-page` | `--sample-dir SEALED-DO-NOT-OPEN-sample-r4-20261230`, `--requests-dir SEALED-DO-NOT-OPEN-requests-r4-20261230`, `--page-dir pages-r4-20261230` |
| `lock-adjudication` | `--page-dir`: the settling folder that `settling-page` creates |
| `assess` (only after Gate B and both locks) | `--requests-dir SEALED-DO-NOT-OPEN-requests-r4-20261230` |
| `analyze` | The same sample, requests and pages folders as `settling-page` |

Section 3.3 of the [implementation report](histor_labeling_pilot.md) still says "Use only the r3 folders". This section replaces that sentence.

## 3. Verification

| Check | Result |
|---|---|
| New tests on a copy of the approved code | 9 failed as expected (8 for part b, 1 for part a); the other 92 tests in the two files passed |
| The same two files on the corrected code | 101 passed |
| `uv run --locked pytest -q` | 626 passed, 18 skipped (before: 625 and 18) |
| `HISTOR_GOLDEN=1 HISTOR_PILOT=1 uv run --locked pytest -q`, real-data tests on r4 | 640 passed, 4 skipped (before: 639 and 4) |
| Channel tests with the SDK and browser tests with Chromium, separate environment | 57 passed (before: 49) |
| Real r4 pages in offline Chromium, counts only | 100 records on each page; 0 display mismatches, 0 active elements from tool text, 0 outside requests, 0 script errors |
| `ruff check .` | Passed |
| `ruff format --check .` | The 1 known hit, `histor_labeling_methodology_codebook_corrections.md` |
| `uv lock --check` | Passed |
| Eight read-only files listed in the run log | All hashes match |
| Git | All five r4 folders are ignored; nothing committed, pushed or deleted |

The four skips in the second full run are the browser file and two SDK tests, which passed in the separate run, and one older test that needs `HISTOR_AUDIT_OUT`.

**Not run:** the real Claude service, and browsers other than Chromium. No human judgment was created, no request was sent, and no record text was displayed.

## 4. Open

| Finding | Needed |
|---|---|
| REV-001 | Owner: accept the CSV file as the place for historical paths, or approve exceptions |
| REV-002 | Owner: decide that codebook v1.0 names all three register files |
| REV-003 | Owner: keep the unweighted rows with intervals, or remove the intervals |
| REV-004 | Correct the row numbers in codebook v1.0 |
| REV-005 | Independent re-review of this change and of the r4 folders |
