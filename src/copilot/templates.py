"""
templates.py - the no-key (deterministic) mode.

Two jobs, both plain Python with no language model:
  1. route(question): decide which tool(s) to call, with what arguments.
  2. render(...): turn tool output into a readable answer. Every number printed is read
     straight from a tool result, so the answer is grounded by construction (the
     grounding check still runs on it, as a test of this very code).
"""
from __future__ import annotations

import re

import config as cfg
from .tools import SKU_RE

_WORDS_LEAD = r"lead[ -]?time"


def _has(q: str, *pats: str) -> bool:
    return any(re.search(p, q) for p in pats)


def _parse_what_if(q: str) -> dict:
    args = {}
    m = re.search(_WORDS_LEAD + r"[^0-9]{0,25}(\d+)", q) or re.search(r"(\d+)[ -]weeks?[ -]lead", q)
    if m:
        args["lead_time"] = int(m.group(1))
    elif _has(q, r"(lead[ -]?time|lead).{0,25}(doubl|twice|2x)", r"(doubl|twice).{0,25}lead"):
        args["lead_time"] = 2 * cfg.LEAD_TIME_WEEKS
    elif _has(q, r"(lead[ -]?time|lead).{0,25}(tripl|3x)", r"tripl.{0,25}lead"):
        args["lead_time"] = 3 * cfg.LEAD_TIME_WEEKS
    m = re.search(r"service[ -]?level[^0-9.]{0,20}(\d+(?:\.\d+)?)\s*%?", q) or re.search(r"(\d{2}(?:\.\d+)?)\s*%", q)
    if m:
        args["service_level"] = float(m.group(1))
    return args


def route(question: str) -> list[tuple[str, dict]]:
    """Return a list of (tool_name, args). An empty list means 'out of scope'."""
    q = question.lower()
    skus = []
    for s in SKU_RE.findall(question.upper()):
        if s not in skus:
            skus.append(s)

    if _has(q, r"purchase order", r"\bpo\b", r"draft (an? )?order", r"order sheet", r"buy list"):
        if skus:
            return [("draft_purchase_order", {"skus": skus})]
        if _has(q, r"stock\s?out", r"at[ -]risk", r"run out"):
            return [("draft_purchase_order", {"skus": "stockout-risk"})]
        return [("draft_purchase_order", {"skus": "auto-approve"})]
    if _has(q, r"what if", r"what happens", r"suppose", r"scenario", r"\bif (the )?(lead|service)",
            r"(raise|increase|lower|reduce|change) (the )?(service|lead)", r"doubl", r"tripl"):
        return [("what_if", _parse_what_if(q))]
    if skus:
        return [("explain_item", {"sku": s}) for s in skus[:3]]
    if _has(q, r"overstock", r"too much", r"excess"):
        return [("list_at_risk_items", {"flag": "overstock"})]
    if _has(q, r"slow[ -]?mover", r"slow[ -]moving", r"\bslow\b"):
        return [("list_at_risk_items", {"flag": "slow_mover"})]
    if _has(q, r"auto[ -]?approve", r"safe to approve", r"touchless"):
        return [("list_at_risk_items", {"flag": "auto_approve"})]
    if _has(q, r"needs? review", r"\breview\b", r"planner (should|needs)"):
        return [("list_at_risk_items", {"flag": "needs_review"})]
    if _has(q, r"at[ -]risk", r"stock\s?out", r"run(ning)? out", r"\brisk", r"shortage", r"urgent"):
        return [("list_at_risk_items", {"flag": "stockout_risk"})]
    if _has(q, r"fill rate", r"summary", r"overview", r"headline", r"result", r"how (well|good|are we)",
            r"accura", r"wape", r"forecast error", r"\bbeat", r"compar", r"spreadsheet", r"inventory (dollars|value|\$)",
            r"assum(e|es|ed|ing|ption)", r"engine.{0,20}settings", r"save", r"saving"):
        return [("headline_results", {})]
    return []


# ----------------------------------------------------------------------- rendering
def _inventory_phrase(d: dict) -> str:
    """'inventory value X% lower', plus a plain-words significance note when backing_stats.csv has one."""
    base = f"inventory value {abs(d['avg_inventory_dollars_cost_pct']):.1f}% {_sign_word(d['avg_inventory_dollars_cost_pct'])}"
    sig = d.get("avg_inventory_difference_significant_at_5pct")
    if sig is None or "avg_inventory_dollars_cost_diff_ci95" not in d:
        return base + "."
    lo, hi = d["avg_inventory_dollars_cost_diff_ci95"]
    pt = d.get("avg_inventory_dollars_cost_diff_p_value_text") or f"= {d['avg_inventory_dollars_cost_diff_p_value']:.2f}"
    if sig:
        return (f"{base} (difference {_money_signed(d['avg_inventory_dollars_cost_diff'])} per SKU, "
                f"95% interval {_money_signed(lo)} to {_money_signed(hi)}, p {pt}: statistically significant).")
    return (f"inventory difference {_money_signed(d['avg_inventory_dollars_cost_diff'])} per SKU "
            f"(95% interval {_money_signed(lo)} to {_money_signed(hi)}, p {pt}): not statistically significant; "
            "the two policies hold about the same inventory.")


