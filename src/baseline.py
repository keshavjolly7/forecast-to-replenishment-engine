"""
baseline.py - the "planner's spreadsheet" forecasts we must beat.

Setup (rolling one-week-ahead, exactly like a planner who re-forecasts every Monday):
  for each week t in the 26-week holdout, use ONLY weeks before t to forecast week t.
Three simple methods:
  * naive_last_week   : next week = last week
  * ma_4 / ma_13      : next week = average of the last 4 / 13 weeks (Excel AVERAGE)
  * seasonal_naive_52 : next week = the same week one year ago (52 weeks back)
No future data is ever used, so the numbers are honest.

Metrics (computed over all SKU-weeks in the holdout):
  * MAE   = average |forecast - actual|, in units per SKU-week
  * WAPE  = sum|forecast - actual| / sum(actual)  -> "% of volume we got wrong". Preferred for
            retail because it is volume-weighted and works when many weeks are zero
            (MAPE blows up on zeros).
  * Bias  = sum(forecast - actual) / sum(actual)  -> positive = over-forecast (excess stock risk),
            negative = under-forecast (stockout risk)

Outputs: outputs/tables/baseline_metrics.csv, baseline_metrics_by_abc.csv,
         data/processed/baseline_forecasts.parquet (reused later by the ML model & the planner)

Run:  python src/baseline.py
"""
import numpy as np
import pandas as pd
import config as cfg


def build_baseline_forecasts(weekly):
    """Return a long table: sku, wm_yr_wk, actual, and one column per baseline method."""
    # Matrix: rows = SKU, columns = weeks in order, cells = units sold.
    mat = weekly.pivot(index="sku", columns="wm_yr_wk", values="units").sort_index(axis=1)
    weeks = list(mat.columns)
    n = len(weeks)
    first_test = n - cfg.HOLDOUT_WEEKS

    recs = []
    for t in range(first_test, n):                      # t = position of the week being forecast
        hist = mat.iloc[:, :t]                          # everything strictly BEFORE week t
        f = pd.DataFrame({"sku": mat.index, "wm_yr_wk": weeks[t], "actual": mat.iloc[:, t].values})
        f["naive_last_week"] = hist.iloc[:, -1].values
        for w in cfg.MA_WINDOWS:
            f[f"ma_{w}"] = hist.iloc[:, -w:].mean(axis=1).values
        f[f"seasonal_naive_{cfg.SEASONAL_LAG_WEEKS}"] = mat.iloc[:, t - cfg.SEASONAL_LAG_WEEKS].values
        recs.append(f)
    return pd.concat(recs, ignore_index=True)


def score(df, methods):
    """MAE, WAPE, Bias for each method on the rows given."""
    out = []
    for m in methods:
        err = df[m] - df["actual"]
        out.append({"method": m, "MAE_units": err.abs().mean(),
                    "WAPE": err.abs().sum() / df["actual"].sum(),
                    "Bias": err.sum() / df["actual"].sum()})
    return pd.DataFrame(out)


def main():
    weekly = pd.read_parquet(cfg.PROCESSED / "weekly_sales.parquet")
    fc = build_baseline_forecasts(weekly)
    methods = [c for c in fc.columns if c not in ("sku", "wm_yr_wk", "actual")]

    overall = score(fc, methods)
    fc = fc.merge(weekly[["sku", "abc_class"]].drop_duplicates(), on="sku")
    by_abc = pd.concat([score(g, methods).assign(abc_class=k) for k, g in fc.groupby("abc_class")])

    cfg.OUT_TABLES.mkdir(parents=True, exist_ok=True)
    fc.to_parquet(cfg.PROCESSED / "baseline_forecasts.parquet", index=False)
    overall.to_csv(cfg.OUT_TABLES / "baseline_metrics.csv", index=False)
    by_abc.to_csv(cfg.OUT_TABLES / "baseline_metrics_by_abc.csv", index=False)

    pd.set_option("display.float_format", "{:.4f}".format)
    print(f"Holdout: {cfg.HOLDOUT_WEEKS} weeks x {fc.sku.nunique()} SKUs = {len(fc)} SKU-weeks; "
          f"total actual units = {int(fc.actual.sum())}")
    print("\nOverall:\n", overall.to_string(index=False))
    print("\nBy ABC class:\n", by_abc.to_string(index=False))


if __name__ == "__main__":
    main()
