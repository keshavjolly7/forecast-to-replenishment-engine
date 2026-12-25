"""
simulate.py - replay the 26-week holdout as if we had been the planner.

Three policies, same demand, same lead time, same starting rule:

  Policy A  "days-of-supply spreadsheet" (original, fixed cover)
            Order up to 3 weeks of the 4-week moving average. No statistical SS.
            Cover does not grow with lead time.

  Policy A2 "adaptive days-of-supply" (fair spreadsheet baseline)
            Order up to (lead time + review + buffer) weeks of the 4-week MA.
            Buffer is chosen on the calibration window, not the holdout.

  Policy B  "statistical / forecast"
            Order up to (L+R)*weekly_forecast + safety stock, using the
            operational forecast (LightGBM on A/B, 4-week MA on C) and
            sigma = forecast-error std from the calibration window.

Each week, for each SKU (lost-sales, not backorders — leftover demand is lost,
which is realistic for grocery):
  1. Orders placed L weeks ago arrive.
  2. We review inventory and place a new order (arrives in L weeks).
  3. That week's actual sales (from M5) are filled from on-hand; leftovers are lost.

Starting inventory (assumption in docs/assumptions.md): on-hand at the start of
the first holdout week equals that policy's order-up-to level, with nothing in
the pipeline. This avoids a fake stockout in week 1.

Inventory dollars: end-of-week on-hand * unit cost, with unit cost = 70% of
that week's shelf price (config.UNIT_COST_PCT_OF_PRICE). We also report the
same inventory valued at shelf price. If a week has no price, we carry the
last known price forward.

Outputs (all under outputs/tables/):
  simulation_results.csv       headline comparison (default L=1, 95%)
  simulation_results_by_abc.csv
  simulation_weekly.csv        one row per SKU-week-policy (for charts / Power BI)
  replenishment_plan.csv       last holdout week, policy B, with flags
  sensitivity.csv              service level 90/95/98% x lead time 1/2/3 weeks
  dos_adaptive_tune.csv        calibration fill rate for each candidate buffer
  simulation_adaptive.csv      adaptive spreadsheet vs statistical policy, L=1/2/3

Run:  python src/simulate.py
"""
import numpy as np
import pandas as pd
import config as cfg
import policy as pol


def _prices(weekly: pd.DataFrame) -> pd.DataFrame:
    """Forward-fill shelf price per SKU; then fill any remaining gaps with the SKU median."""
    p = weekly[["sku", "wm_yr_wk", "avg_price"]].sort_values(["sku", "wm_yr_wk"]).copy()
    p["price"] = p.groupby("sku")["avg_price"].ffill()
    med = p.groupby("sku")["price"].transform("median")
    p["price"] = p["price"].fillna(med).fillna(0.0)
    p["unit_cost"] = p["price"] * cfg.UNIT_COST_PCT_OF_PRICE
    return p[["sku", "wm_yr_wk", "price", "unit_cost"]]


def _sigma_map(sigma: pd.DataFrame) -> dict:
    out = {}
    for r in sigma.itertuples(index=False):
        s = r.error_std
        if s != s or s <= 0:  # NaN or zero
            s = 0.25
        out[r.sku] = max(float(s), 0.25)
    return out


def _dos_cover_for(policy_name, lead_time, cover_weeks=None, buffer_weeks=None):
    """Weeks of cover for a spreadsheet policy. Adaptive cover grows with L+R."""
    if policy_name == "days_of_supply_adaptive":
        if buffer_weeks is None:
            raise ValueError("days_of_supply_adaptive needs buffer_weeks")
        return pol.adaptive_cover_weeks(lead_time, cfg.REVIEW_PERIOD_WEEKS, buffer_weeks)
    return cfg.DOS_COVER_WEEKS if cover_weeks is None else cover_weeks