def _money_signed(x):
    return f"-${abs(x):.2f}" if x < 0 else f"+${x:.2f}"


def _f(x, nd=1):
    return "n/a" if x is None else f"{x:.{nd}f}"


def _money(x):
    return "n/a" if x is None else f"${x:,.2f}"


def _sign_word(x, up="higher", down="lower"):
    return up if x > 0 else down if x < 0 else "unchanged"


def render_explain(r: dict) -> str:
    if "error" in r:
        return r["error"]
    f, ss, inv = r["forecast"], r["safety_stock"], r["inventory"]
    last4 = ", ".join(str(x) for x in f["last_4_weeks_actual_units"])
    lines = [
        f"**{r['sku']}** (class {r['abc_class']}), plan week starting {r['week']['week_start']} (last week of the replay).",
        f"- **Forecast:** {_f(f['forecast_units'])} units next week, from the {f['method_used']} "
        f"(for comparison: LightGBM {_f(f['lightgbm_units'])}, 4-week moving average {_f(f['moving_average_4wk_units'])}). "
        f"The last four weeks sold {last4} units.",
        f"- **Safety stock:** {_f(ss['safety_stock_units'])} units = z {_f(ss['z_value'], 2)} ({_f(ss['service_level_pct'], 0)}% service level) "
        f"x forecast-error std {_f(ss['forecast_error_std_units'])} x square root of the protection period "
        f"({ss['protection_period_weeks']} weeks = lead time {ss['lead_time_weeks']} + review {ss['review_period_weeks']}).",
        f"- **Reorder point:** {_f(r['reorder_point_units'])} units = lead-time demand {_f(r['lead_time_demand_units'])} + safety stock {_f(ss['safety_stock_units'])}.",
        f"- **Inventory:** {_f(inv['on_hand_units'])} on hand + {_f(inv['on_order_units'])} on order = position {_f(inv['inventory_position_units'])}. "
        + (f"That is {_f(inv['gap_below_reorder_point_units'])} units below the reorder point."
           if inv["gap_below_reorder_point_units"] and inv["gap_below_reorder_point_units"] > 0
           else "That is at or above the reorder point."),
        f"- **Recommended order:** {_f(r['recommended_order_units'])} units, to bring the position up to the order-up-to level of {_f(r['order_up_to_units'])}. "
        f"Cost proxy {_money(r['unit_cost_proxy_dollars'])} per unit ({_f(r['unit_cost_pct_of_price'], 0)}% of the {_money(r['shelf_price_dollars'])} shelf price).",
        f"- **Why flagged:** " + "; ".join(r["why"]) + f". Review status: {r['review_status'].replace('_', ' ')}. "
        f"Weeks of cover after the week: {_f(inv['weeks_of_cover_after_week'])} (overstock threshold {inv['overstock_threshold_weeks']} weeks).",
        f"- **What happened in the replay week:** actual demand was {_f(r['actual_demand_that_week_units'], 0)} units "
        f"and {_f(r['actual_lost_sales_that_week_units'])} units of sales were lost.",
    ]
    return "\n".join(lines)


def render_list(r: dict) -> str:
    if "error" in r:
        return r["error"]
    names = {"stockout_risk": "stockout risk", "overstock": "overstock", "slow_mover": "slow-mover",
             "needs_review": "needing planner review", "auto_approve": "auto-approve candidate"}
    head = (f"**{r['count']} of {r['of_skus']} SKUs** are flagged {names[r['flag']]} "
            f"(plan week starting {r['week']['week_start']}). Showing {r['showing']}, most urgent first:")
    if not r["items"]:
        return head
    rows = ["| SKU | Class | Forecast | Inv. position | Reorder point | Weeks of cover | Order qty |",
            "|---|---|---:|---:|---:|---:|---:|"]
    for i in r["items"]:
        rows.append(f"| {i['sku']} | {i['abc_class']} | {_f(i['forecast_units'])} | {_f(i['inventory_position_units'])} | "
                    f"{_f(i['reorder_point_units'])} | {_f(i['weeks_of_cover'])} | {_f(i['order_qty_units'])} |")
    notes = {
        "stockout_risk": (
            "Stockout risk means the inventory position (on-hand plus on-order) is below the "
            "reorder point in the plan week. It is not a forecast of which SKUs will stock out "
            "over a future multi-week horizon. The engine does not compute a stockout forecast "
            "for a horizon such as the next 3 weeks; this list is the plan-week flag only."
        ),
        "overstock": "Overstock means weeks of cover is above the threshold.",
        "slow_mover": "Slow-mover means the forecast is below the slow-mover threshold.",
        "needs_review": "These have a stockout-risk or overstock flag, so a planner should look before ordering.",
        "auto_approve": (
            "These have no stockout-risk or overstock flag (a rule, not a measured approval rate). "
            f"{r.get('with_zero_order_qty', 0)} of {r['count']} have a recommended order of zero and would "
            f"not appear on an auto-approve purchase-order draft; {r.get('with_positive_order_qty', 0)} have "
            f"a positive order."
        ),
    }
    note = notes[r["flag"]]
    return head + "\n\n" + "\n".join(rows) + "\n\n" + note


