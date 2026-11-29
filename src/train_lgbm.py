"""
train_lgbm.py - one LightGBM model across all 150 SKUs, scored like the baseline.

Protocol (same as baseline.py, so the comparison is fair):
  For each week t in the 26-week holdout, train ONLY on weeks before t, then
  predict week t. Features for week t also use only data before t (see features.py).
  Predictions below 0 are clipped to 0 (you cannot sell a negative unit).

We also produce the same rolling forecasts for the 26 weeks *before* the holdout.
Those are not used in the published WAPE; they are the 'calibration' errors that
safety stock will use (std of past forecast errors, not of demand itself).

Metrics use the same score() function as the baseline (MAE, WAPE, Bias), overall
and by ABC class. We always print the 4-week moving average next to LightGBM.

Run:  python src/features.py && python src/train_lgbm.py
"""
import numpy as np
import pandas as pd
import lightgbm as lgb
import config as cfg
from baseline import score
from forecast_choice import apply_hybrid, HYBRID_RULE


def ma4_all_weeks(weekly: pd.DataFrame, weeks: list, start_idx: int) -> pd.DataFrame:
    """4-week moving average (mean of the 4 weeks strictly before week t) for every
    forecast week from start_idx on, calibration weeks included. Same definition as
    baseline.py, which only covers the holdout."""
    mat = weekly.pivot(index="sku", columns="wm_yr_wk", values="units").reindex(columns=weeks)
    recs = []
    for t in range(start_idx, len(weeks)):
        recs.append(pd.DataFrame({"sku": mat.index, "wm_yr_wk": weeks[t],
                                  "ma_4": mat.iloc[:, t - 4:t].mean(axis=1).values}))
    return pd.concat(recs, ignore_index=True)

# Columns we treat as categories (LightGBM handles them without one-hot encoding).
CAT_COLS = ["sku", "dept", "abc_class"]

# Numeric / flag features. Calendar event flags are added dynamically (evt_*).
BASE_NUM = [
    "lag_1", "lag_2", "lag_4", "lag_8", "lag_52",
    "rmean_4", "rmean_13", "rstd_4", "rstd_13",
    "weeks_since_sale", "sold_last_week",
    "price", "price_lag_1", "price_chg", "is_priced",
    "month", "year", "week_of_year", "snap_days", "n_event_days",
]


def feature_list(df: pd.DataFrame) -> list[str]:
    evts = [c for c in df.columns if c.startswith("evt_")]
    cols = BASE_NUM + evts + CAT_COLS
    missing = [c for c in cols if c not in df.columns]
    if missing:
        raise ValueError(f"Missing feature columns: {missing}")
    return cols


