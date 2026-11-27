"""
export_csv.py - write CSV copies of the processed tables so Excel / Power Query / Power BI /
SQL tools can read them (they read CSV easily; parquet is a Python-friendly format).

Run:  python src/export_csv.py   (after prepare_data.py and baseline.py)
"""
import pandas as pd
import config as cfg

for name in ["weekly_sales", "baseline_forecasts"]:
    df = pd.read_parquet(cfg.PROCESSED / f"{name}.parquet")
    df.to_csv(cfg.PROCESSED / f"{name}.csv", index=False)
    print(f"wrote {name}.csv  ({len(df)} rows)")