def render_what_if(r: dict) -> str:
    if "error" in r:
        return r["error"]
    sc, st, sp = r["scenario"], r["statistical_policy"], r["spreadsheet_policy"]
    d, df, ch = r["statistical_vs_spreadsheet"], r["default_scenario"], r["statistical_change_vs_default"]
    return "\n".join([
        f"**Scenario:** lead time {sc['lead_time_weeks']} weeks, {_f(sc['service_level_pct'])}% service level, "
        f"replayed over the same {sc['holdout_weeks']} holdout weeks. The spreadsheet rule still orders up to {sc['spreadsheet_cover_weeks']} weeks of the 4-week average.",
        f"- **Statistical policy:** fill rate {_f(st['fill_rate_pct'])}%, average inventory per SKU {_money(st['avg_inventory_dollars_cost'])} at cost, "
        f"{_f(st['lost_sales_units'], 0)} units of lost sales, {st['stockout_sku_weeks']} stockout SKU-weeks.",
        f"- **Spreadsheet policy:** fill rate {_f(sp['fill_rate_pct'])}%, average inventory per SKU {_money(sp['avg_inventory_dollars_cost'])} at cost, "
        f"{_f(sp['lost_sales_units'], 0)} units of lost sales, {sp['stockout_sku_weeks']} stockout SKU-weeks.",
        f"- **Statistical vs spreadsheet:** fill rate {abs(d['fill_rate_pp']):.1f} points {_sign_word(d['fill_rate_pp'])}, "
        f"{_inventory_phrase(d)}",
        *_adaptive_what_if_lines(r),
        f"- **Statistical vs the default scenario** (lead time {df['lead_time_weeks']} week, {_f(df['service_level_pct'])}% service): "
        f"fill rate {_f(df['statistical_fill_rate_pct'])}% -> {_f(st['fill_rate_pct'])}% ({abs(ch['fill_rate_pp']):.1f} points {_sign_word(ch['fill_rate_pp'])}), "
        f"inventory {_money(df['statistical_avg_inventory_dollars_cost'])} -> {_money(st['avg_inventory_dollars_cost'])} "
        f"({abs(ch['avg_inventory_dollars_cost_pct']):.1f}% {_sign_word(ch['avg_inventory_dollars_cost_pct'])}).",
        r["note"],
    ])


def render_po(r: dict) -> str:
    if "error" in r:
        return r["error"]
    rows = ["| SKU | Qty | Unit cost (proxy) | Extended cost | Reason |", "|---|---:|---:|---:|---|"]
    for t in r["table"]:
        rows.append(f"| {t['sku']} | {t['qty_units']} | {_money(t['unit_cost_proxy'])} | {_money(t['extended_cost'])} | {t['reason']} |")
    more = (f"\n\n(Showing {r['table_rows_shown']} of {r['lines']} lines; the full table is in the files.)"
            if r["lines"] > r["table_rows_shown"] else "")
    sn = r.get("scope_note") or ""
    scope = (" " + sn) if "left off" in sn else ""  # only mention scope when some requested SKUs are not on the draft
    return (f"**Draft purchase order: {r['set']}**, plan week starting {r['week']['week_start']}. "
            f"{r['lines']} lines, {r['total_units']} units, total {_money(r['total_cost_dollars'])} (cost proxy).{scope}\n\n"
            + "\n".join(rows) + more
            + f"\n\nFiles: `{r['files']['csv']}` and `{r['files']['markdown']}`. {r['note']} It is a draft for planner approval and is not sent anywhere.")


