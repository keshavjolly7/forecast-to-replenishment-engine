"""
backing_stats.py - the evidence behind every headline number: sample size, 95% interval, and a paired test.

Run:  python src/backing_stats.py            (about 2 minutes, no API key needed)
Writes: outputs/tables/backing_stats.csv     one row per number (id, n, estimate, 95% interval, test, p-value, source)
        outputs/tables/example_cases.csv     a few real SKU-weeks from the replay (the story behind the averages)
        outputs/tables/backing_stats_runlog.txt

Methods (all fixed seed, so a re-run gives the same numbers):
  * Rates that are counts out of n (stockout share, precision, recall, pass rates): Wilson 95% interval.
    Wilson treats SKU-weeks as independent. They are not fully (the same SKU appears in 26 weeks), so for
    the replay results the bootstrap interval below is the more honest one and is shown next to it.
  * Fill rate, inventory dollars, forecast error, precision/recall/AUC differences: percentile bootstrap
    (BOOT resamples of the 150 SKUs, each SKU keeping all its weeks; both methods are scored on the same
    resampled SKUs, so differences are paired).
  * Paired significance: sign-flip permutation test over SKUs (swap the two methods' results for a random half
    of the SKUs, recompute, count how often the difference is as large), exact McNemar test for
    "caught / not caught" on the same SKU-weeks, and the bootstrap p (twice the smaller tail).
  * "Not significant" is reported as such: p >= 0.05 or an interval that includes 0.
Only the Python standard library, numpy and pandas are used (no scipy).
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as cfg  # noqa: E402
import simulate as sim  # noqa: E402
from agent import plan_week as pw  # noqa: E402
from agent import replay as rp  # noqa: E402

BOOT = 5000
PERM = 20000
SEED = 20261208
OUT_T = cfg.OUT_TABLES
EVAL = cfg.ROOT / "eval" / "results"
ROWS: list[dict] = []


# ----------------------------------------------------------------------------- helpers
def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact binomial test on the discordant pairs b (A only) and c (B only)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def pct(a, lo=2.5, hi=97.5):
    return float(np.percentile(a, lo)), float(np.percentile(a, hi))


def boot_p(d: np.ndarray) -> float:
    d = d[~np.isnan(d)]
    return float(min(1.0, 2 * min((d <= 0).mean(), (d >= 0).mean())))


def add(id_, comparison, metric, n, est, lo, hi, test="", p=None, method="", source="", note="", unit=""):
    ROWS.append({"id": id_, "comparison": comparison, "metric": metric, "n": n, "unit": unit, "estimate": est,
                 "ci95_low": lo, "ci95_high": hi, "test": test, "p_value": p, "method": method,
                 "source_file": source, "note": note})


def sign_flip_p(d: np.ndarray, rng, scale=None) -> float:
    """Sign-flip permutation test for the sum of paired per-SKU differences d (two-sided)."""
    obs = abs(d.sum())
    signs = rng.choice([-1.0, 1.0], size=(PERM, len(d)))
    perm = np.abs(signs @ d)
    return float((np.sum(perm >= obs - 1e-12) + 1) / (PERM + 1))


# ----------------------------------------------------------------------------- A. policy vs spreadsheet rule
def per_sku(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("sku")
    return pd.DataFrame({"demand": g.demand.sum(), "lost": g.lost_sales.sum(), "inv": g.inventory_dollars_cost.mean(),
                         "so": g.stockout.sum(), "ov": g.overstock.sum(), "weeks": g.size()})


def policy_vs_rule(inp, rng, L: int):
    hold, prices, sig = inp["hold"], inp["prices"], inp["sigma_map"]
    dos = sim.simulate_policy(hold, prices, sig, "days_of_supply", L, np.nan, cover_weeks=cfg.DOS_COVER_WEEKS)
    stat = sim.simulate_policy(hold, prices, sig, "statistical", L, cfg.SERVICE_LEVEL)
    A, B = per_sku(stat), per_sku(dos).reindex(per_sku(stat).index)     # A = statistical policy, B = spreadsheet rule
    skus = len(A)
    tag = f"L{L}"
    src = "outputs/tables/simulation_results.csv" if L == 1 else "outputs/tables/sensitivity.csv"
    D = A.demand.values
    la, lb = A.lost.values, B.lost.values
    ia, ib = A.inv.values, B.inv.values
    sa, sb = A.so.values, B.so.values
    oa, ob = A.ov.values, B.ov.values
    nw = int(A.weeks.iloc[0])
    idx = rng.integers(0, skus, size=(BOOT, skus))

    def fill(l, d, ix):
        return 1 - l[ix].sum(1) / d[ix].sum(1)
    fa, fb = 1 - la.sum() / D.sum(), 1 - lb.sum() / D.sum()
    bfa, bfb = fill(la, D, idx), fill(lb, D, idx)
    add(f"fill_policy_{tag}", f"statistical policy, lead time {L} wk", "fill rate", skus, fa, *pct(bfa), method="bootstrap over SKUs", unit="share of demand", source=src)
    add(f"fill_rule_{tag}", f"spreadsheet rule (3 wk cover), lead time {L} wk", "fill rate", skus, fb, *pct(bfb), method="bootstrap over SKUs", unit="share of demand", source=src)
    d = bfa - bfb
    p = sign_flip_p(lb - la, rng)       # lost units saved per SKU; fill diff = sum / total demand
    add(f"fill_diff_{tag}", f"policy minus spreadsheet rule, lead time {L} wk", "fill rate difference", skus, fa - fb, *pct(d),
        test="paired sign-flip permutation over SKUs", p=p, method="paired bootstrap over SKUs", unit="share of demand", source=src,
        note=f"n = {skus} SKUs x {nw} weeks; the same SKUs and weeks under both methods")
    # inventory dollars per SKU (avg over weeks), paired by SKU
    bia, bib = ia[idx].mean(1), ib[idx].mean(1)
    di = ia - ib
    add(f"inv_diff_{tag}", f"policy minus spreadsheet rule, lead time {L} wk", "avg inventory $ per SKU (at cost)", skus, ia.mean() - ib.mean(),
        *pct(bia - bib), test="paired sign-flip permutation over SKUs", p=sign_flip_p(di, rng), method="paired bootstrap over SKUs",
        unit="dollars", source=src, note=f"policy ${ia.mean():.2f} vs rule ${ib.mean():.2f} per SKU")
    # stockout SKU-weeks (a count out of 3,900): Wilson + paired McNemar on the same SKU-weeks
    n_sw = int(A.weeks.sum())
    for nm, k in (("policy", int(sa.sum())), ("rule", int(sb.sum()))):
        lo, hi = wilson(k, n_sw)
        bs = ((sa if nm == "policy" else sb)[idx].sum(1)) / (A.weeks.values[idx].sum(1))
        add(f"stockout_{nm}_{tag}", f"{nm}, lead time {L} wk", "stockout SKU-week share", n_sw, k / n_sw, lo, hi,
            method=f"Wilson (SKU-weeks treated as independent); bootstrap over SKUs: {pct(bs)[0]:.4f}-{pct(bs)[1]:.4f}", unit="share of SKU-weeks", source=src)
    ma = dos.set_index(["sku", "wm_yr_wk"]).stockout.reindex(stat.set_index(["sku", "wm_yr_wk"]).index).values
    st = stat.set_index(["sku", "wm_yr_wk"]).stockout.values
    b_only, c_only = int((st & ~ma).sum()), int((~st & ma).sum())   # policy-only stockouts, rule-only stockouts
    bso = (sa[idx].sum(1) - sb[idx].sum(1)) / A.weeks.values[idx].sum(1)
    add(f"stockout_diff_{tag}", f"policy minus spreadsheet rule, lead time {L} wk", "stockout SKU-week share difference", n_sw,
        (sa.sum() - sb.sum()) / n_sw, *pct(bso), test="exact McNemar on the same SKU-weeks", p=mcnemar_exact(b_only, c_only),
        method="paired bootstrap over SKUs", unit="share of SKU-weeks", source=src,
        note=f"stockout under policy only: {b_only}; under rule only: {c_only}")
    # overstock (the cost side)
    bov = (oa[idx].sum(1) - ob[idx].sum(1)) / A.weeks.values[idx].sum(1)
    add(f"overstock_diff_{tag}", f"policy minus spreadsheet rule, lead time {L} wk", "overstock SKU-week share difference", n_sw,
        (oa.sum() - ob.sum()) / n_sw, *pct(bov), method="paired bootstrap over SKUs", unit="share of SKU-weeks", source=src,
        note=f"policy {int(oa.sum())} vs rule {int(ob.sum())} overstock SKU-weeks (the policy holds MORE overstock)")
    return dos, stat


def _adaptive_buffer(inp) -> float:
    """Re-tune on calibration so backing_stats does not depend on a stale config value."""
    cal = sim.calibration_forecasts()
    chosen, _ = sim.tune_adaptive_buffer(cal, inp["prices"], inp["sigma_map"])
    return chosen


def policy_vs_adaptive(inp, rng, L: int, buffer_weeks: float):
    """Statistical policy vs the fair adaptive spreadsheet rule at lead time L."""
    hold, prices, sig = inp["hold"], inp["prices"], inp["sigma_map"]
    ada = sim.simulate_policy(hold, prices, sig, "days_of_supply_adaptive", L, np.nan,
                              buffer_weeks=buffer_weeks)
    stat = sim.simulate_policy(hold, prices, sig, "statistical", L, cfg.SERVICE_LEVEL)
    A, B = per_sku(stat), per_sku(ada).reindex(per_sku(stat).index)
    skus = len(A)
    tag = f"L{L}"
    src = "outputs/tables/simulation_adaptive.csv"
    cover = L + cfg.REVIEW_PERIOD_WEEKS + buffer_weeks
    D = A.demand.values
    la, lb = A.lost.values, B.lost.values
    ia, ib = A.inv.values, B.inv.values
    sa, sb = A.so.values, B.so.values
    oa, ob = A.ov.values, B.ov.values
    nw = int(A.weeks.iloc[0])
    idx = rng.integers(0, skus, size=(BOOT, skus))

    def fill(l, d, ix):
        return 1 - l[ix].sum(1) / d[ix].sum(1)
    fa, fb = 1 - la.sum() / D.sum(), 1 - lb.sum() / D.sum()
    bfa, bfb = fill(la, D, idx), fill(lb, D, idx)
    add(f"fill_adaptive_{tag}", f"adaptive spreadsheet (cover {cover:g} wk), lead time {L} wk",
        "fill rate", skus, fb, *pct(bfb), method="bootstrap over SKUs", unit="share of demand", source=src)
    d = bfa - bfb
    p = sign_flip_p(lb - la, rng)
    add(f"fill_diff_adaptive_{tag}", f"policy minus adaptive spreadsheet, lead time {L} wk",
        "fill rate difference", skus, fa - fb, *pct(d),
        test="paired sign-flip permutation over SKUs", p=p, method="paired bootstrap over SKUs",
        unit="share of demand", source=src,
        note=f"n = {skus} SKUs x {nw} weeks; buffer {buffer_weeks:g} wk chosen on calibration")
    bia, bib = ia[idx].mean(1), ib[idx].mean(1)
    di = ia - ib
    add(f"inv_diff_adaptive_{tag}", f"policy minus adaptive spreadsheet, lead time {L} wk",
        "avg inventory $ per SKU (at cost)", skus, ia.mean() - ib.mean(),
        *pct(bia - bib), test="paired sign-flip permutation over SKUs", p=sign_flip_p(di, rng),
        method="paired bootstrap over SKUs", unit="dollars", source=src,
        note=f"policy ${ia.mean():.2f} vs adaptive ${ib.mean():.2f} per SKU")
    n_sw = int(A.weeks.sum())
    lo, hi = wilson(int(sb.sum()), n_sw)
    bs = (sb[idx].sum(1)) / (A.weeks.values[idx].sum(1))
    add(f"stockout_adaptive_{tag}", f"adaptive spreadsheet, lead time {L} wk",
        "stockout SKU-week share", n_sw, sb.sum() / n_sw, lo, hi,
        method=f"Wilson (SKU-weeks treated as independent); bootstrap over SKUs: {pct(bs)[0]:.4f}-{pct(bs)[1]:.4f}",
        unit="share of SKU-weeks", source=src)
    bso = (sa[idx].sum(1) - sb[idx].sum(1)) / A.weeks.values[idx].sum(1)
    add(f"stockout_diff_adaptive_{tag}", f"policy minus adaptive spreadsheet, lead time {L} wk",
        "stockout SKU-week share difference", n_sw, (sa.sum() - sb.sum()) / n_sw, *pct(bso),
        method="paired bootstrap over SKUs", unit="share of SKU-weeks", source=src,
        note=f"policy {int(sa.sum())} vs adaptive {int(sb.sum())} stockout SKU-weeks")
    bov = (oa[idx].sum(1) - ob[idx].sum(1)) / A.weeks.values[idx].sum(1)
    add(f"overstock_diff_adaptive_{tag}", f"policy minus adaptive spreadsheet, lead time {L} wk",
        "overstock SKU-week share difference", n_sw, (oa.sum() - ob.sum()) / n_sw, *pct(bov),
        method="paired bootstrap over SKUs", unit="share of SKU-weeks", source=src,
        note=f"policy {int(oa.sum())} vs adaptive {int(ob.sum())} overstock SKU-weeks")
    return ada, stat


def calibration_tune_stats(inp, rng, buffer_weeks: float):
    """Fill rate of each candidate buffer on the calibration window."""
    cal = sim.calibration_forecasts()
    for buf in cfg.DOS_ADAPTIVE_BUFFER_CANDIDATES:
        ada = sim.simulate_policy(cal, inp["prices"], inp["sigma_map"], "days_of_supply_adaptive",
                                  cfg.LEAD_TIME_WEEKS, np.nan, buffer_weeks=buf)
        g = ada.groupby("sku")
        lost, demand = g.lost_sales.sum().values, g.demand.sum().values
        skus = len(lost)
        idx = rng.integers(0, skus, size=(BOOT, skus))
        fill = 1 - lost.sum() / demand.sum()
        bfill = 1 - lost[idx].sum(1) / demand[idx].sum(1)
        tag = "chosen" if buf == buffer_weeks else f"buf{buf:g}"
        add(f"fill_adaptive_cal_{tag}",
            f"adaptive spreadsheet, buffer {buf:g} wk, calibration window",
            "fill rate", skus, fill, *pct(bfill), method="bootstrap over SKUs", unit="share of demand",
            source="outputs/tables/dos_adaptive_tune.csv",
            note=f"n = {skus} SKUs x {cfg.CALIBRATION_WEEKS} calibration weeks; holdout not used"
                 + ("; chosen by the selection rule" if buf == buffer_weeks else ""))


# ----------------------------------------------------------------------------- B. forecast error
def forecast_error(inp, rng):
    h = inp["hold"]
    g = h.assign(e_h=(h.hybrid - h.actual).abs(), e_m=(h.ma_4 - h.actual).abs()).groupby("sku")
    eh, em, ac = g.e_h.sum().values, g.e_m.sum().values, g.actual.sum().values
    skus = len(eh)
    idx = rng.integers(0, skus, size=(BOOT, skus))
    wa, wb = eh.sum() / ac.sum(), em.sum() / ac.sum()
    bh, bm = eh[idx].sum(1) / ac[idx].sum(1), em[idx].sum(1) / ac[idx].sum(1)
    add("wape_hybrid", "operational hybrid forecast", "WAPE", skus, wa, *pct(bh), method="bootstrap over SKUs", unit="share", source="outputs/tables/model_metrics.csv")
    add("wape_ma4", "4-week moving average", "WAPE", skus, wb, *pct(bm), method="bootstrap over SKUs", unit="share", source="outputs/tables/model_metrics.csv")
    add("wape_diff", "hybrid minus 4-week moving average", "WAPE difference", skus, wa - wb, *pct(bh - bm),
        test="paired sign-flip permutation over SKUs", p=sign_flip_p(em - eh, rng), method="paired bootstrap over SKUs", unit="share",
        source="outputs/tables/model_metrics.csv", note=f"n = {skus} SKUs x 26 weeks; negative = hybrid is more accurate")


# ----------------------------------------------------------------------------- C. agent flag vs naive rule
def skuweek_tables(inp):
    weeks = pw.holdout_weeks(inp)
    full1 = rp.full_sim(inp, 1)
    act = rp.actual_stockouts(full1, weeks, 1)
    lost = full1.pivot(index="sku", columns="wm_yr_wk", values="lost_sales")
    rows = []
    for wk in weeks:
        p = pw.build_week_plan(wk, inp).set_index("sku")
        p["actual"] = act[wk].reindex(p.index).astype(bool)
        p["lost_units"] = lost[wk].reindex(p.index)
        p["score_agent"] = p.inventory_position / p.lead_time_demand_need
        p["score_base"] = (p.inventory_position / p.ma_4.where(p.ma_4 > 0)).fillna(np.inf)
        rows.append(p.reset_index())
    return pd.concat(rows, ignore_index=True), weeks


def _auc_np(score_neg: np.ndarray, y: np.ndarray) -> float:
    n1 = int(y.sum()); n0 = len(y) - n1
    if n1 == 0 or n0 == 0:
        return float("nan")
    r = pd.Series(score_neg).rank(method="average").values
    return float((r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def agent_vs_naive(inp, rng):
    df, weeks = skuweek_tables(inp)
    skus = sorted(df.sku.unique())
    W, S = len(weeks), len(skus)
    def mat(col):
        return df.pivot(index="wm_yr_wk", columns="sku", values=col).loc[weeks, skus].values
    fa, fb = mat("stockout_risk").astype(bool), mat("baseline_risk").astype(bool)
    sa, sb = mat("score_agent").astype(float), mat("score_base").astype(float)
    y = mat("actual").astype(bool)
    n_tot = W * S
    src = "eval/results/agent_replay/summary.json"
    def topk(score, k):
        r = np.argsort(np.argsort(score, axis=1, kind="stable"), axis=1, kind="stable")
        return r < k[:, None]
    def metrics(ix):
        yy, a, b, s_a, s_b = y[:, ix], fa[:, ix], fb[:, ix], sa[:, ix], sb[:, ix]
        ka, kb = a.sum(1), b.sum(1)
        a_k, b_k = topk(s_a, kb), topk(s_b, ka)             # agent top-K_b ; baseline top-K_a   (matched flag counts)
        def pr(f):
            tp = (f & yy).sum(); return tp / max(f.sum(), 1), tp / max(yy.sum(), 1)
        out = {}
        out["agent"] = pr(a); out["base"] = pr(b); out["agent_at_Kb"] = pr(a_k); out["base_at_Ka"] = pr(b_k)
        out["auc_agent"] = _auc_np(-s_a.ravel(), yy.ravel()); out["auc_base"] = _auc_np(-s_b.ravel(), yy.ravel())
        return out
    m0 = metrics(np.arange(S))
    boots = [metrics(rng.integers(0, S, size=S)) for _ in range(2000)]
    def col(f):
        return np.array([f(b) for b in boots], dtype=float)
    # per-rate Wilson intervals (counts out of n) + bootstrap
    for nm, f, key in (("agent", fa, "agent"), ("naive", fb, "base")):
        tp, fl, ac = int((f & y).sum()), int(f.sum()), int(y.sum())
        lo, hi = wilson(tp, fl)
        bp = col(lambda b, key=key: b[key][0])
        add(f"precision_{nm}", f"{nm} flag, lead time 1 wk", "precision (flagged SKU-weeks that really stocked out)", fl, tp / fl, lo, hi,
            method=f"Wilson; bootstrap over SKUs {pct(bp)[0]:.3f}-{pct(bp)[1]:.3f}", unit="share of flags", source=src, note=f"{tp} of {fl} flags")
        lo, hi = wilson(tp, ac)
        br = col(lambda b, key=key: b[key][1])
        add(f"recall_{nm}", f"{nm} flag, lead time 1 wk", "recall (real stockouts that were flagged)", ac, tp / ac, lo, hi,
            method=f"Wilson; bootstrap over SKUs {pct(br)[0]:.3f}-{pct(br)[1]:.3f}", unit="share of stockouts", source=src, note=f"{tp} of {ac} stockouts")
    for nm, key in (("agent", "auc_agent"), ("naive", "auc_base")):
        b = col(lambda x, key=key: x[key])
        add(f"auc_{nm}", f"{nm} score, lead time 1 wk", "AUC", n_tot, m0[key], *pct(b), method="bootstrap over SKUs", unit="probability", source=src)
    ac_n = int(y.sum())
    # paired: AUC difference
    d = col(lambda b: b["auc_agent"] - b["auc_base"])
    add("auc_diff", "agent minus naive, lead time 1 wk", "AUC difference", n_tot, m0["auc_agent"] - m0["auc_base"], *pct(d),
        test="paired bootstrap (p = twice the smaller tail)", p=boot_p(d), method="paired bootstrap over SKUs", unit="probability", source=src,
        note="NOT significant if the interval includes 0")
    # paired at matched flag counts: agent's top-K_b vs naive flag (K = naive's count that week)
    for label, ka, kb_, id_ in (("agent top-K vs naive flag, K = naive's flags each week", "agent_at_Kb", "base", "matchedKb"),
                                ("agent flag vs naive top-K, K = agent's flags each week", "agent", "base_at_Ka", "matchedKa")):
        for j, mname in ((0, "precision"), (1, "recall")):
            d = col(lambda b, ka=ka, kb_=kb_, j=j: b[ka][j] - b[kb_][j])
            add(f"{mname}_diff_{id_}", label, f"{mname} difference (agent minus naive)", (ac_n if j else (int(fb.sum()) if id_ == "matchedKb" else int(fa.sum()))), m0[ka][j] - m0[kb_][j], *pct(d),
                test="paired bootstrap (p = twice the smaller tail)", p=boot_p(d), method="paired bootstrap over SKUs", unit="share", source=src)
    # exact McNemar on the real stockouts: caught by one rule's matched flags and not the other's
    Ka, Kb = fa.sum(1), fb.sum(1)
    a_kb, b_ka = topk(sa, Kb), topk(sb, Ka)
    for id_, A_, B_, lab in (("matchedKb", a_kb, fb, "agent top-K (K = naive's count) vs naive flag"),
                             ("matchedKa", fa, b_ka, "agent flag vs naive top-K (K = agent's count)")):
        only_a, only_b = int((A_ & ~B_ & y).sum()), int((B_ & ~A_ & y).sum())
        add(f"mcnemar_{id_}", lab, "real stockouts caught by only one rule", ac_n, only_a - only_b, None, None,
            test="exact McNemar on the same stockout SKU-weeks", p=mcnemar_exact(only_a, only_b), method="exact binomial on discordant pairs",
            unit="stockouts", source=src, note=f"caught by agent only: {only_a}; by naive only: {only_b}")
    return df, weeks


def example_cases(df: pd.DataFrame, inp) -> pd.DataFrame:
    """A few real SKU-weeks from the replay, picked by fixed rules (not cherry-picked by eye)."""
    d = df.copy()
    d["agent_flag"], d["naive_flag"] = d.stockout_risk, d.baseline_risk
    d["naive_threshold_units"] = d.ma_4 * cfg.LEAD_TIME_WEEKS
    cols = ["sku", "wm_yr_wk", "forecast", "ma_4", "inventory_position", "reorder_point", "naive_threshold_units",
            "agent_flag", "naive_flag", "actual", "lost_units"]
    picks = []
    def pick(mask, by, tag, desc):
        s = d[mask].sort_values(by, ascending=False).head(1)
        if len(s):
            r = s[cols].iloc[0].to_dict()
            r.update(case=tag, why_chosen=desc)
            picks.append(r)
    pick(d.agent_flag & ~d.naive_flag & d.actual, "lost_units", "caught by the agent only", "largest lost sales among stockouts the agent flagged and the naive rule did not")
    pick(d.agent_flag & d.naive_flag & d.actual, "lost_units", "caught by both", "largest lost sales among stockouts both rules flagged")
    pick(d.agent_flag & ~d.actual, "ma_4", "false alarm", "highest-volume SKU-week the agent flagged that did not stock out")
    pick(~d.agent_flag & ~d.naive_flag & d.actual, "lost_units", "missed by both", "largest lost sales among stockouts neither rule flagged")
    out = pd.DataFrame(picks)[["case", "why_chosen"] + cols]
    return out


# ----------------------------------------------------------------------------- D. the language-model runs
def _frac(s: str) -> tuple[int, int]:
    a, b = s.split("/")
    return int(a), int(b)


def llm_runs():
    runs = {}
    for r in (7, 9):
        p = EVAL / f"run_{r}" / "summary.json"
        if p.exists():
            runs[r] = json.loads(p.read_text())
    for r, s in runs.items():
        for key, label in (("tool_selection_correct", "right tool called (normal questions)"),
                           ("tool_and_args_correct", "right tool and arguments (normal questions)"),
                           ("grounded_first_answer", "answer passed the number check on the first try"),
                           ("grounded_final_after_one_rewrite", "answer passed the number check after one rewrite"),
                           ("answer_usable", "usable answers (automatic check)"),
                           ("trap_auto_pass", "trap questions passed (automatic check)")):
            if key in s:
                k, n = _frac(s[key]); lo, hi = wilson(k, n)
                add(f"llm_run{r}_{key}", f"live model run {r}", label, n, k / n, lo, hi, method="Wilson (questions written by me; small n)",
                    unit="share of questions", source=f"eval/results/run_{r}/summary.json", note=f"{k} of {n}")
    if 7 in runs and 9 in runs:
        pq = {r: {q["id"]: q for q in runs[r]["per_question"]} for r in (7, 9)}
        ids = sorted(set(pq[7]) & set(pq[9]))
        for field, label in (("first_answer_grounded", "first-try number check"), ("final_grounded", "number check after one rewrite")):
            b = sum(1 for i in ids if pq[9][i][field] and not pq[7][i][field])      # better in run 9
            c = sum(1 for i in ids if pq[7][i][field] and not pq[9][i][field])      # better in run 7
            add(f"llm_run9_vs_run7_{field}", "run 9 vs run 7 (same question ids)", label, len(ids), b - c, None, None,
                test="exact McNemar on the same questions", p=mcnemar_exact(b, c), method="exact binomial on discordant pairs",
                unit="questions (run 9 better minus run 7 better)", source="eval/results/run_9/summary.json; eval/results/run_7/summary.json",
                note=f"only run 9 passed: {b}; only run 7 passed: {c}")
    w = EVAL / "agent_replay" / "weekly_results.csv"
    if w.exists():
        wd = pd.read_csv(w)
        l = wd[wd.brief_requested == "llm"]
        n = len(l)
        if n:
            for col, label in (("brief_first_try_clean", "model-written brief passed all checks on the first try"),
                               ("brief_first_try_grounded", "model-written brief passed the number check on the first try")):
                k = int(l[col].astype(bool).sum()); lo, hi = wilson(k, n)
                add(f"{col}", "weekly brief summary written by the model", label, n, k / n, lo, hi, method="Wilson", unit="share of weeks",
                    source="eval/results/agent_replay/weekly_results.csv", note=f"{k} of {n} weeks")
        k = int(wd.po_matches_engine.astype(bool).sum()); lo, hi = wilson(k, len(wd))
        add("po_match", "PO draft equals the engine's own plan", "weeks where lines, units and total $ match", len(wd), k / len(wd), lo, hi, method="Wilson",
            unit="share of weeks", source="eval/results/agent_replay/weekly_results.csv", note=f"{k} of {len(wd)} weeks")


def main() -> int:
    rng = np.random.default_rng(SEED)
    inp = pw.load_inputs()
    print("A. policy vs spreadsheet rule ...", flush=True)
    policy_vs_rule(inp, rng, 1)
    policy_vs_rule(inp, rng, 3)
    print("B. forecast error ...", flush=True)
    forecast_error(inp, rng)
    print("C. agent flag vs naive rule ...", flush=True)
    df, weeks = agent_vs_naive(inp, rng)
    ex = example_cases(df, inp)
    print("D. language-model runs ...", flush=True)
    llm_runs()
    # Adaptive comparisons run last so the original rows keep the same RNG stream.
    print("E. policy vs adaptive spreadsheet rule ...", flush=True)
    buf = _adaptive_buffer(inp)
    calibration_tune_stats(inp, rng, buf)
    for L in (1, 2, 3):
        policy_vs_adaptive(inp, rng, L, buf)
    out = pd.DataFrame(ROWS)
    out.to_csv(OUT_T / "backing_stats.csv", index=False)
    ex.to_csv(OUT_T / "example_cases.csv", index=False)
    (OUT_T / "backing_stats_runlog.txt").write_text(
        f"seed={SEED} bootstrap_resamples={BOOT} (agent-vs-naive: 2000) permutations={PERM}\n"
        f"command: python src/backing_stats.py\nrows={len(out)}\n")
    with pd.option_context("display.width", 250, "display.max_columns", 20, "display.max_colwidth", 60):
        print(out[["id", "n", "estimate", "ci95_low", "ci95_high", "test", "p_value"]].to_string())
        print(ex.to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main())
