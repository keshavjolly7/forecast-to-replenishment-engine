"""
profile_data.py - a quick, honest "what is in this data?" report built from CODE.
Every number in the README's data-profile section should be copied from the file this writes
(outputs/tables/data_profile.csv + data_profile.txt). Never type numbers by hand.

Run:  python src/profile_data.py
"""
import pandas as pd
import config as cfg


def main():
    cfg.OUT_TABLES.mkdir(parents=True, exist_ok=True)
    daily = pd.read_parquet(cfg.PROCESSED / "daily_sales.parquet")
    weekly = pd.read_parquet(cfg.PROCESSED / "weekly_sales.parquet")

    weeks = sorted(weekly.wm_yr_wk.unique())
    hold_weeks = weeks[-cfg.HOLDOUT_WEEKS:]
    hold_start = weekly[weekly.wm_yr_wk == hold_weeks[0]].week_start.min()

    # Share of SKU-days / SKU-weeks with zero sales = how "intermittent" demand is.
    # Weeks where the item had no shelf price are not "stockouts", just "not carried".
    carried = weekly[weekly.avg_price.notna()]
    per_sku_zero = (daily.assign(z=daily.units == 0).groupby("sku").z.mean())
    sku_units = daily.groupby("sku").units.sum()
    price_med = weekly.groupby("sku").avg_price.median()

    rows = [
        ("Store", cfg.STORE_ID),
        ("Category", cfg.CATEGORY),
        ("SKUs in scope", daily.sku.nunique()),
        ("First day", daily.date.min().date()),
        ("Last day (last full week)", daily.date.max().date()),
        ("Days of history", daily.date.nunique()),
        ("Weeks of history", len(weeks)),
        ("Holdout weeks", cfg.HOLDOUT_WEEKS),
        ("Holdout starts (week_start)", hold_start.date()),
        ("Daily SKU-rows", len(daily)),
        ("Total units sold (all days)", int(daily.units.sum())),
        ("Zero-sales share, SKU-days (all history)", round((daily.units == 0).mean(), 4)),
        ("Zero-sales share, SKU-weeks (all history)", round((weekly.units == 0).mean(), 4)),
        ("Zero-sales share, SKU-weeks (carried weeks only)", round((carried.units == 0).mean(), 4)),
        ("Zero-sales share, SKU-days (holdout only)", round((daily[daily.wm_yr_wk.isin(hold_weeks)].units == 0).mean(), 4)),
        ("Zero-sales share, SKU-weeks (holdout only)", round((weekly[weekly.wm_yr_wk.isin(hold_weeks)].units == 0).mean(), 4)),
        ("Median SKU zero-day share", round(per_sku_zero.median(), 4)),
        ("SKUs with >50% zero days", int((per_sku_zero > 0.5).sum())),
        ("Missing-price share of SKU-weeks (not carried)", round(weekly.avg_price.isna().mean(), 4)),
        ("Median shelf price ($)", round(price_med.median(), 2)),
        ("Min / max median shelf price ($)", f"{price_med.min():.2f} / {price_med.max():.2f}"),
        ("Median units per SKU per week (holdout)", float(weekly[weekly.wm_yr_wk.isin(hold_weeks)].groupby("sku").units.sum().median() / cfg.HOLDOUT_WEEKS)),
        ("Top SKU share of units", round(sku_units.max() / sku_units.sum(), 4)),
        ("Top 20% of SKUs share of units", round(sku_units.sort_values(ascending=False).head(int(0.2 * len(sku_units))).sum() / sku_units.sum(), 4)),
    ]
    prof = pd.DataFrame(rows, columns=["metric", "value"])
    # Same table by ABC class, useful later for the dashboard
    abc = (weekly.groupby("abc_class").agg(skus=("sku", "nunique"), units=("units", "sum"),
                                            zero_week_share=("units", lambda s: (s == 0).mean())).reset_index())
    prof.to_csv(cfg.OUT_TABLES / "data_profile.csv", index=False)
    abc.to_csv(cfg.OUT_TABLES / "data_profile_by_abc.csv", index=False)
    text = prof.to_string(index=False) + "\n\nBy ABC class:\n" + abc.to_string(index=False)
    (cfg.OUT_TABLES / "data_profile.txt").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
