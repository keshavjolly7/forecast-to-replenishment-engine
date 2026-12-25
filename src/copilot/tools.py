"""
tools.py - the ONLY place the copilot gets numbers from.

Each tool returns a plain dict (JSON-safe). Rules we follow so answers can be checked:
  * Numbers are already rounded for display (rates as percentages, dollars to 2 places).
    The copilot must quote them exactly as given.
  * Anything the copilot might want to say (a difference, a total) is computed HERE,
    in Python, and returned as its own field - so the language model never does arithmetic.
  * Errors are returned as {"error": "..."} rather than guessed around.

Data sources (all produced by earlier steps, nothing invented):
  outputs/tables/replenishment_plan.csv    policy B state at the last week of the replay
  outputs/tables/simulation_results*.csv   26-week headline results
  outputs/tables/model_metrics*.csv        forecast error
  data/processed/holdout_forecasts.parquet forecasts by method
  data/processed/weekly_sales.parquet      recent actual sales
  simulate.simulate_policy                 re-run live for what_if()
"""
from __future__ import annotations

import math
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

import config as cfg
import policy as pol
import simulate as sim

SKU_RE = re.compile(r"FOODS_\d_\d{3}")
FLAGS = {
    "stockout_risk": "stockout_risk",
    "overstock": "overstock_flag",
    "slow_mover": "slow_mover",
}
MIN_LEAD, MAX_LEAD = 1, 8            # what_if supports whole-week lead times in this range
MIN_SL, MAX_SL = 0.50, 0.995
DEFAULT_PO_DIR = cfg.ROOT / "outputs" / "copilot"
PO_TABLE_ROWS = 15                   # rows returned to the copilot; the full table is in the files


# ----------------------------------------------------------------- data loading
@lru_cache(maxsize=1)
def _data() -> dict:
    t = cfg.OUT_TABLES
    plan = pd.read_csv(t / "replenishment_plan.csv")
    weekly = pd.read_parquet(cfg.PROCESSED / "weekly_sales.parquet")
    wk_start = weekly[["wm_yr_wk", "week_start"]].drop_duplicates().set_index("wm_yr_wk")["week_start"]
    return {
        "plan": plan.set_index("sku", drop=False),
        "weekly": weekly,
        "week_start": wk_start,
        "hold": pd.read_parquet(cfg.PROCESSED / "holdout_forecasts.parquet"),
        "sim": pd.read_csv(t / "simulation_results.csv").set_index("policy"),
        "adaptive": (pd.read_csv(t / "simulation_adaptive.csv")
                     if (t / "simulation_adaptive.csv").exists() else None),
        "tune": (pd.read_csv(t / "dos_adaptive_tune.csv")
                 if (t / "dos_adaptive_tune.csv").exists() else None),
        "sim_abc": pd.read_csv(t / "simulation_results_by_abc.csv"),
        "model": pd.read_csv(t / "model_metrics.csv").set_index("method"),
        "model_abc": pd.read_csv(t / "model_metrics_by_abc.csv"),
        "sigma": pd.read_csv(t / "forecast_error_sigma.csv"),
        "prices": sim._prices(weekly),
    }


def _r(x, nd=2):
    """Round for display; return plain Python numbers (JSON-safe)."""
    if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))):
        return None
    return round(float(x), nd)


def _pct(frac, nd=1):
    return _r(float(frac) * 100.0, nd)


def _norm_sku(sku: str) -> str | None:
    m = SKU_RE.search(str(sku).upper())
    return m.group(0) if m else None


def _plan_week_label(plan: pd.DataFrame) -> dict:
    wk = int(plan["wm_yr_wk"].iloc[0])
    ws = _data()["week_start"].loc[wk]
    return {"wm_yr_wk": wk, "week_start": str(pd.Timestamp(ws).date())}


