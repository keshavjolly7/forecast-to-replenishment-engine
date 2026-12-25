"""
app.py - Streamlit demo of the Forecast-to-Replenishment Engine.

Two tabs:
  Results  - numbers and charts read from outputs/tables/ (display only; the engine is not re-run here).
  Copilot  - ask questions; answers come from Python tools over those tables. With no API key it
             runs in deterministic mode; set COPILOT_API_KEY + COPILOT_MODEL to use an LLM
             (see README). Every answer shows its tool calls and a number-grounding check.

Charts use Altair, which is already installed with Streamlit. No extra package is required.

Run from the project root (venv active):

    streamlit run app.py
"""
from pathlib import Path
import json
import sys

import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from copilot import answer as copilot_answer  # noqa: E402
from copilot import demo_llm  # noqa: E402
from copilot import llm as copilot_llm  # noqa: E402
import demo_guard  # noqa: E402

TABLES = ROOT / "outputs" / "tables"

# Display labels only. The underlying CSV keys (days_of_supply, statistical, method names) stay as-is.
POLICY_LABEL = {
    "days_of_supply": "Spreadsheet (3 weeks of supply)",
    "statistical": "Statistical (forecast + safety stock)",
}
POLICY_COLOR = {
    "Spreadsheet (3 weeks of supply)": "#6b7280",
    "Statistical (forecast + safety stock)": "#1f4e79",
}
METHOD_LABEL = {
    "naive_last_week": "Naive: last week",
    "ma_4": "4-week moving average",
    "lgbm": "LightGBM only",
    "hybrid": "Operational hybrid",
    "ma_13": "13-week moving average",
    "seasonal_naive_52": "Seasonal naive (same week last year)",
}
METHOD_COLOR = {
    "Naive: last week": "#9ca3af",
    "4-week moving average": "#e07b1f",
    "LightGBM only": "#6aa6d6",
    "Operational hybrid": "#1f4e79",
}
# Same flag priority as the Power BI export: stockout risk first, then overstock, then slow mover.
FLAG_LABEL = {
    "stockout_risk": "Stockout risk",
    "overstock": "Overstock",
    "slow_mover": "Slow mover",
    "ok": "No flag",
}

guard = demo_guard.shared_guard()
demo_llm.install(guard)   # key from Streamlit secrets or env; no key = no-key mode

