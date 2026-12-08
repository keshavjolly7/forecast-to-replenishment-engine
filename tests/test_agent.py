"""
Tests for the weekly planner agent (src/agent/). No API key and no network needed.

  python tests/test_agent.py        (or: python -m pytest tests/test_agent.py)

What they pin down:
  * NO LEAKAGE: the plan for week W does not change when actual sales of week W and later change,
    does change when an earlier week changes, carries no outcome columns, and its 4-week average
    uses only earlier weeks;
  * the rebuilt plan equals the simulator's own week-W row and the project's last-week plan file;
  * the PO draft covers the full stockout-risk set, via the flag name;
  * the agent's output is always 'pending approval', never sent, works with no key and no network;
  * the LLM brief path: grounded reply accepted, bad number or missing status gets ONE rewrite,
    a second failure or an API error falls back to the template;
  * the replay's measurement helpers (outcome window, counts, AUC, PO cross-check).
"""
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import config as cfg  # noqa: E402
import simulate as sim  # noqa: E402
from agent import plan_week as pw  # noqa: E402
from agent import replay as rp  # noqa: E402
from agent import weekly_run as wr  # noqa: E402
from copilot import llm  # noqa: E402

_need = [cfg.PROCESSED / "holdout_forecasts.parquet", cfg.PROCESSED / "weekly_sales.parquet",
         cfg.OUT_TABLES / "replenishment_plan.csv", cfg.OUT_TABLES / "forecast_error_sigma.csv"]
if not all(p.exists() for p in _need):
    _msg = ("Result tables not built yet. Put the M5 files in data/raw/ (see data/README.md), "
            "then run: python src/run_all.py")
    if __name__ == "__main__":
        sys.exit(_msg)
    import pytest  # noqa: E402
    pytest.skip(_msg, allow_module_level=True)

INP = pw.load_inputs()
WEEKS = pw.holdout_weeks(INP)
FULL1 = rp.full_sim(INP, 1)
PLANS: dict = {}


def plan(wk):
    if wk not in PLANS:
        PLANS[wk] = pw.build_week_plan(wk, INP)
    return PLANS[wk]


def no_llm_env():
    return {k: v for k, v in os.environ.items() if not k.startswith("COPILOT_")}


class TestNoLeakage(unittest.TestCase):
    def test_plan_has_no_outcome_columns(self):
        self.assertFalse(pw.OUTCOME_COLUMNS & set(plan(WEEKS[10]).columns))

    def test_plan_unchanged_when_this_and_later_weeks_sales_change(self):
        rng = np.random.default_rng(0)
        for wk in (WEEKS[0], WEEKS[1], WEEKS[13], WEEKS[-1]):
            hold2 = INP["hold"].copy()
            m = hold2.wm_yr_wk >= wk
            hold2.loc[m, "actual"] = rng.integers(0, 500, int(m.sum()))
            p2 = pw.build_week_plan(wk, {**INP, "hold": hold2})
            pd.testing.assert_frame_equal(plan(wk), p2, check_exact=True, obj=f"plan week {wk}")

    def test_plan_does_change_when_an_earlier_week_changes(self):
        wk = WEEKS[13]
        hold2 = INP["hold"].copy()
        hold2.loc[hold2.wm_yr_wk == WEEKS[12], "actual"] = 10_000   # a huge sale last week empties shelves
        p2 = pw.build_week_plan(wk, {**INP, "hold": hold2})
        self.assertGreater(p2.stockout_risk.sum(), plan(wk).stockout_risk.sum())  # the check has power

    def test_four_week_average_uses_only_earlier_weeks(self):
        piv = INP["weekly"].pivot(index="sku", columns="wm_yr_wk", values="units").sort_index(axis=1)
        cols = list(piv.columns)
        for wk in (WEEKS[0], WEEKS[12], WEEKS[-1]):     # includes weeks after the year boundary
            i = cols.index(wk)
            exp = piv[cols[i - 4:i]].mean(axis=1)
            got = plan(wk).set_index("sku").ma_4
            np.testing.assert_allclose(got.sort_index().to_numpy(), exp.sort_index().to_numpy(), atol=1e-9)

    def test_first_week_starts_from_opening_stock_with_nothing_on_order(self):
        p = plan(WEEKS[0])
        self.assertTrue((p.on_order_before == 0).all())
        np.testing.assert_allclose(p.on_hand_start, p.order_up_to)
        self.assertEqual(int(p.stockout_risk.sum()), 0)


