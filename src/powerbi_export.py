"""
powerbi_export.py - turn this project's result tables into a clean STAR SCHEMA for Power BI.

Star schema in one line: a few narrow "dimension" tables (who / what / when) and a few "fact"
tables (numbers, one row per event) that point at the dimensions through keys. Power BI filters
flow from dimension to fact, which is what makes slicers and DAX measures simple.

NOTHING is calculated here except trivial per-row arithmetic that is labelled below (0/1 flags,
absolute error, inventory position, order cost). Fill rate, WAPE, etc. are computed by the DAX
measures in powerbi/measures.dax. This script also writes powerbi/expected_values.csv: the same
KPIs computed independently in pandas, so you can check that your Power BI numbers match.

Run from the project root (after simulate.py and train_lgbm.py):
    python src/powerbi_export.py
Output: powerbi/data/*.csv  and  powerbi/expected_values.csv
"""
import pandas as pd
import config as cfg

OUT = cfg.ROOT / "powerbi" / "data"
T = cfg.OUT_TABLES
ND = 6  # decimal places kept in exported numbers (enough that totals match the Python tables)

POLICY_LABEL = {
    "days_of_supply": "Spreadsheet (3 weeks of supply)",
    "statistical": "Statistical (forecast + safety stock)",
}
METHOD_LABEL = {
    "hybrid": "Operational hybrid (LightGBM A/B, 4-wk avg C)",
    "lgbm": "LightGBM only",
    "ma_4": "4-week moving average (baseline)",
    "naive_last_week": "Naive: last week",
    "ma_13": "13-week moving average",
    "seasonal_naive_52": "Seasonal naive (same week last year)",
}
ABC_LABEL = {
    "A": "A - fastest third (by pre-holdout volume)",
    "B": "B - middle third",
    "C": "C - slowest third (intermittent demand)",
}


