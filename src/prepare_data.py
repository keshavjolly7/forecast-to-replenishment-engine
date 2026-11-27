"""
prepare_data.py - turn the three raw M5 files into ONE tidy weekly table for our scope.

Raw M5 shape (why we need this step):
  * sales_train_evaluation.csv is WIDE: one row per item-store, one COLUMN per day (d_1..d_1941).
  * calendar.csv maps day ids (d_123) to real dates and to Walmart week numbers (wm_yr_wk).
  * sell_prices.csv gives the shelf price per item, store, WEEK. A missing price means the
    item was not on sale that week (NOT a zero-price).

Output files (in data/processed/):
  * daily_sales.parquet  : sku, date, units   (long format, one row per SKU per day)
  * weekly_sales.parquet : sku, wm_yr_wk, week_start, units, avg_price
  * sku_list.csv         : the chosen SKUs with their volume class (A/B/C)

Run:  python src/prepare_data.py
"""
import numpy as np
import pandas as pd
import config as cfg


def load_raw():
    """Read the 3 raw CSVs. Only the rows for our store + category are kept right away
    so memory stays small (the full price file is 6.8M rows)."""
    sales = pd.read_csv(cfg.RAW / "sales_train_evaluation.csv")
    sales = sales[(sales.store_id == cfg.STORE_ID) & (sales.cat_id == cfg.CATEGORY)].copy()
    calendar = pd.read_csv(cfg.RAW / "calendar.csv", parse_dates=["date"])
    prices = pd.read_csv(cfg.RAW / "sell_prices.csv")
    prices = prices[prices.store_id == cfg.STORE_ID]
    return sales, calendar, prices


def wide_to_long(sales, calendar):
    """Melt 'one column per day' into 'one row per SKU per day', keep only full weeks."""
    day_cols = [f"d_{i}" for i in range(1, cfg.LAST_FULL_DAY + 1)]
    long = sales.melt(id_vars=["item_id", "dept_id"], value_vars=day_cols,
                      var_name="d", value_name="units")
    long = long.merge(calendar[["d", "date", "wm_yr_wk"]], on="d", how="left")
    return long.rename(columns={"item_id": "sku"})


def select_skus(weekly):
    """Pick N_SKUS items in a fixed, explainable way (no randomness):
      1. ELIGIBLE = the item had a shelf price in every one of the last 52 weeks
         (so it was actually carried through the test period, not discontinued) and
         has at least 52+HOLDOUT weeks of history.
      2. Rank eligible items by units sold in the 52 weeks BEFORE the holdout
         (we do not peek at the holdout when choosing).
      3. Take evenly spaced items down that ranking, so we get fast, medium AND slow movers.
    Then label each SKU A / B / C (top third / middle / bottom third by that volume)."""
    weeks = sorted(weekly.wm_yr_wk.unique())
    last52 = weeks[-52:]
    train_end = weeks[-cfg.HOLDOUT_WEEKS - 1]
    pre = [w for w in weeks if w <= train_end][-52:]

    carried = (weekly[weekly.wm_yr_wk.isin(last52)].groupby("sku").avg_price
               .apply(lambda s: s.notna().all()))
    has_history = weekly.groupby("sku").wm_yr_wk.nunique() >= 52 + cfg.HOLDOUT_WEEKS
    eligible = carried[carried & has_history.reindex(carried.index, fill_value=False)].index

    vol = (weekly[weekly.wm_yr_wk.isin(pre) & weekly.sku.isin(eligible)]
           .groupby("sku").units.sum().sort_values(ascending=False))
    idx = np.linspace(0, len(vol) - 1, cfg.N_SKUS).round().astype(int)
    chosen = vol.iloc[idx]
    cls = pd.qcut(chosen.rank(ascending=False, method="first"), 3, labels=["A", "B", "C"])
    sku_list = pd.DataFrame({"sku": chosen.index, "units_52w_before_holdout": chosen.values,
                             "abc_class": cls.values})
    print(f"Eligible SKUs: {len(eligible)} -> kept {len(sku_list)}")
    return sku_list


def main():
    cfg.PROCESSED.mkdir(parents=True, exist_ok=True)
    sales, calendar, prices = load_raw()
    daily = wide_to_long(sales, calendar)

    # Weekly table: sum units, and attach the weekly shelf price.
    weekly = (daily.groupby(["sku", "wm_yr_wk"], as_index=False)
                   .agg(units=("units", "sum"), week_start=("date", "min")))
    prices = prices.rename(columns={"item_id": "sku", "sell_price": "avg_price"})[["sku", "wm_yr_wk", "avg_price"]]
    weekly = weekly.merge(prices, on=["sku", "wm_yr_wk"], how="left")

    sku_list = select_skus(weekly)
    keep = set(sku_list.sku)
    weekly = weekly[weekly.sku.isin(keep)].merge(sku_list[["sku", "abc_class"]], on="sku")
    daily = daily[daily.sku.isin(keep)][["sku", "date", "wm_yr_wk", "units"]]

    daily.to_parquet(cfg.PROCESSED / "daily_sales.parquet", index=False)
    weekly.to_parquet(cfg.PROCESSED / "weekly_sales.parquet", index=False)
    sku_list.to_csv(cfg.PROCESSED / "sku_list.csv", index=False)
    print("Saved:", len(daily), "daily rows,", len(weekly), "weekly rows")


if __name__ == "__main__":
    main()