class TestPlanEqualsSimulator(unittest.TestCase):
    def test_rebuilt_plan_matches_full_simulator_week_row(self):
        for wk in (WEEKS[1], WEEKS[7], WEEKS[19], WEEKS[-1]):
            f = FULL1[FULL1.wm_yr_wk == wk].set_index("sku")
            p = plan(wk).set_index("sku").loc[f.index]
            np.testing.assert_allclose(p.on_hand_start, f.on_hand_end + f.sales, atol=1e-8)
            np.testing.assert_allclose(p.on_order_before, f.on_order_after - f.order_qty, atol=1e-8)
            np.testing.assert_allclose(p.order_qty, f.order_qty, atol=1e-8)

    def test_last_week_equals_the_projects_replenishment_plan_file(self):
        rpf = pd.read_csv(cfg.OUT_TABLES / "replenishment_plan.csv").set_index("sku")
        p = plan(WEEKS[-1]).set_index("sku").loc[rpf.index]
        self.assertEqual(set(p[p.stockout_risk].index), set(rpf[rpf.stockout_risk].index))
        np.testing.assert_allclose(p.order_qty, rpf.order_qty, atol=1e-8)
        np.testing.assert_allclose(p.on_hand_start, rpf.on_hand_start, atol=1e-8)

    def test_longer_lead_time_plan_matches_its_simulator(self):
        full3 = rp.full_sim(INP, 3)
        wk = WEEKS[9]
        f = full3[full3.wm_yr_wk == wk].set_index("sku")
        p = pw.build_week_plan(wk, INP, lead_time=3).set_index("sku").loc[f.index]
        np.testing.assert_allclose(p.order_qty, f.order_qty, atol=1e-8)
        np.testing.assert_allclose(p.on_hand_start, f.on_hand_end + f.sales, atol=1e-8)

    def test_invalid_week_is_rejected(self):
        with self.assertRaises(ValueError):
            pw.build_week_plan(11600, INP)


