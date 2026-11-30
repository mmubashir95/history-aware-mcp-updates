# Development environment setup

## Scope and status

Added dependency and verification instructions to AGENTS.md and README.md,
declared approved PyArrow in pyproject.toml, generated uv.lock, and configured
pytest to find the repository's pipeline module. Existing Step 08 work was
preserved. No research data or results were changed.

## Verification

| Check | Result |
| --- | --- |
| `uv sync --group dev` | Passed using a temporary uv bootstrap and cache |
| `uv run --locked pytest` | 6 passed |
| `uv run --locked ruff check .` | Passed |
| `uv run --locked ruff format --check .` | Passed; 28 files checked |

The first pytest invocation failed to import `pipelines`; setting pytest's
repository-root pythonpath resolved it. The system did not have uv, so it was
installed in a temporary directory (`$TMPDIR/histor-uv-bootstrap`, not retained) for verification; a persistent
shell installation remains a separate setup step documented in README.md.

## Reproduction and review

Install uv using the official instructions in README.md, then run
`uv sync --group dev`, `uv run --locked pytest`, and the Ruff commands above.
Review AGENTS.md, README.md, pyproject.toml, and uv.lock. The existing
eligibility changes and tests predate this task and are separate from this
change. No independent review or owner acceptance is claimed.
