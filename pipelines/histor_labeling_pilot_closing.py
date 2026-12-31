"""Build the results of Activity 03.06 from the finished runs (ADR 010).

The finished folders come from the configuration.  No stage runs Claude or
changes a stored answer, and the printed output holds counts only.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from mcp_history_security.data.histor.labeling_pilot_closing import (
    load_closing_config,
    run_final_labels,
    run_results_page,
    run_summary,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = REPO_ROOT / "configs/labeling/histor_labeling_pilot_closing.yaml"

# Stage: help text, function, then the paths that it takes, in order.
STAGES = {
    "final-labels": (
        "write one row with label and usage for every record",
        run_final_labels,
        ("output-dir",),
    ),
    "summary": (
        "count the rows and recompute the attack test",
        run_summary,
        ("labels-dir", "output-dir"),
    ),
    "results-page": (
        "build the read-only results page",
        run_results_page,
        ("labels-dir", "summary-dir", "output-dir"),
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
    args = parser.parse_args(arguments)
    _, run, options = STAGES[args.stage]
    paths = [getattr(args, option.replace("-", "_")) for option in options]
    result = run(load_closing_config(args.config, repo_root), *paths)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
