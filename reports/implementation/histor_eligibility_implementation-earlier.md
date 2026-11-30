# Step 08 implementation — incomplete

## Scope and status

Only an initial structural-window helper and five unit tests have been written.
The source reconstruction and preliminary full-data assessment now exist, but
the offset-index history reproduction, final artifact verification, refreshed
research report and manifest remain incomplete. This is not yet ready for
independent review or research use.

## Assessment and assumptions

The November 16 snapshot is present in `data/raw/histor/2026-11-16` and the
previous audit remains outside the repository at the researcher's supplied
location. The prior history script filters unknown states before counting
revisions; its index truncates hashes and normalizes names. Its results require
separate reconciliation rather than use as verified continuity evidence.
The new helper assumes its input is already ordered and classifies substantive
events upstream; neither assumption is currently enforced by a pipeline.

## Changes and verification

| Check | Result |
| --- | --- |
| `PYTHONPATH=src python3 -m unittest discover -s tests/unit -p test_eligibility.py -v` | 4 passed |
| `uv run pytest` | Not run: `uv` not installed |
| `python3 -m pytest -q` | Not run: pytest not installed |
| Full dataset and reproducibility | Not run |
| `UV_CACHE_DIR="$TMPDIR/histor-uv-cache" uv run --locked pytest` | 7 passed |
| `UV_CACHE_DIR="$TMPDIR/histor-uv-cache" uv run --locked ruff check .` | Passed |
| `UV_CACHE_DIR="$TMPDIR/histor-uv-cache" uv run --locked ruff format --check .` | Passed |

Changed `src/mcp_history_security/data/histor/eligibility.py`; added
`tests/unit/test_eligibility.py` and this report. Review the working-tree diff
and untracked test file together. No research counts were generated.

## Remaining work and risks

The initial helper has since been connected to source-derived histories and
extended with window reference, launch, scanner, annotation and field checks.
The verification table above preserves the earlier environment failures; `uv`
and the project dependencies are now available. No source data were modified
by these checks. There is no Claude review verdict.

The latest change preserves an earlier substantive reversion when the earlier
state has the same reference as the target predecessor; a regression test covers
the A → B → A → C sequence. This does not establish full window correctness.

## Continued work

Added a source-validation module, unit tests, a working definitions decision
record, and a persistent checklist. The full snapshot validation parsed all
manifest-listed JSONL files and matched their declared row counts. It verified
the SHA-256 of the uncompressed pattern and record JSON files. The available
JSONL files are decompressed, so their computed hashes are recorded separately
and are not claimed to match the manifest's compressed-file hashes. For example,
toolsets had 166,645 rows and changes had 126,105 rows. Reproduce using
`uv run python pipelines/prepare_histor.py --config configs/data/histor.yaml --validate-source`.
The full eligibility pipeline and results remain incomplete.

The new source-change parser independently counted 215,945 distinct exact
`(serverId, tool name)` pairs with modifications and 544,244 modification
events, matching the two original audit references. The count used
`Counter((e.server_id, e.tool_name) for e in modifications(path))`; this
population count is not an eligibility result.

A first reconstruction produced 215,945 histories and 1,915,430 recorded
server-transition entries containing 544,244 modifications. A follow-up audit
found six schema changes for which Python equality treated different JSON
values as equal. Revision comparison was corrected and reconstruction is being
repeated from the existing index. First-pass eligibility and statistics are
provisional and must not be reported as final research findings.

The original audit scripts 04 and 05 were rerun against the local snapshot in
`data/interim/histor/audit-reproduction`, using the previous audit's existing
index and modification-count inputs read-only. Script 04 reproduced 27,228
tools with at least four distinct definitions and 27,106 after its flapping
rule. Script 05 reproduced 20,112 tools with at least three substantive
revisions (reported as four versions) and 228,627 trivial modification events.
Those scripts use their original counting and triviality rules; the figures
are not sequential stages of the new window eligibility funnel.
The original full-rescan linkage script was also rerun in the isolated audit
directory and reproduced 403 newly introduced block-tier finding instances
under its original rule/location matching and touched-tool population.

## Offset index and measured checks

The earlier 7.3 GB index stored copied definition text. It was replaced in the
project by a 290 MB index containing raw-file offsets, ordinals and full hashes.
The new index and earlier index matched on all 1,809,885 indexed definition
rows and occurrence counts. The index's recorded source hashes matched the
source baseline; 100 offset lookups were checked directly against raw records.
The earlier index was moved to `$TMPDIR/histor-step08-legacy-definitions-31d13d9f.sqlite` (temporary, not retained)
and restricted to owner access. It is recoverable while that temporary file
exists and can be removed by system temporary-file cleanup. Its SHA-256 is
`31d13d9f62c0846f69fb763c564a8c8a5096462ce8c8d4f9f625a5383d58adc0`.

A full history reconstruction using the earlier index was repeated and all
215,945 Parquet records matched the first pass. `/usr/bin/time -p` reported
177.52 seconds wall time for that run. Full reconstruction and field-coverage
comparisons using the offset index were then started. Both offset-based
field-coverage runs completed and each matched all 723,128 selected-state
records produced with the earlier index. The offset-based full-history
reconstruction comparisons remain in progress.

The corrected assessment was repeated and all 215,945 records matched; the
leakage-cluster stage was repeated and all 215,945 membership records matched.
The offset index was also used to reproduce the full cluster table, again
matching all 215,945 records. These checks do not yet establish full end-to-end
reproducibility for every output and do not constitute independent review.

On a selected 3,000-lookup workload, a 32-entry cache took 13.62 seconds and a
subsequent 256-entry cache took 0.46 seconds; order and warm filesystem cache
make this a local diagnostic, not a general performance claim. A later run with
the byte-bounded cache took 0.42 seconds for the same lookup count. The cache
limit counts serialized source bytes; decoded objects and benchmark input
extraction consumed additional memory. The benchmark process reported a peak
RSS of 2,610,348,032 bytes including its input extraction, not just the cache.
