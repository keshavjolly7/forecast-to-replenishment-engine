"""
key_visuals.py - static PNG previews of the four Power BI pages (use them as a fallback if you do
not have Power BI, or as the target to compare your dashboard against).

Reads ONLY the star-schema CSVs in powerbi/data/ (so the picture and the dashboard share one source)
and computes each KPI with the same formula as powerbi/measures.dax. Nothing is typed by hand;
every bar label is printed from data.

Run from the project root (after powerbi_export.py):  python src/key_visuals.py
Outputs: outputs/figures/04_exec_kpis.png, 05_item_worklist.png, 06_forecast_accuracy.png,
         07_whatif_sensitivity.png
"""
import matplotlib.pyplot as plt
import pandas as pd
import config as cfg

D = cfg.ROOT / "powerbi" / "data"
OUT = cfg.OUT_FIGS
BLUE, ORANGE, GREY, RED = "#1f6fb2", "#e07b1f", "#8a8a8a", "#c0392b"
POL_COLOR = {"days_of_supply": GREY, "statistical": BLUE}
POL_NAME = {"days_of_supply": "Spreadsheet\n(3 weeks of supply)", "statistical": "Statistical\n(forecast + safety stock)"}


def style():
    plt.rcParams.update({"font.size": 11, "axes.titlesize": 12, "axes.titleweight": "bold",
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.color": "#e3e3e3", "axes.axisbelow": True})


def save(fig, name):
    fig.savefig(OUT / name, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", name)


def exec_kpis():
    sim = pd.read_csv(D / "fact_sim_weekly.csv")
    g = sim.groupby("policy")
    fill = g.apply(lambda x: x.sales.sum() / x.demand.sum() * 100, include_groups=False)
    inv = g.inventory_dollars_cost.mean()
    stock = g.stockout.sum()
    panels = [("Fill rate (%), axis starts at 90", fill, "{:.1f}%", (90, 100)), ("Avg inventory $ per SKU", inv, "${:.2f}", None),
              ("Stockout SKU-weeks", stock, "{:,.0f}", None)]
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))
    for ax, (title, s, fmt, ylim) in zip(axes, panels):
        s = s.loc[["days_of_supply", "statistical"]]
        bars = ax.bar([POL_NAME[p] for p in s.index], s.values, color=[POL_COLOR[p] for p in s.index], width=0.55)
        for b, v in zip(bars, s.values):
            ax.text(b.get_x() + b.get_width() / 2, v, fmt.format(v), ha="center", va="bottom", fontweight="bold")
        ax.set_title(title, fontsize=11)
        if ylim:
            ax.set_ylim(*ylim)
        ax.margins(y=0.12)
    fig.suptitle("Executive KPIs: 26-week replay, 150 SKUs, one store (lead time 1 week, 95% service level; inventory valued at cost)", y=1.04, fontsize=13, fontweight="bold")
    save(fig, "04_exec_kpis.png")


def item_worklist(n=12):
    p = pd.read_csv(D / "fact_replenishment_plan.csv").merge(pd.read_csv(D / "dim_sku.csv")[["sku", "abc_class"]], on="sku")
    top = p[p.stockout_risk == 1].sort_values("gap_to_reorder_point", ascending=False).head(n).iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 5.6))
    y = range(len(top))
    ax.barh([i + 0.2 for i in y], top.reorder_point, height=0.38, color=GREY, label="Reorder point")
    ax.barh([i - 0.2 for i in y], top.inventory_position, height=0.38, color=RED, label="Inventory position (on hand + on order)")
    for i, (_, r) in zip(y, top.iterrows()):
        ax.text(max(r.reorder_point, r.inventory_position) * 1.01, i, f"order {r.order_qty:.1f}", va="center", fontsize=9)
    ax.set_yticks(list(y))
    ax.set_yticklabels([f"{s} ({c})" for s, c in zip(top.sku, top.abc_class)])
    n_risk = int(p.stockout_risk.sum())
    ax.set_title(f"Item worklist: {n_risk} of {len(p)} SKUs are below their reorder point; the {n} furthest below")
    ax.set_xlabel("Units")
    ax.legend(loc="lower right")
    ax.margins(x=0.12)
    save(fig, "05_item_worklist.png")


