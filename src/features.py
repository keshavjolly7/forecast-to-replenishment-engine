"""
features.py - build one row of features per SKU per week, with NO future data.

Every feature on week t is computed from weeks strictly before t (or from the
calendar of week t itself, which a planner would know in advance: Thanksgiving
is on the calendar before the week starts). The target, `units`, is week t's
sales and is NEVER used as a feature.

Feature groups (so you can explain them in an interview):
  * Lags: sales 1, 2, 4, 8, and 52 weeks ago ("what happened last week / last year").
  * Rolling means/std: average and volatility of the last 4 and 13 completed weeks.
  * Intermittency: weeks since the last non-zero sale, and a "sold last week?" flag.
  * Price: this week's shelf price (known from the ticket), change vs last week,
    and a flag for "not carried" (missing price).
  * Calendar: month, week-of-year, SNAP days in the week (California), and
    flags for major events (Thanksgiving, Christmas, ...).
  * Identity: department and ABC class (ABC was computed from pre-holdout volume
    only, in prepare_data.py, so it does not leak the test period).

Run:  python src/features.py
Output: data/processed/features.parquet
"""
import numpy as np
import pandas as pd
import config as cfg

LAGS = (1, 2, 4, 8, 52)
ROLL_WINDOWS = (4, 13)
EVENT_FLAGS = (
    "Thanksgiving", "Christmas", "NewYear", "Easter", "SuperBowl",
    "LaborDay", "Halloween", "ValentinesDay", "Mother's day", "Father's day",
    "Pesach", "Purim End", "Chanukah End", "Ramadan starts", "Eid al-Fitr",
    "EidAlAdha", "Cinco De Mayo", "IndependenceDay", "ColumbusDay",
    "VeteransDay", "PresidentsDay", "MartinLutherKingDay", "StPatricksDay",
    "NBAFinalsStart", "NBAFinalsEnd",
)


def weekly_calendar():
    """Roll the daily M5 calendar up to one row per Walmart week (wm_yr_wk)."""
    cal = pd.read_csv(cfg.RAW / "calendar.csv", parse_dates=["date"])
    names = cal["event_name_1"].fillna("").astype(str)
    names2 = cal["event_name_2"].fillna("").astype(str)
    # A week "has" an event if it appears as event 1 or event 2 on any day.
    aggs = {
        "date": "min",
        "month": "first",
        "year": "first",
        "snap_CA": "sum",
    }
    week = cal.groupby("wm_yr_wk", as_index=False).agg(aggs)
    week = week.rename(columns={"date": "cal_week_start", "snap_CA": "snap_days"})
    week["n_event_days"] = (
        (cal["event_name_1"].notna() | cal["event_name_2"].notna())
        .groupby(cal["wm_yr_wk"]).sum().to_numpy()
    )
    for ev in EVENT_FLAGS:
        flag = ((names == ev) | (names2 == ev)).groupby(cal["wm_yr_wk"]).any()
        col = "evt_" + ev.replace(" ", "_").replace("'", "").replace("-", "_")
        week[col] = week["wm_yr_wk"].map(flag).astype(int)
    # Week-of-year from the Saturday that starts the Walmart week.
    week["week_of_year"] = week["cal_week_start"].dt.isocalendar().week.astype(int)
    return week


def _weeks_since_last_sale(units: pd.Series) -> pd.Series:
    """For week t, how many weeks since the last positive sale in weeks < t.

    Computed left-to-right so week t's own sales cannot leak into the feature.
    999 means 'no prior sale in the history we have'.
    """
    out = np.empty(len(units), dtype=np.int16)
    since = 999
    for i, u in enumerate(units.to_numpy()):
        out[i] = since
        since = 1 if u > 0 else min(since + 1, 999)
    return pd.Series(out, index=units.index)


def build_features(weekly: pd.DataFrame) -> pd.DataFrame:
    cal = weekly_calendar()
    df = weekly.merge(cal, on="wm_yr_wk", how="left")
    df = df.sort_values(["sku", "wm_yr_wk"]).reset_index(drop=True)

    # Department is in the item id: FOODS_3_090 -> FOODS_3.
    df["dept"] = df["sku"].str.rsplit("_", n=1).str[0]

    g = df.groupby("sku", sort=False)
    for lag in LAGS:
        df[f"lag_{lag}"] = g["units"].shift(lag)

    # Shift first so the rolling window is 'completed weeks before t'.
    shifted = g["units"].shift(1)
    df["_shifted"] = shifted
    sg = df.groupby("sku", sort=False)["_shifted"]
    for win in ROLL_WINDOWS:
        df[f"rmean_{win}"] = sg.transform(lambda s, w=win: s.rolling(w, min_periods=1).mean())
        df[f"rstd_{win}"] = sg.transform(lambda s, w=win: s.rolling(w, min_periods=2).std())

    df["weeks_since_sale"] = g["units"].transform(_weeks_since_last_sale)
    df["sold_last_week"] = (df["lag_1"].fillna(0) > 0).astype(int)

    df["is_priced"] = df["avg_price"].notna().astype(int)
    # Last known price, then 0 if the item has never been priced yet.
    df["price"] = g["avg_price"].ffill().fillna(0.0)
    df["price_lag_1"] = g["price"].shift(1)
    df["price_chg"] = df["price"] - df["price_lag_1"]

    df = df.drop(columns=["_shifted", "cal_week_start"])
    return df


def feature_columns(df: pd.DataFrame) -> list[str]:
    """Columns that may go into the model (not the target, not raw ids used only for joins)."""
    skip = {"units", "week_start", "wm_yr_wk", "sku", "avg_price"}
    # Keep sku/dept/abc as categoricals; they are added back by the trainer.
    cols = [c for c in df.columns if c not in skip]
    return cols


def main():
    weekly = pd.read_parquet(cfg.PROCESSED / "weekly_sales.parquet")
    feat = build_features(weekly)
    dest = cfg.PROCESSED / "features.parquet"
    feat.to_parquet(dest, index=False)
    print(f"Wrote {dest}  ({len(feat)} rows, {feat.sku.nunique()} SKUs, "
          f"{feat.shape[1]} columns)")


if __name__ == "__main__":
    main()