def simulate_policy(hold, prices, sigma_map, policy_name, lead_time, service_level,
                    cover_weeks=None, buffer_weeks=None):
    """Return per-SKU-week rows for one policy under one (L, service level)."""
    z = pol.z_from_service_level(service_level) if policy_name == "statistical" else None
    weeks = list(hold.wm_yr_wk.sort_values().unique())
    week_i = {w: i for i, w in enumerate(weeks)}
    L = lead_time
    R = cfg.REVIEW_PERIOD_WEEKS
    dos_cover = None if policy_name == "statistical" else _dos_cover_for(
        policy_name, L, cover_weeks, buffer_weeks)
    rows = []

    for sku, g in hold.groupby("sku", sort=False):
        g = g.sort_values("wm_yr_wk")
        pr = prices[prices.sku == sku].set_index("wm_yr_wk")
        sig = sigma_map[sku]
        abc = g.abc_class.iloc[0]
        # Opening stock = first week's order-up-to.
        first = g.iloc[0]
        if policy_name == "statistical":
            ss0 = pol.safety_stock(sig, z, L, R)
            S0 = pol.order_up_to(first.hybrid, ss0, L, R)
        else:
            ss0 = 0.0
            S0 = pol.dos_order_up_to(first.ma_4, dos_cover)
        on_hand = float(S0)
        # pipeline[k] = quantity that will arrive at the start of holdout week k
        pipeline = [0.0] * (len(weeks) + int(L) + 2)

        for rec in g.itertuples(index=False):
            i = week_i[rec.wm_yr_wk]
            on_hand += pipeline[i]
            price = float(pr.loc[rec.wm_yr_wk, "price"]) if rec.wm_yr_wk in pr.index else 0.0
            cost = float(pr.loc[rec.wm_yr_wk, "unit_cost"]) if rec.wm_yr_wk in pr.index else 0.0

            if policy_name == "statistical":
                ss = pol.safety_stock(sig, z, L, R)
                S = pol.order_up_to(rec.hybrid, ss, L, R)
                rop = pol.reorder_point(rec.hybrid, ss, L)
                fc = float(rec.hybrid)
            else:
                ss = 0.0
                S = pol.dos_order_up_to(rec.ma_4, dos_cover)
                rop = S  # no separate ROP in a pure order-up-to spreadsheet rule
                fc = float(rec.ma_4)

            on_order = sum(pipeline[i + 1 :])
            qty = pol.order_qty(S, on_hand, on_order)
            arrive = i + int(L)
            if qty > 0 and arrive < len(pipeline):
                pipeline[arrive] += qty

            demand = float(rec.actual)
            sales = min(demand, on_hand)
            lost = demand - sales
            on_hand = on_hand - sales
            cover = on_hand / fc if fc > 0.5 else (np.inf if on_hand > 0 else 0.0)
            overstock = bool(cover > cfg.OVERSTOCK_COVER_WEEKS)

            rows.append({
                "sku": sku, "abc_class": abc, "wm_yr_wk": rec.wm_yr_wk,
                "policy": policy_name, "lead_time_weeks": L, "service_level": service_level,
                "forecast": fc, "sigma": sig, "z": z if z is not None else np.nan,
                "safety_stock": ss, "reorder_point": rop, "order_up_to": S,
                "order_qty": qty, "demand": demand, "sales": sales, "lost_sales": lost,
                "on_hand_end": on_hand, "on_order_after": sum(pipeline[i + 1 :]),
                "price": price, "unit_cost": cost,
                "inventory_dollars_cost": on_hand * cost,
                "inventory_dollars_shelf": on_hand * price,
                "stockout": lost > 0, "overstock": overstock, "weeks_of_cover": cover,
            })
    return pd.DataFrame(rows)


