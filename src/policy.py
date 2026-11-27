"""
policy.py - turn a demand forecast into safety stock, reorder point, and order-up-to.

Formulas (periodic review, lost-sales later in the simulation):

    protection period  P = lead time L + review period R     (in weeks)
    safety stock       SS = z * sigma_e * sqrt(P)
    reorder point      ROP = forecast_weekly * L + SS
    order-up-to level  S  = forecast_weekly * P + SS
    order quantity     Q  = max(0, S - inventory_position)
    inventory_position    = on_hand + on_order

sigma_e is the standard deviation of past *forecast errors* (units per week) for
that SKU, measured on the calibration window. z comes from the service-level
target: z = inverse of the standard normal at 95% is about 1.65.

Why error std, not demand std? Safety stock is there to cover the times the
forecast is wrong over the weeks we are waiting for the next order, not to
cover demand as if we had no forecast.

Spreadsheet (days-of-supply) policy, the comparison:
    S_dos = DOS_COVER_WEEKS * (4-week moving average)
No statistical safety stock. This is the Excel rule of thumb.

Assumptions (L, R, service level, cost, cover) live in config.py and
docs/assumptions.md. Nothing is hidden in this file.

This module is functions only; the simulation in simulate.py calls them.
"""
from statistics import NormalDist
import math
import config as cfg


def z_from_service_level(service_level: float) -> float:
    """Inverse standard-normal CDF. Example: 0.95 -> about 1.64485."""
    if not 0.5 <= service_level < 1:
        raise ValueError(f"service_level should be in [0.5, 1), got {service_level}")
    return NormalDist().inv_cdf(service_level)


def safety_stock(sigma_week: float, z: float, lead_time: float, review: float,
                 sigma_floor: float = 0.25) -> float:
    """SS = z * sigma * sqrt(L + R). Floor keeps SS from going to 0 on flat SKUs."""
    p = lead_time + review
    sig = max(float(sigma_week) if sigma_week == sigma_week else 0.0, sigma_floor)
    return z * sig * math.sqrt(p)


def order_up_to(forecast_weekly: float, ss: float, lead_time: float, review: float) -> float:
    """S = expected demand over L+R plus safety stock. Forecast is one week ahead;
    we scale it by L+R (assumption: next weeks look like this week)."""
    fc = max(float(forecast_weekly), 0.0)
    return fc * (lead_time + review) + ss


def reorder_point(forecast_weekly: float, ss: float, lead_time: float) -> float:
    return max(float(forecast_weekly), 0.0) * lead_time + ss


def order_qty(order_up_to_level: float, on_hand: float, on_order: float) -> float:
    return max(0.0, order_up_to_level - (on_hand + on_order))


def dos_order_up_to(ma_4: float, cover_weeks: float = None) -> float:
    cover = cfg.DOS_COVER_WEEKS if cover_weeks is None else cover_weeks
    return max(float(ma_4), 0.0) * cover


def default_z() -> float:
    return z_from_service_level(cfg.SERVICE_LEVEL)
