"""
run_all.py - rebuild every result in this project from the raw M5 files, in order.

Needs data/raw/ to hold the three M5 files (see data/README.md; python src/download_data.py
checks them). About a minute on a laptop after the data is in place.

Run from the project root:  python src/run_all.py
"""
import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent
STEPS = [
    "download_data.py",      # check (or fetch) the raw files
    "check_setup.py",        # confirm packages and files load
    "prepare_data.py",       # 150-SKU weekly tables
    "profile_data.py",       # data profile
    "profile_charts.py",     # charts 01-03 in outputs/figures/
    "baseline.py",           # baseline forecasts + metrics
    "export_csv.py",         # CSV copies of the processed tables
    "features.py",           # lag / price / calendar features
    "train_lgbm.py",         # rolling LightGBM + hybrid rule
    "simulate.py",           # safety stock, orders, 26-week simulation, sensitivity
    "export_interfaces.py",  # order and exception feeds in outputs/interfaces/
    "powerbi_export.py",     # star-schema CSVs + expected values for Power BI
    "key_visuals.py",        # preview charts 04-07 in outputs/figures/
    "copilot_demo.py",       # docs/copilot-examples.md and a sample draft PO
]

for step in STEPS:
    print(f"\n=== {step}", flush=True)
    result = subprocess.run([sys.executable, str(SRC / step)], cwd=SRC.parent)
    if result.returncode != 0:
        sys.exit(f"Stopped: {step} failed (exit code {result.returncode}).")
print("\nAll steps finished. Next: python tests/test_copilot.py, python tests/test_powerbi_export.py, streamlit run app.py")
