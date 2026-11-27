"""
check_setup.py - run this first on any new computer. It confirms Python packages import
and the data files are where the project expects them.

Run:  python src/check_setup.py
"""
import importlib
import sys
import config as cfg

print("Python", sys.version.split()[0])
for pkg in ["pandas", "numpy", "matplotlib", "lightgbm", "sklearn", "openpyxl", "pyarrow"]:
    m = importlib.import_module(pkg)
    print(f"  {pkg:<10} {getattr(m, '__version__', '?')}")

for f in ["calendar.csv", "sales_train_evaluation.csv", "sell_prices.csv"]:
    p = cfg.RAW / f
    print(f"raw/{f:<28}", "found" if p.exists() else "MISSING -> run: python src/download_data.py")

import pandas as pd
w = pd.read_parquet(cfg.PROCESSED / "weekly_sales.parquet") if (cfg.PROCESSED / "weekly_sales.parquet").exists() else None
if w is None:
    print("processed data missing -> run: python src/prepare_data.py")
else:
    print(f"weekly_sales.parquet loads: {len(w)} rows, {w.sku.nunique()} SKUs. SETUP OK")
