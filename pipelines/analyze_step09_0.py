"""Run the Step 09.0 preliminary labeling feasibility analysis."""

from __future__ import annotations

import argparse
from pathlib import Path

from mcp_history_security.data.histor.step09 import run_step09


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--eligibility-dir", type=Path, required=True)
    parser.add_argument("--raw-dir", type=Path, required=True)
    parser.add_argument("--index", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    print(run_step09(args.eligibility_dir, args.raw_dir, args.index, args.output_dir))


if __name__ == "__main__":
    main()