def _as_category(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for c in CAT_COLS:
        out[c] = out[c].astype("category")
    return out


def fit_one(train: pd.DataFrame, cols: list[str], val: pd.DataFrame | None = None):
    """Train one LightGBM regressor. Early-stop on `val` when it is provided."""
    y = train["units"].to_numpy()
    X = train[cols]
    params = dict(
        objective="regression",
        metric="l2",
        learning_rate=0.05,
        num_leaves=31,
        min_data_in_leaf=40,
        feature_fraction=0.8,
        bagging_fraction=0.8,
        bagging_freq=1,
        verbosity=-1,
        seed=cfg.RANDOM_SEED,
    )
    dtrain = lgb.Dataset(X, label=y, categorical_feature=CAT_COLS, free_raw_data=False)
    if val is not None and len(val) >= 50:
        dval = lgb.Dataset(val[cols], label=val["units"].to_numpy(),
                           categorical_feature=CAT_COLS, free_raw_data=False)
        model = lgb.train(
            params, dtrain, num_boost_round=400,
            valid_sets=[dval], valid_names=["val"],
            callbacks=[lgb.early_stopping(30, verbose=False)],
        )
    else:
        model = lgb.train(params, dtrain, num_boost_round=200)
    return model


def rolling_forecasts(feat: pd.DataFrame, start_idx: int) -> pd.DataFrame:
    """Walk-forward: for each week index t >= start_idx, train on < t, predict t."""
    weeks = list(feat.wm_yr_wk.sort_values().unique())
    feat = feat.copy()
    feat["week_idx"] = feat["wm_yr_wk"].map({w: i for i, w in enumerate(weeks)})
    # Need lag_1 (and ideally lag_52) so early history is not used as a shaky train row.
    train_ok = feat["lag_52"].notna() & feat["lag_1"].notna()
    cols = feature_list(feat)
    feat_cat = _as_category(feat)

    rows = []
    for t in range(start_idx, len(weeks)):
        hist = feat_cat[train_ok & (feat_cat["week_idx"] < t)]
        pred_rows = feat_cat[feat_cat["week_idx"] == t]
        if hist.empty or pred_rows.empty:
            raise RuntimeError(f"No training or prediction rows for week {weeks[t]}")
        # Last 8 complete weeks, when available, are a validation slice for early stopping.
        val_cut = t - 8
        val = hist[hist["week_idx"] >= val_cut] if val_cut > hist["week_idx"].min() else None
        train = hist[hist["week_idx"] < val_cut] if val is not None and len(val) else hist
        if val is not None and (len(train) < 200 or len(val) < 50):
            train, val = hist, None
        model = fit_one(train, cols, val)
        pred = model.predict(pred_rows[cols], num_iteration=getattr(model, "best_iteration", None) or model.current_iteration())
        pred = np.clip(pred, 0, None)
        out = pred_rows[["sku", "wm_yr_wk", "units", "abc_class"]].copy()
        out = out.rename(columns={"units": "actual"})
        out["lgbm"] = pred
        rows.append(out)
        if (t - start_idx) % 5 == 0 or t == len(weeks) - 1:
            print(f"  forecast week {t - start_idx + 1}/{len(weeks) - start_idx}  "
                  f"(wm_yr_wk={weeks[t]}, trees={model.best_iteration or model.current_iteration()})")
    return pd.concat(rows, ignore_index=True)


def main():
    feat = pd.read_parquet(cfg.PROCESSED / "features.parquet")
    weeks = list(feat.wm_yr_wk.sort_values().unique())
    hold_start = len(weeks) - cfg.HOLDOUT_WEEKS
    # Start 26 weeks earlier so we have a calibration window of forecast errors.
    fc_start = hold_start - cfg.CALIBRATION_WEEKS
    print(f"Rolling LightGBM forecasts for {len(weeks) - fc_start} weeks "
          f"({cfg.CALIBRATION_WEEKS} calibration + {cfg.HOLDOUT_WEEKS} holdout)...")
    fc = rolling_forecasts(feat, fc_start)
    # Operational (hybrid) forecast for all 52 weeks: needs the 4-week MA on calibration weeks too.
    weekly = pd.read_parquet(cfg.PROCESSED / "weekly_sales.parquet")
    fc = fc.merge(ma4_all_weeks(weekly, weeks, fc_start), on=["sku", "wm_yr_wk"], how="left")
    fc = apply_hybrid(fc)

    # Attach the 4-week MA (and other baselines) for an apples-to-apples table.
    base = pd.read_parquet(cfg.PROCESSED / "baseline_forecasts.parquet")
    hold = fc[fc.wm_yr_wk.isin(weeks[hold_start:])].merge(
        base[["sku", "wm_yr_wk", "ma_4", "naive_last_week", "ma_13", "seasonal_naive_52"]],
        on=["sku", "wm_yr_wk"], how="left", suffixes=("_check", ""),
    )
    # The MA computed here must equal baseline.py's MA on the holdout weeks.
    if not np.allclose(hold["ma_4_check"], hold["ma_4"]):
        raise RuntimeError("4-week MA mismatch between train_lgbm.py and baseline.py")
    hold = apply_hybrid(hold.drop(columns=["ma_4_check", "hybrid"]))
    methods = ["hybrid", "lgbm", "ma_4", "naive_last_week", "ma_13", "seasonal_naive_52"]
    overall = score(hold, methods)
    by_abc = pd.concat(
        [score(g, methods).assign(abc_class=k) for k, g in hold.groupby("abc_class")],
        ignore_index=True,
    )

    cfg.OUT_TABLES.mkdir(parents=True, exist_ok=True)
    fc.to_parquet(cfg.PROCESSED / "lgbm_forecasts.parquet", index=False)
    hold.to_parquet(cfg.PROCESSED / "holdout_forecasts.parquet", index=False)
    hold.to_csv(cfg.PROCESSED / "holdout_forecasts.csv", index=False)
    overall.to_csv(cfg.OUT_TABLES / "model_metrics.csv", index=False)
    by_abc.to_csv(cfg.OUT_TABLES / "model_metrics_by_abc.csv", index=False)

    # Per-SKU error std on the calibration window (for safety stock). Uses only
    # weeks BEFORE the holdout, so the holdout does not set its own safety stock.
    cal_weeks = weeks[fc_start:hold_start]
    cal = fc[fc.wm_yr_wk.isin(cal_weeks)].copy()
    # Safety stock uses the error of the operational (hybrid) forecast.
    cal["error"] = cal["hybrid"] - cal["actual"]
    sigma = (cal.groupby("sku", as_index=False)
                .agg(n_cal_weeks=("error", "size"),
                     error_mean=("error", "mean"),
                     error_std=("error", "std"),
                     actual_mean=("actual", "mean"),
                     abc_class=("abc_class", "first")))
    # If a SKU had almost no variation, std can be 0 or NaN; use a small floor later.
    sigma.to_csv(cfg.OUT_TABLES / "forecast_error_sigma.csv", index=False)

    pd.set_option("display.float_format", "{:.4f}".format)
    print(f"\nHoldout: {cfg.HOLDOUT_WEEKS} weeks x {hold.sku.nunique()} SKUs = {len(hold)} "
          f"SKU-weeks; total actual units = {int(hold.actual.sum())}")
    print("\nOverall:\n", overall.to_string(index=False))
    print("\nBy ABC class:\n", by_abc.to_string(index=False))
    lgbm_w = float(overall.loc[overall.method == "lgbm", "WAPE"].iloc[0])
    ma_w = float(overall.loc[overall.method == "ma_4", "WAPE"].iloc[0])
    delta = (ma_w - lgbm_w) * 100
    print("\nOperational forecast rule:", HYBRID_RULE)
    hyb_w = float(overall.loc[overall.method == "hybrid", "WAPE"].iloc[0])
    print(f"\nLightGBM WAPE {lgbm_w:.4f} vs 4-week MA {ma_w:.4f}  "
          f"({delta:+.2f} percentage points; positive = LightGBM is better).")


if __name__ == "__main__":
    main()