# ----------------------------------------------------------------- tool 0: headline
def _inventory_evidence(row_id: str) -> dict:
    """Paired-test evidence for an inventory difference, read from outputs/tables/backing_stats.csv.

    Added so an answer can say whether an inventory difference is statistically significant.
    Returns {} if the file or row is missing (the answer then makes no significance statement)."""
    path = cfg.OUT_TABLES / "backing_stats.csv"
    if not path.exists():
        return {}
    t = pd.read_csv(path).set_index("id")
    if row_id not in t.index:
        return {}
    r = t.loc[row_id]
    p = float(r["p_value"])
    return {
        "avg_inventory_dollars_cost_diff": _r(float(r["estimate"])),
        "avg_inventory_dollars_cost_diff_ci95": [_r(float(r["ci95_low"])), _r(float(r["ci95_high"]))],
        "avg_inventory_dollars_cost_diff_p_value": _r(p, 2),
        "avg_inventory_dollars_cost_diff_p_value_text": (f"= {p:.2f}" if p >= 0.01 else "< 0.0001"),
        "avg_inventory_difference_significant_at_5pct": bool(p < 0.05),
    }


def headline_results() -> dict:
    """Headline numbers from the 26-week holdout (same tables the README uses)."""
    d = _data()
    s, a = d["sim"].loc["statistical"], d["sim"].loc["days_of_supply"]
    m = d["model"]
    plan = d["plan"]
    auto_plan = plan[plan.review_status == "auto_approve_candidate"]
    auto = int(len(auto_plan))
    auto_zero = int((auto_plan.order_qty <= 0).sum())
    auto_pos = int((auto_plan.order_qty > 0).sum())
    return {
        "scope": f"store {cfg.STORE_ID}, {cfg.CATEGORY}, {plan.shape[0]} SKUs, weekly",
        "holdout_weeks": cfg.HOLDOUT_WEEKS,
        "assumptions": {
            "lead_time_weeks": cfg.LEAD_TIME_WEEKS,
            "service_level_pct": _pct(cfg.SERVICE_LEVEL, 0),
            "unit_cost_pct_of_price": _pct(cfg.UNIT_COST_PCT_OF_PRICE, 0),
            "spreadsheet_cover_weeks": cfg.DOS_COVER_WEEKS,
        },
        "statistical_policy": {
            "fill_rate_pct": _pct(s.fill_rate), "avg_inventory_dollars_cost": _r(s.avg_inventory_dollars_cost),
            "lost_sales_units": _r(s.lost_sales_units, 0), "stockout_sku_weeks": int(s.stockout_sku_weeks),
            "overstock_sku_weeks": int(s.overstock_sku_weeks),
        },
        "spreadsheet_policy": {
            "fill_rate_pct": _pct(a.fill_rate), "avg_inventory_dollars_cost": _r(a.avg_inventory_dollars_cost),
            "lost_sales_units": _r(a.lost_sales_units, 0), "stockout_sku_weeks": int(a.stockout_sku_weeks),
            "overstock_sku_weeks": int(a.overstock_sku_weeks),
        },
        "difference": {
            "fill_rate_pp": _r((s.fill_rate - a.fill_rate) * 100, 1),
            "avg_inventory_dollars_cost_pct": _r((s.avg_inventory_dollars_cost / a.avg_inventory_dollars_cost - 1) * 100, 1),
            **_inventory_evidence("inv_diff_L1"),
        },
        **_adaptive_headline(d, s),
        "forecast_wape_pct": {
            "hybrid_lgbm_AB_ma4_C": _pct(m.loc["hybrid", "WAPE"]),
            "lightgbm_only": _pct(m.loc["lgbm", "WAPE"]),
            "moving_average_4wk": _pct(m.loc["ma_4", "WAPE"]),
        },
        "auto_approve_candidates": {
            "count": auto, "of_skus": int(len(plan)), "share_pct": _pct(auto / len(plan)),
            "with_zero_order_qty": auto_zero, "with_positive_order_qty": auto_pos,
            "note": ("Auto-approve is a rule (no stockout-risk or overstock flag), not a measured "
                     "approval rate. Candidates with a zero recommended order do not appear on an "
                     "auto-approve purchase-order draft."),
        },
    }