def summarize(df: pd.DataFrame) -> pd.Series:
    demand = df["demand"].sum()
    sales = df["sales"].sum()
    weeks = df["wm_yr_wk"].nunique()
    avg_units = df["on_hand_end"].mean()
    avg_cost = df["inventory_dollars_cost"].mean()
    avg_shelf = df["inventory_dollars_shelf"].mean()
    # Holding cost on the 26-week window: annual rate * 26/52 * average inventory at cost.
    hold_26w = avg_cost * cfg.HOLDING_COST_PCT * (cfg.HOLDOUT_WEEKS / 52)
    return pd.Series({
        "sku_weeks": len(df),
        "demand_units": demand,
        "sales_units": sales,
        "lost_sales_units": df["lost_sales"].sum(),
        "fill_rate": (sales / demand) if demand else np.nan,
        "stockout_sku_weeks": int(df["stockout"].sum()),
        "stockout_sku_week_share": df["stockout"].mean(),
        "overstock_sku_weeks": int(df["overstock"].sum()),
        "avg_inventory_units": avg_units,
        "avg_inventory_dollars_cost": avg_cost,
        "avg_inventory_dollars_shelf": avg_shelf,
        "holding_cost_dollars_26w": hold_26w,
        "holding_cost_dollars_annualized": avg_cost * cfg.HOLDING_COST_PCT,
        "total_order_qty": df["order_qty"].sum(),
    })


def flags_for_plan(plan: pd.DataFrame) -> pd.DataFrame:
    """Add stockout-risk, overstock, slow-mover, and auto-approve flags."""
    out = plan.copy()
    # Risk: inventory position cannot cover expected lead-time demand + safety stock.
    lt_need = out["forecast"] * out["lead_time_weeks"] + out["safety_stock"]
    ip = out["on_hand_start"] + out["on_order_before"]
    out["stockout_risk"] = ip < lt_need
    out["overstock_flag"] = out["weeks_of_cover"] > cfg.OVERSTOCK_COVER_WEEKS
    out["slow_mover"] = out["forecast"] < cfg.SLOW_MOVER_UNITS
    out["review_status"] = np.where(
        out["stockout_risk"] | out["overstock_flag"],
        "needs_review",
        "auto_approve_candidate",
    )
    return out


def calibration_forecasts() -> pd.DataFrame:
    """Forecasts for the 26 weeks before the holdout. Used only to tune the buffer."""
    fc = pd.read_parquet(cfg.PROCESSED / "lgbm_forecasts.parquet")
    hold_weeks = set(pd.read_parquet(cfg.PROCESSED / "holdout_forecasts.parquet").wm_yr_wk)
    cal = fc[~fc.wm_yr_wk.isin(hold_weeks)].copy()
    if cal.wm_yr_wk.nunique() != cfg.CALIBRATION_WEEKS:
        raise RuntimeError(
            f"expected {cfg.CALIBRATION_WEEKS} calibration weeks, got {cal.wm_yr_wk.nunique()}")
    return cal


def tune_adaptive_buffer(cal, prices, sigma_map, lead_time=None):
    """Pick the adaptive-DOS buffer on the calibration window. Never uses the holdout.

    Returns (chosen_buffer, tune_table). The selection rule is in
    policy.choose_adaptive_buffer: smallest buffer whose calibration fill rate
    is at least SERVICE_LEVEL; otherwise the highest fill rate.
    """
    L = cfg.LEAD_TIME_WEEKS if lead_time is None else lead_time
    rows = []
    fill_by_buffer = {}
    for buf in cfg.DOS_ADAPTIVE_BUFFER_CANDIDATES:
        sim = simulate_policy(cal, prices, sigma_map, "days_of_supply_adaptive",
                              lead_time=L, service_level=np.nan, buffer_weeks=buf)
        s = summarize(sim)
        fill_by_buffer[buf] = float(s.fill_rate)
        rows.append({
            "buffer_weeks": buf,
            "cover_weeks": pol.adaptive_cover_weeks(L, cfg.REVIEW_PERIOD_WEEKS, buf),
            "lead_time_weeks": L,
            "n_skus": int(cal.sku.nunique()),
            "n_weeks": int(cal.wm_yr_wk.nunique()),
            "sku_weeks": int(s.sku_weeks),
            "fill_rate": float(s.fill_rate),
            "avg_inventory_dollars_cost": float(s.avg_inventory_dollars_cost),
            "stockout_sku_weeks": int(s.stockout_sku_weeks),
            "meets_service_target": bool(s.fill_rate >= cfg.SERVICE_LEVEL),
        })
    chosen = pol.choose_adaptive_buffer(fill_by_buffer, cfg.SERVICE_LEVEL)
    tune = pd.DataFrame(rows)
    tune["chosen"] = tune.buffer_weeks == chosen
    tune["selection_rule"] = (
        "smallest buffer with calibration fill rate >= SERVICE_LEVEL; "
        "else highest calibration fill rate; ties go to the smaller buffer"
    )
    return chosen, tune