class TestRunWeek(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="agent_test_"))
        with mock.patch.dict(os.environ, no_llm_env(), clear=True):
            cls.res = wr.run_week(WEEKS[-1], "auto", cls.tmp / "last", INP)

    def test_po_covers_the_full_stockout_set(self):
        po = self.res["po"]
        self.assertEqual((po["lines"], po["total_units"], po["total_cost_dollars"]), (51, 927, 1652.11))
        df = pd.read_csv(self.res["po_files"]["csv"])
        self.assertEqual(set(df.sku), set(plan(WEEKS[-1]).query("stockout_risk").sku))

    def test_status_is_pending_and_nothing_is_sent(self):
        r = self.res
        self.assertEqual((r["status"], r["sent"]), ("pending approval", False))
        saved = json.loads((Path(r["out_dir"]) / "run.json").read_text())
        self.assertEqual((saved["status"], saved["sent"]), ("pending approval", False))
        self.assertIn("pending approval", r["brief"].lower())
        self.assertIn("Nothing has been sent", r["brief"])

    def test_no_key_uses_template_and_it_passes_its_own_checks(self):
        r = self.res
        self.assertTrue(r["brief_mode"].startswith("template"))
        p = wr.brief_problems(r["brief"], r["facts"])
        self.assertEqual({k: v for k, v in p.items() if v}, {})

    def test_template_brief_is_clean_for_every_week(self):
        for wk in WEEKS[::5]:
            p_ = plan(wk)
            po = {"lines": 0, "total_units": 0, "total_cost_dollars": 0.0}
            if p_.stockout_risk.any():
                from copilot.tools import draft_purchase_order
                po = draft_purchase_order("stockout-risk", out_dir=self.tmp / f"po{wk}", label="t", plan=p_)
            facts = wr.build_facts(wk, p_, po, INP)
            problems = wr.brief_problems(wr.template_brief(facts), facts)
            self.assertEqual({k: v for k, v in problems.items() if v}, {}, wk)

    def test_week_with_no_flags_drafts_no_po_and_does_not_fail(self):
        with mock.patch.dict(os.environ, no_llm_env(), clear=True):
            r = wr.run_week(WEEKS[0], "auto", self.tmp / "first", INP)
        self.assertEqual(r["po"]["lines"], 0)
        self.assertIn("No purchase order was drafted", r["brief"])
        self.assertEqual(r["status"], "pending approval")

    def test_works_offline_without_any_network(self):
        def boom(*a, **k):
            raise AssertionError("the agent tried to use the network")
        with mock.patch.dict(os.environ, no_llm_env(), clear=True), \
                mock.patch.object(socket.socket, "connect", boom):
            r = wr.run_week(WEEKS[3], "auto", self.tmp / "offline", INP)
        self.assertEqual(r["status"], "pending approval")

    def test_agent_code_has_no_send_or_approve_function(self):
        src = (ROOT / "src" / "agent" / "weekly_run.py").read_text() + (ROOT / "src" / "agent" / "plan_week.py").read_text()
        for bad in ("smtplib", "def send", "def approve", "sendmail", "requests.post"):
            self.assertNotIn(bad, src)


class FakeLLM:
    """Stands in for llm.complete_messages; replies come from a list."""
    def __init__(self, replies):
        self.replies, self.calls = list(replies), []

    def __call__(self, conf, system, messages, max_tokens=1500):
        self.calls.append(messages)
        r = self.replies.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