def _adaptive_buffer(d) -> float | None:
    tune = d.get("tune")
    if tune is None or "chosen" not in tune.columns:
        return None
    chosen = tune[tune.chosen.astype(bool)]
    if chosen.empty:
        return None
    return float(chosen.buffer_weeks.iloc[0])


def _adaptive_row(d, lead_time: int):
    ada = d.get("adaptive")
    if ada is None:
        return None
    rows = ada[(ada.policy == "days_of_supply_adaptive") & (ada.lead_time_weeks == lead_time)]
    return None if rows.empty else rows.iloc[0]


def _adaptive_headline(d, statistical) -> dict:
    row = _adaptive_row(d, cfg.LEAD_TIME_WEEKS)
    buf = _adaptive_buffer(d)
    if row is None or buf is None:
        return {}
    out = {
        "adaptive_spreadsheet_policy": {
            "cover_weeks": _r(row.dos_cover_weeks, 1),
            "buffer_weeks": _r(buf, 1),
            "fill_rate_pct": _pct(row.fill_rate),
            "avg_inventory_dollars_cost": _r(row.avg_inventory_dollars_cost),
            "lost_sales_units": _r(row.lost_sales_units, 0),
            "stockout_sku_weeks": int(row.stockout_sku_weeks),
            "overstock_sku_weeks": int(row.overstock_sku_weeks),
            "note": ("Fair spreadsheet baseline: cover = lead time + review + buffer. "
                     "Buffer chosen on the calibration window, not the holdout."),
        },
        "statistical_vs_adaptive": {
            "fill_rate_pp": _r((statistical.fill_rate - row.fill_rate) * 100, 1),
            "avg_inventory_dollars_cost_diff": _r(
                statistical.avg_inventory_dollars_cost - row.avg_inventory_dollars_cost),
            **_inventory_evidence("inv_diff_adaptive_L1"),
        },
    }
    return out


# ----------------------------------------------------------------- tool 1: list
def list_at_risk_items(flag: str = "stockout_risk", limit: int = 10) -> dict:
    """List SKUs carrying a flag. flag: stockout_risk | overstock | slow_mover |
    needs_review | auto_approve.  Sorted by how urgent they are."""
    plan = _data()["plan"].copy()
    f = str(flag).lower().replace("-", "_").replace(" ", "_")
    if f in FLAGS:
        sel = plan[plan[FLAGS[f]]]
    elif f == "needs_review":
        sel = plan[plan.review_status == "needs_review"]
    elif f in ("auto_approve", "auto_approve_candidate"):
        sel = plan[plan.review_status == "auto_approve_candidate"]
        f = "auto_approve"
    else:
        return {"error": f"unknown flag '{flag}'. Use one of: stockout_risk, overstock, slow_mover, needs_review, auto_approve."}

    plan["inventory_position"] = plan.on_hand_start + plan.on_order_before
    plan["gap_to_rop"] = plan.reorder_point - plan.inventory_position
    if f == "overstock":
        sel = sel.sort_values("weeks_of_cover", ascending=False)
    elif f in ("stockout_risk", "needs_review"):
        sel = sel.assign(gap=(sel.reorder_point - (sel.on_hand_start + sel.on_order_before)))
        sel = sel.sort_values("gap", ascending=False)
    else:
        sel = sel.sort_values("forecast", ascending=False)
    n_total = len(sel)
    items = []
    for r in sel.head(int(limit)).itertuples(index=False):
        items.append({
            "sku": r.sku, "abc_class": r.abc_class,
            "forecast_units": _r(r.forecast, 1),
            "inventory_position_units": _r(r.on_hand_start + r.on_order_before, 1),
            "reorder_point_units": _r(r.reorder_point, 1),
            "weeks_of_cover": _r(r.weeks_of_cover, 1),
            "order_qty_units": _r(r.order_qty, 1),
        })
    out = {"flag": f, "week": _plan_week_label(plan), "count": int(n_total), "of_skus": int(len(plan)),
           "showing": len(items), "items": items,
           # Every SKU carrying the flag, even when `items` shows only the first `limit` rows.
           "all_flagged_skus": [str(x) for x in sel.sku.tolist()]}
    if f == "stockout_risk":
        out["flag_meaning"] = (
            "Stockout risk means the inventory position (on-hand plus on-order) is below the "
            "reorder point in the plan week. It is not a forecast of which SKUs will stock out "
            "over a future multi-week horizon."
        )
        out["horizon_note"] = (
            "The engine does not compute a stockout forecast for a future horizon such as the "
            "next 3 weeks. This list is the plan-week flag only."
        )
    if f in ("stockout_risk", "overstock", "needs_review"):
        po_flag = f.replace("_", "-")
        out["purchase_order_hint"] = (
            f"To draft a purchase order for ALL {int(n_total)} SKUs carrying this flag, call "
            f"draft_purchase_order with skus='{po_flag}'. The `items` list above may show only the "
            f"first rows; `all_flagged_skus` has every flagged SKU id.")
    elif f == "auto_approve":
        n_zero = int((sel.order_qty <= 0).sum())
        n_pos = int((sel.order_qty > 0).sum())
        out["with_zero_order_qty"] = n_zero
        out["with_positive_order_qty"] = n_pos
        out["note"] = (
            "Auto-approve is a rule (no stockout-risk or overstock flag), not a measured approval "
            "rate. Candidates with a zero recommended order do not appear on an auto-approve "
            "purchase-order draft."
        )
    return out


