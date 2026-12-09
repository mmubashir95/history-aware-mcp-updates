"""Run Activity 03.04 evidence preparation from accepted frozen inputs."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from mcp_history_security.data.histor.labeling_evidence import (
    run_labeling_evidence_preparation,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--evidence-dir", type=Path, required=True)
    parser.add_argument("--partition-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    print(
        run_labeling_evidence_preparation(
            args.evidence_dir,
            args.partition_dir,
            args.output_dir,
            command=["python", *sys.argv],
        )
    )


if __name__ == "__main__":
    main()
