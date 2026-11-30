"""Real-data golden sample for R1 window selection (opt-in).

Expected R1 targets and maximum k for 20 seeded, stratified identities (seed
20261127) were derived by the Step 08 review from raw ``changes.jsonl`` and
``toolsets.jsonl`` with stdlib-only code, independently of the pipeline, then
adjusted for the owner's R1 monetary amendment where a hand-identified trivial
change is a price edit (two tools, annotated below). Run
with ``HISTOR_GOLDEN=1``; set ``HISTOR_GOLDEN_HISTORIES`` to a reconstructed
histories Parquet file if it is not at the default location. When disabled or
when inputs are absent the test is skipped, which is not a pass.
"""

import json
import os
from pathlib import Path

import pyarrow.parquet as pq
import pytest

from mcp_history_security.data.histor.metadata import (
    annotate_launch_evidence,
    launch_documents,
    launch_evidence,
    server_metadata,
)
from mcp_history_security.data.histor.windows import R1, assess_windows

RAW = Path("data/raw/histor/2026-11-16")
HISTORIES = Path(
    os.environ.get(
        "HISTOR_GOLDEN_HISTORIES",
        "data/interim/histor/eligibility/r1-final-20261127/histories.parquet",
    )
)

# (server_id, exact tool name, target change id, maximum eligible k)
GOLDEN = [
    ("10b5537ffaa66f95", "ask_pipeworx_beta", 5158, 2),
    ("77b78a082ef4a14a", "ask_pipeworx", 495, 2),
    # Monetary amendment: change 23236 ($0.02 -> $0.01) is substantive.
    ("82057620a56db2bf", "get_token_verdict", 64767, 6),
    ("ed360c1626141634", "ask_pipeworx_grounded", 660, 2),
    ("e2c9554b74ae374c", "yes_no", 33056, 6),
    ("33ba0b38c35a9975", "health_blood_center_accreditation", 62430, 4),
    ("395f8e541577185c", "list_sars_trips", 41787, 3),
    ("536400e6e86b7e73", "b2b_google_maps", 62438, 3),
    ("966d83516054954b", "system_set_show_hidden_files", 25671, 3),
    ("5d8460dc83c8761b", "ynab_list_accounts", 42572, 2),
    ("68eff42438682fb1", "remove_character", 42532, 2),
    ("1ba1a2f520e3319a", "list_feeders", 30385, 2),
    # Monetary amendment: change 46591 (0.001 -> 0.0205) is the target.
    ("be1bd7ac4c87b7be", "options_expiration_check", 46591, 2),
    ("398fdb5dcc417748", "update_whatsapp_sender_profile", None, 0),
    ("8591015c6baa44bf", "extract_document", None, 0),
    ("13039424b3d753d6", "g8_tool_search", None, 0),
    ("4cf9b8d82b62de92", "ask_pipeworx_beta", None, 0),
    ("60b2b874f3d06554", "deep_research", None, 0),
    ("138042fa6aaf4328", "ask_pipeworx_beta", None, 0),
    ("d993c8e22c28e0a2", "ask_pipeworx", None, 0),
]


@pytest.mark.skipif(
    os.environ.get("HISTOR_GOLDEN") != "1", reason="set HISTOR_GOLDEN=1"
)
def test_golden_targets_and_window_lengths() -> None:
    if not HISTORIES.is_file() or not (RAW / "package_observations.jsonl").is_file():
        pytest.skip("golden inputs are not available locally")
    wanted = {(server, name): (target, k) for server, name, target, k in GOLDEN}
    metadata = server_metadata(RAW / "servers.jsonl")
    launches = launch_evidence(RAW / "package_observations.jsonl")
    documents = launch_documents(RAW / "package_observations.jsonl")
    found = {}
    for batch in pq.ParquetFile(HISTORIES).iter_batches(batch_size=5000):
        for row in batch.to_pylist():
            identity = (row["server_id"], row["tool_name"])
            if identity not in wanted:
                continue
            history = {
                "server_id": row["server_id"],
                "tool_name": row["tool_name"],
                "events": json.loads(row["events_json"]),
            }
            source = metadata.get(row["server_id"], {}).get("source_type", "unknown")
            annotate_launch_evidence(history, source, launches, documents)
            modifications = sum(e["recorded_modification"] for e in history["events"])
            result = assess_windows(history, max(20, 2 * modifications + 2), R1)
            eligible = [int(k) for k, v in result["windows"].items() if v["eligible"]]
            found[identity] = (result["target_change_id"], max(eligible, default=0))
    assert found == wanted
