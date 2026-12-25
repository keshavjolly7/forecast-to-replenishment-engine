"""
config.py - ONE place for every setting in the project.

Why: every assumption lives in one place, so it is easy to see and to change.
The pipeline scripts read their settings from here: change a number and re-run
(descriptive text in the app and docs is not updated automatically).
"""
from pathlib import Path

# ---------- Folders (paths are built relative to the project root so the
# project works the same on Windows, Mac, or the box) ----------
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"            # downloaded M5 files (NOT in git)
PROCESSED = ROOT / "data" / "processed"  # cleaned files this project creates
OUT_TABLES = ROOT / "outputs" / "tables"
OUT_FIGS = ROOT / "outputs" / "figures"

# ---------- Scope: which part of M5 we use ----------
STORE_ID = "CA_1"        # one Walmart store (California store #1)
CATEGORY = "FOODS"       # grocery: fast movers AND slow/intermittent movers
N_SKUS = 150             # how many SKUs we keep (see select_skus in prepare_data.py)

# M5 has 1,941 daily columns (d_1..d_1941). d_1 is a Saturday (2011-01-29) and
# Walmart weeks run Saturday-Friday, so d_1939 is the last FULL week (Fri 2016-05-20).
# d_1940-d_1941 are a 2-day partial week, so we drop them to avoid a fake "low" week.
LAST_FULL_DAY = 1939

# ---------- Forecast evaluation ----------
HOLDOUT_WEEKS = 26       # last 26 full weeks (~6 months) are the "future" we test on
SEASONAL_LAG_WEEKS = 52  # seasonal naive = "same week last year"
MA_WINDOWS = (4, 13)     # moving-average windows in weeks (1 month, 1 quarter)

# ---------- Inventory assumptions (M5 has NO costs / lead times / stock levels,
# so these are ASSUMPTIONS. They go on the assumptions sheet + sensitivity run.) ----------
LEAD_TIME_WEEKS = 1      # supplier lead time (assumption; 1-3 weeks tested in the sensitivity run)
REVIEW_PERIOD_WEEKS = 1  # we review and order weekly
SERVICE_LEVEL = 0.95     # target in-stock probability per cycle
HOLDING_COST_PCT = 0.20  # yearly holding cost as % of unit cost
UNIT_COST_PCT_OF_PRICE = 0.70  # assume cost = 70% of shelf price (grocery margin ballpark)

# ---------- Model / policy extras ----------
RANDOM_SEED = 42
# Weeks of pre-holdout forecasts we also generate so safety stock can use
# past forecast *errors* (not raw demand volatility) without peeking at the holdout.
CALIBRATION_WEEKS = 26
# Days-of-supply spreadsheet policy: order up to this many weeks of the 4-week MA.
# This cover does NOT grow with lead time. It is the original comparison rule.
DOS_COVER_WEEKS = 3
# Fair adaptive spreadsheet rule: cover = lead time + review period + buffer.
# The buffer is chosen on the 26-week calibration window (never the holdout) by
# src/simulate.py: smallest candidate whose calibration fill rate is at least
# SERVICE_LEVEL; if none reach it, the candidate with the highest fill rate.
DOS_ADAPTIVE_BUFFER_CANDIDATES = (0, 1, 2, 3)
# Flag "overstock" when end-of-week on-hand exceeds this many weeks of the forecast.
OVERSTOCK_COVER_WEEKS = 6
# Slow-mover flag: mean weekly demand below this (units).
SLOW_MOVER_UNITS = 1.0