class TestBriefChecks(unittest.TestCase):
    """The model writes only the Summary paragraph; code writes every count, label, table and the PO lines."""
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="agent_brief_"))
        with mock.patch.dict(os.environ, no_llm_env(), clear=True):
            r = wr.run_week(WEEKS[-1], "template", cls.tmp, INP)
        cls.facts, cls.full = r["facts"], r["brief"]
        cls.good = wr.template_summary(cls.facts)          # a summary that passes every check
        cls.conf = {"key": "k", "model": "m", "provider": "openai", "base_url": "http://x"}

    def run_brief(self, replies):
        fake = FakeLLM(replies)
        with mock.patch.object(llm, "config_from_env", return_value=(self.conf, "ok")), \
                mock.patch.object(llm, "complete_messages", fake):
            out = wr.make_brief(self.facts, "llm", cache={})
        return out, fake

    def test_clean_reply_is_accepted_on_the_first_try(self):
        out, fake = self.run_brief([self.good])
        self.assertEqual(out["brief_mode"], "llm")
        self.assertTrue(out["stats"]["first_try_clean"])
        self.assertFalse(out["stats"]["rewrite_used"])
        self.assertEqual(len(fake.calls), 1)

    def test_model_sees_only_the_narrative_sheet_not_other_flag_counts(self):
        out, fake = self.run_brief([self.good])
        sent = json.dumps(fake.calls[0])
        for hidden in ("overstock_count", "slow_mover_count", "needs_review_count", "auto_approve"):
            self.assertNotIn(hidden, sent)
        self.assertIn("stockout_risk_count", sent)

    def test_whole_brief_around_the_model_text_is_the_codes_brief(self):
        """Replacing the model's summary with another valid one changes nothing outside the Summary section."""
        other = self.good + " Please review the top items first."
        out, _ = self.run_brief([other])
        def outside(t):
            a = t.index("## Summary"); b = t.index("## Stock check")
            return t[:a] + t[b:]
        self.assertEqual(outside(out["brief"]), outside(self.full))
        self.assertIn("Please review the top items first.", out["brief"])

    def test_invented_number_gets_one_rewrite_then_passes(self):
        bad = self.good.replace("927 units", "937 units")
        out, fake = self.run_brief([bad, self.good])
        self.assertEqual(out["brief_mode"], "llm")
        self.assertFalse(out["stats"]["first_try_clean"])
        self.assertFalse(out["stats"]["first_try_grounded"])
        self.assertTrue(out["stats"]["rewrite_used"])
        self.assertIn("937", json.dumps(fake.calls[1]))     # the rewrite request names the bad number

    def test_claiming_something_was_sent_is_caught(self):
        bad = self.good + " The order was sent to the supplier."
        p = wr.summary_problems(bad, wr.narrative_facts(self.facts))
        self.assertTrue(any("sent" in m for m in p["missing"]))
        out, _ = self.run_brief([bad, self.good])
        self.assertTrue(out["stats"]["rewrite_used"])
        self.assertTrue(out["stats"]["first_try_grounded"])   # numbers were fine; the claim was not

    def test_a_count_not_on_the_narrative_sheet_is_caught(self):
        """The old mislabel: the model wrote counts for other flags. Those counts are not on its sheet, so they fail."""
        bad = self.good + " Overstock affects 17 SKUs (5 slow movers, 68 need review)."
        p = wr.summary_problems(bad, wr.narrative_facts(self.facts))
        self.assertTrue({"17", "5", "68"} & {str(x).split(".")[0] for x in p["ungrounded"]}, p)

    def test_missing_po_totals_is_caught(self):
        p = wr.summary_problems(self.good.replace("$1,652.11", "an amount"), wr.narrative_facts(self.facts))
        self.assertTrue(any("PO total cost" in m for m in p["missing"]))

    def test_blank_reply_is_rewritten(self):
        out, _ = self.run_brief(["_", self.good])
        self.assertEqual(out["brief_mode"], "llm")
        self.assertTrue(out["stats"]["rewrite_used"])

    def test_second_failure_falls_back_to_template(self):
        bad = self.good.replace("927 units", "937 units")
        out, fake = self.run_brief([bad, bad])
        self.assertEqual(out["brief_mode"], "template (fallback)")
        self.assertEqual(out["brief"], wr.template_brief(self.facts))
        self.assertTrue(out["stats"]["fallback"])
        self.assertEqual(len(fake.calls), 2)                # exactly one rewrite, never more

    def test_api_error_falls_back_to_template(self):
        out, _ = self.run_brief([llm.LLMError("TimeoutError: read operation timed out")])
        self.assertEqual(out["brief_mode"], "template (fallback)")
        self.assertIn("timed out", out["stats"]["error"])

    def test_cache_replays_without_calling_the_model(self):
        cache = {}
        fake = FakeLLM([self.good])
        with mock.patch.object(llm, "config_from_env", return_value=(self.conf, "ok")), \
                mock.patch.object(llm, "complete_messages", fake):
            wr.make_brief(self.facts, "llm", cache=cache)
            out = wr.make_brief(self.facts, "llm", cache=cache)
        self.assertEqual(len(fake.calls), 1)
        self.assertEqual(out["stats"]["cache_hits"], 1)

    def test_invented_sku_and_date_are_caught(self):
        p = wr.summary_problems(self.good + "\nAlso check FOODS_9_999 on 2016-01-01.", wr.narrative_facts(self.facts))
        self.assertIn("FOODS_9_999", p["ungrounded"])
        self.assertIn("2016-01-01", p["ungrounded"])


