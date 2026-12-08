"""
replay.py - measure the weekly planner agent on the 26 real holdout weeks.

For each holdout week W the agent is run with ONLY what was known at the start of W
(see plan_week.py). Its flags and PO draft are then compared with what really happened,
using the project's own simulator and the real M5 sales.

DEFINITION OF AN "ACTUAL STOCKOUT" (used for every precision/recall number)
  Statistical policy replayed by simulate.simulate_policy (lead time L, 95% service level),
  fed with the real M5 weekly sales. SKU s has an actual stockout for plan week W if it
  loses sales (real demand > simulated stock on hand) in any week W .. W+L-1, i.e. before an
  order placed in week W can arrive. With the default L=1 that is week W itself.
  Weeks whose window runs past the last holdout week are left out (matters only for L>1).
  Caveats: M5 sales are sales, not demand (days the item was out of stock look like zero demand),
  and stock levels are SIMULATED (the project has no real inventory data).

FLAGS COMPARED
  agent    stockout-risk flag = inventory position < forecast x L + safety stock (reorder point)
  baseline "minimum level" check = inventory position < last-4-week average demand x L
           (no forecast model, no safety stock)
Both flags are computed on the same simulated inventory position, so the comparison isolates the
forecast + safety-stock logic from the stocking decisions.

ALSO MEASURED  (lead time 1 week, all 26 weeks)
  * does the PO draft equal the engine's own recommendation (lines / units / dollars)? The expected
    value is recomputed from a SEPARATE full-holdout simulator run, not from the agent's own plan;
  * the brief's number check (first try, after one rewrite, fallbacks) and latency;
  * the agent's own steps (stock check + flags + PO) latency.

Run:  python -m src.agent.replay --llm-weeks none|all|<k>|<w1,w2,...>   (default none = no API calls)
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as cfg  # noqa: E402
import simulate as sim  # noqa: E402
from agent import plan_week as pw  # noqa: E402
from agent import weekly_run as wr  # noqa: E402
from copilot import llm  # noqa: E402
from copilot.grounding import check_grounding  # noqa: E402

OUT = cfg.ROOT / "eval" / "results" / "agent_replay"
LEAD_TIMES = (1, 2, 3)


def full_sim(inp: dict, L: int) -> pd.DataFrame:
    return sim.simulate_policy(inp["hold"], inp["prices"], inp["sigma_map"], "statistical", L, cfg.SERVICE_LEVEL)


def actual_stockouts(full: pd.DataFrame, weeks: list[int], L: int) -> pd.DataFrame:
    """Per (sku, week): True if any lost sales in weeks W..W+L-1; NaN when the window is cut off."""
    lost = full.pivot(index="sku", columns="wm_yr_wk", values="lost_sales")[weeks] > 0
    out = {}
    for i, w in enumerate(weeks):
        out[w] = lost[weeks[i:i + L]].any(axis=1) if i + L <= len(weeks) else pd.Series(np.nan, index=lost.index)
    return pd.DataFrame(out)


def _counts(flag: pd.Series, actual: pd.Series) -> dict:
    flag, actual = flag.astype(bool), actual.astype(bool)
    tp, fp = int((flag & actual).sum()), int((flag & ~actual).sum())
    fn, tn = int((~flag & actual).sum()), int((~flag & ~actual).sum())
    return {"flagged": tp + fp, "actual": tp + fn, "tp": tp, "fp": fp, "fn": fn, "tn": tn}


def _ratios(c: dict) -> dict:
    prec = c["tp"] / c["flagged"] if c["flagged"] else None
    rec = c["tp"] / c["actual"] if c["actual"] else None
    return {"precision": prec, "recall": rec}


def auc(score: pd.Series, actual: pd.Series) -> float | None:
    """Rank AUC: chance a random actual-stockout SKU-week scores higher than a random non-stockout one."""
    actual = actual.astype(bool)
    n1, n0 = int(actual.sum()), int((~actual).sum())
    if n1 == 0 or n0 == 0:
        return None
    r = score.rank(method="average")
    return float((r[actual].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def pooled(rows: list[dict]) -> dict:
    keys = ("flagged", "actual", "tp", "fp", "fn", "tn")
    c = {k: int(sum(r[k] for r in rows)) for k in keys}
    return {**c, **_ratios(c)}


def po_check(plan: pd.DataFrame, run: dict, full: pd.DataFrame, wk: int) -> dict:
    """Does the PO draft equal the engine recommendation, recomputed from the separate full simulator run?"""
    f = full[full.wm_yr_wk == wk].copy()
    start_oh = f.on_hand_end + f.sales
    ip = start_oh + (f.on_order_after - f.order_qty)
    risk = ip < (f.forecast * f.lead_time_weeks + f.safety_stock)
    exp = f[risk & (f.order_qty > 0)]
    q = np.ceil(exp.order_qty - 1e-9)
    # PO convention (copilot/tools.py): each line's extended cost is rounded to cents, the total is their sum.
    exp_lines, exp_units = int(len(exp)), int(q.sum())
    exp_cost = round(sum(round(float(n * c), 2) for n, c in zip(q, exp.unit_cost)), 2)
    exp_set = set(f[risk].sku)
    flagged_set = set(plan[plan.stockout_risk].sku)
    got = run["po"]
    files = run.get("po_files")
    if files and files.get("csv") and Path(files["csv"]).exists():
        df = pd.read_csv(files["csv"])
        file_lines, file_units, file_cost = int(len(df)), int(df.qty_units.sum()), round(float(df.extended_cost.sum()), 2)
    else:
        file_lines = file_units = 0
        file_cost = 0.0
    ok = (got["lines"] == exp_lines and got["total_units"] == exp_units and abs(got["total_cost_dollars"] - exp_cost) < 0.0051
          and (file_lines, file_units) == (exp_lines, exp_units) and abs(file_cost - exp_cost) < 0.0051
          and exp_set == flagged_set)
    return {"po_lines": got["lines"], "po_units": got["total_units"], "po_cost": got["total_cost_dollars"],
            "engine_lines": exp_lines, "engine_units": exp_units, "engine_cost": exp_cost,
            "flag_set_matches_engine": exp_set == flagged_set, "po_matches_engine": bool(ok)}


def pick_llm_weeks(spec: str, weeks: list[int]) -> set[int]:
    spec = (spec or "none").strip().lower()
    if spec == "none":
        return set()
    if spec == "all":
        return set(weeks)
    if spec.isdigit():
        k = max(1, min(int(spec), len(weeks)))
        idx = sorted({round(i * (len(weeks) - 1) / max(k - 1, 1)) for i in range(k)})
        return {weeks[i] for i in idx}
    return {int(x) for x in spec.split(",") if x.strip()}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--llm-weeks", default="none", help="none | all | <k evenly spaced weeks> | comma list of wm_yr_wk")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    inp = pw.load_inputs()
    weeks = pw.holdout_weeks(inp)
    llm_weeks = pick_llm_weeks(a.llm_weeks, weeks)
    conf, why = llm.config_from_env()
    if llm_weeks and conf is None:
        sys.exit(f"--llm-weeks needs a key: {why}")
    cache_path = out / "llm_cache.json"
    cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
    started = time.strftime("%Y-%m-%dT%H:%M:%S%z")

    # ---------------- headline run: lead time 1, full agent (steps + brief) for every week
    full1 = full_sim(inp, 1)
    act1 = actual_stockouts(full1, weeks, 1)
    weekly_rows, agent_c, base_c, score_a, score_b, act_all = [], [], [], [], [], []
    agent_k, base_k = [], []
    for wk in weeks:
        mode = "llm" if wk in llm_weeks else "template"
        t0 = time.time()
        res = wr.run_week(wk, mode, out / f"week_{wk}", inp, cache=cache)
        total_s = time.time() - t0
        if mode == "llm":
            cache_path.write_text(json.dumps(cache))
        plan = res["plan"].set_index("sku")
        act = act1[wk].reindex(plan.index)
        ca, cb = _counts(plan.stockout_risk, act), _counts(plan.baseline_risk, act)
        agent_c.append(ca), base_c.append(cb)
        # same-number-of-flags comparison: each rule's most urgent K SKUs, K = the OTHER rule's flag count that week
        ratio_a = plan.inventory_position / plan.lead_time_demand_need
        ratio_b = (plan.inventory_position / plan.ma_4.where(plan.ma_4 > 0)).fillna(np.inf)
        top_a = pd.Series(plan.index.isin(ratio_a.sort_values(kind="stable").index[:cb["flagged"]]), index=plan.index)
        top_b = pd.Series(plan.index.isin(ratio_b.sort_values(kind="stable").index[:ca["flagged"]]), index=plan.index)
        agent_k.append(_counts(top_a, act)), base_k.append(_counts(top_b, act))
        score_a.append(plan.inventory_position / plan.lead_time_demand_need)
        score_b.append((plan.inventory_position / plan.ma_4.where(plan.ma_4 > 0)).fillna(np.inf))
        act_all.append(act)
        pc = po_check(res["plan"], res, full1, wk)
        st = res["brief_stats"]
        facts = res["facts"]
        g = check_grounding(res["brief"], [facts])
        prob = wr.brief_problems(res["brief"], facts)
        row = {"wm_yr_wk": wk, "week_start": facts["week"]["week_start"],
               **{f"agent_{k}": v for k, v in {**ca, **_ratios(ca)}.items()},
               **{f"baseline_{k}": v for k, v in {**cb, **_ratios(cb)}.items()},
               **pc, "brief_mode": res["brief_mode"], "brief_requested": mode,
               "brief_final_grounded": g["ok"], "brief_final_complete": not prob["missing"],
               "brief_numbers_checked": g["checked"],
               "brief_first_try_clean": st["first_try_clean"], "brief_first_try_grounded": st["first_try_grounded"],
               "brief_rewrite_used": st["rewrite_used"], "brief_fallback": st["fallback"],
               "brief_llm_calls": st["llm_calls"], "brief_cache_hits": st["cache_hits"],
               "brief_seconds": st["seconds"], "brief_error": st["error"], "agent_total_seconds": round(total_s, 2)}
        weekly_rows.append(row)
        print(f"wk {wk} agent flagged {ca['flagged']} (tp {ca['tp']}) actual {ca['actual']} | baseline flagged {cb['flagged']} (tp {cb['tp']}) "
              f"| PO {pc['po_lines']} lines {pc['po_units']}u ${pc['po_cost']} match={pc['po_matches_engine']} | brief {res['brief_mode']}", flush=True)
    wdf = pd.DataFrame(weekly_rows)
    wdf.to_csv(out / "weekly_results.csv", index=False)

    act_cat = pd.concat(act_all)
    sa, sb = pd.concat(score_a), pd.concat(score_b)
    pa, pb = pooled(agent_c), pooled(base_c)
    pa["auc"], pb["auc"] = auc(-sa, act_cat), auc(-sb, act_cat)
    n_skuweeks = pa["tp"] + pa["fp"] + pa["fn"] + pa["tn"]
    base_rate = pa["actual"] / n_skuweeks

    # ---------------- robustness: lead time 2 and 3 (deterministic, no brief, no API)
    robust = {}
    for L in LEAD_TIMES[1:]:
        fullL = full_sim(inp, L)
        actL = actual_stockouts(fullL, weeks, L)
        ag, bs, sa_l, sb_l, ac_l = [], [], [], [], []
        for wk in weeks:
            if actL[wk].isna().all():
                continue
            plan = pw.build_week_plan(wk, inp, lead_time=L).set_index("sku")
            act = actL[wk].reindex(plan.index)
            ag.append(_counts(plan.stockout_risk, act)); bs.append(_counts(plan.baseline_risk, act))
            sa_l.append(plan.inventory_position / plan.lead_time_demand_need)
            sb_l.append((plan.inventory_position / plan.ma_4.where(plan.ma_4 > 0)).fillna(np.inf)); ac_l.append(act)
        ac = pd.concat(ac_l)
        ra, rb = pooled(ag), pooled(bs)
        ra["auc"], rb["auc"] = auc(-pd.concat(sa_l), ac), auc(-pd.concat(sb_l), ac)
        robust[f"L{L}"] = {"weeks_evaluated": len(ag), "agent": ra, "baseline": rb,
                           "base_rate": ra["actual"] / (ra["tp"] + ra["fp"] + ra["fn"] + ra["tn"])}

    llm_rows = wdf[wdf.brief_requested == "llm"]
    tmpl_rows = wdf[wdf.brief_requested == "template"]
    n_l = len(llm_rows)
    summary = {
        "started": started, "model": conf["model"] if conf else None, "temperature": 0 if conf else None,
        "weeks": len(weeks), "first_week": weeks[0], "last_week": weeks[-1], "sku_weeks": n_skuweeks,
        "stockout_definition": "lost sales (simulated stock vs real M5 demand) in weeks W..W+L-1, statistical policy, 95% service level",
        "lead_time_1": {"base_rate": base_rate, "agent": pa, "baseline": pb,
                        "matched_flag_count": {"agent_top_K_where_K_is_baseline_count": pooled(agent_k),
                                               "baseline_top_K_where_K_is_agent_count": pooled(base_k)}},
        "robustness": robust,
        "po": {"weeks_checked": len(wdf), "weeks_matching": int(wdf.po_matches_engine.sum()),
               "weeks_flag_set_matches_engine": int(wdf.flag_set_matches_engine.sum()),
               "total_po_lines": int(wdf.po_lines.sum()), "total_po_units": int(wdf.po_units.sum()),
               "total_po_cost": round(float(wdf.po_cost.sum()), 2)},
        "brief": {
            "llm_weeks_requested": sorted(int(w) for w in llm_weeks), "llm_weeks_run": n_l,
            "llm_first_try_clean": int(llm_rows.brief_first_try_clean.astype(bool).sum()) if n_l else None,
            "llm_first_try_grounded": int(llm_rows.brief_first_try_grounded.astype(bool).sum()) if n_l else None,
            "llm_rewrite_used": int(llm_rows.brief_rewrite_used.astype(bool).sum()) if n_l else None,
            "llm_final_llm": int((llm_rows.brief_mode == "llm").sum()) if n_l else None,
            "llm_fallbacks": int(llm_rows.brief_fallback.astype(bool).sum()) if n_l else None,
            "llm_api_errors": int(llm_rows.brief_error.notna().sum()) if n_l else None,
            "llm_calls": int(llm_rows.brief_llm_calls.sum()) if n_l else None,
            "llm_cache_hits": int(llm_rows.brief_cache_hits.sum()) if n_l else None,
            "llm_seconds_median": float(llm_rows.brief_seconds.median()) if n_l else None,
            "llm_seconds_max": float(llm_rows.brief_seconds.max()) if n_l else None,
            "all_final_grounded": int(wdf.brief_final_grounded.sum()), "all_final_complete": int(wdf.brief_final_complete.sum()),
            "template_weeks": len(tmpl_rows),
        },
        "agent_total_seconds_median_excl_llm": float(tmpl_rows.agent_total_seconds.median()) if len(tmpl_rows) else None,
        "agent_total_seconds_max_excl_llm": float(tmpl_rows.agent_total_seconds.max()) if len(tmpl_rows) else None,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=1, default=float))
    print(json.dumps({k: summary[k] for k in ("lead_time_1", "po", "brief")}, indent=1, default=float))
    return 0


if __name__ == "__main__":
    sys.exit(main())
