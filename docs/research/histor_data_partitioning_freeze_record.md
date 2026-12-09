# Activity 03.03 — HISTOR Partition Freeze Record (v1.0)

**Research location:** Phase 03 — HISTOR Data Labeling / Activity 03.03 — Data Partitioning and Leakage Prevention.
**Artifact state:** `FROZEN_V1_0` (2026-12-09).
**Owner acceptance:** Activity 03.03 accepted on 2026-12-09, conditional on this record's mandatory checks, all of which passed ([acceptance record](phase03_activities_0301_0303_acceptance_record.md)).
**Procedure:** [specification §12](histor_data_partitioning_specification.md).

## 1. Frozen artifact

| Item | Value |
|---|---|
| Location (git-ignored, local) | `data/interim/histor/partitioning/frozen-v1.0-20261209/` |
| Determinism repeat | `data/interim/histor/partitioning/frozen-v1.0-20261209-repeat/` (15/15 files byte-identical) |
| Generated from commit | `4a12d37`; clean tree (`working_tree_status` empty) |
| Command | `uv run python pipelines/histor_data_partitioning.py --config configs/data/histor_partitioning.yaml --output-dir data/interim/histor/partitioning/frozen-v1.0-20261209` |
| `partition_assignments.parquet` SHA-256 | `16772f55fcf11ec2a11b94b4ea265fbf541d755a1aaa46a3648cf29624d547f9` (identical to the approved candidate) |
| `manifest.json` SHA-256 | `864e55fe63b3e6f73e6e42472993899178b47418b04a235dcd7b87708a345c58` (`manifest.json.sha256` verified) |
| Exposure register SHA-256 | `fe18013a6363609bf36e91c344b3b8d228ac944d4fdd7dcd34aae2351be4c929` (61 entries, `APPROVED_BY_OWNER_20261209`) |
| Partitions | train 7,292 / validation 1,563 / test 1,563 targets; protected groups 1,213 / 260 / 260; ratio 70/15/15 under G2+ |

The manifest's `status` field is written by the pipeline as `PROVISIONAL_CANDIDATE_NOT_FROZEN`. The configuration was not edited, so that the verified assignment hash is preserved (spec §12). **This record is the authoritative freeze status.**

### Output hashes (13, all verified against files)

| Output | SHA-256 |
|---|---|
| `distribution_breakdown.csv` | `3fae4183c62bb86b8e7d568bc406e8e089518432dc0090e9e3a658afa4618603` |
| `dominant_placement_sensitivity.csv` | `789eb43dab8c9bfdfe30edf31e65bc2f47b41a9882ee0d2340bb49187d0b874f` |
| `evidence_distribution.csv` | `754d201baf3db19453b64a1cf2942e5b5fb8a46f1637b0a07a1013589ccdb788` |
| `exposure_register_resolved.csv` | `f8885cbf8d973ddd015ee34f5f9b442766571a974833101f2b0d8555727d795e` |
| `g3_sensitivity.csv` | `6893eb57859bdf8bc5d59cfa15117b732a81b63f5967bf8f9197cf2597a00f60` |
| `g3_sensitivity_assignments.parquet` | `b1afb08a537a1e2c84487c0b31f0a6e3af15b8fe28d1f43866040e83f30bf661` |
| `grouping_comparison.csv` | `a113c13caa2680003b9f4f6ac00e32443fdfd9287a26b6dfdd1c9062574020dc` |
| `historical_overlap_audit.csv` | `fc69c3f71dbf34c1de43567dec079a172a00ef6a6c5708174d5c944e8b61e37c` |
| `leakage_audit.json` | `f9d0cbf91c62c92d711ddea5e4e61b9a801afdd0db52cc9eb15d42cad875f315` |
| `objective_deviations.csv` | `272b00b3b53dec2847b9218ca35e570259d215c919c69cb80f8b59fbd2a00bb1` |
| `partition_assignments.parquet` | `16772f55fcf11ec2a11b94b4ea265fbf541d755a1aaa46a3648cf29624d547f9` |
| `partition_statistics.csv` | `24431e4f07f9a18114022302475c0b8b74f23c6ec53cde093e291b0f35581399` |
| `ratio_comparison.csv` | `708f2e83fa48c2fa2d7eb85bf451eb18d6648aecb85ab60e8b2194dbda1165ca` |

## 2. Difference from the approved candidate `provisional-v0.2-20261208-a`

Since `3302900`, the only change to code or configuration is the exposure register's `approval_status` column (`PROPOSED_PENDING_OWNER` → `APPROVED_BY_OWNER_20261209`, 61 rows). Python check: 0 other cell changes. This column passes through the pipeline and does not affect allocation. As expected:
- 12 of the 13 outputs are byte-identical, including `partition_assignments.parquet` and `leakage_audit.json`.
- `exposure_register_resolved.csv` differs only in `approval_status`.
- The manifest differs only in the register hash, `git_revision`, the `approval_status` of materially exposed entries, that output hash and `working_tree_status` (now empty).

Assignment-neutral; reviewed under spec §12 step 3.

## 3. Mandatory checks (2026-12-09)

| Check | Result |
|---|---|
| Leakage hard checks (`leakage_audit.json`, selected 70/15/15) | 30 PASS, all with value 0; 4 `NOT_YET_CHECKABLE` non-blocking future checks (attack template, loader, feature exclusion, pilot pool); 0 blocking failures. All ratio candidates and the G3 sensitivity candidate: hard checks passed |
| Independent validation utility (`notebooks/histor/histor_data_partitioning_independent_validation.py`) | Exit 0. Every spanning, duplicate, missing and unexpected count is 0, as is the history-hash count; material targets outside train 0; declared groups equal the independent components; identity sets equal; manifest inputs, outputs and external checksum match |
| Manifest verification | 13/13 output hashes and the external checksum match |
| Reproducibility | Repeat run: 15/15 files byte-identical |
| `uv run pytest -q` | 184 passed, 6 skipped (golden-gated) |
| `HISTOR_GOLDEN=1 HISTOR_AUDIT_OUT=<external stage2_histor_audit/out> pytest -q -rs` | 190 passed, 0 skipped |
| `uv run ruff check .` | Pass |
| `uv run ruff format --check .` | 1 pre-existing hit: the Python snippet inside `reports/implementation/histor_labeling_methodology_codebook_corrections.md` (since `c1cda6f`). No source file; not blocking |

## 4. Governance after freeze

- Spec §9 governs any change: an exceptional revision needs owner approval, a new partition version, a manifest and an independent review. Result-driven repartitioning is prohibited.
- Pilot and methodology development use training groups only, and every inspection is registered (03.02 §10.1).
- Constructed samples inherit their source-history partition.
- Disclosed limitations: spec §4.1 and the acceptance record §4.
