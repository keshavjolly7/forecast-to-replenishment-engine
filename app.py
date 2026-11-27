"""
app.py - Streamlit demo for the Forecast-to-Replenishment Engine.

This is the live demo a recruiter clicks. Today it only shows data that already
exists (scope, data profile, baseline WAPE). Day 2-3 hook up the replenishment
worklist, KPIs, and the copilot. Missing Day 2 files are shown as "not yet",
never as made-up numbers.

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
st.caption("Math decides, AI explains. Store CA_1 · FOODS · 150 SKUs · weekly.")

# --- Already available on Day 0 ---
profile_path = TABLES / "data_profile.csv"
baseline_path = TABLES / "baseline_metrics.csv"
if profile_path.exists():
    profile = pd.read_csv(profile_path)
    st.subheader("Data profile")
    st.dataframe(profile, hide_index=True, width="stretch")
if baseline_path.exists():
    base = pd.read_csv(baseline_path)
    st.subheader("Baseline forecast error (26-week holdout)")
    st.dataframe(base, hide_index=True, width="stretch")
    st.caption("Best baseline so far: 4-week moving average, WAPE 0.3526. Day 1 adds LightGBM on the same holdout.")

# --- Day 2 files: show a clear placeholder, do not invent values ---
st.subheader("Replenishment worklist and headline KPIs")
plan = TABLES / "replenishment_plan.csv"
sim = TABLES / "simulation_results.csv"
if plan.exists() and sim.exists():
    st.dataframe(pd.read_csv(plan).head(50), hide_index=True, width="stretch")
    st.dataframe(pd.read_csv(sim), hide_index=True, width="stretch")
else:
    st.info(
        "These tables are built on Day 2 (simulation vs spreadsheet policy, "
        "order quantities, auto-approve flags). They are not shown as zeros or estimates."
    )

st.subheader("Planner copilot")
st.text_input("Ask about a SKU or a what-if (wired on Day 2)", placeholder="What if lead time doubles for class A items?")
st.caption("The copilot will only be allowed to state numbers returned by get_forecast, explain_order, or run_simulation.")
