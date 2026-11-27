"""
app.py - Streamlit demo of the Forecast-to-Replenishment Engine.

Two tabs:
  Results  - numbers read from outputs/tables/ (nothing computed here).
  Copilot  - ask questions; answers come from Python tools over those tables. With no API key it
             runs in deterministic mode; set COPILOT_API_KEY + COPILOT_MODEL to use an LLM
             (see README). Every answer shows its tool calls and a number-grounding check.

Run from the project root (venv active):

    streamlit run app.py
"""
from pathlib import Path

import json
import sys

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from copilot import answer as copilot_answer  # noqa: E402
from copilot import llm as copilot_llm  # noqa: E402
TABLES = ROOT / "outputs" / "tables"

st.set_page_config(page_title="Forecast-to-Replenishment Engine", layout="wide")
st.title("Forecast-to-Replenishment Engine")
st.caption("Store CA_1 · FOODS · 150 SKUs · weekly. Every number on this page comes from outputs/tables/.")


def load(name):
    path = TABLES / name
    return pd.read_csv(path) if path.exists() else None


tab_results, tab_copilot = st.tabs(["Results", "Copilot"])
with tab_results:
    sim = load("simulation_results.csv")
    plan = load("replenishment_plan.csv")
    metrics = load("model_metrics.csv")
    sens = load("sensitivity.csv")
    by_abc = load("simulation_results_by_abc.csv")

    if sim is not None:
        sim = sim.set_index("policy")
        dos, stat = sim.loc["days_of_supply"], sim.loc["statistical"]
        inv_cut = (dos.avg_inventory_dollars_cost - stat.avg_inventory_dollars_cost) / dos.avg_inventory_dollars_cost
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Fill rate (statistical)", f"{stat.fill_rate:.1%}",
                  f"{(stat.fill_rate - dos.fill_rate)*100:+.1f} pp vs spreadsheet")
        c2.metric("Avg inventory $ per SKU (at cost)", f"${stat.avg_inventory_dollars_cost:.2f}",
                  f"{inv_cut:.1%} vs spreadsheet", delta_color="inverse")
        c3.metric("Fill rate (spreadsheet)", f"{dos.fill_rate:.1%}")
        if plan is not None:
            share = plan.review_status.eq("auto_approve_candidate").mean()
            c4.metric("Auto-approve candidates", f"{share:.1%}",
                      f"{int(plan.review_status.eq('auto_approve_candidate').sum())} of {len(plan)} SKUs")
            st.caption("Auto-approve share is a rule (no stockout-risk or overstock flag), not a measured planner approval rate.")

        st.subheader("Policy comparison (26-week holdout)")
        show = sim.reset_index()[[
            "policy", "fill_rate", "lost_sales_units", "avg_inventory_units",
            "avg_inventory_dollars_cost", "avg_inventory_dollars_shelf",
            "stockout_sku_weeks", "overstock_sku_weeks",
        ]]
        st.dataframe(show, hide_index=True, width="stretch")
        st.caption("avg_inventory_* columns are averages per SKU per week (not store totals); multiply by 150 SKUs for a store-level figure. Dollars are at cost = 70% of shelf price (an assumption).")

    if metrics is not None:
        st.subheader("Forecast error vs the 4-week moving average")
        st.dataframe(metrics, hide_index=True, width="stretch")
        st.caption("Operational forecast = LightGBM on classes A and B, 4-week MA on class C (rule locked on the pre-holdout calibration window). LightGBM alone is worse than the 4-week MA on class C.")

    if plan is not None:
        st.subheader("Replenishment worklist (last holdout week, statistical policy)")
        status = st.multiselect("Review status", sorted(plan.review_status.unique()),
                                default=["needs_review"])
        view = plan if not status else plan[plan.review_status.isin(status)]
        cols = [c for c in [
            "sku", "abc_class", "forecast", "safety_stock", "reorder_point",
            "order_up_to", "order_qty", "on_hand_start", "review_status",
            "stockout_risk", "overstock_flag", "slow_mover",
        ] if c in view.columns]
        st.dataframe(view[cols], hide_index=True, width="stretch")

    if by_abc is not None:
        st.subheader("Fill rate and inventory $ by ABC class")
        st.dataframe(by_abc, hide_index=True, width="stretch")

    if sens is not None:
        st.subheader("Sensitivity: lead time and service level")
        st.dataframe(
            sens[["policy", "lead_time_weeks", "service_level", "fill_rate",
                  "avg_inventory_dollars_cost", "avg_inventory_units", "lost_sales_units"]],
            hide_index=True, width="stretch",
        )
        st.caption("If lead time rises and the spreadsheet rule still covers only 3 weeks, fill rate drops sharply. The statistical policy scales safety stock with lead time.")


EXAMPLES = [
    "Which items are at risk of stockout?",
    "Explain FOODS_1_006",
    "What if lead time doubles?",
    "Draft a purchase order for the auto-approve set",
    "How do the two policies compare?",
]


def show_result(res):
    st.markdown(res["answer"])
    g = res["grounding"]
    if g["ok"]:
        st.success(f"Number check passed: all {g['checked']} numbers in this answer appear in tool output.")
    else:
        st.error(f"Number check FAILED. Not in tool output: {g['ungrounded']}")
    for n in res.get("notes", []):
        st.caption(n)
    with st.expander("Tool calls and raw tool output (the only source of numbers)"):
        st.write("Mode:", res["mode"])
        for call, out in zip(res["tool_calls"], res["tool_outputs"]):
            st.code(f"{call['name']}({json.dumps(call['args'])})", language="python")
            st.json(out, expanded=False)
    for out in res["tool_outputs"]:
        files = out.get("files") if isinstance(out, dict) else None
        if files:
            for label, rel in files.items():
                path = ROOT / rel
                if path.exists():
                    st.download_button(f"Download PO draft ({label})", path.read_bytes(), file_name=path.name, key=f"dl_{label}_{path.name}_{id(res)}")


with tab_copilot:
    st.subheader("Planner copilot")
    st.caption("Math decides, AI explains. The copilot calls Python tools over the tables above and may only quote numbers they return.")
    conf, why = copilot_llm.config_from_env()
    if conf:
        st.info(f"LLM mode on ({conf['provider']}, model {conf['model']}). Answers are checked; if a number is not in tool output the app shows the deterministic answer instead.")
    else:
        st.info(f"No-key mode: answers are templated from tool output ({why}). See the README to add your own key.")
    cols = st.columns(len(EXAMPLES))
    clicked = None
    for c, ex in zip(cols, EXAMPLES):
        if c.button(ex, key=f"ex_{ex}"):
            clicked = ex
    with st.form("ask"):
        typed = st.text_input("Ask about a SKU, a risk list, a what-if, or a purchase order", placeholder="What if lead time is 3 weeks and service level 98%?")
        submitted = st.form_submit_button("Ask")
    q = clicked or (typed if submitted and typed.strip() else None)
    if q:
        with st.spinner("Calling tools..."):
            st.session_state["copilot_last"] = (q, copilot_answer(q))
    if "copilot_last" in st.session_state:
        q, res = st.session_state["copilot_last"]
        st.markdown(f"**You asked:** {q}")
        show_result(res)