# ----------------------------------------------------------------- tool 2: explain
def explain_item(sku: str) -> dict:
    """Everything the engine knows about one SKU: forecast, safety stock, reorder point,
    on-hand, and the specific reason it was (or was not) flagged."""
    d = _data()
    s = _norm_sku(sku)
    if s is None or s not in d["plan"].index:
        return {"error": f"SKU '{sku}' not found. SKUs look like FOODS_3_090 and must be one of the {len(d['plan'])} in scope."}
    r = d["plan"].loc[s]
    wk = int(r.wm_yr_wk)
    hold = d["hold"]
    h = hold[(hold.sku == s) & (hold.wm_yr_wk == wk)].iloc[0]
    weekly = d["weekly"]
    past = weekly[(weekly.sku == s) & (weekly.wm_yr_wk < wk)].sort_values("wm_yr_wk").tail(4)
    ip = r.on_hand_start + r.on_order_before
    lt_demand = r.forecast * cfg.LEAD_TIME_WEEKS
    method = "4-week moving average" if r.abc_class == "C" else "LightGBM model"
    reasons = []
    if bool(r.stockout_risk):
        reasons.append("stockout_risk: inventory position (on-hand plus on-order) is below the reorder point in the plan week; this is not a multi-week stockout forecast")
    if bool(r.overstock_flag):
        reasons.append("overstock: weeks of cover is above the overstock threshold")
    if bool(r.slow_mover):
        reasons.append("slow_mover: forecast is below the slow-mover threshold")
    if not reasons:
        reasons.append("no flags: inventory position is at or above the reorder point and cover is within limits")
    out = {
        "sku": s, "abc_class": r.abc_class, "week": _plan_week_label(d["plan"]),
        "forecast": {
            "method_used": method, "forecast_units": _r(r.forecast, 1),
            "lightgbm_units": _r(h.lgbm, 1), "moving_average_4wk_units": _r(h.ma_4, 1),
            "last_4_weeks_actual_units": [int(x) for x in past.units.tolist()],
        },
        "safety_stock": {
            "forecast_error_std_units": _r(r.sigma, 1), "z_value": _r(r.z, 2),
            "service_level_pct": _pct(cfg.SERVICE_LEVEL, 0),
            "lead_time_weeks": cfg.LEAD_TIME_WEEKS, "review_period_weeks": cfg.REVIEW_PERIOD_WEEKS,
            "protection_period_weeks": cfg.LEAD_TIME_WEEKS + cfg.REVIEW_PERIOD_WEEKS,
            "safety_stock_units": _r(r.safety_stock, 1),
        },
        "reorder_point_units": _r(r.reorder_point, 1),
        "lead_time_demand_units": _r(lt_demand, 1),
        "order_up_to_units": _r(r.order_up_to, 1),
        "inventory": {
            "on_hand_units": _r(r.on_hand_start, 1), "on_order_units": _r(r.on_order_before, 1),
            "inventory_position_units": _r(ip, 1),
            "gap_below_reorder_point_units": _r(max(r.reorder_point - ip, 0), 1),
            "weeks_of_cover_after_week": _r(r.weeks_of_cover, 1),
            "overstock_threshold_weeks": cfg.OVERSTOCK_COVER_WEEKS,
        },
        "recommended_order_units": _r(r.order_qty, 1),
        "unit_cost_proxy_dollars": _r(r.unit_cost, 2),
        "unit_cost_pct_of_price": _pct(cfg.UNIT_COST_PCT_OF_PRICE, 0),
        "shelf_price_dollars": _r(r.price, 2),
        "flags": {"stockout_risk": bool(r.stockout_risk), "overstock": bool(r.overstock_flag),
                  "slow_mover": bool(r.slow_mover)},
        "review_status": r.review_status,
        "why": reasons,
        "actual_demand_that_week_units": _r(r.demand, 0),
        "actual_lost_sales_that_week_units": _r(r.lost_sales, 1),
    }
    return out


