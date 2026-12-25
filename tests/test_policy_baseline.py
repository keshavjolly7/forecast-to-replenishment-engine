"""
Tests for the original and adaptive days-of-supply baselines. No M5 data needed.

  python -m pytest tests/test_policy_baseline.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import config as cfg  # noqa: E402
import policy as pol  # noqa: E402
import simulate as sim  # noqa: E402


def test_original_cover_stays_at_three_weeks():
    assert cfg.DOS_COVER_WEEKS == 3
    assert pol.dos_order_up_to(10.0) == 30.0


def test_adaptive_cover_is_lead_plus_review_plus_buffer():
    assert pol.adaptive_cover_weeks(1, 1, 1) == 3
    assert pol.adaptive_cover_weeks(3, 1, 1) == 5
    # Protection period at L=3, R=1 is 4 weeks; a 3-week cover cannot cover it.
    assert cfg.DOS_COVER_WEEKS < (3 + cfg.REVIEW_PERIOD_WEEKS)
    assert pol.adaptive_cover_weeks(3, 1, 1) >= (3 + cfg.REVIEW_PERIOD_WEEKS)


def test_choose_buffer_smallest_that_meets_target():
    fills = {0: 0.90, 1: 0.95, 2: 0.97, 3: 0.98}
    assert pol.choose_adaptive_buffer(fills, 0.95) == 1


def test_choose_buffer_falls_back_to_highest_fill():
    fills = {0: 0.80, 1: 0.88, 2: 0.91, 3: 0.90}
    assert pol.choose_adaptive_buffer(fills, 0.95) == 2


def test_choose_buffer_tie_goes_to_smaller():
    fills = {0: 0.90, 1: 0.92, 2: 0.92}
    assert pol.choose_adaptive_buffer(fills, 0.95) == 1


def _toy_hold(n_weeks=8, demand=10.0):
    weeks = list(range(100, 100 + n_weeks))
    rows = []
    for sku in ("FOODS_1_001", "FOODS_1_002"):
        for w in weeks:
            rows.append({
                "sku": sku, "abc_class": "A", "wm_yr_wk": w,
                "actual": demand, "hybrid": demand, "ma_4": demand,
            })
    hold = pd.DataFrame(rows)
    prices = pd.DataFrame({
        "sku": hold.sku, "wm_yr_wk": hold.wm_yr_wk,
        "price": 2.0, "unit_cost": 1.4,
    })
    sigma_map = {s: 1.0 for s in hold.sku.unique()}
    return hold, prices, sigma_map


def test_adaptive_rule_covers_long_lead_time_better_than_fixed_three_weeks():
    """At L=3 the fixed 3-week cover cannot cover the 4-week protection period."""
    hold, prices, sigma_map = _toy_hold()
    fixed = sim.simulate_policy(hold, prices, sigma_map, "days_of_supply",
                                lead_time=3, service_level=np.nan, cover_weeks=3)
    adaptive = sim.simulate_policy(hold, prices, sigma_map, "days_of_supply_adaptive",
                                   lead_time=3, service_level=np.nan, buffer_weeks=1)
    assert adaptive.order_up_to.iloc[0] == 50.0  # cover 5 * demand 10
    assert fixed.order_up_to.iloc[0] == 30.0
    assert sim.summarize(adaptive).fill_rate > sim.summarize(fixed).fill_rate
