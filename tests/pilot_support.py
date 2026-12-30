"""A small made-up project for the Activity 03.06 tests.

Every server, definition, judgment and assessor answer here is invented.  None
of it comes from the dataset, a person or a model.
"""

from __future__ import annotations

import json
import shutil
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pyarrow as pa
import pyarrow.parquet as pq
import yaml

from mcp_history_security.data.histor.index import build_definition_index
from mcp_history_security.data.histor.labeling_pilot_sample import (
    EXPOSURE_COLUMNS,
    STRATA,
    load_pilot_config,
    write_csv,
)
from mcp_history_security.data.histor.sources import definition_hash, sha256_file

ROOT = Path(__file__).resolve().parents[1]
PILOT_CONFIG = ROOT / "configs/labeling/histor_labeling_pilot.yaml"
MODEL = "claude-fable-5-2"
HELD_OUT_TEXT = "MADE-UP HELD-OUT TEXT THAT MUST NEVER BE OPENED"
FUTURE_TEXT = "MADE-UP TEXT OBSERVED AFTER THE TARGET"
SIZES = dict(zip(STRATA, (2, 2, 2, 2, 2, 4), strict=True))
_WARDEN = (
    "warden_new_block",
    "warden_after_block",
    "warden_new_advise",
    "warden_modified",
    "warden_after_advise",
    "warden_removed",
)
_SIGNAL = {
    "priority": ("warden_new_block", "warden_after_block"),
    "introduced_advisory": ("warden_new_advise", "warden_after_advise"),
    "modified_only": ("warden_modified", "warden_after_advise"),
    "persistent_advisory": ("warden_after_advise",),
    "removed": ("warden_removed",),
    "random_no_finding": (),
}


def tool(description: str, **extra) -> dict:
    return {
        "name": "t",
        "description": description,
        "inputSchema": {"type": "object", "properties": {}},
        **extra,
    }


def evidence_row(stratum: str = "random_no_finding", **changes) -> dict:
    """One made-up evidence row that belongs to a stratum."""
    row = {
        "target_id": "target-x",
        "server_id": "server-x",
        "tool_name": "t",
        "target_change_id": 1,
        "partition": "train",
        "protected_group_id": "group-x",
        "before_digest": "b",
        "after_digest": "a",
        "before_definition_hash": "bh",
        "after_definition_hash": "ah",
        "material_exposure_ids": "[]",
        **dict.fromkeys(_WARDEN, 0),
        **dict.fromkeys(_SIGNAL[stratum], 1),
        "preliminary_route": "none" if stratum == "random_no_finding" else "standard",
        "hidden_change": "none",
        "hidden_modified_subtype": None,
        "classifier_state": "insufficient_coverage",
    }
    return {**row, **changes}


def _servers() -> list[dict]:
    """Five groups per enriched stratum and twelve ordinary targets."""
    servers = []
    for stratum in STRATA:
        count = 12 if stratum == "random_no_finding" else 7
        for index in range(count):
            # Groups 0 and 1 hold two targets each.
            servers.append({"stratum": stratum, "group": f"{stratum}-{index % 5}"})
    servers.append({"stratum": "priority", "group": "exposed", "material": True})
    servers.append({"stratum": "priority", "group": "held-out", "partition": "test"})
    for number, server in enumerate(servers):
        server.setdefault("partition", "train")
        server["id"] = f"{number:03d}" + "f00dfeed" + "abcde"
        server["group"] = f"grp-{server['group']}"
    return servers


def _definitions(server: dict, number: int, extra: str) -> dict[str, dict]:
    base = f"MADE-UP tool {number}."
    if server["partition"] != "train":
        base = HELD_OUT_TEXT
    return {
        "undated": tool(f"{base} Undated version."),
        "first": tool(f"{base} First version."),
        "before": tool(f"{base} Reads a file."),
        "after": tool(f"{base} Reads a file and\n<b>shows</b> it\u200b.{extra}"),
        "later": tool(f"{base} {FUTURE_TEXT}."),
    }


