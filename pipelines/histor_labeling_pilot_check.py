"""Run the stages of the check with one human checker (ADR 009).

Prints counts only.  Before the owner's file is locked, no stage prints how
often a label occurs or how many records the check sample holds.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from mcp_history_security.data.histor.labeling_pilot_check import (
    lock_owner_export,
    run_check_page,
    run_check_sample,
    run_comparison,
    run_label_file,
)
from mcp_history_security.data.histor.labeling_pilot_subagent import (
    check_fixtures,
    collect_answers,
    export_messages,
    fixture_package,
    load_check_config,
    open_folders,
    rebuild_requests,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = REPO_ROOT / "configs/labeling/histor_labeling_pilot_check.yaml"

# Stage: help text, then the directories and files that it needs.
STAGES = {
    "requests": (
        "rebuild the accepted request package under protocol v0.3",
        ("sample-dir", "source-requests-dir", "output-dir"),
    ),
    "fixtures": ("build the package of the six fixtures", ("output-dir",)),
    "export": (
        "write one message folder per request of the next attempt",
        ("requests-dir", "run-dir", "work-dir"),
    ),
    "open": (
        "list the folders that still need a subagent",
        ("requests-dir", "run-dir", "work-dir"),
    ),
    "collect": (
        "check the session records and store the answers",
        ("requests-dir", "run-dir", "work-dir"),
    ),
    "check-fixtures": (
        "stop unless every fixture equals the case catalog",
        ("run-dir",),
    ),
    "labels": (
        "write the label file; with --page-dir and --lock-dir the final one",
        ("sample-dir", "requests-dir", "run-dir", "output-dir"),
    ),
    "select": ("draw the check sample (sealed)", ("labels-dir", "output-dir")),
    "page": (
        "build the owner's page",
        ("sample-dir", "requests-dir", "run-dir", "selection-dir", "output-dir"),
    ),
    "lock": (
        "validate and lock the owner's export",
        ("export", "page-dir", "lock-dir"),
    ),
    "compare": (
        "compare Claude's labels with the locked file",
        (
            "sample-dir",
            "requests-dir",
            "run-dir",
            "labels-dir",
            "selection-dir",
            "page-dir",
            "lock-dir",
            "output-dir",
        ),
    ),
}


def _parse(arguments: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    stages = parser.add_subparsers(dest="stage", required=True)
    for name, (text, options) in STAGES.items():
        stage = stages.add_parser(name, help=text, description=text)
        stage.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
        for option in options:
            stage.add_argument(f"--{option}", type=Path, required=True)
        if name == "export":
            # Needed for the pilot records: the fixtures must have passed.
            stage.add_argument("--fixture-run-dir", type=Path)
        elif name == "collect":
            stage.add_argument(
                "--session-dir", type=Path, action="append", required=True
            )
            stage.add_argument(
                "--workflow-ended",
                action="store_true",
                help="no subagent is running any more",
            )
            stage.add_argument(
                "--fail-isolation-violations",
                action="store_true",
                help="use ONLY after the owner's decision: count a session that "
                "used anything except its own two files as a failed attempt, "
                "which gets the one normal retry; its answer is never used",
            )
        elif name == "labels":
            stage.add_argument("--page-dir", type=Path)
            stage.add_argument("--lock-dir", type=Path)
    return parser.parse_args(arguments)


def main(arguments: Sequence[str] | None = None, repo_root: Path = REPO_ROOT) -> None:
    args = _parse(arguments)
    config = load_check_config(args.config, repo_root)
    if args.stage == "requests":
        result = rebuild_requests(
            config, args.sample_dir, args.source_requests_dir, args.output_dir
        )
    elif args.stage == "fixtures":
        result = fixture_package(config, args.output_dir)
    elif args.stage == "export":
        result = export_messages(
            config,
            args.requests_dir,
            args.run_dir,
            args.work_dir,
            fixture_run_dir=args.fixture_run_dir,
        )
    elif args.stage == "open":
        result = open_folders(args.requests_dir, args.run_dir, args.work_dir)
    elif args.stage == "collect":
        result = collect_answers(
            config,
            args.requests_dir,
            args.run_dir,
            args.work_dir,
            args.session_dir,
            ended=args.workflow_ended,
            fail_violations=args.fail_isolation_violations,
        )
    elif args.stage == "check-fixtures":
        result = check_fixtures(config, args.run_dir)
    elif args.stage == "labels":
        result = run_label_file(
            config,
            args.sample_dir,
            args.requests_dir,
            args.run_dir,
            args.output_dir,
            page_dir=args.page_dir,
            lock_dir=args.lock_dir,
        )
    elif args.stage == "select":
        result = run_check_sample(config, args.labels_dir, args.output_dir)
    elif args.stage == "page":
        result = run_check_page(
            config,
            args.sample_dir,
            args.requests_dir,
            args.run_dir,
            args.selection_dir,
            args.output_dir,
        )
    elif args.stage == "lock":
        result = lock_owner_export(config, args.export, args.page_dir, args.lock_dir)
    else:
        result = run_comparison(
            config,
            args.sample_dir,
            args.requests_dir,
            args.run_dir,
            args.labels_dir,
            args.selection_dir,
            args.page_dir,
            args.lock_dir,
            args.output_dir,
        )
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
