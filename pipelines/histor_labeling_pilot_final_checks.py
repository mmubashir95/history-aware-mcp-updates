"""Run the stages of the two checks that close Activity 03.06 (ADR 009).

The stages export, open, collect and lock are those of
histor_labeling_pilot_check.py.  Before the owner's file is locked, no stage of
the blind check prints anything about its mix.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from mcp_history_security.data.histor.labeling_pilot_final_checks import (
    load_final_config,
    run_blind_comparison,
    run_blind_page,
    run_blind_requests,
    run_blind_selection,
    run_outside_requests,
    run_outside_result,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = REPO_ROOT / "configs/labeling/histor_labeling_pilot_final_checks.yaml"

# Stage: help text, function, then the paths that it takes, in order.
STAGES = {
    "outside-requests": (
        "build the request package of the outside pairs",
        run_outside_requests,
        ("dataset", "output-dir"),
    ),
    "outside-result": (
        "count the labels of the outside pairs and apply the pass rule",
        run_outside_result,
        ("requests-dir", "run-dir", "output-dir"),
    ),
    "blind-select": (
        "fix the updates of the blind check (sealed)",
        run_blind_selection,
        ("output-dir",),
    ),
    "blind-requests": (
        "build the request package of the blind check",
        run_blind_requests,
        ("selection-dir", "output-dir"),
    ),
    "blind-page": (
        "build the owner's page",
        run_blind_page,
        ("selection-dir", "requests-dir", "output-dir"),
    ),
    "blind-compare": (
        "compare the answers, only after the owner's file is locked",
        run_blind_comparison,
        (
            "selection-dir",
            "requests-dir",
            "run-dir",
            "page-dir",
            "lock-dir",
            "output-dir",
        ),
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
    result = run(load_final_config(args.config, repo_root), *paths)
    print(json.dumps(result, indent=2, sort_keys=True))
    if result.get("rule_met") is False:
        raise SystemExit("The pass rule is not met: stop and show the owner.")


if __name__ == "__main__":
    main()