st.set_page_config(
    page_title="Forecast-to-Replenishment Engine",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
      .block-container {padding-top: 1.4rem; padding-bottom: 2rem; max-width: 1200px;}
      h1 {letter-spacing: -0.02em;}
      div[data-testid="stMetric"] {
        background: #ffffff;
        border: 1px solid #e5e7eb;
        border-radius: 10px;
        padding: 12px 16px;
      }
      /* Make markdown tables in copilot answers easier to read. */
      .stMarkdown table {width: 100%; border-collapse: collapse; font-size: 0.92rem;}
      .stMarkdown th {background: #eef2f6; text-align: left; padding: 6px 8px;}
      .stMarkdown td {padding: 6px 8px; border-bottom: 1px solid #edf0f3;}
    </style>
    """,
    unsafe_allow_html=True,
)


def load(name):
    """Read a result table. Returns None if the file has not been generated yet."""
    path = TABLES / name
    return pd.read_csv(path) if path.exists() else None


def load_backing(row_id):
    """One row of outputs/tables/backing_stats.csv (95% intervals and paired tests), or None."""
    t = load("backing_stats.csv")
    if t is None or row_id not in set(t["id"]):
        return None
    return t.set_index("id").loc[row_id]


def _money_signed(x):
    return f"-${abs(x):.2f}" if x < 0 else f"+${x:.2f}"


def policy_name(code):
    return POLICY_LABEL.get(code, code)


def style_chart(chart, title, height=300):
    """Apply a consistent title and size. Width is a fixed pixel value so Vega-Lite
    does not overflow the Streamlit column (width='container' clipped titles here)."""
    return (
        chart.properties(
            title=alt.TitleParams(text=title, anchor="middle", fontSize=13, fontWeight=600),
            height=height,
            width=380,
        )
        .configure_axis(labelLimit=140, titleLimit=200, labelFontSize=11, titleFontSize=11)
        .configure_legend(labelLimit=200, orient="bottom", columns=2, title=None, labelFontSize=11)
        .configure_view(stroke=None)
        .configure(padding={"top": 12, "bottom": 8, "left": 4, "right": 4})
    )




# ---------------------------------------------------------------------------
# Header (visible on both tabs)
# ---------------------------------------------------------------------------
st.title("Forecast-to-Replenishment Engine")
if not (TABLES / "replenishment_plan.csv").exists():
    st.error(
        "Results are not built yet. The M5 data is not included in this repository: put the three "
        "M5 files in data/raw/ (see data/README.md), run `python src/run_all.py`, then reload this page."
    )
    st.stop()
st.markdown(
    "**The problem:** order too little and you lose sales; order too much and cash sits on the shelf. "
    "This engine decides how much to order of each item, and why."
)
st.caption(
    "Public Walmart M5 data · store CA_1 · FOODS · 150 SKUs · weekly replay of 26 held-out weeks "
    "(21 Nov 2015 – 20 May 2016). Every number on this page is read from outputs/tables/. "
    "Inventory dollars are an average **per SKU** at cost (70% of shelf price, an assumption), not a store total."
)

with st.expander("How it works: forecast → safety stock → reorder point → order"):
    st.markdown(
        """
1. **Forecast** next week's demand for each SKU. The operational forecast uses a LightGBM model for
   class A and B items (faster sellers) and a 4-week moving average for class C (slow, irregular items).
   That rule was locked on the 26 weeks *before* the test window, so it was not tuned on the results below.
2. **Safety stock** = *z* × forecast-error standard deviation × √(lead time + review period).
   *z* comes from the service-level target (1.64 at the default 95%).
3. **Reorder point** = expected demand over the lead time + safety stock.
   **Order-up-to level** = expected demand over lead time + review period + safety stock.
4. **Recommended order** = max(0, order-up-to − inventory position), where inventory position is
   on-hand plus already on order. Items whose position is below the reorder point are flagged
   **stockout risk**. Items whose weeks of cover exceed 6 are flagged **overstock**.

Default assumptions (see `docs/assumptions.md` and `src/config.py`): lead time 1 week, weekly review,
95% service level, unit cost = 70% of shelf price. The spreadsheet comparison is "order up to 3 weeks
of the 4-week average," with no statistical safety stock.
        """
    )

tab_results, tab_copilot = st.tabs(["Results", "Copilot"])

# ---------------------------------------------------------------------------
# Results
# ---------------------------------------------------------------------------
with tab_results:
    sim = load("simulation_results.csv")
    plan = load("replenishment_plan.csv")
    metrics = load("model_metrics.csv")
    metrics_abc = load("model_metrics_by_abc.csv")
    sens = load("sensitivity.csv")
    by_abc = load("simulation_results_by_abc.csv")

    if sim is not None:
        sim_idx = sim.set_index("policy")
        dos, stat = sim_idx.loc["days_of_supply"], sim_idx.loc["statistical"]
        fill_pp = (stat.fill_rate - dos.fill_rate) * 100
        stock_delta = int(stat.stockout_sku_weeks - dos.stockout_sku_weeks)

        k1, k2, k3, k4 = st.columns(4)
        k1.metric(
            "Fill rate",
            f"{stat.fill_rate:.1%}",
            f"{fill_pp:+.1f} pp vs spreadsheet ({dos.fill_rate:.1%})",
        )
        # No percentage delta here: the inventory difference at lead time 1 week is not statistically
        # significant (backing_stats.csv, id inv_diff_L1). Show both dollar figures and say so in plain words.
        k2.metric(
            "Inventory $ per SKU (at cost)",
            f"${stat.avg_inventory_dollars_cost:.2f}",
            help=f"Spreadsheet rule: ${dos.avg_inventory_dollars_cost:.2f} per SKU. See the note below the tiles.",
        )
        k3.metric(
            "Stockout SKU-weeks",
            f"{int(stat.stockout_sku_weeks):,}",
            f"{stock_delta:+d} vs spreadsheet ({int(dos.stockout_sku_weeks):,})",
            delta_color="inverse",
        )
        if plan is not None:
            n_auto = int(plan.review_status.eq("auto_approve_candidate").sum())
            share = n_auto / len(plan)
            k4.metric(
                "Auto-approve share",
                f"{share:.1%}",
                f"{n_auto} of {len(plan)} SKUs",
            )
        inv_ev = load_backing("inv_diff_L1")
        if inv_ev is not None:
            st.caption(
                f"Inventory $ per SKU: ${stat.avg_inventory_dollars_cost:.2f} vs ${dos.avg_inventory_dollars_cost:.2f} for the spreadsheet rule. "
                f"About the same: the difference is not statistically significant "
                f"(95% interval {_money_signed(inv_ev.ci95_low)} to {_money_signed(inv_ev.ci95_high)} per SKU, p = {inv_ev.p_value:.2f}; "
                "outputs/tables/backing_stats.csv, id inv_diff_L1)."
            )
        st.caption(
            "Deltas compare the statistical policy with the original 3-week spreadsheet rule over the same 26 weeks. "
            "That rule keeps 3 weeks of cover even when lead time grows. "
            "A lead-time-scaled spreadsheet (cover = lead time + review + a buffer tuned on the calibration weeks) "
            "is reported in the caption below. Auto-approve means the SKU has no stockout-risk or overstock flag in the plan week. "
            "Overstock SKU-weeks *rise* under the statistical policy (a real trade-off; see the class breakdown)."
        )
        ada = load("simulation_adaptive.csv")
        if ada is not None:
            a1 = ada[(ada.policy == "days_of_supply_adaptive") & (ada.lead_time_weeks == 1)].iloc[0]
            st.caption(
                f"Lead-time-scaled spreadsheet at lead time 1 week (cover {a1.dos_cover_weeks:.0f} weeks): "
                f"fill rate {a1.fill_rate:.1%}, inventory ${a1.avg_inventory_dollars_cost:.2f} per SKU. "
                f"Statistical policy: fill rate {stat.fill_rate:.1%}, inventory ${stat.avg_inventory_dollars_cost:.2f} per SKU. "
                "Fill rates are close; the statistical policy holds less inventory. "
                "See outputs/tables/simulation_adaptive.csv and backing_stats.csv."
            )

        # --- Policy comparison charts (fill rate and inventory $ per SKU) ---
        st.subheader("Policy comparison")
        # Short x-axis labels so they stay horizontal; full names are in the tooltip.
        plot = pd.DataFrame({
            "policy_label": ["Spreadsheet", "Statistical"],
            "policy_full": [policy_name(p) for p in ("days_of_supply", "statistical")],
            "fill_rate_pct": [dos.fill_rate * 100, stat.fill_rate * 100],
            "inventory_per_sku": [dos.avg_inventory_dollars_cost, stat.avg_inventory_dollars_cost],
            "stockout_sku_weeks": [int(dos.stockout_sku_weeks), int(stat.stockout_sku_weeks)],
            "overstock_sku_weeks": [int(dos.overstock_sku_weeks), int(stat.overstock_sku_weeks)],
        })
        short_color = {"Spreadsheet": "#6b7280", "Statistical": "#1f4e79"}
        color = alt.Color(
            "policy_label:N",
            scale=alt.Scale(domain=list(short_color), range=list(short_color.values())),
            legend=None,
        )
        fill_bars = (
            alt.Chart(plot)
            .mark_bar(size=70)
            .encode(
                x=alt.X("policy_label:N", title=None, sort=["Spreadsheet", "Statistical"], axis=alt.Axis(labelAngle=0)),
                y=alt.Y("fill_rate_pct:Q", title="Fill rate (%)", scale=alt.Scale(domain=[90, 100]), axis=alt.Axis(values=[90, 95, 100])),
                color=color,
                tooltip=[
                    alt.Tooltip("policy_full:N", title="Policy"),
                    alt.Tooltip("fill_rate_pct:Q", title="Fill rate (%)", format=".1f"),
                ],
            )
        )
        fill_text = fill_bars.mark_text(dy=-10, fontWeight="bold").encode(
            text=alt.Text("fill_rate_pct:Q", format=".1f")
        )
        inv_bars = (
            alt.Chart(plot)
            .mark_bar(size=70)
            .encode(
                x=alt.X("policy_label:N", title=None, sort=["Spreadsheet", "Statistical"], axis=alt.Axis(labelAngle=0)),
                y=alt.Y("inventory_per_sku:Q", title="$ per SKU"),
                color=color,
                tooltip=[
                    alt.Tooltip("policy_full:N", title="Policy"),
                    alt.Tooltip("inventory_per_sku:Q", title="$ per SKU", format=".2f"),
                ],
            )
        )
        inv_text = inv_bars.mark_text(dy=-10, fontWeight="bold").encode(
            text=alt.Text("inventory_per_sku:Q", format="$.2f")
        )
        c_left, c_right = st.columns(2)
        c_left.altair_chart(style_chart(fill_bars + fill_text, "Fill rate (axis starts at 90%)"), width="stretch")
        c_right.altair_chart(style_chart(inv_bars + inv_text, "Avg inventory $ per SKU (at cost)"), width="stretch")
        st.caption(
            "Average inventory dollars are per SKU (not a store total); multiply by 150 SKUs for a store-level figure. "
            f"Overstock SKU-weeks: spreadsheet {int(dos.overstock_sku_weeks)}, statistical {int(stat.overstock_sku_weeks)}."
        )

        with st.expander("Exact policy-comparison table (from simulation_results.csv)"):
            show = sim.copy()
            show["policy"] = show["policy"].map(policy_name).fillna(show["policy"])
            show = show[[
                "policy", "fill_rate", "lost_sales_units", "avg_inventory_units",
                "avg_inventory_dollars_cost", "avg_inventory_dollars_shelf",
                "stockout_sku_weeks", "overstock_sku_weeks",
            ]]
            st.dataframe(show, hide_index=True, width="stretch")

    if by_abc is not None:
        st.subheader("Results by item class")
        abc = by_abc.copy()
        abc["policy_label"] = abc["policy"].map({"days_of_supply": "Spreadsheet", "statistical": "Statistical"})
        abc["policy_full"] = abc["policy"].map(policy_name)
        abc["fill_rate_pct"] = abc["fill_rate"] * 100
        abc["abc_label"] = abc["abc_class"].map({"A": "Class A", "B": "Class B", "C": "Class C"})
        abc_color = alt.Color(
            "policy_label:N",
            scale=alt.Scale(domain=["Spreadsheet", "Statistical"], range=["#6b7280", "#1f4e79"]),
            legend=alt.Legend(title=None, orient="bottom"),
        )
        abc_fill = (
            alt.Chart(abc)
            .mark_bar()
            .encode(
                x=alt.X("abc_label:N", title=None, sort=["Class A", "Class B", "Class C"], axis=alt.Axis(labelAngle=0)),
                xOffset="policy_label:N",
                y=alt.Y("fill_rate_pct:Q", title="Fill rate (%)", scale=alt.Scale(domain=[80, 100])),
                color=abc_color,
                tooltip=[
                    alt.Tooltip("policy_full:N", title="Policy"),
                    alt.Tooltip("abc_class:N", title="Class"),
                    alt.Tooltip("fill_rate_pct:Q", title="Fill rate (%)", format=".1f"),
                    alt.Tooltip("avg_inventory_dollars_cost:Q", title="$ per SKU", format=".2f"),
                ],
            )
        )
        abc_inv = (
            alt.Chart(abc)
            .mark_bar()
            .encode(
                x=alt.X("abc_label:N", title=None, sort=["Class A", "Class B", "Class C"], axis=alt.Axis(labelAngle=0)),
                xOffset="policy_label:N",
                y=alt.Y("avg_inventory_dollars_cost:Q", title="$ per SKU"),
                color=abc_color,
                tooltip=[
                    alt.Tooltip("policy_label:N", title="Policy"),
                    alt.Tooltip("abc_class:N", title="Class"),
                    alt.Tooltip("avg_inventory_dollars_cost:Q", title="$ per SKU", format=".2f"),
                    alt.Tooltip("fill_rate_pct:Q", title="Fill rate (%)", format=".1f"),
                ],
            )
        )
        a1, a2 = st.columns(2)
        a1.altair_chart(style_chart(abc_fill, "Fill rate by class (axis starts at 80%)"), width="stretch")
        a2.altair_chart(style_chart(abc_inv, "Inventory $ per SKU by class"), width="stretch")
        st.caption(
            "Class C (slow items) is the trade-off: the statistical policy raises fill rate but holds more stock, "
            "which is why overstock flags increase overall."
        )

    if metrics is not None:
        st.subheader("Forecast accuracy")
        # Overall WAPE for the four methods shown in the case study; the expander has the full table.
        keep = [m for m in ("naive_last_week", "ma_4", "lgbm", "hybrid") if m in set(metrics["method"])]
        overall = metrics[metrics["method"].isin(keep)].copy()
        overall["method_label"] = overall["method"].map(METHOD_LABEL)
        overall["method_short"] = overall["method"].map({
            "naive_last_week": "Naive", "ma_4": "4-wk average",
            "lgbm": "LightGBM", "hybrid": "Hybrid",
        })
        overall["wape_pct"] = overall["WAPE"] * 100
        wape_overall = (
            alt.Chart(overall)
            .mark_bar(size=40)
            .encode(
                x=alt.X(
                    "method_short:N",
                    title=None,
                    sort=["Naive", "4-wk average", "LightGBM", "Hybrid"],
                    axis=alt.Axis(labelAngle=0),
                ),
                y=alt.Y("wape_pct:Q", title="WAPE (%)"),
                color=alt.Color(
                    "method_label:N",
                    scale=alt.Scale(
                        domain=[METHOD_LABEL[m] for m in keep],
                        range=[METHOD_COLOR[METHOD_LABEL[m]] for m in keep],
                    ),
                    legend=None,
                ),
                tooltip=[
                    alt.Tooltip("method_label:N", title="Method"),
                    alt.Tooltip("wape_pct:Q", title="WAPE (%)", format=".1f"),
                ],
            )
        )
        wape_text = wape_overall.mark_text(dy=-10, fontWeight="bold").encode(
            text=alt.Text("wape_pct:Q", format=".1f")
        )
        left, right = st.columns(2)
        left.altair_chart(style_chart(wape_overall + wape_text, "WAPE, all 150 SKUs (lower is better)"), width="stretch")
        if metrics_abc is not None:
            by = metrics_abc[metrics_abc["method"].isin(keep)].copy()
            by["method_label"] = by["method"].map(METHOD_LABEL)
            by["wape_pct"] = by["WAPE"] * 100
            by["abc_label"] = by["abc_class"].map({"A": "Class A", "B": "Class B", "C": "Class C"})
            wape_abc = (
                alt.Chart(by)
                .mark_bar()
                .encode(
                    x=alt.X("abc_label:N", title=None, sort=["Class A", "Class B", "Class C"], axis=alt.Axis(labelAngle=0)),
                    xOffset=alt.XOffset("method_label:N", sort=[METHOD_LABEL[m] for m in keep]),
                    y=alt.Y("wape_pct:Q", title="WAPE (%)"),
                    color=alt.Color(
                        "method_label:N",
                        scale=alt.Scale(
                            domain=[METHOD_LABEL[m] for m in keep],
                            range=[METHOD_COLOR[METHOD_LABEL[m]] for m in keep],
                        ),
                        legend=alt.Legend(title=None, orient="bottom", columns=2),
                    ),
                    tooltip=[
                        alt.Tooltip("method_label:N", title="Method"),
                        alt.Tooltip("abc_class:N", title="Class"),
                        alt.Tooltip("wape_pct:Q", title="WAPE (%)", format=".1f"),
                    ],
                )
            )
            right.altair_chart(
                style_chart(wape_abc, "WAPE by class (LightGBM loses on C, so the hybrid uses the 4-week average there)"),
                width="stretch",
            )
        st.caption(
            "WAPE = total absolute error / total actual units, rolling one-week-ahead on the 26 held-out weeks. "
            "The operational hybrid uses LightGBM on A/B and the 4-week average on C; that rule was fixed before the holdout."
        )
        with st.expander("Exact forecast-error table (from model_metrics.csv)"):
            st.dataframe(metrics, hide_index=True, width="stretch")

    if plan is not None:
        st.subheader("Item worklist")
        st.caption(
            "Last week of the 26-week replay (statistical policy). "
            "This is a replay of held-out data, not a live inventory feed."
        )
        work = plan.copy()
        work["inventory_position"] = work["on_hand_start"] + work["on_order_before"]
        work["gap_to_reorder_point"] = work["reorder_point"] - work["inventory_position"]
        flag = pd.Series("ok", index=work.index)
        flag[work["slow_mover"]] = "slow_mover"
        flag[work["overstock_flag"]] = "overstock"
        flag[work["stockout_risk"]] = "stockout_risk"
        work["flag"] = flag.map(FLAG_LABEL)

        f1, f2, f3 = st.columns(3)
        abc_pick = f1.multiselect("ABC class", ["A", "B", "C"], default=["A", "B", "C"])
        flag_pick = f2.multiselect(
            "Flag",
            list(FLAG_LABEL.values()),
            default=list(FLAG_LABEL.values()),
        )
        status_pick = f3.multiselect(
            "Review status",
            sorted(work["review_status"].unique()),
            default=["needs_review"],
        )
        view = work[
            work["abc_class"].isin(abc_pick)
            & work["flag"].isin(flag_pick)
            & work["review_status"].isin(status_pick)
        ].sort_values("gap_to_reorder_point", ascending=False)

        n_risk = int(work["stockout_risk"].sum())
        n_over = int(work["overstock_flag"].sum())
        st.caption(
            f"Showing {len(view)} of {len(work)} SKUs. "
            f"In the full plan week: {n_risk} stockout-risk, {n_over} overstock. "
            "A positive gap means inventory position is below the reorder point."
        )

        cols = [
            "sku", "abc_class", "flag", "forecast", "inventory_position",
            "reorder_point", "gap_to_reorder_point", "order_qty",
            "weeks_of_cover", "review_status",
        ]
        pretty = view[cols].rename(columns={
            "sku": "SKU",
            "abc_class": "Class",
            "flag": "Flag",
            "forecast": "Forecast",
            "inventory_position": "Inventory position",
            "reorder_point": "Reorder point",
            "gap_to_reorder_point": "Gap to ROP",
            "order_qty": "Order qty",
            "weeks_of_cover": "Weeks of cover",
            "review_status": "Review status",
        })

        def _row_style(row):
            flag_val = row["Flag"]
            if flag_val == "Stockout risk":
                color = "#fdecea"
            elif flag_val == "Overstock":
                color = "#fff6e0"
            elif flag_val == "Slow mover":
                color = "#eef3f8"
            else:
                color = ""
            return [f"background-color: {color}" if color else ""] * len(row)

        styler = (
            pretty.style
            .format({
                "Forecast": "{:.1f}",
                "Inventory position": "{:.1f}",
                "Reorder point": "{:.1f}",
                "Gap to ROP": "{:.1f}",
                "Order qty": "{:.1f}",
                "Weeks of cover": "{:.1f}",
            })
            .apply(_row_style, axis=1)
        )
        st.dataframe(styler, hide_index=True, width="stretch")
        st.caption(
            "Row colours: red = stockout risk (position below reorder point), "
            "amber = overstock (weeks of cover above 6), blue-grey = slow mover only."
        )

    if sens is not None:
        st.subheader("What if supplier lead time changes?")
        s = sens.copy()
        # Spreadsheet rows have a blank service level (the rule has none). Statistical rows use 90/95/98%.
        def _series(row):
            if row["policy"] == "days_of_supply":
                return "Spreadsheet"
            sl = row["service_level"]
            if pd.isna(sl):
                return "Statistical"
            return f"Statistical {int(round(sl * 100))}%"

        s["series"] = s.apply(_series, axis=1)
        s["fill_rate_pct"] = s["fill_rate"] * 100
        s["lead_time_label"] = s["lead_time_weeks"].map(lambda n: str(int(n)))
        series_order = [
            "Spreadsheet",
            "Statistical 90%",
            "Statistical 95%",
            "Statistical 98%",
        ]
        series_color = {
            "Spreadsheet": "#6b7280",
            "Statistical 90%": "#9ec5e6",
            "Statistical 95%": "#1f4e79",
            "Statistical 98%": "#0b3d6b",
        }
        dash = alt.StrokeDash(
            "series:N",
            scale=alt.Scale(
                domain=series_order,
                range=[[4, 3], [6, 3], [1, 0], [2, 2]],
            ),
            legend=None,
        )
        col = alt.Color(
            "series:N",
            scale=alt.Scale(domain=series_order, range=[series_color[k] for k in series_order]),
            legend=alt.Legend(title=None, orient="bottom", columns=2),
        )
        fill_line = (
            alt.Chart(s)
            .mark_line(point=True, strokeWidth=2.5)
            .encode(
                x=alt.X("lead_time_label:N", title="Supplier lead time (weeks)", sort=["1", "2", "3"], axis=alt.Axis(labelAngle=0)),
                y=alt.Y("fill_rate_pct:Q", title="Fill rate (%)", scale=alt.Scale(domain=[65, 100])),
                color=col,
                strokeDash=dash,
                tooltip=[
                    alt.Tooltip("series:N", title="Policy"),
                    alt.Tooltip("lead_time_weeks:Q", title="Lead time (weeks)"),
                    alt.Tooltip("fill_rate_pct:Q", title="Fill rate (%)", format=".1f"),
                    alt.Tooltip("avg_inventory_dollars_cost:Q", title="$ per SKU", format=".2f"),
                ],
            )
        )
        inv_line = (
            alt.Chart(s)
            .mark_line(point=True, strokeWidth=2.5)
            .encode(
                x=alt.X("lead_time_label:N", title="Supplier lead time (weeks)", sort=["1", "2", "3"], axis=alt.Axis(labelAngle=0)),
                y=alt.Y("avg_inventory_dollars_cost:Q", title="$ per SKU",
                        scale=alt.Scale(domain=[0, 70])),
                color=col,
                strokeDash=dash,
                tooltip=[
                    alt.Tooltip("series:N", title="Policy"),
                    alt.Tooltip("lead_time_weeks:Q", title="Lead time (weeks)"),
                    alt.Tooltip("avg_inventory_dollars_cost:Q", title="$ per SKU", format=".2f"),
                    alt.Tooltip("fill_rate_pct:Q", title="Fill rate (%)", format=".1f"),
                ],
            )
        )
        w1, w2 = st.columns(2)
        w1.altair_chart(style_chart(fill_line, "Fill rate vs lead time", height=300), width="stretch")
        w2.altair_chart(style_chart(inv_line, "Inventory $ per SKU vs lead time", height=300), width="stretch")
        ada = load("simulation_adaptive.csv")
        if ada is not None:
            a3 = ada[(ada.policy == "days_of_supply_adaptive") & (ada.lead_time_weeks == 3)].iloc[0]
            s3 = ada[(ada.policy == "statistical") & (ada.lead_time_weeks == 3)].iloc[0]
            st.caption(
                "The original spreadsheet rule still targets 3 weeks of cover when lead time grows, so its fill rate falls. "
                "That is not a fair lead-time comparison, because cover does not grow with lead time. "
                f"A fair adaptive spreadsheet raises cover with lead time: at 3 weeks it fills {a3.fill_rate:.1%} "
                f"with ${a3.avg_inventory_dollars_cost:.2f} per SKU, against {s3.fill_rate:.1%} and "
                f"${s3.avg_inventory_dollars_cost:.2f} for the statistical policy. "
                "The statistical policy scales safety stock with lead time. "
                "Only lead times of 1, 2 and 3 weeks and service levels of 90/95/98% were precomputed; "
                "for any other value, ask the copilot, which re-runs the simulation."
            )
        else:
            st.caption(
                "The spreadsheet rule still targets 3 weeks of cover when lead time grows, so its fill rate falls. "
                "The statistical policy scales safety stock with lead time and holds fill rate by holding more inventory. "
                "Only lead times of 1, 2 and 3 weeks and service levels of 90/95/98% were precomputed; "
                "for any other value, ask the copilot, which re-runs the simulation."
            )
        with st.expander("Exact sensitivity table (from sensitivity.csv)"):
            st.dataframe(
                sens[["policy", "lead_time_weeks", "service_level", "fill_rate",
                      "avg_inventory_dollars_cost", "avg_inventory_units",
                      "lost_sales_units", "stockout_sku_weeks"]],
                hide_index=True,
                width="stretch",
            )


# ---------------------------------------------------------------------------
# Copilot
# ---------------------------------------------------------------------------
EXAMPLES = [
    "Which items are at risk of stockout?",
    "Explain FOODS_1_006",
    "What if lead time doubles?",
    "Draft a purchase order for the auto-approve set",
    "How do the two policies compare?",
]


def show_result(res):
    """Render one copilot answer: the text, the number check, tool calls, and any PO download."""
    with st.container(border=True):
        st.markdown(res["answer"])
        g = res["grounding"]
        if g["ok"]:
            st.success(
                f"Number check passed: all {g['checked']} numbers in this answer appear in tool output."
            )
        else:
            st.error(f"Number check FAILED, answer blocked. Not in tool output: {g['ungrounded']}")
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
                        st.download_button(
                            f"Download PO draft ({label})",
                            path.read_bytes(),
                            file_name=path.name,
                            key=f"dl_{label}_{path.name}",
                        )


with tab_copilot:
    st.subheader("Planner copilot")
    st.markdown(
        "The copilot **does not calculate**. It calls Python tools over the tables on the Results tab "
        "and may only quote numbers those tools return. A number check rejects any figure that was not "
        "in the tool output."
    )
    conf, why = copilot_llm.config_from_env()
    if conf:
        st.info(
            f"AI mode is on (model {conf['model']}). Answers are checked; if a number is not in tool output, "
            "or a limit is reached, or the model is slow or fails, the app shows the no-key answer instead. "
            f"{demo_guard.FREE_TIER_NOTE} "
            f"Limits for this public demo: {guard.session_cap} AI answers per visit, "
            f"{guard.cooldown_s:.0f} seconds between them, and a shared daily cap."
        )
    else:
        st.info(
            f"{demo_guard.NO_KEY_NOTE} The wording is templated from tool output and the numbers are still computed live by the tools. "
            "To use an AI model on your own machine, see the README."
        )

    st.caption("Try an example, or type a question about a SKU, a risk list, a what-if, or a purchase order.")
    clicked = st.pills("Example questions", EXAMPLES, selection_mode="single", key="example_pills", label_visibility="collapsed")
    with st.form("ask"):
        typed = st.text_input(
            "Your question",
            placeholder="What if lead time is 3 weeks and service level 98%?",
        )
        submitted = st.form_submit_button("Ask", type="primary")

    q = None
    if clicked and st.session_state.get("copilot_last_click") != clicked:
        q = clicked
        st.session_state["copilot_last_click"] = clicked
    elif submitted and typed.strip():
        q = typed.strip()
    if q:
        with st.spinner("Calling tools..."):
            st.session_state["copilot_last"] = (q, demo_llm.answer_for_demo(q, st.session_state, guard, copilot_answer))

    if "copilot_last" in st.session_state:
        q_show, res = st.session_state["copilot_last"]
        st.markdown(f"**You asked:** {q_show}")
        show_result(res)
    else:
        st.caption("Pick an example or type a question, then click Ask. The answer, the number check and the tool calls will appear here.")
