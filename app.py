"""
app.py - Streamlit demo of the Forecast-to-Replenishment Engine.

Shows only numbers that already exist in outputs/tables/. The planner copilot
is not built yet, so that section says so instead of inventing answers.

Run from the project root (venv active):

    streamlit run app.py
"""
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
TABLES = ROOT / "outputs" / "tables"

st.set_page_config(page_title="Forecast-to-Replenishment Engine", layout="wide")
st.title("Forecast-to-Replenishment Engine")
st.caption("Store CA_1 · FOODS · 150 SKUs · weekly. Every number on this page comes from outputs/tables/.")


def load(name):
    path = TABLES / name
    return pd.read_csv(path) if path.exists() else None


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
    c2.metric("Avg inventory $ at cost", f"${stat.avg_inventory_dollars_cost:.2f}",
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

st.subheader("Planner copilot")
st.info("Not built yet. This page will not invent an explanation or a purchase-order draft.")
