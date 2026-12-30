"""Run the stages of the Activity 03.06 labeling pilot; prints counts only."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from mcp_history_security.data.histor.labeling_pilot_analysis import run_analysis
from mcp_history_security.data.histor.labeling_pilot_channel import (
    run_fixture_check,
    run_pilot_assessment,
)
from mcp_history_security.data.histor.labeling_pilot_page import run_pages
from mcp_history_security.data.histor.labeling_pilot_review import (
    ADJUDICATION,
    lock_export,
    run_settling_page,
)
from mcp_history_security.data.histor.labeling_pilot_sample import (
    load_pilot_config,
    run_eligibility_check,
    run_requests,
    run_sample,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = REPO_ROOT / "configs/labeling/histor_labeling_pilot.yaml"

# Stage: help text, then the directories and files that it needs.
STAGES = {
    "eligibility-check": (
        "repeat the exposure check of the Phase 02 eligibility documents",
        ("output-dir",),
    ),
    "sample": ("select the pilot sample (sealed)", ("output-dir",)),
    "requests": (
        "build Claude's request package; sends nothing",
        ("sample-dir", "output-dir"),
    ),
    "pages": (
        "build one labeling page per reviewer",
        ("sample-dir", "requests-dir", "output-dir"),
    ),
    "lock": (
        "validate and lock one reviewer's export",
        ("export", "reviewer", "page-dir", "lock-dir"),
    ),
    "settling-page": (
        "build the page for settling disagreements",
        ("sample-dir", "requests-dir", "page-dir", "lock-dir", "output-dir"),
    ),
    "lock-adjudication": (
        "validate and lock the adjudication export",
        ("export", "page-dir", "lock-dir"),
    ),
    "fixture-check": (
        "send the six project-written fixtures to Claude (costs money)",
        ("output-dir",),
    ),
    "assess": (
        "send the pilot requests to Claude after both locks (costs money)",
        ("requests-dir", "lock-dir", "output-dir"),
    ),
    "analyze": (
        "compute the results from the locked files",
        (
            "sample-dir",
            "requests-dir",
            "page-dir",
            "lock-dir",
            "assessment-dir",
            "output-dir",
        ),
    ),
}


def _parse() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    stages = parser.add_subparsers(dest="stage", required=True)
    for name, (text, options) in STAGES.items():
        stage = stages.add_parser(name, help=text, description=text)
        stage.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
        for option in options:
            kind = str if option == "reviewer" else Path
            stage.add_argument(f"--{option}", type=kind, required=True)
        if name == "analyze":
            # Not needed when the reviewers agreed on everything.
            stage.add_argument("--settling-dir", type=Path)
            stage.add_argument("--adjudication-lock-dir", type=Path)
    return parser.parse_args()


def main() -> None:
    args = _parse()
    config = load_pilot_config(args.config, REPO_ROOT)
    if args.stage == "eligibility-check":
        result = run_eligibility_check(config, args.output_dir)
    elif args.stage == "sample":
        result = run_sample(config, args.output_dir)
    elif args.stage == "requests":
        result = run_requests(config, args.sample_dir, args.output_dir)
    elif args.stage == "pages":
        result = run_pages(config, args.sample_dir, args.requests_dir, args.output_dir)
    elif args.stage == "lock":
        if args.reviewer not in config.reviewers:
            raise ValueError(f"unknown reviewer {args.reviewer!r}")
        result = lock_export(args.export, args.reviewer, args.page_dir, args.lock_dir)
    elif args.stage == "lock-adjudication":
        result = lock_export(args.export, ADJUDICATION, args.page_dir, args.lock_dir)
    elif args.stage == "settling-page":
        result = run_settling_page(
            config,
            args.sample_dir,
            args.requests_dir,
            args.page_dir,
            args.lock_dir,
            args.output_dir,
        )
    elif args.stage == "fixture-check":
        result = run_fixture_check(config, args.output_dir)
    elif args.stage == "assess":
        result = run_pilot_assessment(
            config, args.requests_dir, args.lock_dir, args.output_dir
        )
    else:
        result = run_analysis(
            config,
            args.sample_dir,
            args.requests_dir,
            args.page_dir,
            args.lock_dir,
            args.assessment_dir,
            args.output_dir,
            settling_dir=args.settling_dir,
            adjudication_lock_dir=args.adjudication_lock_dir,
        )
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
