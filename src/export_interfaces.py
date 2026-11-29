"""
export_interfaces.py - write two plain CSV feeds that another tool could read
(for example a freight planner or an exceptions queue):

  outputs/interfaces/weekly_outbound_orders.csv  recommended order per SKU for the plan week
  outputs/interfaces/exceptions_feed.csv         SKUs that need a planner's review, with the reason
Columns: docs/interfaces.md

Run after simulate.py:  python src/export_interfaces.py
"""
import pandas as pd
import config as cfg

OUT = cfg.ROOT / "outputs" / "interfaces"
PLAN = cfg.OUT_TABLES / "replenishment_plan.csv"
WEEKLY = cfg.OUT_TABLES / "simulation_weekly.csv"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if not PLAN.exists() or not WEEKLY.exists():
        (OUT / "STATUS.txt").write_text(
            "Not generated yet. Run python src/simulate.py first.\n"
        )
        print("Simulation tables not found; wrote outputs/interfaces/STATUS.txt")
        return

    plan = pd.read_csv(PLAN)
    weekly_sales = pd.read_parquet(cfg.PROCESSED / "weekly_sales.parquet")
    week_start = weekly_sales[["wm_yr_wk", "week_start"]].drop_duplicates()
    plan = plan.merge(week_start, on="wm_yr_wk", how="left")
    plan["need_by_week_start"] = (
        pd.to_datetime(plan["week_start"]) + pd.to_timedelta(cfg.LEAD_TIME_WEEKS, unit="W")
    )
    orders = pd.DataFrame({
        "sku": plan["sku"],
        "store_id": cfg.STORE_ID,
        "week_start": plan["week_start"],
        "wm_yr_wk": plan["wm_yr_wk"],
        "order_qty": plan["order_qty"],
        "unit_cost": plan["unit_cost"],
        "sell_price": plan["price"],
        "need_by_week_start": plan["need_by_week_start"].dt.strftime("%Y-%m-%d"),
        "source_policy": "statistical_95",
    })
    orders.to_csv(OUT / "weekly_outbound_orders.csv", index=False)

    flagged = plan[plan["review_status"] == "needs_review"].copy()
    flagged["flag_type"] = "ok"
    flagged.loc[flagged["stockout_risk"], "flag_type"] = "stockout_risk"
    flagged.loc[flagged["overstock_flag"] & ~flagged["stockout_risk"], "flag_type"] = "overstock"
    exc = pd.DataFrame({
        "sku": flagged["sku"],
        "store_id": cfg.STORE_ID,
        "week_start": flagged["week_start"],
        "flag_type": flagged["flag_type"],
        "severity": flagged["flag_type"],
        "order_qty": flagged["order_qty"],
        "forecast_units": flagged["forecast"],
        "on_hand_proxy": flagged["on_hand_start"],
        "reason": flagged["flag_type"],
        "review_status": flagged["review_status"],
    })
    exc.to_csv(OUT / "exceptions_feed.csv", index=False)
    (OUT / "STATUS.txt").write_text(
        f"Generated from replenishment_plan.csv\n"
        f"weekly_outbound_orders.csv: {len(orders)} rows\n"
        f"exceptions_feed.csv: {len(exc)} rows (needs_review only)\n"
    )
    print(f"Wrote {len(orders)} outbound order rows and {len(exc)} exception rows.")


if __name__ == "__main__":
    main()