def render_headline(r: dict) -> str:
    s, a, d, w, au, asm = (r["statistical_policy"], r["spreadsheet_policy"], r["difference"],
                           r["forecast_wape_pct"], r["auto_approve_candidates"], r["assumptions"])
    return "\n".join([
        f"**Headline results** ({r['scope']}, {r['holdout_weeks']}-week replay). "
        f"Assumptions: lead time {asm['lead_time_weeks']} week, {_f(asm['service_level_pct'], 0)}% service level, "
        f"unit cost {_f(asm['unit_cost_pct_of_price'], 0)}% of shelf price, spreadsheet rule covers {asm['spreadsheet_cover_weeks']} weeks.",
        f"- **Statistical policy:** fill rate {_f(s['fill_rate_pct'])}%, average inventory per SKU {_money(s['avg_inventory_dollars_cost'])} at cost, "
        f"{_f(s['lost_sales_units'], 0)} lost units, {s['stockout_sku_weeks']} stockout SKU-weeks, {s['overstock_sku_weeks']} overstock SKU-weeks.",
        f"- **Spreadsheet policy:** fill rate {_f(a['fill_rate_pct'])}%, average inventory per SKU {_money(a['avg_inventory_dollars_cost'])} at cost, "
        f"{_f(a['lost_sales_units'], 0)} lost units, {a['stockout_sku_weeks']} stockout SKU-weeks, {a['overstock_sku_weeks']} overstock SKU-weeks.",
        f"- **Difference:** fill rate {abs(d['fill_rate_pp']):.1f} points {_sign_word(d['fill_rate_pp'])}; "
        f"{_inventory_phrase(d)}",
        *_adaptive_headline_lines(r),
        f"- **Forecast error (WAPE):** hybrid {_f(w['hybrid_lgbm_AB_ma4_C'])}%, LightGBM only {_f(w['lightgbm_only'])}%, "
        f"4-week moving average {_f(w['moving_average_4wk'])}%.",
        f"- **Auto-approve candidates:** {au['count']} of {au['of_skus']} SKUs ({_f(au['share_pct'])}%), a rule-based share, not a measured planner approval rate. {au['with_zero_order_qty']} of {au['count']} have a recommended order of zero and would not appear on an auto-approve purchase-order draft; {au['with_positive_order_qty']} have a positive order.",
    ])


def _adaptive_headline_lines(r: dict) -> list[str]:
    ada = r.get("adaptive_spreadsheet_policy")
    vs = r.get("statistical_vs_adaptive")
    if not ada or not vs:
        return []
    return [
        f"- **Adaptive spreadsheet** (cover {_f(ada['cover_weeks'], 0)} weeks = lead time + review + "
        f"{_f(ada['buffer_weeks'], 0)}-week buffer, tuned on calibration): fill rate {_f(ada['fill_rate_pct'])}%, "
        f"average inventory per SKU {_money(ada['avg_inventory_dollars_cost'])} at cost, "
        f"{ada['stockout_sku_weeks']} stockout SKU-weeks.",
        f"- **Statistical vs adaptive spreadsheet:** fill rate {abs(vs['fill_rate_pp']):.1f} points "
        f"{_sign_word(vs['fill_rate_pp'])}; inventory difference {_money_signed(vs['avg_inventory_dollars_cost_diff'])} per SKU.",
    ]


def _adaptive_what_if_lines(r: dict) -> list[str]:
    ada = r.get("adaptive_spreadsheet_policy")
    vs = r.get("statistical_vs_adaptive")
    if not ada or not vs:
        return []
    return [
        f"- **Adaptive spreadsheet** (cover {_f(ada['cover_weeks'], 0)} weeks; this rule has no service-level setting): "
        f"fill rate {_f(ada['fill_rate_pct'])}%, "
        f"average inventory per SKU {_money(ada['avg_inventory_dollars_cost'])} at cost.",
        f"- **Statistical vs adaptive spreadsheet:** fill rate {abs(vs['fill_rate_pp']):.1f} points "
        f"{_sign_word(vs['fill_rate_pp'])}.",
    ]


RENDERERS = {"headline_results": render_headline, "list_at_risk_items": render_list,
             "explain_item": render_explain, "what_if": render_what_if, "draft_purchase_order": render_po}

HELP = ("I can only answer from the project's tables. Try: which items are at risk of stockout; "
        "explain an item by its SKU id; what if lead time doubles; draft a purchase order for the auto-approve set; "
        "or how do the policies compare. I do not have an answer for that question, and I will not guess.")


def render(calls: list[tuple[str, dict]], outputs: list[dict]) -> str:
    """Join the rendered sections. A list_at_risk_items call made only to feed a PO is not
    shown as its own section."""
    if not calls:
        return HELP
    has_po = any(name == "draft_purchase_order" for name, _ in calls)
    parts = []
    for (name, _), out in zip(calls, outputs):
        if name == "list_at_risk_items" and has_po:
            continue
        parts.append(RENDERERS[name](out))
    return "\n\n".join(p for p in parts if p)