class TestStockCheckLabels(unittest.TestCase):
    """Label test: every count in the brief's Stock check section is the right count under the right label,
    in every holdout week. (Run 8 era bug: 'Overstock 17 (5 slow movers, 68 needs review)'.)"""

    def facts_for(self, wk):
        p_ = plan(wk)
        po = {"lines": 0, "total_units": 0, "total_cost_dollars": 0.0}
        return p_, wr.build_facts(wk, p_, po, INP)

    def test_every_label_matches_the_plan_in_every_week(self):
        for wk in WEEKS:
            p_, facts = self.facts_for(wk)
            lines = wr.stock_check_lines(facts)
            N = len(p_)
            n_risk, n_over = int(p_.stockout_risk.sum()), int(p_.overstock_flag.sum())
            n_rev = int((p_.review_status == "needs_review").sum())
            auto = p_[p_.review_status == "auto_approve_candidate"]
            self.assertTrue(lines[0].startswith(f"- Stockout risk: {n_risk} of {N} SKUs"), (wk, lines[0]))
            self.assertTrue(lines[1].startswith(f"- Overstock: {n_over} of {N} SKUs"), (wk, lines[1]))
            n_both = int((p_.stockout_risk & p_.overstock_flag).sum())
            self.assertTrue(lines[2].startswith(f"- Needs review: {n_rev} SKUs with a stockout-risk flag, an overstock flag, or both ({n_both} carry both)"), (wk, lines[2]))
            self.assertTrue(lines[3].startswith(f"- Auto-approve candidates: {len(auto)} SKUs"), (wk, lines[3]))
            self.assertIn(f"{int((auto.order_qty > 0).sum())} have a positive recommended order", lines[3])
            self.assertIn(f"{int((auto.order_qty <= 0).sum())} have a zero order", lines[3])
            self.assertTrue(lines[4].startswith(f"- Slow movers: {int(p_.slow_mover.sum())} SKUs"), (wk, lines[4]))
            # the definitions the labels rely on
            self.assertEqual(n_rev, n_risk + n_over - n_both, wk)             # union, not sum: some weeks overlap
            self.assertEqual(len(auto) + n_rev, N, wk)

    def test_last_week_counts_are_the_audited_ones(self):
        p_, facts = self.facts_for(WEEKS[-1])
        text = "\n".join(wr.stock_check_lines(facts))
        self.assertIn("Overstock: 17 of 150", text)
        self.assertIn("Needs review: 68 SKUs with a stockout-risk flag, an overstock flag, or both (0 carry both)", text)
        self.assertIn("Slow movers: 5 SKUs", text)
        self.assertNotIn("Overstock: 17 of 150 SKUs (5", text)

    def test_the_whole_brief_passes_its_own_checks_in_every_week(self):
        for wk in WEEKS:
            p_, facts = self.facts_for(wk)
            b = wr.template_brief(facts)
            pr = wr.brief_problems(b, facts)
            self.assertEqual({k: v for k, v in pr.items() if v}, {}, wk)


class TestCompleteMessages(unittest.TestCase):
    """llm.complete_messages: plain chat call with no tools; key only in the header."""

    def setUp(self):
        outer = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                outer.seen = (self.path, dict(self.headers), payload)
                body = (json.dumps({"content": [{"type": "text", "text": "hello from anthropic"}]})
                        if self.path.endswith("/v1/messages")
                        else json.dumps({"choices": [{"message": {"role": "assistant", "content": "hello from openai"}}]})).encode()
                self.send_response(200); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

        self.srv = HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.srv.server_port}"

    def tearDown(self):
        self.srv.shutdown()

    def test_openai_format_has_no_tools_and_key_in_header_only(self):
        conf = {"key": "sk-test-key", "model": "m", "provider": "openai", "base_url": self.base}
        self.assertEqual(llm.complete_messages(conf, "SYS", [{"role": "user", "content": "hi"}]), "hello from openai")
        path, headers, payload = self.seen
        self.assertNotIn("tools", payload)
        self.assertEqual(payload["messages"][0], {"role": "system", "content": "SYS"})
        self.assertNotIn("sk-test-key", json.dumps(payload))
        self.assertEqual(payload["temperature"], 0)

    def test_anthropic_format(self):
        conf = {"key": "sk-test-key", "model": "m", "provider": "anthropic", "base_url": self.base}
        self.assertEqual(llm.complete_messages(conf, "SYS", [{"role": "user", "content": "hi"}]), "hello from anthropic")
        self.assertEqual(self.seen[2]["system"], "SYS")
        self.assertNotIn("tools", self.seen[2])


