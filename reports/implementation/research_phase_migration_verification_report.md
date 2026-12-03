# Research phase migration verification report

## Scope and status

Generated 2026-12-02 against repository revision `1b85671` plus the correction
set later committed as `232e904`, and updated 2026-12-03 for the re-review
corrections (see the closure report). Status: **ready for independent
re-review; not self-approved**. This is repository-maintenance evidence only; it
does not approve Activity 03.01 methodology or mark it complete.

The baseline was detached revision `af03df9`. The baseline CLI and corrected
canonical CLI were run against identical immutable local inputs in separate
directories under `/private/tmp`; no existing research artifact was overwritten.

## Actual verification

| Check | Result |
| --- | --- |
| Default test suite (at `232e904`) | 110 passed, 6 opt-in tests skipped |
| Opt-in real-data suite (at `232e904`) | 116 passed, 0 skipped |
| Ruff lint / format | passed / 117 files already formatted |
| Relocated Activity 03.01 artifacts | 43/43 SHA-256 values match pre-relocation values |
| Full-data baseline vs. corrected feasibility run | 10/10 scientific artifacts byte-identical |
| Corrected determinism run | same 10/10 scientific artifacts byte-identical |
| Coverage | not measured in the declared environment (no `coverage`/pytest-cov); the independent review measured it in a scratch environment |

Counts after the 2026-12-03 re-review corrections are in the closure report.
The opt-in suite used `HISTOR_GOLDEN=1` and
`HISTOR_AUDIT_OUT=data/interim/histor/audit-reproduction`. The recorded (not
accepted: Activity 03.01 is not yet accepted) Activity 03.01 output hashes are in
the correction closure report. Manifest comparison normalized only the documented `step08_source` to
`eligibility_source` rename, equivalent absolute/relative input-path spelling,
and execution-specific `git_revision` and `working_tree_status` fields.

## Integrity and historical evidence

The ignored `data/interim/histor/step09_0/` directory was moved to
`data/interim/histor/labeling_feasibility/`; the legacy directory no longer
exists. The r4 generated report received its descriptive filename without a
content change. Existing manifests, including their historical `step08_source`
key and original paths, were not edited. The full original-to-canonical mapping
is in `docs/research/research_phase_migration_mapping.csv`; narrow exceptions
are in `docs/research/research_phase_migration_historical_exceptions.csv`. The
durable per-file pre/post relocation hash table is Appendix A of
`reports/reviews/research_phase_migration_final_review.md`; the original
scratch list (`/private/tmp/step09_0_before_sha256.txt`) is not durable.

The two historical implementation reports now retain their original commands,
paths, and terminology with a separated migration annotation. The external
`05_revision_substance.py` provenance comment was restored at `232e904`. The
frozen Phase 02 report-template sentence was **not** correctly restored at
`232e904` (it emitted "validation validation"); it was corrected on 2026-12-03
and is now pinned by SHA-256 against the accepted manifest's
`working_code_sha256`.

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
