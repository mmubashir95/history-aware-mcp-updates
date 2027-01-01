"""Select the Activity 03.06 labeling pilot sample and prepare its records.

Selection uses scanner evidence, protected groups and exposure registers only.
It never loads an assessment status, a label or definition text.  Definitions
are resolved after selection, for the selected training records alone.
"""

from __future__ import annotations

import csv
import json
import platform
import random
import re
import subprocess
from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from fractions import Fraction
from importlib.metadata import version
from pathlib import Path

import pyarrow.parquet as pq
import yaml

from .index import DefinitionStore
from .llm_assessment import (
    Protocol,
    # The accepted ingest compares a request package with exactly this
    # summary, so the pilot must write the same one.
    _protocol_summary,
    build_request,
    load_protocol,
)
from .sources import jsonl_records, sha256_file

ACTIVITY = "Phase 03 / Activity 03.06 — Labeling Pilot and Validation"
PILOT_PARTITION = "train"
# First match wins (specification section 3.3, the order of codebook 8.3).
STRATA = (
    "priority",
    "introduced_advisory",
    "modified_only",
    "persistent_advisory",
    "removed",
    "random_no_finding",
)
RANDOM_STRATUM = "random_no_finding"
# The only evidence columns that selection loads.  No column that holds an
# assessment status, a label or classifier output is among them.
SELECTION_COLUMNS = (
    "target_id",
    "server_id",
    "tool_name",
    "target_change_id",
    "partition",
    "protected_group_id",
    "before_digest",
    "after_digest",
    "before_definition_hash",
    "after_definition_hash",
    "material_exposure_ids",
    "warden_new_block",
    "warden_after_block",
    "warden_new_advise",
    "warden_modified",
    "warden_after_advise",
    "warden_removed",
    "preliminary_route",
)
EXPOSURE_COLUMNS = (
    "exposure_id",
    "server_id",
    "tool_name",
    "target_change_id",
    "protected_group_id",
    "partition_at_inspection",
    "exposure_purpose",
    "exposure_type",
    "materiality",
    "required_treatment",
    "inspection_stage",
    "inspection_date",
    "source_documents",
    "evidence_and_rationale",
    "approval_status",
    "remaining_uncertainty",
)
CHECK_COLUMNS = (
    "document",
    "line",
    "match_type",
    "matched_value",
    "server_id",
    "partition",
    "protected_group_id",
    "targets_on_server",
    "targets_in_group",
    "register_entries",
)
# A tool name is a weaker identifier than the others: a document can use the
# same word for something else.
WEAK_MATCH_TYPES = ("tool_name",)
_MODULE_DIR = Path(__file__).resolve().parent
CODE_FILES = (
    *sorted(_MODULE_DIR.glob("labeling_pilot_*.*")),
    _MODULE_DIR / "llm_assessment.py",
    _MODULE_DIR.parents[3] / "pipelines" / "histor_labeling_pilot.py",
)
_TOKEN = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9_.\-/]*[A-Za-z0-9])?")
_HEX_PREFIX = re.compile(r"[0-9a-f]{8,64}")
_CODE_SPAN = re.compile(r"`([^`]+)`")
# A change ID is cited at the start of a "Change" cell, together with its
# tool.  Other tables use that heading for prose or for differences in counts.
_CHANGE_CELL = re.compile(r"\s*(\d+(?:\s*,\s*\d+)*)\s+`[^`]+`")


@dataclass(frozen=True)
class PilotConfig:
    """The pilot configuration, with every pinned input verified."""

    path: Path
    repo_root: Path
    values: dict
    sha256: str
    protocol: Protocol

    def input_path(self, name: str) -> Path:
        return self.repo_root / self.values["inputs"][name]["path"]

    @property
    def sampling(self) -> dict:
        return self.values["sampling"]

    @property
    def page(self) -> dict:
        return self.values["page"]

    @property
    def reviewers(self) -> tuple[str, ...]:
        return tuple(self.values["page"]["reviewers"])


_REQUIRED = {
    "inputs": (
        "assignments",
        "evidence",
        "exposure_register",
        "exposure_supplement",
        "protocol",
        "prompt",
        "codebook",
        "catalog",
        "practice",
        "phase_02_files",
    ),
    "sampling": ("partition", "seed", "group_cap", "strata", "frame_version"),
    "eligibility_exposure": ("entries",),
    "page": ("reviewers", "order_seed", "numbering_seed", "idle_limit_minutes"),
    "analysis": ("bootstrap_draws", "bootstrap_seed"),
}