class TestReplayHelpers(unittest.TestCase):
    def test_actual_stockout_window(self):
        weeks = [1, 2, 3, 4]
        full = pd.DataFrame({"sku": ["a"] * 4, "wm_yr_wk": weeks, "lost_sales": [0, 0, 5, 0]})
        a1 = rp.actual_stockouts(full, weeks, 1)
        self.assertEqual(a1.loc["a"].tolist(), [False, False, True, False])
        a2 = rp.actual_stockouts(full, weeks, 2)        # window W..W+1; last week's window is cut off
        self.assertEqual(a2.loc["a"].tolist()[:3], [False, True, True])
        self.assertTrue(np.isnan(a2.loc["a", 4]))

    def test_counts_precision_recall(self):
        flag = pd.Series([True, True, True, False, False, False])
        act = pd.Series([True, False, False, True, True, False])
        c = rp._counts(flag, act)
        self.assertEqual((c["tp"], c["fp"], c["fn"], c["tn"]), (1, 2, 2, 1))
        r = rp._ratios(c)
        self.assertAlmostEqual(r["precision"], 1 / 3)
        self.assertAlmostEqual(r["recall"], 1 / 3)

    def test_auc(self):
        act = pd.Series([True, True, False, False])
        self.assertEqual(rp.auc(pd.Series([4, 3, 2, 1.0]), act), 1.0)
        self.assertEqual(rp.auc(pd.Series([1, 2, 3, 4.0]), act), 0.0)
        self.assertEqual(rp.auc(pd.Series([1, 1, 1, 1.0]), act), 0.5)

    def test_po_check_matches_real_draft_and_catches_tampering(self):
        wk = WEEKS[8]
        tmp = Path(tempfile.mkdtemp(prefix="po_check_"))
        with mock.patch.dict(os.environ, no_llm_env(), clear=True):
            res = wr.run_week(wk, "template", tmp, INP)
        self.assertTrue(rp.po_check(res["plan"], res, FULL1, wk)["po_matches_engine"])
        df = pd.read_csv(res["po_files"]["csv"])
        df.loc[0, "qty_units"] += 1
        df.to_csv(res["po_files"]["csv"], index=False)
        self.assertFalse(rp.po_check(res["plan"], res, FULL1, wk)["po_matches_engine"])

    def test_pick_llm_weeks(self):
        self.assertEqual(rp.pick_llm_weeks("none", WEEKS), set())
        self.assertEqual(rp.pick_llm_weeks("all", WEEKS), set(WEEKS))
        k = rp.pick_llm_weeks("5", WEEKS)
        self.assertEqual(len(k), 5)
        self.assertTrue({WEEKS[0], WEEKS[-1]} <= k)
        self.assertEqual(rp.pick_llm_weeks("11543,11616", WEEKS), {11543, 11616})


class TestCLI(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-m", "src.agent.weekly_run", *args], cwd=ROOT, env=no_llm_env(),
                              capture_output=True, text=True, timeout=120)

    def test_cli_runs_without_a_key(self):
        out = Path(tempfile.mkdtemp(prefix="agent_cli_"))
        r = self.run_cli("--week", str(WEEKS[-1]), "--out", str(out))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("PENDING APPROVAL", r.stdout)
        self.assertIn("51 lines, 927 units", r.stdout)
        self.assertTrue((out / "brief.md").exists())

    def test_cli_rejects_a_non_holdout_week(self):
        r = self.run_cli("--week", "11600")
        self.assertEqual(r.returncode, 2)
        self.assertIn("not a holdout week", r.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=1)