# ----------------------------------------------------------------- tool 3: what-if
@lru_cache(maxsize=64)
def _run_policies(lead_time: int, service_level: float):
    d = _data()
    sigma_map = sim._sigma_map(d["sigma"])
    a = sim.simulate_policy(d["hold"], d["prices"], sigma_map, "days_of_supply", lead_time=lead_time,
                            service_level=np.nan, cover_weeks=cfg.DOS_COVER_WEEKS)
    b = sim.simulate_policy(d["hold"], d["prices"], sigma_map, "statistical", lead_time=lead_time,
                            service_level=service_level)
    return sim.summarize(a), sim.summarize(b)


def _summ(s: pd.Series) -> dict:
    return {"fill_rate_pct": _pct(s.fill_rate), "avg_inventory_dollars_cost": _r(s.avg_inventory_dollars_cost),
            "avg_inventory_units": _r(s.avg_inventory_units, 1), "lost_sales_units": _r(s.lost_sales_units, 0),
            "stockout_sku_weeks": int(s.stockout_sku_weeks), "overstock_sku_weeks": int(s.overstock_sku_weeks)}


def what_if(lead_time: float = None, service_level: float = None) -> dict:
    """Re-run the project's own 26-week simulation with a different lead time (whole weeks)
    and/or service level (e.g. 0.98 or 98). Compares the statistical policy and the 3-week
    days-of-supply spreadsheet rule at that lead time, and the scenario vs the default."""
    L = cfg.LEAD_TIME_WEEKS if lead_time is None else lead_time
    sl = cfg.SERVICE_LEVEL if service_level is None else service_level
    if sl is not None and sl > 1:      # allow "98" meaning 98%
        sl = sl / 100.0
    if float(L) != int(L) or not (MIN_LEAD <= int(L) <= MAX_LEAD):
        return {"error": f"lead_time must be a whole number of weeks between {MIN_LEAD} and {MAX_LEAD} (got {lead_time})."}
    if not (MIN_SL <= float(sl) <= MAX_SL):
        return {"error": f"service_level must be between {int(MIN_SL*100)}% and {MAX_SL*100:.1f}% (got {service_level})."}
    L, sl = int(L), round(float(sl), 4)
    a, b = _run_policies(L, sl)
    a0, b0 = _run_policies(cfg.LEAD_TIME_WEEKS, round(cfg.SERVICE_LEVEL, 4))
    d = _data()
    buf = _adaptive_buffer(d)
    adaptive_block = {}
    if buf is not None:
        sigma_map = sim._sigma_map(d["sigma"])
        a2 = sim.simulate_policy(d["hold"], d["prices"], sigma_map, "days_of_supply_adaptive",
                                 lead_time=L, service_level=np.nan, buffer_weeks=buf)
        a2s = sim.summarize(a2)
        adaptive_block = {
            "adaptive_spreadsheet_policy": {
                **_summ(a2s),
                "cover_weeks": _r(pol.adaptive_cover_weeks(L, cfg.REVIEW_PERIOD_WEEKS, buf), 1),
                "buffer_weeks": _r(buf, 1),
            },
            "statistical_vs_adaptive": {
                "fill_rate_pp": _r((b.fill_rate - a2s.fill_rate) * 100, 1),
                "avg_inventory_dollars_cost_pct": _r(
                    (b.avg_inventory_dollars_cost / a2s.avg_inventory_dollars_cost - 1) * 100, 1),
            },
        }
    return {
        "scenario": {"lead_time_weeks": L, "service_level_pct": _pct(sl, 1),
                     "spreadsheet_cover_weeks": cfg.DOS_COVER_WEEKS, "holdout_weeks": cfg.HOLDOUT_WEEKS},
        "statistical_policy": _summ(b),
        "spreadsheet_policy": _summ(a),
        **adaptive_block,
        "statistical_vs_spreadsheet": {
            "fill_rate_pp": _r((b.fill_rate - a.fill_rate) * 100, 1),
            "avg_inventory_dollars_cost_pct": _r((b.avg_inventory_dollars_cost / a.avg_inventory_dollars_cost - 1) * 100, 1),
            **(_inventory_evidence(f"inv_diff_L{L}") if abs(float(sl) - float(cfg.SERVICE_LEVEL)) < 1e-9 else {}),
        },
        "default_scenario": {"lead_time_weeks": cfg.LEAD_TIME_WEEKS, "service_level_pct": _pct(cfg.SERVICE_LEVEL, 1),
                             "statistical_fill_rate_pct": _pct(b0.fill_rate),
                             "statistical_avg_inventory_dollars_cost": _r(b0.avg_inventory_dollars_cost),
                             "spreadsheet_fill_rate_pct": _pct(a0.fill_rate),
                             "spreadsheet_avg_inventory_dollars_cost": _r(a0.avg_inventory_dollars_cost)},
        "statistical_change_vs_default": {
            "fill_rate_pp": _r((b.fill_rate - b0.fill_rate) * 100, 1),
            "avg_inventory_dollars_cost_pct": _r((b.avg_inventory_dollars_cost / b0.avg_inventory_dollars_cost - 1) * 100, 1),
        },
        "note": "Re-run of the project's 26-week replay (src/simulate.py); demand is the actual holdout sales; orders are not rounded to packs.",
    }