def _positive_int(value: object, where: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise ValueError(f"{where} must be a positive integer")
    return value


def _verify_input(name: str, entry: dict, repo_root: Path) -> None:
    source = repo_root / entry["path"]
    if not source.is_file():
        raise FileNotFoundError(f"inputs.{name} not found: {source}")
    if sha256_file(source) != entry["sha256"]:
        raise ValueError(f"{source}: SHA-256 does not match inputs.{name}")


def _add_phase_02_files(values: dict, repo_root: Path) -> None:
    """Add the accepted Phase 02 files, which keep their historical names.

    They are listed in a pinned CSV file with a role: the definition index,
    the documents that the exposure check reads, and among these the document
    with the table of hand-checked changes.
    """
    path = repo_root / values["inputs"]["phase_02_files"]["path"]
    by_role: dict[str, list[dict]] = defaultdict(list)
    for row in read_csv(path):
        _verify_input(row["role"], row, repo_root)
        by_role[row["role"]].append(row)
    for role in ("definition_index", "hand_check_table"):
        if len(by_role[role]) != 1:
            raise ValueError(f"{path}: expected exactly one {role}")
    index, table = by_role["definition_index"][0], by_role["hand_check_table"][0]
    values["inputs"]["definition_index"] = {k: index[k] for k in ("path", "sha256")}
    section = values["eligibility_exposure"]
    section["documents"] = sorted(
        row["path"] for row in [table, *by_role["eligibility_document"]]
    )
    for entry in section["entries"]:
        entry["source_documents"] = f"{table['path']} (section 3, line {entry['line']})"


def load_pilot_config(path: Path, repo_root: Path) -> PilotConfig:
    """Read the configuration and stop on a missing or changed pinned input."""
    values = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(values, dict):
        raise ValueError(f"{path}: expected a mapping")
    for section, keys in _REQUIRED.items():
        if not isinstance(values.get(section), dict):
            raise ValueError(f"{path}: missing section {section!r}")
        for key in keys:
            if key not in values[section]:
                raise ValueError(f"{path}: missing key {section}.{key}")
    for name, entry in values["inputs"].items():
        if not isinstance(entry, dict) or not {"path", "sha256"} <= entry.keys():
            raise ValueError(f"{path}: inputs.{name} needs a path and a sha256")
        _verify_input(name, entry, repo_root)
    _add_phase_02_files(values, repo_root)
    sampling = values["sampling"]
    if sampling["partition"] != PILOT_PARTITION:
        # Codebook section 10.1: the pilot is training-only.
        raise ValueError(f"{path}: the pilot partition must be {PILOT_PARTITION!r}")
    if tuple(sampling["strata"]) != STRATA:
        raise ValueError(f"{path}: strata must be exactly {STRATA}, in this order")
    for name, size in sampling["strata"].items():
        _positive_int(size, f"{path}: sampling.strata.{name}")
    for key in ("seed", "group_cap"):
        _positive_int(sampling[key], f"{path}: sampling.{key}")
    for key in ("order_seed", "numbering_seed", "idle_limit_minutes"):
        _positive_int(values["page"][key], f"{path}: page.{key}")
    for key in ("bootstrap_draws", "bootstrap_seed"):
        _positive_int(values["analysis"][key], f"{path}: analysis.{key}")
    reviewers = values["page"]["reviewers"]
    if (
        not isinstance(reviewers, list)
        or len(reviewers) != 2
        or len(set(reviewers)) != 2
        or not all(
            isinstance(name, str) and re.fullmatch(r"[A-Za-z0-9]+", name)
            for name in reviewers
        )
    ):
        raise ValueError(f"{path}: page.reviewers must be two distinct pseudonyms")
    protocol_path = repo_root / values["inputs"]["protocol"]["path"]
    protocol = load_protocol(protocol_path, repo_root)
    if protocol.prompt_sha256 != values["inputs"]["prompt"]["sha256"]:
        raise ValueError(f"{path}: the protocol uses a different prompt")
    if protocol.evidence_sha256 != values["inputs"]["evidence"]["sha256"]:
        raise ValueError(f"{path}: the protocol pins a different evidence dataset")
    return PilotConfig(path, repo_root, values, sha256_file(path), protocol)


# --- Shared output helpers ------------------------------------------------


def new_output_dir(output_dir: Path) -> None:
    """Create a new directory; an existing one is never reused."""
    if output_dir.exists():
        raise FileExistsError(f"refusing to use an existing directory: {output_dir}")
    output_dir.mkdir(parents=True)


def write_json(path: Path, value: object) -> None:
    path.write_text(
        json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def write_jsonl(path: Path, rows: Iterable[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        for row in rows:
            # ASCII output keeps hidden characters explicit.
            stream.write(json.dumps(row, sort_keys=True) + "\n")


def write_csv(path: Path, rows: Iterable[dict], columns: tuple[str, ...]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(columns), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _git_revision() -> str:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
            cwd=_MODULE_DIR,
        )
    except (OSError, subprocess.CalledProcessError) as error:
        return f"unavailable: {error}"
    return result.stdout.strip()


def write_manifest(
    output_dir: Path,
    stage: str,
    *,
    config_sha256: str,
    inputs: dict[str, str],
    files: Iterable[str],
    extra: dict | None = None,
    activity: str = ACTIVITY,
) -> dict:
    """Record what a stage read and wrote.

    The manifest holds no time and no output path, so two runs of the same
    code on the same inputs give identical directories.
    """
    manifest = {
        "activity": activity,
        "stage": stage,
        "config_sha256": config_sha256,
        "input_sha256": dict(sorted(inputs.items())),
        "output_sha256": {
            name: sha256_file(output_dir / name) for name in sorted(files)
        },
        "code_sha256": {path.name: sha256_file(path) for path in CODE_FILES},
        "git_revision": _git_revision(),
        "python_version": platform.python_version(),
        "dependency_versions": {name: version(name) for name in ("pyarrow", "PyYAML")},
        **(extra or {}),
    }
    write_json(output_dir / "manifest.json", manifest)
    return manifest


def read_manifest(directory: Path, stage: str) -> dict:
    """Read a stage's manifest and verify every file that it lists."""
    path = directory / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if manifest.get("stage") != stage:
        raise ValueError(f"{path}: expected stage {stage!r}")
    for name, expected in manifest["output_sha256"].items():
        if sha256_file(directory / name) != expected:
            raise ValueError(f"{directory / name}: SHA-256 does not match its manifest")
    return manifest


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


# --- Exposure check of the Phase 02 eligibility documents ---------------


def _change_ids(line: str, header: list[str] | None) -> list[int]:
    if header is None:
        return []
    cells = line.strip().strip("|").split("|")
    found: list[int] = []
    for name, cell in zip(header, cells, strict=False):
        match = _CHANGE_CELL.match(cell) if name == "Change" else None
        if match:
            found.extend(int(number) for number in match[1].split(","))
    return found


def _unique_prefix(token: str, values: list[str]) -> str | None:
    matches = [value for value in values if value.startswith(token)]
    return matches[0] if len(matches) == 1 else None


def check_eligibility_exposure(
    documents: dict[str, str],
    assignments: list[dict],
    servers: list[dict],
    change_servers: dict[int, str],
    tool_servers: dict[str, set[str]],
    registers: list[dict],
) -> list[dict]:
    """Find servers with targets that the documents identify.

    ``servers`` holds id, name and endpoint; ``change_servers`` maps a change
    ID to its server; ``tool_servers`` maps a tool name to every server whose
    recorded changes mention it.  A tool name identifies a server only when no
    other server uses it.  The result holds identifiers and partitions, never
    text from a document or a tool definition.
    """
    server_ids = sorted(server["id"] for server in servers)
    known_ids = set(server_ids)
    names: dict[str, set[str]] = defaultdict(set)
    hosts: dict[str, set[str]] = defaultdict(set)
    for server in servers:
        # A name without a separator can be an ordinary word.
        if server["name"] and re.search(r"[./]", server["name"]):
            names[server["name"]].add(server["id"])
        host = re.match(r"https?://([^/:]+)", server["endpoint"] or "")
        if host:
            hosts[host[1].lower()].add(server["id"])
    partition: dict[str, str] = {}
    group: dict[str, str] = {}
    on_server: Counter[str] = Counter()
    in_group: Counter[str] = Counter()
    clusters: dict[str, set[str]] = defaultdict(set)
    for row in assignments:
        server_id = row["server_id"]
        partition[server_id] = row["partition"]
        group[server_id] = row["protected_group_id"]
        on_server[server_id] += 1
        in_group[row["protected_group_id"]] += 1
        clusters[row["existing_duplicate_cluster_id"]].add(server_id)
    cluster_ids = sorted(clusters)
    entries: dict[str, list[str]] = defaultdict(list)
    for row in registers:
        if row["server_id"]:
            entries[row["server_id"]].append(row["exposure_id"])

    rows: list[dict] = []
    for document, text in documents.items():
        header: list[str] | None = None
        for number, line in enumerate(text.splitlines(), 1):
            matches: set[tuple[str, str, str]] = set()
            for token in _TOKEN.findall(line):
                if token in known_ids:
                    matches.add(("server_id", token, token))
                elif _HEX_PREFIX.fullmatch(token):
                    server_id = _unique_prefix(token, server_ids)
                    if server_id:
                        matches.add(("server_id_prefix", token, server_id))
                    cluster_id = _unique_prefix(token, cluster_ids)
                    if cluster_id:
                        matches.update(
                            ("cluster_id", token, member)
                            for member in clusters[cluster_id]
                        )
                matches.update(
                    ("server_name", token, found) for found in names.get(token, ())
                )
                matches.update(
                    ("endpoint_host", token, found)
                    for found in hosts.get(token.lower(), ())
                )
            for span in _CODE_SPAN.findall(line):
                using = tool_servers.get(span, set())
                if len(using) == 1:
                    matches.add(("tool_name", span, next(iter(using))))
            # A table inside a list item is indented.
            if line.lstrip().startswith("|"):
                if header is None:
                    header = [cell.strip() for cell in line.strip("| \t").split("|")]
                for change_id in _change_ids(line, header):
                    if change_id in change_servers:
                        matches.add(
                            ("change_id", str(change_id), change_servers[change_id])
                        )
            else:
                header = None
            rows.extend(
                {
                    "document": document,
                    "line": number,
                    "match_type": match_type,
                    "matched_value": value,
                    "server_id": server_id,
                    "partition": partition[server_id],
                    "protected_group_id": group[server_id],
                    "targets_on_server": on_server[server_id],
                    "targets_in_group": in_group[group[server_id]],
                    "register_entries": ";".join(sorted(entries[server_id])),
                }
                for match_type, value, server_id in sorted(matches)
                if server_id in partition
            )
    return rows


def summarize_eligibility_exposure(rows: list[dict]) -> dict:
    """List the unregistered servers, strong and weak identifications apart."""
    strong = {r["server_id"] for r in rows if r["match_type"] not in WEAK_MATCH_TYPES}
    registered = {r["server_id"] for r in rows if r["register_entries"]}
    weak = {r["server_id"] for r in rows} - strong
    by_type: dict[str, set[str]] = defaultdict(set)
    for row in rows:
        if row["server_id"] in strong - registered:
            by_type[row["match_type"]].add(row["server_id"])
    return {
        "matches": len(rows),
        "servers_identified": len(strong),
        "unregistered_by_match_type": {k: sorted(v) for k, v in by_type.items()},
        "unregistered_tool_name_only": sorted(weak - registered),
    }


def run_eligibility_check(config: PilotConfig, output_dir: Path) -> dict:
    """Repeat the exposure check of the Phase 02 eligibility documents."""
    documents = {
        name: (config.repo_root / name).read_text(encoding="utf-8")
        for name in config.values["eligibility_exposure"]["documents"]
    }
    raw_dir = config.repo_root / config.values["paths"]["raw_dir"]
    assignments = pq.read_table(config.input_path("assignments")).to_pylist()
    servers = [
        {key: record[key] for key in ("id", "name", "endpoint")}
        for record in jsonl_records(raw_dir / "servers.jsonl")
    ]
    change_servers: dict[int, str] = {}
    tool_servers: dict[str, set[str]] = defaultdict(set)
    for record in jsonl_records(raw_dir / "changes.jsonl"):
        change_servers[record["id"]] = record["serverId"]
        summary = json.loads(record["summaryJson"])
        for kind in ("modified", "added", "removed"):
            for item in summary.get(kind) or []:
                name = item.get("tool") if isinstance(item, dict) else item
                if isinstance(name, str):
                    tool_servers[name].add(record["serverId"])
    registers = read_csv(config.input_path("exposure_register")) + read_csv(
        config.input_path("exposure_supplement")
    )
    rows = check_eligibility_exposure(
        documents, assignments, servers, change_servers, tool_servers, registers
    )
    new_output_dir(output_dir)
    write_csv(output_dir / "matches.csv", rows, CHECK_COLUMNS)
    summary = summarize_eligibility_exposure(rows)
    write_json(output_dir / "summary.json", summary)
    inputs = {name: sha256_file(config.repo_root / name) for name in documents}
    for name in ("assignments", "exposure_register", "exposure_supplement"):
        inputs[name] = config.values["inputs"][name]["sha256"]
    for name in ("servers.jsonl", "changes.jsonl"):
        inputs[name] = sha256_file(raw_dir / name)
    write_manifest(
        output_dir,
        "eligibility_exposure_check",
        config_sha256=config.sha256,
        inputs=inputs,
        files=("matches.csv", "summary.json"),
    )
    return summary


# --- Frame and selection --------------------------------------------------


def _key(row: dict) -> tuple[str, str, int]:
    return row["server_id"], row["tool_name"], row["target_change_id"]


def _entry_rows(entry: dict, rows: list[dict]) -> list[dict]:
    """Rows a register entry covers; an empty tool name means the whole server."""
    return [
        row
        for row in rows
        if row["server_id"] == entry["server_id"]
        and entry["tool_name"] in ("", None, row["tool_name"])
    ]


def excluded_groups(
    rows: list[dict],
    register: list[dict],
    supplement: list[dict],
    eligibility_entries: list[dict],
) -> dict[str, list[str]]:
    """Map every materially exposed protected group to its exposure IDs."""
    known_groups = {row["protected_group_id"] for row in rows}
    found: dict[str, set[str]] = defaultdict(set)
    for entry in [*register, *eligibility_entries]:
        if entry["materiality"] != "material":
            continue
        covered = _entry_rows(entry, rows)
        if not covered:
            raise ValueError(f"{entry['exposure_id']}: material, but matches no target")
        for row in covered:
            found[row["protected_group_id"]].add(entry["exposure_id"])
    for entry in supplement:
        if entry["materiality"] != "material":
            continue
        if entry["protected_group_id"] not in known_groups:
            raise ValueError(f"{entry['exposure_id']}: unknown protected group")
        found[entry["protected_group_id"]].add(entry["exposure_id"])
    marked = {
        row["protected_group_id"]
        for row in rows
        if row["material_exposure_ids"] not in (None, "", "[]")
    }
    if marked - found.keys():
        raise ValueError(
            f"{len(marked - found.keys())} groups are marked as materially exposed "
            "in the evidence dataset but not in the registers"
        )
    return {group: sorted(ids) for group, ids in sorted(found.items())}


def assign_stratum(row: dict) -> str:
    """Return the first matching stratum of specification section 3.3."""
    if row["warden_new_block"] > 0 or row["warden_after_block"] > 0:
        return "priority"
    if row["warden_new_advise"] > 0:
        return "introduced_advisory"
    if row["warden_modified"] > 0:
        return "modified_only"
    if row["warden_after_advise"] > 0:
        return "persistent_advisory"
    if row["warden_removed"] > 0:
        return "removed"
    if row["preliminary_route"] == "none":
        return RANDOM_STRATUM
    raise ValueError("a frame target matches no pilot stratum")


def build_frame(
    rows: list[dict], excluded: dict[str, list[str]]
) -> dict[str, list[dict]]:
    """Group the eligible training targets by stratum, in a fixed order."""
    frame: dict[str, list[dict]] = {name: [] for name in STRATA}
    for row in sorted(rows, key=_key):
        if row["partition"] != PILOT_PARTITION:
            continue
        if row["protected_group_id"] not in excluded:
            frame[assign_stratum(row)].append(row)
    return frame


def inclusion_probability(
    *, size: int, population: int, groups: int = 0, in_group: int = 0, cap: int = 0
) -> Fraction:
    """Exact inclusion probability of one target.

    Without groups: simple random sampling of targets.  With groups: a simple
    random sample of ``size`` groups, then up to ``cap`` targets per group.
    """
    if groups:
        return Fraction(size, groups) * Fraction(min(cap, in_group), in_group)
    return Fraction(size, population)


def select_pilot(
    rows: list[dict],
    excluded: dict[str, list[str]],
    *,
    sizes: dict[str, int],
    seed: int,
    cap: int,
) -> list[dict]:
    """Draw the pilot sample; the result does not depend on the row order."""
    frame = build_frame(rows, excluded)
    selected: list[dict] = []
    for stratum in STRATA:
        size, targets = sizes[stratum], frame[stratum]
        # A separate stream per stratum: changing one size leaves the other
        # strata unchanged.
        rng = random.Random(f"{seed}:{stratum}")
        design = {
            "stratum": stratum,
            "stratum_population": len(targets),
            "seed": seed,
        }
        groups: dict[str, list[dict]] = defaultdict(list)
        for row in targets:
            groups[row["protected_group_id"]].append(row)
        design["stratum_groups"] = len(groups)
        drawn: list[tuple[dict, Fraction]] = []
        if stratum == RANDOM_STRATUM:
            if size > len(targets):
                raise ValueError(f"stratum {stratum}: too few targets for {size}")
            design["design"] = "srs"
            chance = inclusion_probability(size=size, population=len(targets))
            drawn = [(row, chance) for row in rng.sample(targets, size)]
        else:
            if size % cap:
                raise ValueError(f"stratum {stratum}: size is not a multiple of cap")
            group_count = size // cap
            if group_count > len(groups):
                raise ValueError(f"stratum {stratum}: too few groups for {size}")
            design["design"] = "cluster"
            for group in rng.sample(sorted(groups), group_count):
                members = groups[group]
                chance = inclusion_probability(
                    size=group_count,
                    population=len(targets),
                    groups=len(groups),
                    in_group=len(members),
                    cap=cap,
                )
                drawn.extend(
                    (row, chance) for row in rng.sample(members, min(cap, len(members)))
                )
        if len(drawn) != size:
            raise ValueError(f"stratum {stratum}: the cap leaves fewer than {size}")
        for row, chance in drawn:
            selected.append(
                {
                    **{name: row[name] for name in SELECTION_COLUMNS},
                    **design,
                    "group_targets_in_stratum": len(groups[row["protected_group_id"]]),
                    "inclusion_probability": str(chance),
                    "inclusion_probability_decimal": float(chance),
                }
            )
    return sorted(selected, key=_key)


def number_records(selected: list[dict], seed: int) -> list[dict]:
    """Give each record an opaque number that is unrelated to its stratum."""
    shuffled = sorted(selected, key=_key)
    random.Random(f"{seed}:record_numbers").shuffle(shuffled)
    return [
        {"record": f"P{number:03d}", **row} for number, row in enumerate(shuffled, 1)
    ]


def _eligibility_exposure_row(entry: dict, group: str, partition: str) -> dict:
    return {
        "exposure_id": entry["exposure_id"],
        "server_id": entry["server_id"],
        "tool_name": "",
        "target_change_id": "",
        "protected_group_id": group,
        "partition_at_inspection": partition,
        "exposure_purpose": "eligibility_verification",
        "exposure_type": entry["exposure_type"],
        "materiality": entry["materiality"],
        "required_treatment": "none",
        "inspection_stage": "phase_02_eligibility_recheck",
        "inspection_date": entry["inspection_date"],
        "source_documents": entry["source_documents"],
        "evidence_and_rationale": (
            f"Change {entry['change_id']} was hand-checked against a revision rule. "
            "No security judgement or labeling rule was derived from it. The change "
            "is not a target; the entry covers the whole server."
        ),
        "approval_status": "PROPOSED_PENDING_OWNER",
        "remaining_uncertainty": (
            "Reviewers saw short wording fragments while checking the rule."
        ),
    }


def exposure_rows(
    selected: list[dict], rows: list[dict], eligibility_entries: list[dict]
) -> list[dict]:
    """Propose the register entries of the pilot (codebook section 10.1).

    The entries are ordered by target identity.  They hold no stratum, route,
    finding, record number or assessor answer.
    """
    proposed: list[dict] = []
    for entry in eligibility_entries:
        covered = [row for row in rows if row["server_id"] == entry["server_id"]]
        if not covered:
            raise ValueError(f"{entry['exposure_id']}: the server has no target")
        proposed.append(
            _eligibility_exposure_row(
                entry, covered[0]["protected_group_id"], covered[0]["partition"]
            )
        )
    for number, row in enumerate(sorted(selected, key=_key), 1):
        proposed.append(
            {
                "exposure_id": f"EXP-0306-{number:04d}",
                "server_id": row["server_id"],
                "tool_name": row["tool_name"],
                "target_change_id": row["target_change_id"],
                "protected_group_id": row["protected_group_id"],
                "partition_at_inspection": row["partition"],
                "exposure_purpose": "pilot",
                "exposure_type": "individual_labeling_pilot",
                "materiality": "material",
                "required_treatment": "component_remains_in_train",
                "inspection_stage": "activity_03_06_labeling_pilot",
                "inspection_date": "PENDING_PILOT_EXECUTION",
                "source_documents": (
                    "docs/research/histor_labeling_pilot_specification.md (section 3.3)"
                ),
                "evidence_and_rationale": (
                    "Selected for the labeling pilot. Its raw before and after "
                    "definitions are shown to two reviewers and assessed by Claude."
                ),
                "approval_status": "PROPOSED_PENDING_OWNER",
                "remaining_uncertainty": (
                    "None: the protected component is in training under the frozen "
                    "v1.0 partition."
                ),
            }
        )
    return proposed


def _nonmaterial_flags(row: dict, entries: list[dict]) -> str:
    return ";".join(
        sorted(
            entry["exposure_id"]
            for entry in entries
            if entry["materiality"] == "non_material"
            and entry["server_id"] == row["server_id"]
            and entry["tool_name"] in ("", None, row["tool_name"])
        )
    )


def _check_against_assignments(rows: list[dict], assignments: list[dict]) -> None:
    """Partition and group must be the frozen ones, not a copy that drifted."""
    frozen = {
        _key(row): (row["partition"], row["protected_group_id"]) for row in assignments
    }
    if len(frozen) != len(assignments) or len(rows) != len(assignments):
        raise ValueError("target identities are not unique or are incomplete")
    for row in rows:
        if frozen.get(_key(row)) != (row["partition"], row["protected_group_id"]):
            raise ValueError("evidence and frozen assignments disagree on a target")


def run_sample(config: PilotConfig, output_dir: Path) -> dict:
    """Select the pilot sample into a sealed directory; return counts only."""
    evidence_path = config.input_path("evidence")
    rows = pq.read_table(evidence_path, columns=list(SELECTION_COLUMNS)).to_pylist()
    assignments = pq.read_table(
        config.input_path("assignments"),
        columns=[
            "server_id",
            "tool_name",
            "target_change_id",
            "partition",
            "protected_group_id",
        ],
    ).to_pylist()
    _check_against_assignments(rows, assignments)
    register = read_csv(config.input_path("exposure_register"))
    supplement = read_csv(config.input_path("exposure_supplement"))
    eligibility_entries = [
        {"tool_name": "", **entry}
        for entry in config.values["eligibility_exposure"]["entries"]
    ]
    excluded = excluded_groups(rows, register, supplement, eligibility_entries)
    sampling = config.sampling
    selected = select_pilot(
        rows,
        excluded,
        sizes=sampling["strata"],
        seed=sampling["seed"],
        cap=sampling["group_cap"],
    )
    flags = [*register, *supplement, *eligibility_entries]
    sample = [
        {**row, "nonmaterial_exposure_ids": _nonmaterial_flags(row, flags)}
        for row in number_records(selected, config.page["numbering_seed"])
    ]
    frame = build_frame(rows, excluded)
    training = [row for row in rows if row["partition"] == PILOT_PARTITION]
    new_output_dir(output_dir)
    write_jsonl(output_dir / "sample.jsonl", sample)
    write_csv(
        output_dir / "record_map.csv",
        [{"record": row["record"], "target_id": row["target_id"]} for row in sample],
        ("record", "target_id"),
    )
    write_csv(
        output_dir / "exposure_register_proposed.csv",
        exposure_rows(selected, rows, eligibility_entries),
        EXPOSURE_COLUMNS,
    )
    counts = {
        "training_targets": len(training),
        "excluded_training_targets": sum(
            row["protected_group_id"] in excluded for row in training
        ),
        "excluded_training_groups": len(
            {row["protected_group_id"] for row in training} & excluded.keys()
        ),
        "frame_targets": sum(map(len, frame.values())),
        "frame_groups": len(
            {row["protected_group_id"] for part in frame.values() for row in part}
        ),
        "sampled_records": len(sample),
        "sampled_groups": len({row["protected_group_id"] for row in sample}),
        "sampled_with_nonmaterial_flag": sum(
            bool(row["nonmaterial_exposure_ids"]) for row in sample
        ),
    }
    write_manifest(
        output_dir,
        "pilot_sample",
        config_sha256=config.sha256,
        inputs={k: v["sha256"] for k, v in config.values["inputs"].items()},
        files=("sample.jsonl", "record_map.csv", "exposure_register_proposed.csv"),
        extra={
            # Set only by the configuration of a test or rehearsal project.
            "made_up": bool(config.values.get("made_up", False)),
            "frame_version": sampling["frame_version"],
            "seed": sampling["seed"],
            "numbering_seed": config.page["numbering_seed"],
            "group_cap": sampling["group_cap"],
            "counts": counts,
            "excluded_groups": excluded,
            "strata": {
                name: {
                    "population_targets": len(frame[name]),
                    "population_groups": len(
                        {row["protected_group_id"] for row in frame[name]}
                    ),
                    "sample_size": sampling["strata"][name],
                    "design": "srs" if name == RANDOM_STRATUM else "cluster",
                }
                for name in STRATA
            },
            "selection_columns_loaded": sorted(SELECTION_COLUMNS),
        },
    )
    return counts


# --- Request package ------------------------------------------------------


def read_sample(sample_dir: Path) -> tuple[list[dict], dict]:
    """Read a sealed sample; every record must be a training record."""
    manifest = read_manifest(sample_dir, "pilot_sample")
    sample = list(jsonl_records(sample_dir / "sample.jsonl"))
    if any(row["partition"] != PILOT_PARTITION for row in sample):
        raise ValueError("the pilot sample holds a record outside training")
    return sample, manifest


def resolve_pair(store: DefinitionStore, row: dict) -> tuple[dict, dict]:
    """Resolve the raw pair of a training record and verify both hashes."""
    if row["partition"] != PILOT_PARTITION:
        raise ValueError("refusing to open a definition outside training")
    pair: list[dict] = []
    for side in ("before", "after"):
        status, found, tool = store.lookup(row[f"{side}_digest"], row["tool_name"])
        if status != "present" or tool is None:
            raise ValueError(f"{row['target_id']}: {side} is {status} (R-ID)")
        if found != row[f"{side}_definition_hash"]:
            raise ValueError(f"{row['target_id']}: {side} definition changed (R-ID)")
        pair.append(tool)
    return pair[0], pair[1]


def request_subject(row: dict) -> dict:
    """Identity and provenance in the form the accepted ingest expects."""
    return {
        "subject_id": row["target_id"],
        "origin": "natural",
        **{
            name: row[name]
            for name in (
                "server_id",
                "tool_name",
                "target_change_id",
                "partition",
                "protected_group_id",
                "before_definition_hash",
                "after_definition_hash",
            )
        },
        "catalog_case": None,
        "catalog_treatment": None,
    }


def write_request_package(
    requests: list[dict],
    output_dir: Path,
    *,
    stage: str,
    protocol: Protocol,
    config_sha256: str,
    inputs: dict[str, str],
    extra: dict | None = None,
    activity: str = ACTIVITY,
) -> dict:
    """Write requests in the format of the accepted Activity 03.05 ingest."""
    requests = sorted(requests, key=lambda request: request["request_id"])
    if len({request["request_id"] for request in requests}) != len(requests):
        raise ValueError("request identifiers are not unique")
    new_output_dir(output_dir)
    write_jsonl(output_dir / "requests.jsonl", requests)
    write_jsonl(
        output_dir / "assessor_messages.jsonl",
        (
            {"request_id": request["request_id"], "message": request["message"]}
            for request in requests
            if not request["oversize"]
        ),
    )
    counts = {
        "requests": len(requests),
        "oversize_requests": sum(request["oversize"] for request in requests),
    }
    write_manifest(
        output_dir,
        stage,
        config_sha256=config_sha256,
        inputs=inputs,
        files=("requests.jsonl", "assessor_messages.jsonl"),
        extra={
            "protocol": _protocol_summary(protocol),
            "counts": counts,
            **(extra or {}),
        },
        activity=activity,
    )
    return counts


def run_requests(config: PilotConfig, sample_dir: Path, output_dir: Path) -> dict:
    """Build the request package for Claude; nothing is sent."""
    sample, _ = read_sample(sample_dir)
    raw_dir = config.repo_root / config.values["paths"]["raw_dir"]
    with DefinitionStore(
        config.input_path("definition_index"), raw_dir / "toolsets.jsonl"
    ) as store:
        requests = []
        for row in sample:
            before, after = resolve_pair(store, row)
            requests.append(
                build_request(
                    subject=request_subject(row),
                    before=before,
                    after=after,
                    protocol=config.protocol,
                )
            )
    sample_manifest_sha256 = sha256_file(sample_dir / "manifest.json")
    return write_request_package(
        requests,
        output_dir,
        stage="pilot_requests",
        protocol=config.protocol,
        config_sha256=config.sha256,
        inputs={
            "sample/manifest.json": sample_manifest_sha256,
            "definition_index": config.values["inputs"]["definition_index"]["sha256"],
        },
        extra={"sample_manifest_sha256": sample_manifest_sha256},
    )
