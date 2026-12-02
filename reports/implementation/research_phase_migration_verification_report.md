# Research phase migration verification report

## Scope and status

Generated 2026-12-02 against repository revision `1b85671` plus the
uncommitted correction set described in the migration mapping. Status:
**VERIFICATION_INCOMPLETE**. This is repository-maintenance evidence only; it
does not approve Activity 03.01 methodology or mark it complete.

The baseline was detached revision `af03df9`. The baseline CLI and corrected
canonical CLI were run against identical immutable local inputs in separate
directories under `/private/tmp`; no existing research artifact was overwritten.

## Actual verification

| Check | Result |
| --- | --- |
| Focused correction tests | 21 passed |
| Default test suite | 109 passed, 6 opt-in tests skipped |
| Opt-in real-data suite | 115 passed, 0 skipped |
| Ruff lint / format | passed / 116 files already formatted |
| Relocated Activity 03.01 artifacts | 43/43 SHA-256 values match pre-relocation values |
| Full-data baseline vs. corrected feasibility run | 10/10 scientific artifacts byte-identical |
| Corrected determinism run | same 10/10 scientific artifacts byte-identical |
| Coverage | not measured: neither `coverage` nor pytest coverage support is installed |

The full-data comparison used `HISTOR_GOLDEN=1` and
`HISTOR_AUDIT_OUT=data/interim/histor/audit-reproduction` for the opt-in suite.
The accepted scientific-output hashes are recorded in the correction closure
report. Manifest comparison normalized only the documented `step08_source` to
`eligibility_source` rename, equivalent absolute/relative input-path spelling,
and execution-specific `git_revision` and `working_tree_status` fields.

## Integrity and historical evidence

The ignored `data/interim/histor/step09_0/` directory was moved to
`data/interim/histor/labeling_feasibility/`; the legacy directory no longer
exists. The r4 generated report received its descriptive filename without a
content change. Existing manifests, including their historical `step08_source`
key and original paths, were not edited. The full original-to-canonical mapping
is in `docs/research/research_phase_migration_mapping.csv`; narrow exceptions
are in `docs/research/research_phase_migration_historical_exceptions.csv`.

The two historical implementation reports now retain their original commands,
paths, and terminology with a separated migration annotation. The frozen Phase
02 report-template sentence and external `05_revision_substance.py` provenance
comment have been restored and are pinned by migration regression tests.

## Reproduction

```bash
UV_CACHE_DIR=/private/tmp/history-migration-uv uv run pytest -q
HISTOR_GOLDEN=1 HISTOR_AUDIT_OUT=data/interim/histor/audit-reproduction \
  UV_CACHE_DIR=/private/tmp/history-migration-uv uv run pytest -q
UV_CACHE_DIR=/private/tmp/history-migration-uv uv run ruff check .
UV_CACHE_DIR=/private/tmp/history-migration-uv uv run ruff format --check .
```

Full-data comparison requires a detached clone at `af03df9`, the same six
immutable inputs recorded in each manifest, and fresh scratch output
directories. It must not write into `data/raw/` or accepted research outputs.
