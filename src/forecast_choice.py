"""
forecast_choice.py - which forecast we actually order from.

Raw LightGBM beat the 4-week moving average overall, but on the 26-week
CALIBRATION window (the year-end stretch just before the holdout) it lost badly
on class C (slow / intermittent items) and over-forecast them. A planner who
looked at that evidence *before* the test period would not use LightGBM on C.

Operational rule (locked using calibration only, then scored on the holdout):
    class A or B  -> LightGBM
    class C      -> 4-week moving average

The published comparison always shows LightGBM, the 4-week MA, AND this hybrid,
so a reader can see both the raw model and the rule we would actually use.
"""
HYBRID_RULE = "LightGBM for ABC classes A and B; 4-week moving average for class C. Rule locked on the pre-holdout calibration window."


def apply_hybrid(df, lgbm_col="lgbm", ma_col="ma_4", out_col="hybrid"):
    """Add the operational forecast column. Requires abc_class."""
    out = df.copy()
    out[out_col] = out[lgbm_col].where(out["abc_class"] != "C", out[ma_col])
    return out