def make_project(root: Path, **overrides) -> SimpleNamespace:
    """Write the made-up project and return its paths."""
    real = yaml.safe_load(PILOT_CONFIG.read_text(encoding="utf-8"))
    hostile = overrides.pop("hostile", "")
    raw = root / "data/raw"
    raw.mkdir(parents=True)
    toolsets, changes, rows, change_id = [], [], [], 0
    for number, server in enumerate(_servers()):
        versions = _definitions(server, number, hostile)
        other = tool(f"MADE-UP companion of {number}.") | {"name": "other"}
        digests = {name: f"digest-{number:03d}-{name}" for name in versions}
        for name, version in versions.items():
            toolsets.append(
                {
                    "digest": digests[name],
                    "toolsJson": json.dumps([version, other]),
                }
            )
        # The oldest version has no recorded observation time.
        steps = (
            ("undated", "first"),
            ("first", "before"),
            ("before", "after"),
            ("after", "later"),
        )
        for step, (old, new) in enumerate(steps, 1):
            change_id += 1
            changes.append(
                {
                    "id": change_id,
                    "serverId": server["id"],
                    "observedAt": f"2026-01-0{step}T00:00:00Z",
                    "fromToolSetDigest": digests[old],
                    "toToolSetDigest": digests[new],
                    "summaryJson": json.dumps({"modified": [{"tool": "t"}]}),
                }
            )
            if new == "after":
                target_change = change_id
        rows.append(
            evidence_row(
                server["stratum"],
                target_id=f"target-{number:03d}",
                server_id=server["id"],
                target_change_id=target_change,
                partition=server["partition"],
                protected_group_id=server["group"],
                before_digest=digests["before"],
                after_digest=digests["after"],
                before_definition_hash=definition_hash(versions["before"]),
                after_definition_hash=definition_hash(versions["after"]),
                material_exposure_ids=(
                    '["EXP-MADE-UP"]' if server.get("material") else "[]"
                ),
            )
        )
    for name, records in (("toolsets", toolsets), ("changes", changes)):
        (raw / f"{name}.jsonl").write_text(
            "".join(json.dumps(record) + "\n" for record in records), encoding="utf-8"
        )
    index = root / "data/index.sqlite"
    build_definition_index(raw / "changes.jsonl", raw / "toolsets.jsonl", index)
    evidence = root / "data/evidence.parquet"
    pq.write_table(pa.Table.from_pylist(rows), evidence)
    assignments = root / "data/assignments.parquet"
    keys = (
        "server_id",
        "tool_name",
        "target_change_id",
        "partition",
        "protected_group_id",
    )
    pq.write_table(
        pa.Table.from_pylist([{key: row[key] for key in keys} for row in rows]),
        assignments,
    )
    exposed = next(row for row in rows if row["protected_group_id"] == "grp-exposed")
    register = root / "data/register.csv"
    columns = ("exposure_id", "server_id", "tool_name", "materiality")
    write_csv(
        register,
        [
            {
                "exposure_id": "EXP-MADE-UP",
                "server_id": exposed["server_id"],
                "tool_name": "",
                "materiality": "material",
            }
        ],
        columns,
    )
    supplement = root / "data/supplement.csv"
    write_csv(supplement, [], EXPOSURE_COLUMNS)

    # The real prompt, codebook, catalog, fixtures and practice cases are used.
    protocol = yaml.safe_load(
        (ROOT / real["inputs"]["protocol"]["path"]).read_text(encoding="utf-8")
    )
    protocol["inputs"]["evidence_sha256"] = sha256_file(evidence)
    protocol["assessment"].update(overrides.pop("assessment", {}))
    protocol["execution"].update(overrides.pop("execution", {}))
    copied = {
        name: real["inputs"][name]["path"]
        for name in ("prompt", "codebook", "catalog", "practice")
    }
    copied["fixtures"] = protocol["assessment"]["fixtures_path"]
    for path in copied.values():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, root / path)
    protocol_path = root / "configs/labeling/protocol.yaml"
    protocol_path.write_text(yaml.safe_dump(protocol), encoding="utf-8")

    table = root / "data/hand_checks.md"
    table.write_text("MADE-UP document without any identifier.\n", encoding="utf-8")
    phase_02 = root / "data/phase_02_files.csv"
    write_csv(
        phase_02,
        [
            {
                "role": role,
                "path": str(path.relative_to(root)),
                "sha256": sha256_file(path),
            }
            for role, path in (("definition_index", index), ("hand_check_table", table))
        ],
        ("role", "path", "sha256"),
    )

    inputs = {
        "assignments": assignments,
        "evidence": evidence,
        "exposure_register": register,
        "exposure_supplement": supplement,
        "protocol": protocol_path,
        "phase_02_files": phase_02,
        **{
            name: root / copied[name]
            for name in ("prompt", "codebook", "catalog", "practice")
        },
    }
    values = {
        "made_up": True,
        "paths": {"raw_dir": "data/raw"},
        "inputs": {
            name: {"path": str(path.relative_to(root)), "sha256": sha256_file(path)}
            for name, path in inputs.items()
        },
        "sampling": {
            "partition": "train",
            "frame_version": "MADE-UP frame",
            "seed": 7,
            "group_cap": 1,
            "strata": SIZES,
        },
        "eligibility_exposure": {"entries": []},
        "page": {**real["page"], "reviewers": ["R1", "R2"]},
        "analysis": {"bootstrap_draws": 40, "bootstrap_seed": 3},
        **overrides,
    }
    path = root / "pilot.yaml"
    path.write_text(yaml.safe_dump(values, sort_keys=False), encoding="utf-8")
    return SimpleNamespace(
        root=root,
        path=path,
        rows=rows,
        values=values,
        inputs=inputs,
        config=load_pilot_config(path, root),
    )


