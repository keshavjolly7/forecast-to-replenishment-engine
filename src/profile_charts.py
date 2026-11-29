"""
profile_charts.py - three data-profile charts, built only from processed data.

Run from the project root:
    python src/profile_charts.py

Outputs (overwritten each run):
    outputs/figures/01_weekly_sales_fast_vs_slow.png
    outputs/figures/02_abc_volume_share.png
    outputs/figures/03_sku_concentration.png
    outputs/figures/profile_chart_notes.txt   (the exact numbers drawn on the charts)
"""
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
import config as cfg

OUT = cfg.OUT_FIGS
FAST = "FOODS_3_090"   # highest-volume SKU in our 150
SLOW = "FOODS_3_442"   # a class-C item with intermittent demand (visible, not a flat zero)


def style():
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.labelsize": 11,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": "#444444",
        "axes.grid": True,
        "grid.color": "#dddddd",
        "grid.linewidth": 0.6,
        "axes.spines.top": False,
        "axes.spines.right": False,
    })


def chart_weekly(weekly, hold_start):
    """Two panels, same dates: a fast mover vs a slow, intermittent mover."""
    fig, axes = plt.subplots(2, 1, figsize=(10.5, 6.4), sharex=True,
                             gridspec_kw={"hspace": 0.28})
    specs = [
        (FAST, "A — fast mover", "#1f4e79", axes[0]),
        (SLOW, "C — slow, intermittent mover", "#c65911", axes[1]),
    ]
    notes = []
    for sku, label, color, ax in specs:
        w = weekly[weekly.sku == sku].sort_values("week_start")
        ax.plot(w.week_start, w.units, color=color, linewidth=1.4)
        ax.axvspan(hold_start, w.week_start.max(), color="#1f4e79", alpha=0.08,
                   label="Holdout (26 weeks we test on)")
        ax.set_ylabel("Units sold that week")
        ax.set_title(f"{sku}  ({label})")
        notes.append(f"{sku}: total units={int(w.units.sum())}, "
                     f"mean weekly={w.units.mean():.2f}, "
                     f"zero-week share={((w.units==0).mean()*100):.1f}%")
    axes[0].legend(loc="upper left", frameon=False, fontsize=9)
    axes[1].set_xlabel("Week starting (Saturday)")
    axes[1].xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    axes[1].xaxis.set_major_locator(mdates.MonthLocator(interval=6))
    fig.suptitle("Weekly unit sales at store CA_1: one fast item vs one slow item",
                 y=0.98)
    fig.savefig(OUT / "01_weekly_sales_fast_vs_slow.png", dpi=150, bbox_inches="tight")
    plt.close()
    return notes


def chart_abc(weekly):
    """Units sold by ABC class (50 SKUs each)."""
    totals = weekly.groupby("abc_class").units.sum().reindex(["A", "B", "C"])
    share = totals / totals.sum()
    fig, ax = plt.subplots(figsize=(8.2, 4.6))
    colors = {"A": "#1f4e79", "B": "#5b8db8", "C": "#c65911"}
    bars = ax.bar(["A (50 SKUs)", "B (50 SKUs)", "C (50 SKUs)"],
                  totals.values, color=[colors[c] for c in totals.index], width=0.62)
    ax.set_ylabel("Total units sold (all 277 weeks)")
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _p: f"{int(x):,}"))
    ax.set_title("Most of the volume sits in 50 of the 150 items (class A)")
    ymax = totals.max() * 1.18
    ax.set_ylim(0, ymax)
    for bar, n, s in zip(bars, totals.values, share.values):
        ax.text(bar.get_x() + bar.get_width() / 2, n + ymax * 0.02,
                f"{int(n):,} units\n{s*100:.1f}% of volume",
                ha="center", va="bottom", fontsize=10)
    fig.savefig(OUT / "02_abc_volume_share.png", dpi=150, bbox_inches="tight")
    plt.close()
    return {k: (int(totals[k]), float(share[k])) for k in totals.index}


def chart_concentration(weekly):
    """Pareto curve: SKUs ranked by volume vs cumulative share of units."""
    vol = weekly.groupby("sku").units.sum().sort_values(ascending=False)
    cum = vol.cumsum() / vol.sum()
    rank = range(1, len(vol) + 1)
    fig, ax = plt.subplots(figsize=(8.2, 4.8))
    ax.plot(rank, cum.values * 100, color="#1f4e79", linewidth=2)
    # mark top 20% (30 of 150) and the single top SKU
    top20_n = int(0.2 * len(vol))  # 30
    top20_share = float(cum.iloc[top20_n - 1])
    top1_share = float(cum.iloc[0])
    ax.axvline(top20_n, color="#c65911", linestyle="--", linewidth=1,
               label=f"Top 20% of SKUs (n={top20_n}) = {top20_share*100:.1f}% of units")
    ax.scatter([1], [top1_share * 100], color="#c65911", zorder=3)
    ax.annotate(f"Top SKU ({vol.index[0]})\n{top1_share*100:.1f}% of units",
                xy=(1, top1_share * 100), xytext=(18, top1_share * 100 - 8),
                fontsize=9, arrowprops=dict(arrowstyle="->", color="#444444"))
    ax.set_xlim(1, 150)
    ax.set_ylim(0, 100)
    ax.set_xlabel("SKUs ranked from highest to lowest volume")
    ax.set_ylabel("Cumulative share of units sold (%)")
    ax.set_title("A few items do most of the selling (Pareto / concentration)")
    ax.legend(loc="lower right", frameon=False, fontsize=9)
    fig.savefig(OUT / "03_sku_concentration.png", dpi=150, bbox_inches="tight")
    plt.close()
    return {"top_sku": vol.index[0], "top1_share": top1_share,
            "top1_units": int(vol.iloc[0]), "top20_n": top20_n,
            "top20_share": top20_share}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    style()
    weekly = pd.read_parquet(cfg.PROCESSED / "weekly_sales.parquet")
    weekly["week_start"] = pd.to_datetime(weekly["week_start"])
    weeks = sorted(weekly.wm_yr_wk.unique())
    hold_start = weekly.loc[weekly.wm_yr_wk == weeks[-26], "week_start"].min()

    notes = chart_weekly(weekly, hold_start)
    abc = chart_abc(weekly)
    conc = chart_concentration(weekly)

    lines = [
        f"Holdout window starts {hold_start.date()} (shaded on chart 1).",
        *notes,
        "ABC volume (all 277 weeks):",
        *[f"  {k}: {n:,} units ({s*100:.2f}%)" for k, (n, s) in abc.items()],
        f"Top SKU {conc['top_sku']}: {conc['top1_units']:,} units "
        f"({conc['top1_share']*100:.2f}%).",
        f"Top {conc['top20_n']} SKUs (20%): {conc['top20_share']*100:.2f}% of units.",
    ]
    text = "\n".join(lines) + "\n"
    (OUT / "profile_chart_notes.txt").write_text(text)
    print(text)
    print("Wrote three PNGs in", OUT)


if __name__ == "__main__":
    main()
