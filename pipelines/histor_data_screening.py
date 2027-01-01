"""Run the stages of Activity 03.07, Automated Data Screening (ADR 011).

No stage runs Claude.  The printed output holds counts only; ``open`` also
lists working folders, whose names say nothing about a record.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from mcp_history_security.data.histor.data_screening import (
    collect_screening,
    export_screening,
    load_screening_config,
    open_screening,
    run_screening_fixtures,
    run_screening_labels,
    run_screening_pages,
    run_screening_requests,
    run_screening_sample,
    run_screening_summary,
    run_sizes,
)
from mcp_history_security.data.histor.labeling_pilot_subagent import check_fixtures

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = REPO_ROOT / "configs/labeling/histor_data_screening.yaml"

_RUN = ("requests-dir", "run-dir", "work-dir")
_FINISHED = ("sample-dir", "requests-dir", "run-dir")
# Stage: help text, function, then the paths that it takes, in order.
STAGES = {
    "sizes": (
        "measure the message of every remaining training update",
        run_sizes,
        ("output-dir",),
    ),
    "sample": (
        "draw the batch and propose its exposure entries",
        run_screening_sample,
        ("sizes-dir", "output-dir"),
    ),
    "requests": (
        "build the request package of the batch",
        run_screening_requests,
        ("sample-dir", "output-dir"),
    ),
    "fixtures": (
        "build the package of the six fixtures",
        run_screening_fixtures,
        ("output-dir",),
    ),
    "export": (
        "write one message folder per request of the next attempt",
        export_screening,
        _RUN,
    ),
    "open": ("list the folders that still need a subagent", open_screening, _RUN),
    "collect": (
        "check the session records and store the answers",
        collect_screening,
        _RUN,
    ),
    "check-fixtures": (
        "stop unless every fixture equals the case catalog",
        check_fixtures,
        ("run-dir",),
    ),
    "labels": (
        "write one row with label and usage for every record",
        run_screening_labels,
        (*_FINISHED, "output-dir"),
    ),
    "summary": (
        "count this batch, Activity 03.06 and the total",
        run_screening_summary,
        (*_FINISHED, "labels-dir", "output-dir"),
    ),
    "results-pages": (
        "build the read-only results pages",
        run_screening_pages,
        (*_FINISHED, "labels-dir", "summary-dir", "output-dir"),
    ),
}


def main(arguments: Sequence[str] | None = None, repo_root: Path = REPO_ROOT) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    stages = parser.add_subparsers(dest="stage", required=True)
    for name, (text, _, options) in STAGES.items():
        stage = stages.add_parser(name, help=text, description=text)
        stage.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
        for option in options:
            stage.add_argument(f"--{option}", type=Path, required=True)
        if name == "export":
            stage.add_argument(
                "--fixture-run-dir",
                type=Path,
                help="the finished fixture run; needed for the batch",
            )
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
                help="count a session that used anything except its own two files "
                "as a failed attempt, which gets the one normal retry; its answer "
                "is never used (ADR 011, item 4)",
            )
    args = parser.parse_args(arguments)
    _, run, options = STAGES[args.stage]
    paths = [getattr(args, option.replace("-", "_")) for option in options]
    more = {}
    if args.stage == "export":
        more = {"fixture_run_dir": args.fixture_run_dir}
    elif args.stage == "collect":
        paths.append(args.session_dir)
        more = {
            "ended": args.workflow_ended,
            "fail_violations": args.fail_isolation_violations,
        }
    result = run(load_screening_config(args.config, repo_root), *paths, **more)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