# Flag sets the PO tool can draft in full: key -> (plan column, set name shown in the draft, file label).
FLAG_PO_SETS = {
    "stockout-risk": ("stockout_risk", "all stockout-risk SKUs", "stockout_risk"),
    "stockout": ("stockout_risk", "all stockout-risk SKUs", "stockout_risk"),
    "overstock": ("overstock_flag", "all overstocked SKUs", "overstock"),
    "needs-review": ("needs_review", "all SKUs needing planner review", "needs_review"),
}

# ----------------------------------------------------------------- tool 4: PO
def draft_purchase_order(skus="auto-approve", out_dir: str | Path | None = None, label: str | None = None,
                         plan: pd.DataFrame | None = None) -> dict:
    """Build a purchase-order draft from the recommended order quantities.
    skus: a flag-set name ('stockout-risk', 'overstock', 'needs-review') for every SKU with that flag, a list of SKU ids, or 'auto-approve' for every auto-approve candidate with an order > 0.
    Quantities are rounded UP to whole units (no pack sizes in M5). Unit cost is a PROXY
    (70% of shelf price), not a real supplier cost. Writes CSV + markdown; returns the table."""
    # `plan` is for code callers only (the weekly planner agent passes the plan for any holdout week);
    # it is not in TOOL_SPECS, and anything that is not a DataFrame is ignored.
    if isinstance(plan, pd.DataFrame):
        plan = plan if plan.index.name == "sku" else plan.set_index("sku", drop=False)
    else:
        plan = _data()["plan"]
    plan = plan.assign(needs_review=lambda d: d.review_status == "needs_review")
    requested_n = None
    if isinstance(skus, str):
        key = skus.lower().replace("_", "-").replace(" ", "-")
        if key in FLAG_PO_SETS:
            col, set_name, label_name = FLAG_PO_SETS[key]
            sel = plan[plan[col]]
            requested_n = int(len(sel))
            label = label or f"{label_name}_{len(sel)}skus"
        elif key in ("auto-approve", "auto-approve-set", "auto"):
            sel = plan[(plan.review_status == "auto_approve_candidate") & (plan.order_qty > 0)]
            set_name = "auto-approve candidates"
            label = label or "auto_approve"
        else:
            skus = SKU_RE.findall(skus.upper())
    if not isinstance(skus, str):
        wanted, missing = [], []
        for x in skus:
            n = _norm_sku(x)
            (wanted if n in plan.index else missing).append(n or str(x))
        if not wanted:
            return {"error": f"None of the requested SKUs were found: {missing}"}
        sel = plan.loc[wanted]
        requested_n = len(wanted)
        set_name = "requested SKUs"
        label = label or f"custom_{len(wanted)}skus"
    else:
        missing = []
    sel = sel[sel.order_qty > 0].sort_index()
    if sel.empty:
        return {"error": "No lines: every selected SKU has a recommended order of 0.", "missing_skus": missing}

    week = _plan_week_label(plan)
    lines = []
    for r in sel.itertuples(index=False):
        qty = int(math.ceil(r.order_qty - 1e-9))
        ip = r.on_hand_start + r.on_order_before
        if r.stockout_risk:
            reason = (f"Stockout risk: inventory position {_r(ip,1)} is below reorder point {_r(r.reorder_point,1)}; "
                      f"order up to {_r(r.order_up_to,1)}")
        elif r.overstock_flag:
            reason = f"Overstock flag ({_r(r.weeks_of_cover,1)} weeks of cover); review before ordering"
        else:
            reason = (f"Routine replenishment: order up to {_r(r.order_up_to,1)} minus inventory position {_r(ip,1)}")
        lines.append({"sku": r.sku, "abc_class": r.abc_class, "qty_units": qty,
                      "unit_cost_proxy": _r(r.unit_cost, 2), "extended_cost": _r(qty * r.unit_cost, 2),
                      "review_status": r.review_status, "reason": reason})
    df = pd.DataFrame(lines)
    total_qty, total_cost = int(df.qty_units.sum()), _r(df.extended_cost.sum(), 2)

    out_dir = Path(out_dir) if out_dir else DEFAULT_PO_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path, md_path = out_dir / f"po_{label}.csv", out_dir / f"po_{label}.md"
    df.to_csv(csv_path, index=False)
    md = [f"# Purchase order DRAFT: {set_name}", "",
          f"Plan week starting {week['week_start']} (store {cfg.STORE_ID}). **Draft for planner approval; not sent to any supplier.**", "",
          "| SKU | Qty (units) | Unit cost (proxy) | Extended cost | Reason |", "|---|---:|---:|---:|---|"]
    for r in df.itertuples(index=False):
        md.append(f"| {r.sku} | {r.qty_units} | ${r.unit_cost_proxy:.2f} | ${r.extended_cost:.2f} | {r.reason} |")
    md += ["", f"**Total: {len(df)} lines, {total_qty} units, ${total_cost:,.2f}**", "",
           "Unit cost is a proxy (70% of shelf price) because M5 has no supplier costs. Quantities are rounded up to whole units."]
    md_path.write_text("\n".join(md) + "\n")

    scope_note = None
    if requested_n is not None:
        zero = requested_n - len(df)
        scope_note = (f"The draft covers {len(df)} of the {requested_n} SKUs in '{set_name}'"
                      + (f"; {zero} have a recommended order of 0 and are left off." if zero > 0 else "."))
    return {"set": set_name, "week": week, "lines": int(len(df)), "total_units": total_qty,
            "total_cost_dollars": total_cost, "scope_note": scope_note,
            "skipped_zero_order_or_missing": missing,
            "table_rows_shown": min(len(lines), PO_TABLE_ROWS), "table": lines[:PO_TABLE_ROWS],
            "files": {"csv": str(csv_path.relative_to(cfg.ROOT)) if cfg.ROOT in csv_path.parents else str(csv_path),
                      "markdown": str(md_path.relative_to(cfg.ROOT)) if cfg.ROOT in md_path.parents else str(md_path)},
            "note": "Draft only. Unit cost is a proxy (70% of shelf price); quantities rounded up to whole units."}