def write(df, name):
    """Round floats, turn booleans into 1/0 (easy to SUM in DAX) and save as UTF-8 CSV."""
    df = df.copy()
    for c in df.columns:
        if df[c].dtype == bool:
            df[c] = df[c].astype(int)
        elif pd.api.types.is_float_dtype(df[c]):
            df[c] = df[c].round(ND)
    df.to_csv(OUT / f"{name}.csv", index=False)
    print(f"  {name}.csv  {len(df):>6} rows  columns: {', '.join(df.columns)}")
    return df


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    weekly_sales = pd.read_csv(cfg.PROCESSED / "weekly_sales.csv")
    sku_list = pd.read_csv(cfg.PROCESSED / "sku_list.csv")
    fc = pd.read_csv(cfg.PROCESSED / "holdout_forecasts.csv")
    sim = pd.read_csv(T / "simulation_weekly.csv")
    plan = pd.read_csv(T / "replenishment_plan.csv")
    sens = pd.read_csv(T / "sensitivity.csv")

    holdout_weeks = sorted(fc["wm_yr_wk"].unique())
    plan_week = int(plan["wm_yr_wk"].iloc[0])

    # ---------------- dimensions ----------------
    print("Dimensions")
    dim_sku = sku_list.merge(
        weekly_sales.groupby("sku")["avg_price"].median().rename("median_shelf_price").reset_index(), on="sku")
    dim_sku["item_family"] = dim_sku["sku"].str.rsplit("_", n=1).str[0]  # e.g. FOODS_3
    dim_sku = dim_sku[["sku", "item_family", "abc_class", "units_52w_before_holdout", "median_shelf_price"]]
    write(dim_sku.sort_values("sku"), "dim_sku")

    write(pd.DataFrame({"abc_class": list(ABC_LABEL), "abc_label": list(ABC_LABEL.values()),
                        "sort_order": [1, 2, 3]}), "dim_abc")

    cal = weekly_sales[["wm_yr_wk", "week_start"]].drop_duplicates().sort_values("wm_yr_wk").reset_index(drop=True)
    cal["week_start"] = pd.to_datetime(cal["week_start"])
    cal["week_end"] = cal["week_start"] + pd.Timedelta(days=6)
    cal["week_index"] = range(1, len(cal) + 1)
    cal["year"] = cal["week_start"].dt.year
    cal["month_start"] = cal["week_start"].dt.to_period("M").dt.to_timestamp()
    cal["is_holdout_week"] = cal["wm_yr_wk"].isin(holdout_weeks)
    cal["holdout_week_number"] = cal["wm_yr_wk"].map({w: i + 1 for i, w in enumerate(holdout_weeks)}).astype("Int64")
    cal["is_plan_week"] = cal["wm_yr_wk"] == plan_week
    for c in ["week_start", "week_end", "month_start"]:
        cal[c] = cal[c].dt.strftime("%Y-%m-%d")
    write(cal, "dim_calendar")

    write(pd.DataFrame({"policy": list(POLICY_LABEL), "policy_label": list(POLICY_LABEL.values()),
                        "sort_order": [1, 2]}), "dim_policy")
    write(pd.DataFrame({"method": list(METHOD_LABEL), "method_label": list(METHOD_LABEL.values()),
                        "is_baseline_to_beat": [0, 0, 1, 0, 0, 0],
                        "sort_order": range(1, 7)}), "dim_method")

    # ---------------- facts ----------------
    print("Facts")
    # fact_forecast: one row per SKU x holdout week x method (long format so a slicer can pick the method)
    long = fc.melt(id_vars=["sku", "wm_yr_wk", "actual"], value_vars=list(METHOD_LABEL),
                   var_name="method", value_name="forecast")
    long["error"] = long["forecast"] - long["actual"]        # + = over-forecast
    long["abs_error"] = long["error"].abs()
    write(long[["sku", "wm_yr_wk", "method", "actual", "forecast", "error", "abs_error"]]
          .sort_values(["method", "sku", "wm_yr_wk"]), "fact_forecast")

    # fact_sim_weekly: one row per SKU x holdout week x policy (the 26-week replay, default assumptions)
    s = sim[["sku", "wm_yr_wk", "policy", "forecast", "safety_stock", "reorder_point", "order_up_to",
             "order_qty", "demand", "sales", "lost_sales", "on_hand_end", "unit_cost",
             "inventory_dollars_cost", "inventory_dollars_shelf", "stockout", "overstock", "weeks_of_cover"]]
    write(s.sort_values(["policy", "sku", "wm_yr_wk"]), "fact_sim_weekly")

    # fact_replenishment_plan: one row per SKU for the plan week (last week of the replay)
    p = plan.copy()
    p["inventory_position"] = p["on_hand_start"] + p["on_order_before"]          # on hand + on order
    p["gap_to_reorder_point"] = p["reorder_point"] - p["inventory_position"]    # > 0 means below ROP
    p["order_cost"] = p["order_qty"] * p["unit_cost"]                            # at cost proxy
    p["auto_approve"] = p["review_status"] == "auto_approve_candidate"
    flag = pd.Series("ok", index=p.index)
    flag[p["slow_mover"]] = "slow_mover"
    flag[p["overstock_flag"]] = "overstock"
    flag[p["stockout_risk"]] = "stockout_risk"      # most urgent flag wins (same rule as the exceptions feed)
    p["primary_flag"] = flag
    cols = ["sku", "wm_yr_wk", "forecast", "sigma", "z", "safety_stock", "reorder_point", "order_up_to",
            "on_hand_start", "on_order_before", "inventory_position", "gap_to_reorder_point", "order_qty",
            "unit_cost", "price", "order_cost", "weeks_of_cover", "stockout_risk", "overstock_flag",
            "slow_mover", "primary_flag", "review_status", "auto_approve"]
    write(p[cols].sort_values("sku"), "fact_replenishment_plan")

    # fact_sensitivity: one row per policy x lead time x service level (aggregate over all SKU-weeks, so
    # it cannot be sliced by SKU). Inventory $ per SKU = the table's average; store total = per SKU x SKUs.
    n_weeks = len(holdout_weeks)
    n_skus = int(sens["sku_weeks"].iloc[0] / n_weeks)
    q = sens.rename(columns={"avg_inventory_dollars_cost": "avg_inventory_dollars_cost_per_sku"})
    q["avg_inventory_dollars_cost_store_total"] = q["avg_inventory_dollars_cost_per_sku"] * n_skus
    q["n_skus"] = n_skus
    q["service_level_pct"] = (q["service_level"] * 100).round(0)
    q["scenario_label"] = [
        (f"Spreadsheet, lead time {lt} wk" if pol == "days_of_supply"
         else f"Statistical {int(sl)}%, lead time {lt} wk")
        for pol, lt, sl in zip(q["policy"], q["lead_time_weeks"], q["service_level_pct"].fillna(0))]
    # series_label = legend text for line charts (one line per policy / service level, lead time on the axis)
    q["series_label"] = [
        ("Spreadsheet (3 weeks of supply)" if pol == "days_of_supply" else f"Statistical, {int(sl)}% service level")
        for pol, sl in zip(q["policy"], q["service_level_pct"].fillna(0))]
    write(q[["policy", "lead_time_weeks", "service_level_pct", "series_label", "scenario_label", "n_skus", "sku_weeks",
             "demand_units", "sales_units", "lost_sales_units", "fill_rate", "stockout_sku_weeks",
             "overstock_sku_weeks", "avg_inventory_dollars_cost_per_sku",
             "avg_inventory_dollars_cost_store_total"]], "fact_sensitivity")

    # ---------------- expected values (independent pandas check of the DAX measures) ----------------
    # Columns: the DAX measure to look at, the filter to apply in a visual, and the value pandas gives.
    rows = []
    for pol, g in sim.groupby("policy"):
        f = f"dim_policy[policy] = {pol}"
        rows += [
            ("Fill Rate", f, g["sales"].sum() / g["demand"].sum(), "SUM(sales) / SUM(demand)"),
            ("Inventory $ per SKU", f, g["inventory_dollars_cost"].mean(), "average end-of-week inventory $ at cost over SKU-weeks"),
            ("Inventory $ Total", f, g["inventory_dollars_cost"].sum() / g["wm_yr_wk"].nunique(), "SUM(inventory $) / number of weeks"),
            ("Stockout SKU-Weeks", f, g["stockout"].sum(), "SKU-weeks with lost sales"),
            ("Lost Sales Units", f, g["lost_sales"].sum(), "SUM(lost_sales)"),
            ("Overstock SKU-Weeks", f, g["overstock"].sum(), "SKU-weeks with weeks of cover above the overstock threshold"),
        ]
    for m, g in long.groupby("method"):
        f = f"dim_method[method] = {m}"
        rows.append(("WAPE", f, g["abs_error"].sum() / g["actual"].sum(), "SUM(abs_error) / SUM(actual)"))
        rows.append(("Forecast Bias", f, g["error"].sum() / g["actual"].sum(), "SUM(forecast - actual) / SUM(actual)"))
        rows.append(("MAE (units per SKU-week)", f, g["abs_error"].mean(), "mean of abs_error"))
    rows += [
        ("Auto-Approve Share", "(none)", p["auto_approve"].mean(), "auto-approve SKUs / SKUs"),
        ("Auto-Approve SKUs", "(none)", int(p["auto_approve"].sum()), "count"),
        ("Stockout-Risk SKUs", "(none)", int(p["stockout_risk"].sum()), "count"),
        ("Recommended Order Cost", "(none)", p["order_cost"].sum(), "SUM(order_qty x unit_cost), cost proxy"),
    ]
    exp = pd.DataFrame(rows, columns=["dax_measure", "filter", "expected_value", "how_computed"])
    exp["expected_value"] = exp["expected_value"].astype(float).round(6)
    exp.to_csv(cfg.ROOT / "powerbi" / "expected_values.csv", index=False)
    print(f"  expected_values.csv  {len(exp)} rows")


if __name__ == "__main__":
    main()
