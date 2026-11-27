"""
export_interfaces.py - write the two files later projects will read.

Project 2 (freight planner) reads weekly_outbound_orders.csv.
Project 4 (exceptions agent) reads exceptions_feed.csv.
See docs/shared-data-model.md for the column contract.

This script is a stub until Day 2 produces replenishment_plan.csv and
simulation_results.csv. Running it today writes a short status file only,
so nothing is invented.

Run:  python src/export_interfaces.py
"""
from pathlib import Path
import config as cfg

OUT = cfg.ROOT / "outputs" / "interfaces"
PLAN = cfg.OUT_TABLES / "replenishment_plan.csv"
SIM = cfg.OUT_TABLES / "simulation_results.csv"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if not PLAN.exists() or not SIM.exists():
        (OUT / "STATUS.txt").write_text(
            "Not generated yet. Run this again after Day 2 creates\n"
            "outputs/tables/replenishment_plan.csv and simulation_results.csv.\n"
            "Column contracts: docs/shared-data-model.md\n"
        )
        print("Day 2 tables not found; wrote outputs/interfaces/STATUS.txt")
        return

    # Day 2 will fill this in (join plan + simulation, write the two CSVs).
    raise NotImplementedError(
        "Wire this to replenishment_plan.csv once that file exists. "
        "Do not invent rows."
    )


if __name__ == "__main__":
    main()