def main():
    cfg.OUT_TABLES.mkdir(parents=True, exist_ok=True)
    hold = pd.read_parquet(cfg.PROCESSED / "holdout_forecasts.parquet")
    weekly = pd.read_parquet(cfg.PROCESSED / "weekly_sales.parquet")
    sigma = pd.read_csv(cfg.OUT_TABLES / "forecast_error_sigma.csv")
    prices = _prices(weekly)
    sigma_map = _sigma_map(sigma)
    cal = calibration_forecasts()
    chosen_buffer, tune = tune_adaptive_buffer(cal, prices, sigma_map)
    tune.to_csv(cfg.OUT_TABLES / "dos_adaptive_tune.csv", index=False)

    # ----- Default headline run: L=1, service level 95%, DOS cover = 3 -----
    a = simulate_policy(hold, prices, sigma_map, "days_of_supply",
                        lead_time=cfg.LEAD_TIME_WEEKS, service_level=np.nan,
                        cover_weeks=cfg.DOS_COVER_WEEKS)
    # The spreadsheet rule has no service level, so NaN is passed; it never computes a z-value.
    b = simulate_policy(hold, prices, sigma_map, "statistical",
                        lead_time=cfg.LEAD_TIME_WEEKS, service_level=cfg.SERVICE_LEVEL)
    weekly_out = pd.concat([a, b], ignore_index=True)
    weekly_out.to_csv(cfg.OUT_TABLES / "simulation_weekly.csv", index=False)

    overall = pd.concat([
        summarize(a).to_frame("days_of_supply").T,
        summarize(b).to_frame("statistical").T,
    ])
    overall.index.name = "policy"
    overall = overall.reset_index()
    overall.to_csv(cfg.OUT_TABLES / "simulation_results.csv", index=False)

    by_abc = []
    for pol_name, df in [("days_of_supply", a), ("statistical", b)]:
        for cls, g in df.groupby("abc_class"):
            by_abc.append(summarize(g).to_frame().T.assign(policy=pol_name, abc_class=cls))
    by_abc = pd.concat(by_abc, ignore_index=True)
    by_abc.to_csv(cfg.OUT_TABLES / "simulation_results_by_abc.csv", index=False)

    # ----- Replenishment plan: policy B, last holdout week -----
    last = b[b.wm_yr_wk == b.wm_yr_wk.max()].copy()
    # Reconstruct start-of-week on-hand = end + sales (demand filled).
    last["on_hand_start"] = last["on_hand_end"] + last["sales"]
    # on_order before the review is on_order_after - order_qty + ? After review we added qty.
    last["on_order_before"] = last["on_order_after"] - last["order_qty"]
    last["weeks_of_cover"] = last["on_hand_end"] / last["forecast"].clip(lower=0.5)
    plan = flags_for_plan(last)
    keep = [
        "sku", "abc_class", "wm_yr_wk", "forecast", "sigma", "z", "safety_stock",
        "reorder_point", "order_up_to", "on_hand_start", "on_order_before",
        "order_qty", "demand", "sales", "lost_sales", "on_hand_end", "price",
        "unit_cost", "weeks_of_cover", "stockout_risk", "overstock_flag",
        "slow_mover", "review_status",
    ]
    plan[keep].to_csv(cfg.OUT_TABLES / "replenishment_plan.csv", index=False)

    # ----- Sensitivity grid -----
    sens_rows = []
    for L in (1, 2, 3):
        a_L = simulate_policy(hold, prices, sigma_map, "days_of_supply",
                              lead_time=L, service_level=np.nan,
                              cover_weeks=cfg.DOS_COVER_WEEKS)
        sens_rows.append(summarize(a_L).to_frame().T.assign(
            policy="days_of_supply", lead_time_weeks=L, service_level=np.nan,
            dos_cover_weeks=cfg.DOS_COVER_WEEKS,
        ))
        for sl in (0.90, 0.95, 0.98):
            b_Ls = simulate_policy(hold, prices, sigma_map, "statistical",
                                   lead_time=L, service_level=sl)
            sens_rows.append(summarize(b_Ls).to_frame().T.assign(
                policy="statistical", lead_time_weeks=L, service_level=sl,
                dos_cover_weeks=np.nan,
            ))
    sens = pd.concat(sens_rows, ignore_index=True)
    sens.to_csv(cfg.OUT_TABLES / "sensitivity.csv", index=False)

    # ----- Fair adaptive spreadsheet baseline (cover = L + R + tuned buffer) -----
    adaptive_rows = []
    adaptive_weekly = []
    for L in (1, 2, 3):
        a2 = simulate_policy(hold, prices, sigma_map, "days_of_supply_adaptive",
                             lead_time=L, service_level=np.nan, buffer_weeks=chosen_buffer)
        b_L = simulate_policy(hold, prices, sigma_map, "statistical",
                              lead_time=L, service_level=cfg.SERVICE_LEVEL)
        adaptive_weekly.append(a2)
        cover = pol.adaptive_cover_weeks(L, cfg.REVIEW_PERIOD_WEEKS, chosen_buffer)
        adaptive_rows.append(summarize(a2).to_frame().T.assign(
            policy="days_of_supply_adaptive", lead_time_weeks=L, service_level=np.nan,
            dos_cover_weeks=cover, buffer_weeks=chosen_buffer,
        ))
        adaptive_rows.append(summarize(b_L).to_frame().T.assign(
            policy="statistical", lead_time_weeks=L, service_level=cfg.SERVICE_LEVEL,
            dos_cover_weeks=np.nan, buffer_weeks=np.nan,
        ))
    adaptive = pd.concat(adaptive_rows, ignore_index=True)
    adaptive.to_csv(cfg.OUT_TABLES / "simulation_adaptive.csv", index=False)
    pd.concat(adaptive_weekly, ignore_index=True).to_csv(
        cfg.OUT_TABLES / "simulation_weekly_adaptive.csv", index=False)

    pd.set_option("display.float_format", "{:.4f}".format)
    print("Adaptive DOS buffer tuned on calibration "
          f"(not holdout): {chosen_buffer} week(s); "
          f"cover at L=1 is {pol.adaptive_cover_weeks(1, cfg.REVIEW_PERIOD_WEEKS, chosen_buffer)}")
    print(tune.to_string(index=False))
    print("\nDefault run (L=1 week, statistical service level 95%, DOS cover=3 weeks)")
    print(overall.to_string(index=False))
    print("\nBy ABC class:")
    print(by_abc.to_string(index=False))
    print("\nReplenishment plan (last holdout week, policy B):")
    print(plan["review_status"].value_counts().to_string())
    print(f"  auto-approve share = {(plan.review_status.eq('auto_approve_candidate').mean()):.3f}  "
          f"({int(plan.review_status.eq('auto_approve_candidate').sum())} of {len(plan)} SKUs)")
    print("\nSensitivity (fill rate and avg inventory $ at cost):")
    cols = ["policy", "lead_time_weeks", "service_level", "fill_rate",
            "avg_inventory_dollars_cost", "avg_inventory_units", "lost_sales_units"]
    print(sens[cols].to_string(index=False))
    print("\nAdaptive spreadsheet vs statistical policy (holdout):")
    print(adaptive[["policy", "lead_time_weeks", "dos_cover_weeks", "fill_rate",
                    "avg_inventory_dollars_cost", "stockout_sku_weeks"]].to_string(index=False))


if __name__ == "__main__":
    main()