# ----------------------------------------------------------------- registry
TOOLS = {
    "headline_results": headline_results,
    "list_at_risk_items": list_at_risk_items,
    "explain_item": explain_item,
    "what_if": what_if,
    "draft_purchase_order": draft_purchase_order,
}

TOOL_SPECS = [  # JSON-schema descriptions the LLM sees
    {"name": "headline_results", "description": "Headline 26-week results: fill rate, inventory dollars, forecast error (WAPE), auto-approve share (including how many auto-approve candidates have a zero recommended order), for the statistical policy vs the spreadsheet days-of-supply policy. It ALSO holds the engine-wide assumptions (lead time, service level, unit cost as a percent of shelf price, spreadsheet cover weeks): use this tool for any question about the engine's assumptions or settings.",
     "parameters": {"type": "object", "properties": {}}},
    {"name": "list_at_risk_items", "description": "List SKUs carrying a flag, most urgent first. For stockout_risk, also returns flag_meaning and horizon_note: the flag means inventory position is below the reorder point in the plan week, not a multi-week stockout forecast. For auto_approve, also returns with_zero_order_qty and with_positive_order_qty. Always returns all_flagged_skus (every SKU with the flag, not only the rows shown).",
     "parameters": {"type": "object", "properties": {
         "flag": {"type": "string", "enum": ["stockout_risk", "overstock", "slow_mover", "needs_review", "auto_approve"]},
         "limit": {"type": "integer", "description": "max items to return (default 10)"}}, "required": ["flag"]}},
    {"name": "explain_item", "description": "Forecast, safety stock, reorder point, on-hand, recommended order and the reason for flags for ONE SKU that the user named. Only call it with a SKU id the user wrote; never pick or invent an example SKU. Its unit_cost_proxy is that one SKU's cost, not an engine-wide assumption, so do not use this tool to answer questions about the engine's assumptions (use headline_results).",
     "parameters": {"type": "object", "properties": {"sku": {"type": "string", "description": "e.g. FOODS_3_090"}}, "required": ["sku"]}},
    {"name": "what_if", "description": "Re-run the 26-week simulation with a different lead time (whole weeks, 1-8) and/or service level (e.g. 0.98).",
     "parameters": {"type": "object", "properties": {
         "lead_time": {"type": "integer"}, "service_level": {"type": "number"}}}},
    {"name": "draft_purchase_order", "description": "Draft a purchase order (CSV + markdown) for a whole flagged set or for named SKUs. To draft for ALL SKUs with a flag (for example every stockout-risk SKU), pass the flag name as a string: 'stockout-risk', 'overstock' or 'needs-review'. Do NOT pass the SKU ids shown in the list tool's `items` rows when the user asks for all flagged SKUs, because that list may be cut to the top rows. 'auto-approve' drafts every auto-approve candidate with an order above 0.",
     "parameters": {"type": "object", "properties": {
         "skus": {"description": "a set name: 'stockout-risk', 'overstock', 'needs-review' or 'auto-approve'; or a list of specific SKU ids",
                  "anyOf": [{"type": "array", "items": {"type": "string"}}, {"type": "string"}]}}, "required": ["skus"]}},
]


def call_tool(name: str, args: dict | None = None) -> dict:
    """Run a tool by name with arguments from the LLM or the router; never raises."""
    if name not in TOOLS:
        return {"error": f"unknown tool '{name}'"}
    try:
        return TOOLS[name](**(args or {}))
    except TypeError as e:
        return {"error": f"bad arguments for {name}: {e}"}
    except Exception as e:  # keep the copilot alive; surface the error text
        return {"error": f"{name} failed: {type(e).__name__}: {e}"}
