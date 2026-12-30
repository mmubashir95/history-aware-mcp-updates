"""Run Activity 03.05 LLM assessment preparation (single assessor, ADR 008)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from mcp_history_security.data.histor.llm_assessment import (
    run_assessment_ingest,
    run_trial_preparation,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser()
    stages = parser.add_subparsers(dest="stage", required=True)
    prepare = stages.add_parser(
        "prepare-trial", help="build the blinded training-only request package"
    )
    prepare.add_argument("--config", type=Path, required=True)
    prepare.add_argument("--evidence-dir", type=Path, required=True)
    prepare.add_argument("--raw-dir", type=Path, required=True)
    prepare.add_argument("--index", type=Path, required=True)
    prepare.add_argument("--output-dir", type=Path, required=True)
    prepare.add_argument("--profile-training-requests", action="store_true")
    ingest = stages.add_parser(
        "ingest", help="validate assessor responses and record assessment status"
    )
    ingest.add_argument("--config", type=Path, required=True)
    ingest.add_argument("--request-dir", type=Path, required=True)
    ingest.add_argument("--responses", type=Path, required=True)
    ingest.add_argument("--retry-responses", type=Path)
    ingest.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    command = ["python", *sys.argv]
    if args.stage == "prepare-trial":
        result = run_trial_preparation(
            args.config,
            args.evidence_dir,
            args.raw_dir,
            args.index,
            args.output_dir,
            repo_root=REPO_ROOT,
            profile_training_requests=args.profile_training_requests,
            command=command,
        )
    else:
        result = run_assessment_ingest(
            args.config,
            args.request_dir,
            args.responses,
            args.output_dir,
            repo_root=REPO_ROOT,
            retry_responses_path=args.retry_responses,
            command=command,
        )
    print(result)


if __name__ == "__main__":
    main()
