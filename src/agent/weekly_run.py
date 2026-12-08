"""
weekly_run.py - the weekly planner agent.

For one plan week it does the routine a replenishment planner does every Monday:
  1. STOCK CHECK      rebuild the week's plan from information known at the start of the week
  2. AT-RISK FLAGS    which SKUs are below their reorder point, most urgent first
  3. PO DRAFT         one draft purchase order for the FULL stockout-risk set (flag name, never a
                      truncated list), saved as CSV + markdown
  4. BRIEF            a one-page markdown brief for the planner

Steps 1-3 are plain code (the same engine and tools as the copilot). Step 4 is the only place a
language model is used, and only to put the numbers from steps 1-3 into readable sentences:
  * the model sees a JSON "facts" sheet and nothing else (no data access, no tools);
  * every number, SKU id and date in its brief must appear in that sheet (the project's number check);
  * the brief must also state the flagged count and the PO totals, and say it is pending approval;
  * if a check fails the model gets ONE rewrite request; if it still fails (or the API errors out)
    the deterministic template brief is used instead.
With no API key the template brief is used and everything else is identical.

THE AGENT NEVER SENDS ANYTHING. Its output is a draft with status "pending approval"; there is no
send or approve function in this file. A planner reads the brief and the PO draft and decides.

Run:  python -m src.agent.weekly_run --week 11616          (or: python src/agent/weekly_run.py)
      --mode auto|template|llm   (auto = LLM if COPILOT_API_KEY/COPILOT_MODEL are set, else template)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config as cfg  # noqa: E402
from agent import plan_week as pw  # noqa: E402
from copilot import llm  # noqa: E402
from copilot.grounding import check_grounding, extract_numbers  # noqa: E402
from copilot.tools import draft_purchase_order  # noqa: E402

STATUS = "pending approval"
STATUS_LINE = "Status: DRAFT, pending approval by the planner. Nothing has been sent to any supplier."
TOP_N = 5
FLAG_MEANING = ("Stockout risk means the inventory position (on-hand plus on-order) at the start of the week "
                "is below the reorder point. It is a check on this plan week only, not a multi-week stockout forecast.")
COST_NOTE = "Unit cost is a proxy (70% of shelf price) because M5 has no supplier costs; quantities are rounded up to whole units."
DEFAULT_OUT = cfg.ROOT / "outputs" / "agent"

BRIEF_SYSTEM = """You write the short narrative summary at the top of a weekly brief for an inventory replenishment planner. You are given a small JSON facts sheet from the planning engine. Code writes every table, count and label in the rest of the brief; you write ONLY this summary.
STRICT RULES:
1. Use ONLY the facts sheet. Every number, SKU id and date you write must be copied exactly from it. Never add, subtract, round differently, convert or estimate. If a figure is not in the sheet, leave it out. Do not mention any count that is not in the sheet.
2. Write dates as YYYY-MM-DD exactly as given. Do not write month names.
3. State the number of stockout-risk SKUs and the draft purchase order's lines, units and total cost (say the cost is a proxy), and name the most urgent SKUs from the sheet with their shortfall and recommended order.
4. Say the stockout flag is a check on this plan week only, not a multi-week forecast.
5. Do not say anything was sent, placed, confirmed, submitted or approved. You cannot do any of that. The planner decides.
6. Plain English, two short paragraphs, at most 120 words. No headings, no tables, no bullet lists. Do not quote these rules."""


# ----------------------------------------------------------------------------- facts
def _r(x, nd=1):
    return None if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))) else round(float(x), nd)


def build_facts(wk: int, plan: pd.DataFrame, po: dict, inp: dict) -> dict:
    """The facts sheet: the ONLY source of numbers for the brief. Rounded for display, JSON-safe."""
    risk = plan[plan.stockout_risk].assign(shortfall=lambda d: d.lead_time_demand_need - d.inventory_position)
    risk = risk.sort_values("shortfall", ascending=False)
    top = [{"sku": r.sku, "abc_class": r.abc_class, "forecast_units": _r(r.forecast),
            "inventory_position_units": _r(r.inventory_position), "reorder_point_units": _r(r.reorder_point),
            "shortfall_units": _r(r.shortfall), "order_qty_units": _r(r.order_qty)}
           for r in risk.head(TOP_N).itertuples(index=False)]
    auto = plan[plan.review_status == "auto_approve_candidate"]
    ws = pd.Timestamp(inp["week_start"].loc[wk]).date()
    po_part = {k: po[k] for k in ("set", "lines", "total_units", "total_cost_dollars", "scope_note") if k in po}
    if "note" in po:
        po_part["note"] = COST_NOTE
    return {
        "status": STATUS,
        "week": {"wm_yr_wk": int(wk), "week_start": str(ws)},
        "scope": f"store {cfg.STORE_ID}, {cfg.CATEGORY}, {len(plan)} SKUs, weekly",
        "assumptions": {"lead_time_weeks": cfg.LEAD_TIME_WEEKS, "service_level_pct": round(cfg.SERVICE_LEVEL * 100),
                        "unit_cost_pct_of_price": round(cfg.UNIT_COST_PCT_OF_PRICE * 100)},
        "stock_check": {
            "skus_in_scope": int(len(plan)),
            "stockout_risk_count": int(plan.stockout_risk.sum()),
            "overstock_count": int(plan.overstock_flag.sum()),
            "slow_mover_count": int(plan.slow_mover.sum()),
            "needs_review_count": int((plan.review_status == "needs_review").sum()),
            "both_stockout_and_overstock_count": int((plan.stockout_risk & plan.overstock_flag).sum()),
            "auto_approve_candidates": int(len(auto)),
            "auto_approve_with_zero_order": int((auto.order_qty <= 0).sum()),
            "auto_approve_with_positive_order": int((auto.order_qty > 0).sum()),
            "slow_mover_threshold_units": cfg.SLOW_MOVER_UNITS,
            "flag_meaning": FLAG_MEANING,
            "overstock_meaning": f"Overstock means the inventory position is more than {cfg.OVERSTOCK_COVER_WEEKS} weeks of forecast demand.",
        },
        "at_risk_top": top, "top_n_shown": len(top),
        "purchase_order_draft": po_part,
    }


def narrative_facts(facts: dict) -> dict:
    """The small sheet the model sees: only the figures its summary needs. Counts of other flags are left
    out on purpose, so the model cannot mislabel them; code writes those lines (see stock_check_lines)."""
    sc, po = facts["stock_check"], facts["purchase_order_draft"]
    return {
        "week": facts["week"], "scope": facts["scope"],
        "assumptions": {k: v for k, v in facts["assumptions"].items() if k != "unit_cost_pct_of_price"},
        "stockout_risk_count": sc["stockout_risk_count"], "skus_in_scope": sc["skus_in_scope"],
        "most_urgent_stockout_risk_skus": facts["at_risk_top"][:3],
        "purchase_order_draft": {k: po[k] for k in ("lines", "total_units", "total_cost_dollars") if k in po},
        "cost_note": "Unit cost is a proxy (70% of shelf price), not a supplier cost.",
    }


# ----------------------------------------------------------------------------- template brief
def _money(x):
    return f"${x:,.2f}"


def stock_check_lines(facts: dict) -> list[str]:
    """The stock-check section, written by code from the plan. Labels are fixed here, never by a model.
    Needs-review SKUs carry a stockout-risk flag, an overstock flag, or both (a SKU can carry both in some
    weeks, so needs-review is the union, not the sum). Slow movers are a separate flag that can overlap with the others, so they are not a subset of anything."""
    sc = facts["stock_check"]
    n, ov, N = sc["stockout_risk_count"], sc["overstock_count"], sc["skus_in_scope"]
    return [
        f"- Stockout risk: {n} of {N} SKUs. {sc['flag_meaning']}",
        f"- Overstock: {ov} of {N} SKUs. {sc['overstock_meaning']}",
        f"- Needs review: {sc['needs_review_count']} SKUs with a stockout-risk flag, an overstock flag, or both "
        f"({sc['both_stockout_and_overstock_count']} carry both).",
        f"- Auto-approve candidates: {sc['auto_approve_candidates']} SKUs with neither flag; "
        f"{sc['auto_approve_with_positive_order']} have a positive recommended order and "
        f"{sc['auto_approve_with_zero_order']} have a zero order.",
        f"- Slow movers: {sc['slow_mover_count']} SKUs forecast below {sc['slow_mover_threshold_units']} unit a week. "
        "This is a separate flag; a slow mover can also carry another flag, so it is not a subset of the counts above.",
    ]


def template_summary(facts: dict) -> str:
    """Deterministic summary paragraph, used when no model writes it."""
    w, po, n = facts["week"], facts["purchase_order_draft"], facts["stock_check"]["stockout_risk_count"]
    if n == 0:
        return f"For the plan week starting {w['week_start']}, no SKU is below its reorder point, so no purchase order is drafted."
    top = facts["at_risk_top"][:3]
    names = ", ".join(f"{t['sku']} (shortfall {t['shortfall_units']} units, recommended order {t['order_qty_units']} units)" for t in top)
    po_txt = (f"The draft purchase order covers all {n} of them: {po['lines']} lines, {po['total_units']} units, "
              f"total {_money(po['total_cost_dollars'])} at the cost proxy."
              if po.get("lines", 0) > 0 else "No purchase order was drafted because none has a recommended order above zero.")
    return (f"For the plan week starting {w['week_start']}, {n} of {facts['stock_check']['skus_in_scope']} SKUs are at stockout risk. "
            f"The most urgent are {names}. {po_txt} The stockout flag is a check on this plan week only, not a multi-week forecast.")


def assemble_brief(facts: dict, summary: str) -> str:
    """The whole brief. Everything except `summary` is built by code from the plan."""
    w, po, n = facts["week"], facts["purchase_order_draft"], facts["stock_check"]["stockout_risk_count"]
    L = [f"# Weekly planner brief: plan week starting {w['week_start']} (wm_yr_wk {w['wm_yr_wk']})", "",
         STATUS_LINE, "", "## Summary", summary.strip(), "", "## Stock check", *stock_check_lines(facts), ""]
    top = facts["at_risk_top"]
    L.append("## Needs attention first")
    if top:
        L += [f"The {facts['top_n_shown']} most urgent of {n} stockout-risk SKUs (largest shortfall below the reorder point):", "",
              "| SKU | Class | Forecast | Inventory position | Reorder point | Shortfall | Recommended order |",
              "|---|---|---:|---:|---:|---:|---:|"]
        L += [f"| {t['sku']} | {t['abc_class']} | {t['forecast_units']} | {t['inventory_position_units']} | "
              f"{t['reorder_point_units']} | {t['shortfall_units']} | {t['order_qty_units']} |" for t in top]
    else:
        L.append("No SKU is below its reorder point this week.")
    L += ["", "## Draft purchase order"]
    if po["lines"] > 0:
        L.append(f"One draft covering the full stockout-risk set: {po['lines']} lines, {po['total_units']} units, "
                 f"total {_money(po['total_cost_dollars'])}. {COST_NOTE}")
    else:
        L.append("No purchase order was drafted: no stockout-risk SKU has a recommended order above zero.")
    L += ["", "## Before you approve",
          "- Check the draft quantities against any supplier minimums or pack sizes; the engine uses continuous quantities rounded up to whole units.",
          "- This is a replay of public Walmart M5 data with assumed costs and lead times, not a live feed.",
          "- Approval is yours. This brief and the draft are not sent anywhere."]
    return "\n".join(L) + "\n"


def template_brief(facts: dict) -> str:
    return assemble_brief(facts, template_summary(facts))


# ----------------------------------------------------------------------------- LLM brief with checks
def _numbers_in(text: str) -> list[float]:
    return [n["value"] * n["scale"] for n in extract_numbers(text)]


def brief_problems(text: str, facts: dict, for_grounding: dict | None = None) -> dict:
    """What is wrong with an LLM brief? Returns {unusable, ungrounded:[...], missing:[...]}; all empty = fine."""
    out = {"unusable": llm.is_unusable_answer(text), "ungrounded": [], "missing": []}
    if out["unusable"]:
        return out
    g = check_grounding(text, [for_grounding or facts])
    out["ungrounded"] = g["ungrounded"]
    low = text.lower()
    if STATUS not in low:
        out["missing"].append("the status line saying the brief is pending approval")
    if "sent" not in low:
        out["missing"].append("a statement that nothing has been sent")
    vals = _numbers_in(text)
    has = lambda v, tol=0.006: any(abs(x - v) <= tol for x in vals)
    n = facts["stock_check"]["stockout_risk_count"]
    if not has(n):
        out["missing"].append(f"the number of stockout-risk SKUs ({n})")
    po = facts["purchase_order_draft"]
    if po["lines"] > 0:
        for label, v in (("PO lines", po["lines"]), ("PO units", po["total_units"]), ("PO total cost", po["total_cost_dollars"])):
            if not has(v):
                out["missing"].append(f"{label} ({v})")
    return out


FORBIDDEN_CLAIMS = ("sent", "placed", "confirmed", "submitted", "approved")


def summary_problems(text: str, nfacts: dict) -> dict:
    """What is wrong with a model-written summary? Same shape as brief_problems. The summary may use only the
    narrative facts sheet, must state the stockout count and PO totals, and may not claim anything was sent,
    placed, confirmed, submitted or approved."""
    out = {"unusable": llm.is_unusable_answer(text), "ungrounded": [], "missing": []}
    if out["unusable"]:
        return out
    out["ungrounded"] = check_grounding(text, [nfacts])["ungrounded"]
    vals = _numbers_in(text)
    has = lambda v, tol=0.006: any(abs(x - v) <= tol for x in vals)
    n = nfacts["stockout_risk_count"]
    if not has(n):
        out["missing"].append(f"the number of stockout-risk SKUs ({n})")
    po = nfacts["purchase_order_draft"]
    if po.get("lines", 0) > 0:
        for label, v in (("PO lines", po["lines"]), ("PO units", po["total_units"]), ("PO total cost", po["total_cost_dollars"])):
            if not has(v):
                out["missing"].append(f"{label} ({v})")
    words = set(re.findall(r"[a-z]+", text.lower()))
    bad = [w for w in FORBIDDEN_CLAIMS if w in words]
    if bad:
        out["missing"].append("no claim that anything was " + "/".join(bad) + " (remove those words; you cannot do that)")
    if len(text.split()) > 220:
        out["missing"].append("a shorter summary (at most 120 words)")
    return out


def _clean(p: dict) -> bool:
    return not (p["unusable"] or p["ungrounded"] or p["missing"])


def _cached_complete(conf, system, messages, cache: dict | None, stats: dict) -> str:
    key = hashlib.sha256(json.dumps([conf["model"], system, messages], sort_keys=True).encode()).hexdigest()
    if cache is not None and key in cache:
        stats["cache_hits"] += 1
        return cache[key]
    stats["llm_calls"] += 1
    text = llm.complete_messages(conf, system, messages)
    if cache is not None:
        cache[key] = text
    return text


def make_brief(facts: dict, mode: str = "auto", cache: dict | None = None) -> dict:
    """Return {brief, brief_mode, stats}. brief_mode: 'llm' | 'template (no key)' | 'template (fallback)'."""
    stats = {"llm_calls": 0, "cache_hits": 0, "first_try_clean": None, "first_try_grounded": None,
             "rewrite_used": False, "fallback": False, "error": None, "seconds": 0.0, "problems_first": None}
    tmpl = template_brief(facts)
    conf, reason = llm.config_from_env()
    if mode == "template" or (mode == "auto" and conf is None) or conf is None:
        why = "template requested" if mode == "template" else f"no key ({reason})"
        return {"brief": tmpl, "brief_mode": "template (no key)" if mode != "template" else "template (requested)",
                "stats": stats, "note": why}
    t0 = time.time()
    nf = narrative_facts(facts)   # the model sees only this small sheet and writes only the summary paragraph
    user = "Write this week's summary from these facts (JSON):\n" + json.dumps(nf, indent=1)
    msgs = [{"role": "user", "content": user}]
    try:
        text = _cached_complete(conf, BRIEF_SYSTEM, msgs, cache, stats)
        p = summary_problems(text, nf)
        stats["first_try_clean"] = _clean(p)
        stats["first_try_grounded"] = not (p["unusable"] or p["ungrounded"])
        stats["problems_first"] = {k: v for k, v in p.items() if v}
        if not _clean(p):
            stats["rewrite_used"] = True
            asks = []
            if p["unusable"]:
                asks.append("Your reply was blank or unusable. Write the full summary.")
            if p["ungrounded"]:
                asks.append(f"These numbers or ids are not in the facts sheet: {p['ungrounded']}. Use only values copied exactly from the sheet; leave out anything not in it.")
            if p["missing"]:
                asks.append("The summary must also include or follow: " + "; ".join(p["missing"]) + ".")
            msgs = msgs + [{"role": "assistant", "content": text or "(blank)"}, {"role": "user", "content": " ".join(asks)}]
            text = _cached_complete(conf, BRIEF_SYSTEM, msgs, cache, stats)
            p = summary_problems(text, nf)
        stats["seconds"] = round(time.time() - t0, 1)
        if _clean(p):
            return {"brief": assemble_brief(facts, text), "brief_mode": "llm", "stats": stats, "note": ""}
        stats["fallback"] = True
        return {"brief": tmpl, "brief_mode": "template (fallback)", "stats": stats,
                "note": f"LLM brief still failed the checks after one rewrite: {json.dumps({k: v for k, v in p.items() if v})}"}
    except llm.LLMError as e:
        stats["fallback"], stats["error"], stats["seconds"] = True, str(e)[:200], round(time.time() - t0, 1)
        return {"brief": tmpl, "brief_mode": "template (fallback)", "stats": stats, "note": f"LLM call failed ({e})"}


# ----------------------------------------------------------------------------- the weekly run
def run_week(wk: int, mode: str = "auto", out_dir: Path | str | None = None, inp: dict | None = None,
             cache: dict | None = None, lead_time: int = cfg.LEAD_TIME_WEEKS) -> dict:
    """Run the four steps for plan week `wk`. Writes brief.md, run.json and the PO draft under out_dir.
    The result's status is always 'pending approval'; nothing is sent."""
    inp = inp or pw.load_inputs()
    out_dir = Path(out_dir) if out_dir else DEFAULT_OUT / f"week_{wk}"
    out_dir.mkdir(parents=True, exist_ok=True)

    plan = pw.build_week_plan(wk, inp, lead_time=lead_time)                      # steps 1-2: stock check + flags
    if plan.stockout_risk.any():                                                 # step 3: PO for the FULL flagged set
        po = draft_purchase_order("stockout-risk", out_dir=out_dir / "po", label=f"wk{wk}_stockout_risk", plan=plan)
    else:
        po = {"set": "all stockout-risk SKUs", "lines": 0, "total_units": 0, "total_cost_dollars": 0.0}
    if "error" in po:
        po = {"set": "all stockout-risk SKUs", "lines": 0, "total_units": 0, "total_cost_dollars": 0.0,
              "note": po["error"]}
    facts = build_facts(wk, plan, po, inp)
    b = make_brief(facts, mode, cache)                                           # step 4: the brief
    (out_dir / "brief.md").write_text(b["brief"])
    result = {"status": STATUS, "sent": False, "week": facts["week"], "brief_mode": b["brief_mode"],
              "brief_note": b.get("note", ""), "brief_stats": b["stats"], "facts": facts,
              "po_files": po.get("files"), "plan": plan, "po": po, "brief": b["brief"], "out_dir": str(out_dir)}
    (out_dir / "run.json").write_text(json.dumps({k: v for k, v in result.items() if k not in ("plan", "po", "brief")},
                                                 indent=1, default=str))
    return result


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Weekly planner agent: stock check, at-risk flags, PO draft, planner brief.")
    ap.add_argument("--week", type=int, default=None, help="plan week (wm_yr_wk), default = last holdout week")
    ap.add_argument("--mode", choices=["auto", "template", "llm"], default="auto")
    ap.add_argument("--out", default=None, help="output folder (default outputs/agent/week_<wk>)")
    a = ap.parse_args(argv)
    inp = pw.load_inputs()
    wk = a.week or pw.holdout_weeks(inp)[-1]
    try:
        res = run_week(wk, a.mode, a.out, inp)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(res["brief"])
    print(f"[{res['status'].upper()}] brief written by: {res['brief_mode']}. Nothing was sent. Files: {res['out_dir']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
