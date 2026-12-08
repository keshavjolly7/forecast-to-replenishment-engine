"""
Checks on the Power BI star schema (run: python tests/test_powerbi_export.py).
 1. Keys are unique in every dimension and every fact key resolves to a dimension row.
 2. KPIs recomputed from the exported CSVs equal the project's own result tables
    (simulation_results.csv, model_metrics.csv, sensitivity.csv, replenishment_plan.csv).
This does NOT test the DAX itself (that needs Power BI Desktop); powerbi/expected_values.csv is
what you compare your report against.
"""
import sys
from pathlib import Path
import unittest
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "powerbi" / "data"
T = ROOT / "outputs" / "tables"
rd = lambda n: pd.read_csv(D / f"{n}.csv")
if not (D / "fact_sim_weekly.csv").exists():
    _msg = ("Power BI tables not built yet. Put the M5 files in data/raw/ (see data/README.md), "
            "then run: python src/run_all.py")
    if __name__ == "__main__":
        sys.exit(_msg)
    import pytest  # noqa: E402
    pytest.skip(_msg, allow_module_level=True)


class StarSchema(unittest.TestCase):
    def test_dimension_keys_unique(self):
        for name, key in [("dim_sku", "sku"), ("dim_abc", "abc_class"), ("dim_calendar", "wm_yr_wk"),
                          ("dim_policy", "policy"), ("dim_method", "method")]:
            self.assertTrue(rd(name)[key].is_unique, f"{name}.{key} not unique")

    def test_foreign_keys_resolve(self):
        sku, cal = set(rd("dim_sku").sku), set(rd("dim_calendar").wm_yr_wk)
        pol, met = set(rd("dim_policy").policy), set(rd("dim_method").method)
        for name in ["fact_forecast", "fact_sim_weekly", "fact_replenishment_plan"]:
            f = rd(name)
            self.assertTrue(set(f.sku) <= sku, name)
            self.assertTrue(set(f.wm_yr_wk) <= cal, name)
            self.assertFalse(f.isna().any().any() and name != "fact_replenishment_plan", name)
        self.assertTrue(set(rd("fact_sim_weekly").policy) <= pol)
        self.assertTrue(set(rd("fact_sensitivity").policy) <= pol)
        self.assertTrue(set(rd("fact_forecast").method) <= met)
        self.assertTrue(set(rd("dim_sku").abc_class) <= set(rd("dim_abc").abc_class))

    def test_grain_has_no_duplicates(self):
        self.assertTrue(rd("fact_forecast").duplicated(["sku", "wm_yr_wk", "method"]).sum() == 0)
        self.assertTrue(rd("fact_sim_weekly").duplicated(["sku", "wm_yr_wk", "policy"]).sum() == 0)
        self.assertTrue(rd("fact_replenishment_plan").sku.is_unique)

    def test_simulation_kpis_tie_to_result_table(self):
        res = pd.read_csv(T / "simulation_results.csv").set_index("policy")
        f = rd("fact_sim_weekly")
        for pol, g in f.groupby("policy"):
            self.assertAlmostEqual(g.sales.sum() / g.demand.sum(), res.loc[pol, "fill_rate"], places=5)
            self.assertAlmostEqual(g.inventory_dollars_cost.mean(), res.loc[pol, "avg_inventory_dollars_cost"], places=4)
            self.assertEqual(g.stockout.sum(), res.loc[pol, "stockout_sku_weeks"])
            self.assertEqual(g.overstock.sum(), res.loc[pol, "overstock_sku_weeks"])

    def test_wape_ties_to_model_metrics(self):
        mm = pd.read_csv(T / "model_metrics.csv").set_index("method")
        bm = pd.read_csv(T / "baseline_metrics.csv").set_index("method")
        f = rd("fact_forecast")
        for m, g in f.groupby("method"):
            ref = mm.loc[m, "WAPE"] if m in mm.index else bm.loc[m, "WAPE"]
            self.assertAlmostEqual(g.abs_error.sum() / g.actual.sum(), ref, places=5, msg=m)

    def test_sensitivity_default_row_matches_simulation(self):
        res = pd.read_csv(T / "simulation_results.csv").set_index("policy")
        s = rd("fact_sensitivity")
        row = s[(s.policy == "statistical") & (s.lead_time_weeks == 1) & (s.service_level_pct == 95)].iloc[0]
        self.assertAlmostEqual(row.fill_rate, res.loc["statistical", "fill_rate"], places=5)
        self.assertAlmostEqual(row.avg_inventory_dollars_cost_per_sku, res.loc["statistical", "avg_inventory_dollars_cost"], places=4)
        self.assertEqual(len(s), 12)

    def test_plan_counts_tie(self):
        p, raw = rd("fact_replenishment_plan"), pd.read_csv(T / "replenishment_plan.csv")
        self.assertEqual(int(p.auto_approve.sum()), int((raw.review_status == "auto_approve_candidate").sum()))
        self.assertEqual(int(p.stockout_risk.sum()), int(raw.stockout_risk.sum()))
        self.assertTrue(((p.gap_to_reorder_point > 0) == (p.stockout_risk == 1)).all())


if __name__ == "__main__":
    r = unittest.main(exit=False, verbosity=1).result
    print(f"Power BI export tests: {r.testsRun - len(r.failures) - len(r.errors)} passed, "
          f"{len(r.failures)} failed, {len(r.errors)} errors")
    sys.exit(0 if r.wasSuccessful() else 1)
