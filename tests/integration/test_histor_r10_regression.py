"""R10 regression on the real snapshot (opt-in with ``HISTOR_GOLDEN=1``).

Asserts the stage-2 audit counts that the pipeline's own functions reproduce:
05's substantive-revision counts from raw change summaries, and 04's
distinct-version counts from reconstructed histories. A skip is not a pass.
"""

import json
import os
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq
import pytest

from mcp_history_security.data.histor.output import ratio_flapping_04
from mcp_history_security.data.histor.revisions import monetary_basis, trivial_05

RAW = Path("data/raw/histor/2026-11-16")
HISTORIES = Path(
    os.environ.get(
        "HISTOR_GOLDEN_HISTORIES",
        "data/interim/histor/eligibility/r1-review-fixes-20261127/histories.parquet",
    )
)
AUDIT_OUT = os.environ.get("HISTOR_AUDIT_OUT")
pytestmark = pytest.mark.skipif(
    os.environ.get("HISTOR_GOLDEN") != "1", reason="set HISTOR_GOLDEN=1"
)


def test_stage2_05_counts_reproduce() -> None:
    if not (RAW / "changes.jsonl").is_file():
        pytest.skip("raw snapshot not available locally")
    substantive: Counter = Counter()
    modifications = trivial = 0
    tools = set()
    with (RAW / "changes.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            record = json.loads(line)
            for item in json.loads(record["summaryJson"]).get("modified", []):
                modifications += 1
                tools.add((record["serverId"], item["tool"]))
                if trivial_05(item.get("fields") or {}):
                    trivial += 1
                else:
                    substantive[(record["serverId"], item["tool"])] += 1
    assert len(tools) == 215_945
    assert modifications == 544_244
    assert trivial == 228_627
    assert [
        sum(value >= k for value in substantive.values()) for k in (1, 2, 3, 4, 9)
    ] == [208_115, 46_206, 20_112, 10_869, 1_806]


def test_stage2_04_distinct_version_counts_reproduce() -> None:
    if not HISTORIES.is_file():
        pytest.skip("reconstructed histories not available locally")
    at_least_four = non_flapping = 0
    for batch in pq.ParquetFile(HISTORIES).iter_batches(batch_size=5000):
        for row in batch.to_pylist():
            events = json.loads(row["events_json"])
            distinct = {
                event[key]
                for event in events
                for key in ("before_hash", "after_hash")
                if event[key] is not None
            }
            if len(distinct) >= 4:
                at_least_four += 1
                non_flapping += not ratio_flapping_04(events)
    assert (at_least_four, non_flapping) == (27_228, 27_106)


def test_stage2_block_tier_counts_reproduce() -> None:
    """R10: 403 new block-tier WARDEN instances on 372 tools (REV-029)."""
    if AUDIT_OUT is None:
        pytest.skip("set HISTOR_AUDIT_OUT to the stage-2 audit out directory")
    instances: Counter = Counter()
    tools: dict[str, set] = {"added": set(), "modified": set()}
    path = Path(AUDIT_OUT) / "03_scanner_candidates_full.jsonl"
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            record = json.loads(line)
            if (
                record["scanner"] == "WARDEN"
                and record["status"] == "NEW"
                and record["tier_or_severity"] == "block"
            ):
                kind = "added" if record["tool_change"] == ["ADDED"] else "modified"
                instances[kind] += 1
                tools[kind].add((record["serverId"], record["tool"]))
    assert (instances["added"], instances["modified"]) == (234, 169)
    assert len(tools["added"] | tools["modified"]) == 372


def test_report_method_text_states_monetary_amendment() -> None:
    """REV-024/REV-033: the generated report describes R1 with its amendments."""
    report = HISTORIES.parent / "histor_eligibility_report.md"
    if not report.is_file():
        pytest.skip("generated research report not available locally")
    text = report.read_text(encoding="utf-8")
    method = next(
        line for line in text.splitlines() if line.startswith("A distinct definition")
    )
    assert "monetary number edit" in method
    assert "ADR 002 §2" in method
    assert "hidden characters (ADR 002 §3)" in method
    assert "under the monetary amendment" in text


def test_r1_trivial_count_identity() -> None:
    """R1 trivial = 05 trivial - monetary amendments - hidden overrides.

    Joins the raw 05 verdict of every recorded modification to the R1 class
    and monetary basis stored in the reconstructed histories. No R1 total is
    hard-coded; the partition itself is asserted (REV-029).
    """
    if not HISTORIES.is_file() or not (RAW / "changes.jsonl").is_file():
        pytest.skip("reconstructed histories not available locally")
    raw: dict[tuple, tuple[bool, str | None]] = {}
    with (RAW / "changes.jsonl").open(encoding="utf-8") as stream:
        for line in stream:
            record = json.loads(line)
            for item in json.loads(record["summaryJson"]).get("modified", []):
                fields = item.get("fields") or {}
                trivial = trivial_05(fields)
                basis = monetary_basis(fields) if trivial else None
                raw[(record["id"], record["serverId"], item["tool"])] = (trivial, basis)
    counts: Counter = Counter()
    for batch in pq.ParquetFile(HISTORIES).iter_batches(batch_size=5000):
        for row in batch.to_pylist():
            for event in json.loads(row["events_json"]):
                if not event["recorded_modification"]:
                    continue
                key = (event["change_id"], row["server_id"], row["tool_name"])
                trivial, basis = raw[key]
                assert event["monetary_basis"] == basis, key
                counts["modifications"] += 1
                counts["trivial_05"] += trivial
                counts["r1_trivial"] += event["r1_class"] == "trivial"
                if not trivial:
                    assert event["r1_class"] == "substantive", key
                elif basis is not None:
                    assert event["r1_class"] == "substantive", key
                    counts["monetary"] += 1
                elif event["r1_class"] == "substantive":
                    counts["hidden_override"] += 1
    assert counts["modifications"] == len(raw) == 544_244
    assert counts["trivial_05"] == 228_627
    assert counts["r1_trivial"] == (
        counts["trivial_05"] - counts["monetary"] - counts["hidden_override"]
    )
