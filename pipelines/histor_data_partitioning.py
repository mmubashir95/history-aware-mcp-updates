"""Generate a provisional, group-aware HISTOR partition candidate (Activity 03.03).

All parameters come from the authoritative configuration file; the output
directory must be new or empty so earlier candidates are never overwritten.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from mcp_history_security.data.histor.partitioning import run_partitioning


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config", type=Path, default=Path("configs/data/histor_partitioning.yaml")
    )
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    manifest = run_partitioning(args.config, args.output_dir)
    print(
        json.dumps(
            {
                "status": manifest["status"],
                "selected_ratio": manifest["selected_ratio"],
                "validation": manifest["validation"],
                "counts": manifest["counts"]["by_partition"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
