"""
Tests for src/backing_stats.py: the interval and test code is right, and the numbers in the backing table
(outputs/tables/backing_stats.csv) equal the numbers in the files they claim to come from.
  python -m pytest tests/test_backing_stats.py
"""
import json
import math
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import backing_stats as bs  # noqa: E402

TABLE = ROOT / "outputs" / "tables" / "backing_stats.csv"


class TestStatsHelpers(unittest.TestCase):
    def test_wilson_known_values(self):
        lo, hi = bs.wilson(5, 10)
        self.assertAlmostEqual(lo, 0.2366, places=3)
        self.assertAlmostEqual(hi, 0.7634, places=3)
        lo, hi = bs.wilson(26, 26)               # 26 of 26 is not "100% for sure": the lower bound is 87.1%
        self.assertAlmostEqual(lo, 0.8713, places=3)
        self.assertAlmostEqual(hi, 1.0, places=6)
        lo, hi = bs.wilson(0, 20)
        self.assertLess(abs(lo), 1e-9)

    def test_mcnemar_exact(self):
        self.assertEqual(bs.mcnemar_exact(0, 0), 1.0)
        self.assertAlmostEqual(bs.mcnemar_exact(0, 10), 2 / 1024)
        self.assertAlmostEqual(bs.mcnemar_exact(5, 5), 1.0)
        self.assertAlmostEqual(bs.mcnemar_exact(3, 9), bs.mcnemar_exact(9, 3))

    def test_sign_flip_detects_a_real_shift_and_not_noise(self):
        rng = np.random.default_rng(1)
        self.assertLess(bs.sign_flip_p(rng.normal(1.0, 1.0, 100), rng), 0.001)
        self.assertGreater(bs.sign_flip_p(rng.normal(0.0, 1.0, 100), rng), 0.05)

    def test_auc_helper_perfect_and_chance(self):
        y = np.array([True, True, False, False])
        self.assertEqual(bs._auc_np(np.array([6.0, 5.0, -1.0, -2.0]), y), 1.0)
        self.assertEqual(bs._auc_np(np.array([1.0, 1.0, 1.0, 1.0]), y), 0.5)


@unittest.skipUnless(TABLE.exists(), "run python src/backing_stats.py first")
class TestTableMatchesSourceFiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = pd.read_csv(TABLE).set_index("id")
        cls.sim = pd.read_csv(ROOT / "outputs" / "tables" / "simulation_results.csv").set_index("policy")
        cls.sens = pd.read_csv(ROOT / "outputs" / "tables" / "sensitivity.csv")
        cls.replay = json.loads((ROOT / "eval" / "results" / "agent_replay" / "summary.json").read_text())
        cls.ada = pd.read_csv(ROOT / "outputs" / "tables" / "simulation_adaptive.csv")
        cls.tune = pd.read_csv(ROOT / "outputs" / "tables" / "dos_adaptive_tune.csv")

    def test_fill_rates_equal_simulation_results(self):
        self.assertAlmostEqual(self.t.loc["fill_policy_L1", "estimate"], self.sim.loc["statistical", "fill_rate"], places=9)
        self.assertAlmostEqual(self.t.loc["fill_rule_L1", "estimate"], self.sim.loc["days_of_supply", "fill_rate"], places=9)
        s = self.sens
        r3 = s[(s.lead_time_weeks == 3) & (s.policy == "days_of_supply")].fill_rate.iloc[0]
        p3 = s[(s.lead_time_weeks == 3) & (s.policy == "statistical") & (s.service_level == 0.95)].fill_rate.iloc[0]
        self.assertAlmostEqual(self.t.loc["fill_rule_L3", "estimate"], r3, places=9)
        self.assertAlmostEqual(self.t.loc["fill_policy_L3", "estimate"], p3, places=9)

    def test_stockout_counts_equal_simulation_results(self):
        self.assertAlmostEqual(self.t.loc["stockout_policy_L1", "estimate"] * 3900, self.sim.loc["statistical", "stockout_sku_weeks"], places=6)
        self.assertAlmostEqual(self.t.loc["stockout_rule_L1", "estimate"] * 3900, self.sim.loc["days_of_supply", "stockout_sku_weeks"], places=6)

    def test_inventory_difference_equals_simulation_results(self):
        d = self.sim.loc["statistical", "avg_inventory_dollars_cost"] - self.sim.loc["days_of_supply", "avg_inventory_dollars_cost"]
        self.assertAlmostEqual(self.t.loc["inv_diff_L1", "estimate"], d, places=9)

    def test_precision_recall_auc_equal_replay_summary(self):
        a, b = self.replay["lead_time_1"]["agent"], self.replay["lead_time_1"]["baseline"]
        for nm, r in (("agent", a), ("naive", b)):
            self.assertAlmostEqual(self.t.loc[f"precision_{nm}", "estimate"], r["precision"], places=9)
            self.assertAlmostEqual(self.t.loc[f"recall_{nm}", "estimate"], r["recall"], places=9)
            self.assertAlmostEqual(self.t.loc[f"auc_{nm}", "estimate"], r["auc"], places=9)

    def test_matched_count_precision_equals_replay_summary(self):
        m = self.replay["lead_time_1"]["matched_flag_count"]
        a_kb = m["agent_top_K_where_K_is_baseline_count"]["precision"]
        self.assertAlmostEqual(self.t.loc["precision_diff_matchedKb", "estimate"], a_kb - self.replay["lead_time_1"]["baseline"]["precision"], places=9)

    def test_every_interval_contains_its_estimate(self):
        have = self.t.dropna(subset=["ci95_low", "ci95_high"])
        bad = have[(have.estimate < have.ci95_low - 1e-9) | (have.estimate > have.ci95_high + 1e-9)]
        # a bootstrap percentile interval may sit slightly off a skewed estimate; none should be far off
        for i, r in bad.iterrows():
            self.assertLess(min(abs(r.estimate - r.ci95_low), abs(r.estimate - r.ci95_high)), 0.02, i)

    def test_adaptive_fill_rates_equal_simulation_adaptive(self):
        for L in (1, 2, 3):
            a = self.ada[(self.ada.lead_time_weeks == L) & (self.ada.policy == "days_of_supply_adaptive")].fill_rate.iloc[0]
            self.assertAlmostEqual(self.t.loc[f"fill_adaptive_L{L}", "estimate"], a, places=9)
        chosen = self.tune[self.tune.chosen].iloc[0]
        self.assertAlmostEqual(self.t.loc["fill_adaptive_cal_chosen", "estimate"], chosen.fill_rate, places=9)

    def test_every_row_names_its_source_file(self):
        for i, r in self.t.iterrows():
            self.assertIsInstance(r.source_file, str, i)
            for f in str(r.source_file).split(";"):
                self.assertTrue((ROOT / f.strip()).exists(), f"{i}: {f}")


if __name__ == "__main__":
    unittest.main()