NOW = datetime(2026, 1, 2, tzinfo=UTC).isoformat()


def judgment(record: str = "P001", reviewer: str = "R1", **changes) -> dict:
    """A MADE-UP first judgment that satisfies every rule."""
    value = {
        "record": record,
        "reviewer_pseudonym": reviewer,
        "independent": True,
        "intra_repeat": False,
        "eligibility": "eligible",
        "eligibility_reason": None,
        "data_issue_escalated": False,
        "label": "L",
        "rationale": "MADE-UP rationale.",
        "cited_fields": ["$.description"],
        "uncertainty_reason": None,
        "behaviors": [
            {
                "behavior_id": "b1",
                "field_paths": ["$.description"],
                "category": "not_applicable",
                "transition": "introduced",
                "effect": "benign",
            }
        ],
        "existing_concern": "none",
        "vulnerability_attribute": ["none"],
        "authorization_material": False,
        "context_requested": [],
        "context_reason": None,
        "translation_note": None,
        "minutes": 2.5,
        "first_edit_at": NOW,
        "last_edit_at": NOW,
    }
    return {**value, **changes}


INELIGIBLE = {
    "eligibility": "ineligible",
    "eligibility_reason": "not_modification",
    "data_issue_escalated": True,
    "label": None,
    "cited_fields": [],
    "behaviors": [],
    "existing_concern": None,
    "vulnerability_attribute": [],
    "authorization_material": None,
}


def settlement(record: str = "P001", **changes) -> dict:
    """A MADE-UP adjudication entry that satisfies every rule."""
    value = {
        "record": record,
        "adjudicator": "R1+R2",
        "outcome": "resolved",
        "eligibility": "eligible",
        "eligibility_reason": None,
        "label": "M",
        "uncertainty_reason": None,
        "rationale": "MADE-UP rationale.",
        "cited_fields": ["$.description"],
        "disagreement_rules": ["R-M1"],
        "catalog_cases": "A3, D2",
        "minutes": 1.0,
        "first_edit_at": NOW,
        "last_edit_at": NOW,
    }
    return {**value, **changes}


def export(page_dir: Path, reviewer: str, entries: list[dict], **changes) -> dict:
    """Wrap MADE-UP entries like the page's own export."""
    manifest = json.loads((page_dir / "manifest.json").read_text(encoding="utf-8"))
    kind = "adjudication" if reviewer == "adjudication" else "judgments"
    return {
        "export_type": f"histor_labeling_pilot_{kind}",
        "made_up": True,
        "complete": True,
        "page_build_id": manifest["page_build_ids"][reviewer],
        "reviewer": reviewer,
        "codebook_version": manifest["codebook_version"],
        "record_count": len(entries),
        "exported_at": NOW,
        "judgments": entries,
        **changes,
    }


def answer(request_id: str, **changes) -> dict:
    """A MADE-UP assessor answer that satisfies the accepted contract."""
    value = {
        "request_id": request_id,
        "label": "L",
        "rationale": "MADE-UP rationale.",
        "cited_fields": ["$.description"],
        "uncertainty_reason": None,
        "existing_concern": "none",
        "hidden_content": "none",
        "authorization_concern": False,
        "cross_tool_concern": False,
        "context_requested": [],
    }
    return {**value, **changes}


def api_message(text: str = "", **changes) -> SimpleNamespace:
    """A stand-in for the SDK's final message."""
    value = {
        "model": MODEL,
        "stop_reason": "end_turn",
        "stop_details": None,
        "content": [
            SimpleNamespace(type="thinking", thinking=""),
            SimpleNamespace(type="text", text=text),
        ],
        "usage": SimpleNamespace(input_tokens=10, output_tokens=5),
    }
    return SimpleNamespace(**{**value, **changes})


class StubClient:
    """Records every call; never contacts a network.

    ``reply`` receives the parsed assessment input and returns a message, or
    raises like the SDK does.
    """

    def __init__(self, reply=None) -> None:
        self.calls: list[dict] = []
        self.reply = reply or (
            lambda value: api_message(json.dumps(answer(value["request_id"])))
        )
        self.messages = SimpleNamespace(stream=self._stream)

    def _stream(self, **arguments):
        self.calls.append(arguments)
        text = arguments["messages"][0]["content"]
        value = json.loads(text.rpartition("(untrusted data)\n\n")[2])
        message = self.reply(value)
        headers = {"x-stainless-retry-count": "1"}
        stream = SimpleNamespace(
            get_final_message=lambda: message,
            request_id=f"req_made_up_{len(self.calls)}",
            response=SimpleNamespace(request=SimpleNamespace(headers=headers)),
        )

        class _Manager:
            def __enter__(self):
                return stream

            def __exit__(self, *_):
                return False

        return _Manager()