def forecast_accuracy():
    f = pd.read_csv(D / "fact_forecast.csv")
    sku = pd.read_csv(D / "dim_sku.csv")[["sku", "abc_class"]]
    f = f.merge(sku, on="sku")
    methods = ["naive_last_week", "ma_4", "lgbm", "hybrid"]
    names = {"naive_last_week": "Naive: last week", "ma_4": "4-week average\n(baseline to beat)",
             "lgbm": "LightGBM only", "hybrid": "Operational hybrid"}
    wape = lambda x: x.abs_error.sum() / x.actual.sum() * 100
    overall = {m: wape(f[f.method == m]) for m in methods}
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.6), gridspec_kw={"width_ratios": [1, 1.4]})
    ax = axes[0]
    bars = ax.bar([names[m] for m in methods], [overall[m] for m in methods],
                  color=[GREY, ORANGE, "#6aa6d6", BLUE], width=0.6)
    for b, m in zip(bars, methods):
        ax.text(b.get_x() + b.get_width() / 2, overall[m], f"{overall[m]:.1f}%", ha="center", va="bottom", fontweight="bold")
    ax.set_title("WAPE, all SKUs (lower is better)", fontsize=11)
    ax.tick_params(axis="x", labelsize=8)
    ax.margins(y=0.15)
    ax = axes[1]
    classes, w = ["A", "B", "C"], 0.2
    for i, m in enumerate(methods):
        vals = [wape(f[(f.method == m) & (f.abc_class == c)]) for c in classes]
        bars = ax.bar([k + (i - 1.5) * w for k in range(3)], vals, width=w, label=names[m].replace("\n", " "),
                      color=[GREY, ORANGE, "#6aa6d6", BLUE][i])
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v, f"{v:.0f}", ha="center", va="bottom", fontsize=8)
    ax.set_xticks(range(3))
    ax.set_xticklabels(["A: fastest third", "B: middle third", "C: slowest third"])
    ax.set_title("WAPE (%) by class: LightGBM loses on C, so the hybrid uses the 4-week average there", fontsize=10)
    ax.legend(fontsize=8, loc="upper left")
    ax.margins(y=0.15)
    fig.suptitle("Forecast accuracy: rolling 1-week-ahead, 26 held-out weeks, 3,900 SKU-weeks", y=1.03, fontsize=13, fontweight="bold")
    save(fig, "06_forecast_accuracy.png")


def whatif():
    s = pd.read_csv(D / "fact_sensitivity.csv")
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    for ax, col, title, fmt in [(axes[0], "fill_rate", "Fill rate (%) vs supplier lead time", "{:.1f}"),
                                (axes[1], "avg_inventory_dollars_cost_per_sku", "Average inventory $ per SKU (at cost) vs lead time", "{:.0f}")]:
        sp = s[s.policy == "days_of_supply"].sort_values("lead_time_weeks")
        scale = 100 if col == "fill_rate" else 1
        ax.plot(sp.lead_time_weeks, sp[col] * scale, "o-", color=GREY, lw=2.5, label="Spreadsheet (3 weeks of supply)")
        for lt, v in zip(sp.lead_time_weeks, sp[col] * scale):
            ax.annotate(fmt.format(v), (lt, v), textcoords="offset points", xytext=(0, 8 if (col != "fill_rate" and lt == 1) else -15), ha="center", fontsize=9, color=GREY,
                        bbox=dict(fc="white", ec="none", pad=0.5))
        for sl, c, ls in [(90, "#9ec5e6", "--"), (95, BLUE, "-"), (98, "#0b3d6b", ":")]:
            st = s[(s.policy == "statistical") & (s.service_level_pct == sl)].sort_values("lead_time_weeks")
            ax.plot(st.lead_time_weeks, st[col] * scale, "o" + ls, color=c, lw=2, label=f"Statistical, {sl}% service level")
            if sl == 95:
                for lt, v in zip(st.lead_time_weeks, st[col] * scale):
                    ax.annotate(fmt.format(v), (lt, v), textcoords="offset points", xytext=(0, 8 if col == "fill_rate" else -15), ha="center", fontsize=9, color=BLUE,
                                bbox=dict(fc="white", ec="none", pad=0.5))
        ax.set_xticks([1, 2, 3])
        ax.set_xlabel("Supplier lead time (weeks)")
        ax.set_title(title)
    axes[0].legend(fontsize=8, loc="lower left")
    fig.suptitle("What-if sensitivity (labels on spreadsheet and statistical 95% lines)\nSpreadsheet fill rate falls as lead time grows; the statistical policy holds it by holding more inventory", y=1.07, fontsize=11, fontweight="bold")
    save(fig, "07_whatif_sensitivity.png")


if __name__ == "__main__":
    style()
    exec_kpis()
    item_worklist()
    forecast_accuracy()
    whatif()
