"""
plan_week.py - rebuild the planner's view of ANY holdout week, using only what was
known at the start of that week.

Why this exists: outputs/tables/replenishment_plan.csv is the plan for the LAST
holdout week only. The weekly planner agent needs the plan for each of the 26 weeks,
and the measurement of the agent is only fair if the plan for week W never touches
week W's (or later) actual sales.

What is known at the start of week W (the "review"):
  * actual sales of weeks BEFORE W (so the inventory the simulator carried to W),
  * the forecast for week W (made before W; one-week-ahead, from holdout_forecasts),
  * safety-stock inputs (forecast-error sigma from the 26 pre-holdout weeks),
  * the shelf price for week W.
NOT known: week W's actual demand, sales, lost sales or end-of-week stock.

How the start-of-week state is derived (no use of week W's sales):
  on_hand_start(W) = on_hand_end(W-1) + order placed in week W-L  (arrives at the start of W)
  on_order_before(W) = orders placed in weeks W-L+1 .. W-1       (still in transit)
  For the first holdout week the state is the opening stock the simulator assumes
  (order-up-to level, nothing on order).
These come from replaying simulate.simulate_policy on the weeks before W only. A test
checks that the result equals the simulator's own week-W row, and that changing actual
sales in W and later does not change the plan.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as cfg  # noqa: E402
import policy as pol  # noqa: E402
import simulate as sim  # noqa: E402

# Columns the agent is allowed to see. Anything about week-W outcomes is deliberately absent.
PLAN_COLUMNS = [
    "sku", "abc_class", "wm_yr_wk", "forecast", "ma_4", "sigma", "z", "safety_stock", "reorder_point",
    "order_up_to", "on_hand_start", "on_order_before", "inventory_position", "lead_time_demand_need",
    "order_qty", "price", "unit_cost", "weeks_of_cover", "stockout_risk", "overstock_flag",
    "slow_mover", "review_status", "baseline_risk",
]
OUTCOME_COLUMNS = {"actual", "demand", "sales", "lost_sales", "on_hand_end", "stockout"}


def load_inputs() -> dict:
    """Read the project's own prepared files (no new data)."""
    hold = pd.read_parquet(cfg.PROCESSED / "holdout_forecasts.parquet")
    weekly = pd.read_parquet(cfg.PROCESSED / "weekly_sales.parquet")
    sigma = pd.read_csv(cfg.OUT_TABLES / "forecast_error_sigma.csv")
    return {"hold": hold, "weekly": weekly, "prices": sim._prices(weekly),
            "sigma_map": sim._sigma_map(sigma),
            "week_start": weekly[["wm_yr_wk", "week_start"]].drop_duplicates().set_index("wm_yr_wk")["week_start"]}


def holdout_weeks(inp: dict) -> list[int]:
    return [int(w) for w in sorted(inp["hold"].wm_yr_wk.unique())]


def build_week_plan(wk: int, inp: dict | None = None, lead_time: int = cfg.LEAD_TIME_WEEKS,
                    service_level: float = cfg.SERVICE_LEVEL) -> pd.DataFrame:
    """Plan for holdout week `wk` from information available at its start. One row per SKU."""
    inp = inp or load_inputs()
    hold = inp["hold"]
    weeks = holdout_weeks(inp)
    if wk not in weeks:
        raise ValueError(f"week {wk} is not a holdout week; choose one of {weeks[0]}..{weeks[-1]}")
    L, R = int(lead_time), cfg.REVIEW_PERIOD_WEEKS
    z = pol.z_from_service_level(service_level)
    i = weeks.index(wk)

    past = hold[hold.wm_yr_wk < wk]                           # actual sales of PAST weeks only
    cur = hold[hold.wm_yr_wk == wk].drop(columns=["actual"])  # week W forecasts; its actual is dropped here
    if i > 0:
        past_sim = sim.simulate_policy(past, inp["prices"], inp["sigma_map"], "statistical", L, service_level)
        past_weeks = weeks[:i]

    rows = []
    for rec in cur.itertuples(index=False):
        sku = rec.sku
        sig = inp["sigma_map"][sku]
        ss = pol.safety_stock(sig, z, L, R)
        S = pol.order_up_to(rec.hybrid, ss, L, R)
        rop = pol.reorder_point(rec.hybrid, ss, L)
        if i == 0:
            on_hand_start, on_order_before = float(S), 0.0    # the simulator's opening stock
        else:
            g = past_sim[past_sim.sku == sku].set_index("wm_yr_wk")
            oh_prev = float(g.loc[past_weeks[-1], "on_hand_end"])
            arrive_wk = weeks[i - L] if i - L >= 0 else None   # order placed L weeks ago lands now
            arrival = float(g.loc[arrive_wk, "order_qty"]) if arrive_wk is not None else 0.0
            in_transit_weeks = [weeks[j] for j in range(max(i - L + 1, 0), i)]
            on_order_before = float(sum(g.loc[w, "order_qty"] for w in in_transit_weeks))
            on_hand_start = oh_prev + arrival
        ip = on_hand_start + on_order_before
        need = float(rec.hybrid) * L + ss
        price_row = inp["prices"][(inp["prices"].sku == sku) & (inp["prices"].wm_yr_wk == wk)]
        price = float(price_row.price.iloc[0]) if len(price_row) else 0.0
        cost = float(price_row.unit_cost.iloc[0]) if len(price_row) else 0.0
        fc = float(rec.hybrid)
        cover = ip / max(fc, 0.5)
        rows.append({
            "sku": sku, "abc_class": rec.abc_class, "wm_yr_wk": wk, "forecast": fc, "ma_4": float(rec.ma_4),
            "sigma": sig, "z": z, "safety_stock": ss, "reorder_point": rop, "order_up_to": S,
            "on_hand_start": on_hand_start, "on_order_before": on_order_before, "inventory_position": ip,
            "lead_time_demand_need": need, "order_qty": pol.order_qty(S, on_hand_start, on_order_before),
            "price": price, "unit_cost": cost, "weeks_of_cover": cover,
            "stockout_risk": bool(ip < need),                       # same rule as simulate.flags_for_plan
            "overstock_flag": bool(cover > cfg.OVERSTOCK_COVER_WEEKS),
            "slow_mover": bool(fc < cfg.SLOW_MOVER_UNITS),
            # naive baseline: position below the last-4-week average demand over the lead time,
            # no forecast model and no safety stock (a plain "minimum level" check)
            "baseline_risk": bool(ip < float(rec.ma_4) * L),
        })
    plan = pd.DataFrame(rows, columns=PLAN_COLUMNS)
    plan["review_status"] = np.where(plan.stockout_risk | plan.overstock_flag, "needs_review", "auto_approve_candidate")
    plan = plan[PLAN_COLUMNS]
    assert not (OUTCOME_COLUMNS & set(plan.columns)), "plan must not carry outcome columns"
    return plan
