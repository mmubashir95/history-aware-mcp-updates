"""Run Activity 03.01 HISTOR labeling-feasibility analysis."""

from __future__ import annotations

import argparse
from pathlib import Path

from mcp_history_security.data.histor.labeling_feasibility import (
    run_labeling_feasibility,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--eligibility-dir", type=Path, required=True)
    parser.add_argument("--raw-dir", type=Path, required=True)
    parser.add_argument("--index", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    print(
        run_labeling_feasibility(
            args.eligibility_dir, args.raw_dir, args.index, args.output_dir
        )
    )


if __name__ == "__main__":
    main()
