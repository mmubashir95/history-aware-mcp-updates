"""Generate provisional, group-aware HISTOR partition candidates."""

from __future__ import annotations

import argparse
from pathlib import Path

from mcp_history_security.data.histor.partitioning import run_partitioning


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--eligibility-dir", type=Path, required=True)
    parser.add_argument("--evidence-dir", type=Path, required=True)
    parser.add_argument("--mapping-file", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    print(run_partitioning(**vars(args)))


if __name__ == "__main__":
    main()
