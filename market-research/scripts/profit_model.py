#!/usr/bin/env python3
"""Source-grounded profit-per-period and unit-economics calculator.

Zero-dependency Python 3 helper for the market-research skill. Computes exact
Bear/Base/Bull period P&Ls, cumulative cash flow, break-even thresholds,
steady-state churn ceilings, and founder economic profit while auditing every
numeric input for source attribution.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from typing import Any


SAMPLE_SUBSCRIPTION: dict[str, Any] = {
    "project": "Example Micro-SaaS",
    "model_type": "subscription",
    "currency": "$",
    "period_unit": "month",
    "periods": 12,
    "upfront_build_cost": {"value": 500, "source": "S1", "note": "Domain, LLC/registration, initial infra"},
    "upfront_founder_hours": {"value": 160, "source": "USER", "note": "4 weeks full-time build"},
    "founder_hourly_rate": {"value": 60, "source": "USER", "note": "Opportunity cost per hour"},
    "scenarios": {
        "bear": {
            "price_per_period": {"value": 19, "source": "S2", "note": "Competitor entry tier median"},
            "platform_fee_pct": {"value": 0.05, "source": "S3", "note": "Paddle MoR 5%"},
            "payment_fixed_fee": {"value": 0.50, "source": "S3", "note": "Paddle $0.50/tx"},
            "variable_cogs_per_user": {"value": 3.50, "source": "S4", "note": "LLM + hosting per active paid user"},
            "free_users_per_period": {"value": [30, 40, 50, 60, 70, 80, 90, 100, 110, 120, 130, 140], "source": "ADJACENT:S5"},
            "variable_cogs_per_free_user": {"value": 0.15, "source": "S4", "note": "Free-tier compute/API cap"},
            "traffic_per_period": {"value": [200, 250, 300, 350, 400, 450, 500, 550, 600, 650, 700, 750], "source": "ADJACENT:S5"},
            "signup_rate": {"value": 0.04, "source": "S6", "note": "25th pct visitor-to-trial"},
            "paid_conversion_rate": {"value": 0.04, "source": "S6", "note": "No-card trial-to-paid low end"},
            "churn_rate": {"value": 0.07, "source": "S7", "note": "Low-ARPA (<$25) high churn"},
            "paid_cac": {"value": 0, "source": "USER", "note": "Organic-only launch"},
            "fixed_costs_per_period": {"value": 45, "source": "S4", "note": "VPS + DB + email"},
            "founder_hours_per_period": {"value": 40, "source": "USER", "note": "Support, marketing, fixes"},
        },
        "base": {
            "price_per_period": {"value": 29, "source": "S2", "note": "Target pro tier"},
            "platform_fee_pct": {"value": 0.05, "source": "S3"},
            "payment_fixed_fee": {"value": 0.50, "source": "S3"},
            "variable_cogs_per_user": {"value": 3.50, "source": "S4"},
            "free_users_per_period": {"value": [40, 60, 80, 100, 130, 160, 190, 220, 250, 280, 310, 340], "source": "ADJACENT:S5"},
            "variable_cogs_per_free_user": {"value": 0.15, "source": "S4"},
            "traffic_per_period": {"value": [300, 450, 600, 800, 1000, 1200, 1400, 1600, 1800, 2000, 2200, 2500], "source": "ADJACENT:S5"},
            "signup_rate": {"value": 0.06, "source": "S6", "note": "Median self-serve signup"},
            "paid_conversion_rate": {"value": 0.06, "source": "S6", "note": "Median no-card trial-to-paid"},
            "churn_rate": {"value": 0.05, "source": "S7", "note": "ChartMogul median <$25-$50 tier"},
            "paid_cac": {"value": 0, "source": "USER"},
            "fixed_costs_per_period": {"value": 65, "source": "S4"},
            "founder_hours_per_period": {"value": 45, "source": "USER"},
        },
        "bull": {
            "price_per_period": {"value": 39, "source": "S2", "note": "B2B team positioning"},
            "platform_fee_pct": {"value": 0.05, "source": "S3"},
            "payment_fixed_fee": {"value": 0.50, "source": "S3"},
            "variable_cogs_per_user": {"value": 4.00, "source": "S4"},
            "free_users_per_period": {"value": [60, 100, 150, 210, 280, 360, 450, 550, 650, 750, 850, 950], "source": "ADJACENT:S5"},
            "variable_cogs_per_free_user": {"value": 0.15, "source": "S4"},
            "traffic_per_period": {"value": [500, 900, 1400, 2000, 2600, 3200, 3800, 4400, 5000, 5600, 6200, 7000], "source": "ADJACENT:S5"},
            "signup_rate": {"value": 0.08, "source": "S6", "note": "Top-quartile PLG"},
            "paid_conversion_rate": {"value": 0.10, "source": "S6", "note": "Top-quartile self-serve"},
            "churn_rate": {"value": 0.03, "source": "S7", "note": "Strong B2B retention"},
            "paid_cac": {"value": 25, "source": "S8", "note": "Targeted search/community ads"},
            "fixed_costs_per_period": {"value": 120, "source": "S4"},
            "founder_hours_per_period": {"value": 55, "source": "USER"},
        },
    },
}

SAMPLE_ONETIME: dict[str, Any] = {
    "project": "Example Indie Desktop App / Game",
    "model_type": "onetime",
    "currency": "$",
    "period_unit": "month",
    "periods": 12,
    "upfront_build_cost": {"value": 1200, "source": "S1", "note": "Store fee, signing cert, art/assets"},
    "upfront_founder_hours": {"value": 400, "source": "USER", "note": "Initial build"},
    "founder_hourly_rate": {"value": 60, "source": "USER"},
    "scenarios": {
        "bear": {
            "unit_price": {"value": 15, "source": "S2"},
            "refund_rate": {"value": 0.10, "source": "S3", "note": "Store refund rate"},
            "platform_fee_pct": {"value": 0.30, "source": "S4", "note": "Store cut (e.g. Steam 30%)"},
            "payment_fixed_fee": {"value": 0.0, "source": "S4"},
            "variable_cogs_per_unit": {"value": 0.10, "source": "S5"},
            "units_sold_per_period": {"value": [120, 45, 30, 25, 20, 20, 18, 15, 15, 15, 15, 25], "source": "ADJACENT:S6"},
            "marketing_spend_per_period": {"value": 0, "source": "USER"},
            "fixed_costs_per_period": {"value": 20, "source": "S5"},
            "founder_hours_per_period": {"value": 20, "source": "USER"},
        },
        "base": {
            "unit_price": {"value": 19, "source": "S2"},
            "refund_rate": {"value": 0.08, "source": "S3"},
            "platform_fee_pct": {"value": 0.30, "source": "S4"},
            "payment_fixed_fee": {"value": 0.0, "source": "S4"},
            "variable_cogs_per_unit": {"value": 0.10, "source": "S5"},
            "units_sold_per_period": {"value": [400, 160, 110, 90, 80, 75, 70, 65, 65, 60, 70, 120], "source": "ADJACENT:S6"},
            "marketing_spend_per_period": {"value": 100, "source": "S7"},
            "fixed_costs_per_period": {"value": 30, "source": "S5"},
            "founder_hours_per_period": {"value": 25, "source": "USER"},
        },
        "bull": {
            "unit_price": {"value": 24, "source": "S2"},
            "refund_rate": {"value": 0.06, "source": "S3"},
            "platform_fee_pct": {"value": 0.30, "source": "S4"},
            "payment_fixed_fee": {"value": 0.0, "source": "S4"},
            "variable_cogs_per_unit": {"value": 0.10, "source": "S5"},
            "units_sold_per_period": {"value": [1500, 600, 400, 320, 280, 260, 240, 220, 220, 210, 260, 450], "source": "ADJACENT:S6"},
            "marketing_spend_per_period": {"value": 300, "source": "S7"},
            "fixed_costs_per_period": {"value": 50, "source": "S5"},
            "founder_hours_per_period": {"value": 35, "source": "USER"},
        },
    },
}


def unwrap_param(
    container: dict[str, Any],
    key: str,
    default: Any,
    scope: str,
    audit_log: list[dict[str, str]],
    required: bool = False,
) -> Any:
    """Extract parameter value while recording source audit status."""
    if key not in container:
        if required:
            raise ValueError(f"Missing required parameter '{key}' in {scope}")
        return default

    raw = container[key]
    if isinstance(raw, dict) and "value" in raw:
        val = raw["value"]
        raw_src = raw.get("source")
        if raw_src is None:
            src = ""
        elif isinstance(raw_src, str):
            src = raw_src.strip()
        else:
            raise ValueError(f"Parameter '{key}' source in {scope} must be a string, got {type(raw_src).__name__}")
        raw_note = raw.get("note")
        note = "" if raw_note is None else str(raw_note).strip()
        if not src:
            audit_log.append(
                {"scope": scope, "param": key, "status": "MISSING_SOURCE", "source": "", "note": note}
            )
        elif src.upper().startswith("UNVERIFIED"):
            audit_log.append(
                {"scope": scope, "param": key, "status": "UNVERIFIED", "source": src, "note": note}
            )
        elif src.upper().startswith("ADJACENT"):
            audit_log.append(
                {"scope": scope, "param": key, "status": "ADJACENT", "source": src, "note": note}
            )
        elif src.upper() == "USER":
            audit_log.append(
                {"scope": scope, "param": key, "status": "USER_INPUT", "source": src, "note": note}
            )
        else:
            audit_log.append(
                {"scope": scope, "param": key, "status": "SOURCED", "source": src, "note": note}
            )
        return val

    audit_log.append(
        {"scope": scope, "param": key, "status": "MISSING_SOURCE", "source": "", "note": "Raw numeric input without source wrapper"}
    )
    return raw


def _to_float(val: Any, name: str) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError(f"Parameter '{name}' must be a number, got {type(val).__name__}")
    num = float(val)
    if not math.isfinite(num):
        raise ValueError(f"Parameter '{name}' must be finite, got {val}")
    return num


def scalar_nonneg(val: Any, name: str) -> float:
    num = _to_float(val, name)
    if num < 0.0:
        raise ValueError(f"Parameter '{name}' must be >= 0, got {num}")
    return num


def series(
    val: Any,
    periods: int,
    name: str,
    *,
    min_val: float = 0.0,
    max_val: float | None = None,
    is_rate: bool = False,
) -> list[float]:
    """Expand and validate a scalar or array parameter to exact length `periods`."""
    if isinstance(val, bool):
        raise ValueError(f"Parameter '{name}' must be a number or non-empty list, got bool")
    if isinstance(val, (int, float)):
        nums = [_to_float(val, name)] * periods
    elif isinstance(val, list) and len(val) > 0:
        raw_nums = [_to_float(x, name) for x in val]
        if len(raw_nums) >= periods:
            nums = raw_nums[:periods]
        else:
            # Hold the last value if shorter than `periods`
            nums = raw_nums + [raw_nums[-1]] * (periods - len(raw_nums))
    else:
        raise ValueError(f"Parameter '{name}' must be a number or non-empty list")

    for num in nums:
        if is_rate and not (0.0 <= num <= 1.0):
            raise ValueError(
                f"Parameter '{name}' must be a decimal rate in [0.0, 1.0] (for example 0.05 for 5%), got {num}"
            )
        if num < min_val:
            raise ValueError(f"Parameter '{name}' must be >= {min_val}, got {num}")
        if max_val is not None and num > max_val:
            raise ValueError(f"Parameter '{name}' must be <= {max_val}, got {num}")
    return nums


def sanitize_for_json(obj: Any) -> Any:
    """Replace non-finite floats (NaN, Infinity) with None for strict RFC 8259 JSON."""
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else None
    if isinstance(obj, dict):
        return {k: sanitize_for_json(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [sanitize_for_json(v) for v in obj]
    return obj


def fmt_money(val: float, currency: str) -> str:
    if math.isnan(val):
        return "n/a"
    if math.isinf(val):
        return "-inf" if val < 0 else "inf"
    sign = "-" if val < 0 else ""
    abs_val = abs(val)
    if abs_val >= 1000:
        return f"{sign}{currency}{abs_val:,.0f}"
    return f"{sign}{currency}{abs_val:,.2f}"


def fmt_pct(val: float) -> str:
    if not math.isfinite(val):
        return "n/a"
    return f"{val * 100:.1f}%"


def fmt_num(val: float) -> str:
    if math.isnan(val):
        return "n/a"
    if math.isinf(val):
        return "-inf" if val < 0 else "inf"
    if abs(val) >= 100:
        return f"{val:,.0f}"
    if abs(val - round(val)) < 1e-6:
        return f"{int(round(val))}"
    return f"{val:,.1f}"


def run_subscription_scenario(
    name: str,
    cfg: dict[str, Any],
    periods: int,
    upfront_cost: float,
    upfront_hours: float,
    hourly_rate: float,
    audit_log: list[dict[str, str]],
) -> dict[str, Any]:
    scope = f"scenario.{name}"
    if not isinstance(cfg, dict):
        raise ValueError(f"Scenario '{name}' must be a JSON object")
    price = series(unwrap_param(cfg, "price_per_period", 0.0, scope, audit_log, required=True), periods, "price_per_period")
    fee_pct = series(unwrap_param(cfg, "platform_fee_pct", 0.0, scope, audit_log, required=True), periods, "platform_fee_pct", is_rate=True)
    fixed_fee = series(unwrap_param(cfg, "payment_fixed_fee", 0.0, scope, audit_log), periods, "payment_fixed_fee")
    var_cogs = series(unwrap_param(cfg, "variable_cogs_per_user", 0.0, scope, audit_log, required=True), periods, "variable_cogs_per_user")
    free_users = series(unwrap_param(cfg, "free_users_per_period", 0.0, scope, audit_log), periods, "free_users_per_period")
    free_cogs = series(unwrap_param(cfg, "variable_cogs_per_free_user", 0.0, scope, audit_log), periods, "variable_cogs_per_free_user")
    churn_key = "churn_rate" if "churn_rate" in cfg else "monthly_churn_rate"
    churn = series(unwrap_param(cfg, churn_key, 0.0, scope, audit_log, required=True), periods, churn_key, is_rate=True)
    refund = series(unwrap_param(cfg, "refund_rate", 0.0, scope, audit_log), periods, "refund_rate", is_rate=True)
    paid_cac = series(unwrap_param(cfg, "paid_cac", 0.0, scope, audit_log), periods, "paid_cac")
    mkt_spend = series(unwrap_param(cfg, "marketing_spend_per_period", 0.0, scope, audit_log), periods, "marketing_spend_per_period")
    fixed_costs = series(unwrap_param(cfg, "fixed_costs_per_period", 0.0, scope, audit_log, required=True), periods, "fixed_costs_per_period")
    founder_hours = series(unwrap_param(cfg, "founder_hours_per_period", 0.0, scope, audit_log), periods, "founder_hours_per_period")

    if "new_paid_per_period" in cfg:
        new_paid_s = series(unwrap_param(cfg, "new_paid_per_period", 0.0, scope, audit_log, required=True), periods, "new_paid_per_period")
    else:
        traffic = series(unwrap_param(cfg, "traffic_per_period", 0.0, scope, audit_log, required=True), periods, "traffic_per_period")
        signup = series(unwrap_param(cfg, "signup_rate", 1.0, scope, audit_log), periods, "signup_rate", is_rate=True)
        conv = series(unwrap_param(cfg, "paid_conversion_rate", 0.0, scope, audit_log, required=True), periods, "paid_conversion_rate", is_rate=True)
        new_paid_s = [traffic[i] * signup[i] * conv[i] for i in range(periods)]

    rows: list[dict[str, float]] = []
    warnings: list[str] = []

    if all(c == 0.0 for c in churn):
        warnings.append("Period churn is 0.0% across all periods; subscription models require a sourced non-zero churn rate.")

    active = 0.0
    cum_cash = -upfront_cost
    cum_econ = -upfront_cost - (upfront_hours * hourly_rate)
    first_cash_pos_period: int | None = None
    first_cum_breakeven_period: int | None = None
    first_econ_pos_period: int | None = None

    for i in range(periods):
        retained = active * (1.0 - churn[i])
        churned = active - retained
        new_paid = new_paid_s[i]
        active = retained + new_paid

        gross_rev = active * price[i]
        refunds = gross_rev * refund[i]
        net_rev = gross_rev - refunds
        fees = net_rev * fee_pct[i] + active * fixed_fee[i]
        cogs = active * var_cogs[i] + free_users[i] * free_cogs[i]
        gross_profit = net_rev - fees - cogs
        acq_spend = new_paid * paid_cac[i] + mkt_spend[i]
        net_cash = gross_profit - acq_spend - fixed_costs[i]
        cum_cash += net_cash
        hours = founder_hours[i]
        time_cost = hours * hourly_rate
        econ_profit = net_cash - time_cost
        cum_econ += econ_profit
        eff_hourly = (net_cash / hours) if hours > 0 else float("nan")
        gm_pct = (gross_profit / net_rev) if net_rev > 0 else 0.0

        if first_cash_pos_period is None and net_cash >= 0:
            first_cash_pos_period = i + 1
        if first_cum_breakeven_period is None and cum_cash >= 0:
            first_cum_breakeven_period = i + 1
        if first_econ_pos_period is None and econ_profit >= 0:
            first_econ_pos_period = i + 1

        rows.append(
            {
                "period": i + 1,
                "new_paid": new_paid,
                "churned": churned,
                "active_paid": active,
                "gross_rev": gross_rev,
                "net_rev": net_rev,
                "fees": fees,
                "cogs": cogs,
                "gross_profit": gross_profit,
                "gross_margin_pct": gm_pct,
                "acq_spend": acq_spend,
                "fixed_costs": fixed_costs[i],
                "net_cash": net_cash,
                "cum_cash": cum_cash,
                "founder_hours": hours,
                "econ_profit": econ_profit,
                "cum_econ": cum_econ,
                "eff_hourly": eff_hourly,
            }
        )

    # Unit economics evaluated at final period parameters (steady-state pricing/costs)
    p_end = price[-1]
    cm_per_user = p_end * (1.0 - refund[-1]) * (1.0 - fee_pct[-1]) - fixed_fee[-1] - var_cogs[-1]
    gm_unit_pct = (cm_per_user / (p_end * (1.0 - refund[-1]))) if (p_end > 0 and refund[-1] < 1.0) else 0.0
    free_subsidy_end = free_users[-1] * free_cogs[-1]
    cash_overhead_end = fixed_costs[-1] + free_subsidy_end + mkt_spend[-1]
    be_users_cash = (cash_overhead_end / cm_per_user) if cm_per_user > 0 else float("inf")
    be_users_econ = ((cash_overhead_end + founder_hours[-1] * hourly_rate) / cm_per_user) if cm_per_user > 0 else float("inf")
    ltv_gm = (cm_per_user / churn[-1]) if (cm_per_user > 0 and churn[-1] > 0) else float("nan")
    if new_paid_s[-1] > 0:
        eff_cac = paid_cac[-1] + (mkt_spend[-1] / new_paid_s[-1])
    elif mkt_spend[-1] > 0:
        eff_cac = float("inf")
    else:
        eff_cac = paid_cac[-1]
    if math.isinf(eff_cac):
        ltv_cac = 0.0 if not math.isnan(ltv_gm) else float("nan")
        payback = float("inf")
    else:
        ltv_cac = (ltv_gm / eff_cac) if (eff_cac > 0 and not math.isnan(ltv_gm)) else float("nan")
        payback = (eff_cac / cm_per_user) if (eff_cac > 0 and cm_per_user > 0) else (0.0 if eff_cac == 0 else float("inf"))
    steady_state_cap = (new_paid_s[-1] / churn[-1]) if churn[-1] > 0 else float("inf")
    total_hours = upfront_hours + sum(r["founder_hours"] for r in rows)
    allin_eff_hourly = (rows[-1]["cum_cash"] / total_hours) if total_hours > 0 else float("nan")

    if cm_per_user <= 0:
        warnings.append("Contribution margin per paying user is <= 0; adding customers increases losses.")
    if math.isinf(eff_cac):
        warnings.append("Marketing spend is > 0 in the final period with 0 new paying users (effective CAC is infinite).")
    if not math.isnan(ltv_cac) and ltv_cac < 3.0:
        warnings.append(f"Gross-margin LTV:CAC is {ltv_cac:.2f}x (below 3.0x healthy threshold).")
    if not math.isinf(payback) and payback > 12.0:
        warnings.append(f"CAC payback is {payback:.1f} periods (>12 periods strains bootstrapped cash flow).")
    if first_cum_breakeven_period is None:
        warnings.append(f"Cumulative cash does not recover upfront build cost within {periods} periods.")
    last_hr = rows[-1]["eff_hourly"]
    if not math.isnan(last_hr) and last_hr < hourly_rate:
        warnings.append(
            f"Final-period effective founder rate ({last_hr:.2f}/hr) is below stated opportunity cost ({hourly_rate:.2f}/hr)."
        )

    totals = {
        "total_net_rev": sum(r["net_rev"] for r in rows),
        "total_fees": sum(r["fees"] for r in rows),
        "total_cogs": sum(r["cogs"] for r in rows),
        "total_gross_profit": sum(r["gross_profit"] for r in rows),
        "total_acq_spend": sum(r["acq_spend"] for r in rows),
        "total_fixed_costs": sum(r["fixed_costs"] for r in rows),
        "total_net_cash": sum(r["net_cash"] for r in rows),
        "ending_cum_cash": rows[-1]["cum_cash"],
        "total_founder_hours": total_hours,
        "total_econ_profit": sum(r["econ_profit"] for r in rows),
        "ending_cum_econ": rows[-1]["cum_econ"],
        "ending_active_paid": rows[-1]["active_paid"],
        "ending_period_net_cash": rows[-1]["net_cash"],
        "ending_eff_hourly": rows[-1]["eff_hourly"],
        "allin_eff_hourly": allin_eff_hourly,
    }

    unit_economics = {
        "contribution_margin_per_user": cm_per_user,
        "unit_gross_margin_pct": gm_unit_pct,
        "breakeven_users_cash": be_users_cash,
        "breakeven_users_econ": be_users_econ,
        "gross_margin_ltv": ltv_gm,
        "effective_cac": eff_cac,
        "ltv_to_cac": ltv_cac,
        "cac_payback_periods": payback,
        "steady_state_user_cap": steady_state_cap,
        "first_cash_positive_period": first_cash_pos_period,
        "first_cumulative_breakeven_period": first_cum_breakeven_period,
        "first_economic_positive_period": first_econ_pos_period,
    }

    return {"rows": rows, "totals": totals, "unit_economics": unit_economics, "warnings": warnings}


def run_onetime_scenario(
    name: str,
    cfg: dict[str, Any],
    periods: int,
    upfront_cost: float,
    upfront_hours: float,
    hourly_rate: float,
    audit_log: list[dict[str, str]],
) -> dict[str, Any]:
    scope = f"scenario.{name}"
    if not isinstance(cfg, dict):
        raise ValueError(f"Scenario '{name}' must be a JSON object")
    price = series(unwrap_param(cfg, "unit_price", 0.0, scope, audit_log, required=True), periods, "unit_price")
    refund = series(unwrap_param(cfg, "refund_rate", 0.0, scope, audit_log), periods, "refund_rate", is_rate=True)
    fee_pct = series(unwrap_param(cfg, "platform_fee_pct", 0.0, scope, audit_log, required=True), periods, "platform_fee_pct", is_rate=True)
    fixed_fee = series(unwrap_param(cfg, "payment_fixed_fee", 0.0, scope, audit_log), periods, "payment_fixed_fee")
    var_cogs = series(unwrap_param(cfg, "variable_cogs_per_unit", 0.0, scope, audit_log), periods, "variable_cogs_per_unit")
    paid_cac = series(unwrap_param(cfg, "paid_cac", 0.0, scope, audit_log), periods, "paid_cac")
    mkt_spend = series(unwrap_param(cfg, "marketing_spend_per_period", 0.0, scope, audit_log), periods, "marketing_spend_per_period")
    fixed_costs = series(unwrap_param(cfg, "fixed_costs_per_period", 0.0, scope, audit_log), periods, "fixed_costs_per_period")
    founder_hours = series(unwrap_param(cfg, "founder_hours_per_period", 0.0, scope, audit_log), periods, "founder_hours_per_period")

    if "units_sold_per_period" in cfg:
        gross_units_s = series(unwrap_param(cfg, "units_sold_per_period", 0.0, scope, audit_log, required=True), periods, "units_sold_per_period")
    else:
        traffic = series(unwrap_param(cfg, "traffic_per_period", 0.0, scope, audit_log, required=True), periods, "traffic_per_period")
        conv = series(unwrap_param(cfg, "paid_conversion_rate", 0.0, scope, audit_log, required=True), periods, "paid_conversion_rate", is_rate=True)
        gross_units_s = [traffic[i] * conv[i] for i in range(periods)]

    rows: list[dict[str, float]] = []
    warnings: list[str] = []

    cum_cash = -upfront_cost
    cum_econ = -upfront_cost - (upfront_hours * hourly_rate)
    first_cash_pos_period: int | None = None
    first_cum_breakeven_period: int | None = None
    first_econ_pos_period: int | None = None

    for i in range(periods):
        gross_units = gross_units_s[i]
        net_units = gross_units * (1.0 - refund[i])
        gross_rev = gross_units * price[i]
        net_rev = net_units * price[i]
        fees = net_rev * fee_pct[i] + net_units * fixed_fee[i]
        cogs = net_units * var_cogs[i]
        gross_profit = net_rev - fees - cogs
        acq_spend = gross_units * paid_cac[i] + mkt_spend[i]
        net_cash = gross_profit - acq_spend - fixed_costs[i]
        cum_cash += net_cash
        hours = founder_hours[i]
        econ_profit = net_cash - hours * hourly_rate
        cum_econ += econ_profit
        eff_hourly = (net_cash / hours) if hours > 0 else float("nan")
        gm_pct = (gross_profit / net_rev) if net_rev > 0 else 0.0

        if first_cash_pos_period is None and net_cash >= 0:
            first_cash_pos_period = i + 1
        if first_cum_breakeven_period is None and cum_cash >= 0:
            first_cum_breakeven_period = i + 1
        if first_econ_pos_period is None and econ_profit >= 0:
            first_econ_pos_period = i + 1

        rows.append(
            {
                "period": i + 1,
                "gross_units": gross_units,
                "new_paid": net_units,
                "churned": gross_units - net_units,
                "active_paid": net_units,
                "gross_rev": gross_rev,
                "net_rev": net_rev,
                "fees": fees,
                "cogs": cogs,
                "gross_profit": gross_profit,
                "gross_margin_pct": gm_pct,
                "acq_spend": acq_spend,
                "fixed_costs": fixed_costs[i],
                "net_cash": net_cash,
                "cum_cash": cum_cash,
                "founder_hours": hours,
                "econ_profit": econ_profit,
                "cum_econ": cum_econ,
                "eff_hourly": eff_hourly,
            }
        )

    p_end = price[-1]
    if paid_cac[-1] == 0.0:
        paid_cac_per_net_unit = 0.0
    elif refund[-1] < 1.0:
        paid_cac_per_net_unit = paid_cac[-1] / (1.0 - refund[-1])
    else:
        paid_cac_per_net_unit = float("inf")
    cm_per_unit = p_end * (1.0 - fee_pct[-1]) - fixed_fee[-1] - var_cogs[-1] - paid_cac_per_net_unit
    gm_unit_pct = ((p_end * (1.0 - fee_pct[-1]) - fixed_fee[-1] - var_cogs[-1]) / p_end) if p_end > 0 else 0.0
    total_fixed_plus_upfront = upfront_cost + sum(fixed_costs) + sum(mkt_spend)
    total_econ_cost = total_fixed_plus_upfront + (upfront_hours + sum(founder_hours)) * hourly_rate
    be_units_cash = (total_fixed_plus_upfront / cm_per_unit) if cm_per_unit > 0 else float("inf")
    be_units_econ = (total_econ_cost / cm_per_unit) if cm_per_unit > 0 else float("inf")

    if cm_per_unit <= 0:
        warnings.append("Contribution margin per net unit (after paid CAC) is <= 0; every sale loses money.")
    if first_cum_breakeven_period is None:
        warnings.append(f"Cumulative cash does not recover upfront build cost within {periods} periods.")

    total_hours = upfront_hours + sum(r["founder_hours"] for r in rows)
    overall_eff_hourly = (rows[-1]["cum_cash"] / total_hours) if total_hours > 0 else float("nan")
    if not math.isnan(overall_eff_hourly) and overall_eff_hourly < hourly_rate:
        warnings.append(
            f"All-in effective founder rate including upfront build ({overall_eff_hourly:.2f}/hr) is below opportunity cost ({hourly_rate:.2f}/hr)."
        )

    totals = {
        "total_net_rev": sum(r["net_rev"] for r in rows),
        "total_fees": sum(r["fees"] for r in rows),
        "total_cogs": sum(r["cogs"] for r in rows),
        "total_gross_profit": sum(r["gross_profit"] for r in rows),
        "total_acq_spend": sum(r["acq_spend"] for r in rows),
        "total_fixed_costs": sum(r["fixed_costs"] for r in rows),
        "total_net_cash": sum(r["net_cash"] for r in rows),
        "ending_cum_cash": rows[-1]["cum_cash"],
        "total_founder_hours": total_hours,
        "total_econ_profit": sum(r["econ_profit"] for r in rows),
        "ending_cum_econ": rows[-1]["cum_econ"],
        "total_net_units": sum(r["new_paid"] for r in rows),
        "ending_period_net_cash": rows[-1]["net_cash"],
        "overall_eff_hourly": overall_eff_hourly,
    }

    unit_economics = {
        "contribution_margin_per_unit": cm_per_unit,
        "unit_gross_margin_pct": gm_unit_pct,
        "breakeven_total_units_cash": be_units_cash,
        "breakeven_total_units_econ": be_units_econ,
        "first_cash_positive_period": first_cash_pos_period,
        "first_cumulative_breakeven_period": first_cum_breakeven_period,
        "first_economic_positive_period": first_econ_pos_period,
    }

    return {"rows": rows, "totals": totals, "unit_economics": unit_economics, "warnings": warnings}


def render_markdown(spec: dict[str, Any], results: dict[str, Any], audit_log: list[dict[str, str]]) -> str:
    currency = spec.get("currency", "$")
    unit = spec.get("period_unit", "month")
    unit_cap = unit.capitalize()
    periods = int(spec.get("periods", 12))
    model_type = spec.get("model_type", "subscription")
    order = [s for s in ("bear", "base", "bull") if s in results] + [
        s for s in results if s not in ("bear", "base", "bull")
    ]

    lines: list[str] = []
    lines.append(f"## Profit-per-period summary: {spec.get('project', 'Project')} ({periods} {unit}s)")
    lines.append("")

    # 1. Scenario comparison
    if model_type == "subscription":
        lines.append("| Metric | " + " | ".join(s.capitalize() for s in order) + " |")
        lines.append("| --- | " + " | ".join("---:" for _ in order) + " |")
        metric_rows = [
            (f"Ending active paid users ({unit_cap} {periods})", lambda r: fmt_num(r["totals"]["ending_active_paid"])),
            (f"Total net revenue ({periods} {unit}s)", lambda r: fmt_money(r["totals"]["total_net_rev"], currency)),
            ("Total platform/payment fees", lambda r: fmt_money(r["totals"]["total_fees"], currency)),
            ("Total variable COGS", lambda r: fmt_money(r["totals"]["total_cogs"], currency)),
            ("Total acquisition spend", lambda r: fmt_money(r["totals"]["total_acq_spend"], currency)),
            ("Total fixed costs", lambda r: fmt_money(r["totals"]["total_fixed_costs"], currency)),
            (f"Net cash profit ({unit_cap} {periods})", lambda r: fmt_money(r["totals"]["ending_period_net_cash"], currency)),
            (f"Cumulative cash (after upfront cost)", lambda r: fmt_money(r["totals"]["ending_cum_cash"], currency)),
            ("Cumulative economic profit (after founder time)", lambda r: fmt_money(r["totals"]["ending_cum_econ"], currency)),
            (f"Effective founder rate ({unit_cap} {periods})", lambda r: "n/a" if math.isnan(r["totals"]["ending_eff_hourly"]) else f"{fmt_money(r['totals']['ending_eff_hourly'], currency)}/hr"),
            ("All-in founder rate (incl. upfront build)", lambda r: "n/a" if math.isnan(r["totals"]["allin_eff_hourly"]) else f"{fmt_money(r['totals']['allin_eff_hourly'], currency)}/hr"),
            ("Contribution margin / user / period", lambda r: fmt_money(r["unit_economics"]["contribution_margin_per_user"], currency)),
            ("Unit gross margin", lambda r: fmt_pct(r["unit_economics"]["unit_gross_margin_pct"])),
            ("Break-even active users (cash)", lambda r: "never" if math.isinf(r["unit_economics"]["breakeven_users_cash"]) else fmt_num(math.ceil(r["unit_economics"]["breakeven_users_cash"]))),
            ("Break-even active users (economic)", lambda r: "never" if math.isinf(r["unit_economics"]["breakeven_users_econ"]) else fmt_num(math.ceil(r["unit_economics"]["breakeven_users_econ"]))),
            ("Steady-state user cap (new / churn)", lambda r: "unbounded" if math.isinf(r["unit_economics"]["steady_state_user_cap"]) else fmt_num(r["unit_economics"]["steady_state_user_cap"])),
            ("Gross-margin LTV", lambda r: "n/a" if math.isnan(r["unit_economics"]["gross_margin_ltv"]) else fmt_money(r["unit_economics"]["gross_margin_ltv"], currency)),
            ("Effective CAC", lambda r: fmt_money(r["unit_economics"]["effective_cac"], currency)),
            ("LTV : CAC", lambda r: f"organic ({currency}0 paid)" if r["unit_economics"]["effective_cac"] == 0 else ("n/a" if math.isnan(r["unit_economics"]["ltv_to_cac"]) else f"{r['unit_economics']['ltv_to_cac']:.2f}x")),
            ("CAC payback", lambda r: "n/a (organic)" if r["unit_economics"]["effective_cac"] == 0 else ("never" if math.isinf(r["unit_economics"]["cac_payback_periods"]) else f"{r['unit_economics']['cac_payback_periods']:.1f} {unit}s")),
            ("First cash-positive period", lambda r: str(r["unit_economics"]["first_cash_positive_period"] or "none")),
            ("Cumulative cash break-even period", lambda r: str(r["unit_economics"]["first_cumulative_breakeven_period"] or "none")),
        ]
    else:
        lines.append("| Metric | " + " | ".join(s.capitalize() for s in order) + " |")
        lines.append("| --- | " + " | ".join("---:" for _ in order) + " |")
        metric_rows = [
            (f"Total net units sold ({periods} {unit}s)", lambda r: fmt_num(r["totals"]["total_net_units"])),
            (f"Total net revenue ({periods} {unit}s)", lambda r: fmt_money(r["totals"]["total_net_rev"], currency)),
            ("Total platform/payment fees", lambda r: fmt_money(r["totals"]["total_fees"], currency)),
            ("Total variable COGS", lambda r: fmt_money(r["totals"]["total_cogs"], currency)),
            ("Total acquisition spend", lambda r: fmt_money(r["totals"]["total_acq_spend"], currency)),
            ("Total fixed costs", lambda r: fmt_money(r["totals"]["total_fixed_costs"], currency)),
            ("Cumulative cash (after upfront cost)", lambda r: fmt_money(r["totals"]["ending_cum_cash"], currency)),
            ("Cumulative economic profit (after founder time)", lambda r: fmt_money(r["totals"]["ending_cum_econ"], currency)),
            ("All-in effective founder rate", lambda r: "n/a" if math.isnan(r["totals"]["overall_eff_hourly"]) else f"{fmt_money(r['totals']['overall_eff_hourly'], currency)}/hr"),
            ("Contribution margin / net unit", lambda r: fmt_money(r["unit_economics"]["contribution_margin_per_unit"], currency)),
            ("Unit gross margin", lambda r: fmt_pct(r["unit_economics"]["unit_gross_margin_pct"])),
            ("Total net units to break even (cash)", lambda r: "never" if math.isinf(r["unit_economics"]["breakeven_total_units_cash"]) else fmt_num(math.ceil(r["unit_economics"]["breakeven_total_units_cash"]))),
            ("Total net units to break even (economic)", lambda r: "never" if math.isinf(r["unit_economics"]["breakeven_total_units_econ"]) else fmt_num(math.ceil(r["unit_economics"]["breakeven_total_units_econ"]))),
            ("Cumulative cash break-even period", lambda r: str(r["unit_economics"]["first_cumulative_breakeven_period"] or "none")),
        ]

    for label, fn in metric_rows:
        vals = [fn(results[s]) for s in order]
        lines.append(f"| {label} | " + " | ".join(vals) + " |")
    lines.append("")

    # 2. Period-by-period breakdown for each scenario
    for s in order:
        res = results[s]
        lines.append(f"### {s.capitalize()} case: period-by-period P&L")
        lines.append("")
        if model_type == "subscription":
            lines.append(
                f"| {unit_cap} | New | Churned | Active Paid | Net Rev | Fees | COGS | Acq | Fixed | Net Cash | Cum Cash | Econ Profit | Eff {currency}/hr |"
            )
            lines.append("| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
        else:
            lines.append(
                f"| {unit_cap} | Gross | Refunds | Net Units | Net Rev | Fees | COGS | Acq | Fixed | Net Cash | Cum Cash | Econ Profit | Eff {currency}/hr |"
            )
            lines.append("| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
        for r in res["rows"]:
            eff_str = "n/a" if math.isnan(r["eff_hourly"]) else fmt_money(r["eff_hourly"], currency)
            first_col = fmt_num(r["new_paid"]) if model_type == "subscription" else fmt_num(r["gross_units"])
            lines.append(
                f"| {int(r['period'])} "
                f"| {first_col} "
                f"| {fmt_num(r['churned'])} "
                f"| {fmt_num(r['active_paid'])} "
                f"| {fmt_money(r['net_rev'], currency)} "
                f"| {fmt_money(r['fees'], currency)} "
                f"| {fmt_money(r['cogs'], currency)} "
                f"| {fmt_money(r['acq_spend'], currency)} "
                f"| {fmt_money(r['fixed_costs'], currency)} "
                f"| {fmt_money(r['net_cash'], currency)} "
                f"| {fmt_money(r['cum_cash'], currency)} "
                f"| {fmt_money(r['econ_profit'], currency)} "
                f"| {eff_str} |"
            )
        lines.append("")
        if res["warnings"]:
            lines.append(f"Warnings ({s}):")
            for w in res["warnings"]:
                lines.append(f"- {w}")
            lines.append("")

    # 3. Source attribution audit
    flagged = [a for a in audit_log if a["status"] in ("MISSING_SOURCE", "UNVERIFIED", "ADJACENT")]
    lines.append("### Source attribution audit")
    lines.append("")
    if not flagged:
        lines.append("All numeric parameters carry direct source IDs or explicit USER inputs.")
    else:
        lines.append("| Scope | Parameter | Status | Source | Note |")
        lines.append("| --- | --- | --- | --- | --- |")
        for item in flagged:
            lines.append(
                f"| {item['scope']} | `{item['param']}` | {item['status']} | {item['source'] or '(none)'} | {item['note']} |"
            )
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Compute source-grounded Bear/Base/Bull profit-per-period tables.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Exit codes:\n"
            "  0  Success\n"
            "  1  Input file, JSON syntax, or parameter validation error\n"
            "  2  Invalid CLI usage or --strict failure (MISSING_SOURCE parameter)\n\n"
            "Examples:\n"
            "  python3 scripts/profit_model.py --sample subscription\n"
            "  python3 scripts/profit_model.py --strict model.json\n"
            "  python3 scripts/profit_model.py --strict --format json --stdin < model.json"
        ),
    )
    parser.add_argument("input_file", nargs="?", help="Path to JSON model specification")
    parser.add_argument("--stdin", action="store_true", help="Read JSON specification from stdin")
    parser.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        help="Output format (default: markdown)",
    )
    parser.add_argument(
        "--sample",
        choices=("subscription", "onetime"),
        help="Print a starter JSON specification and exit",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit with code 2 if any numeric parameter is missing a source tag",
    )
    args = parser.parse_args(argv)

    if args.sample:
        sample = SAMPLE_SUBSCRIPTION if args.sample == "subscription" else SAMPLE_ONETIME
        print(json.dumps(sample, indent=2, allow_nan=False))
        return 0

    def _reject_non_rfc_constant(const: str) -> Any:
        raise ValueError(f"Invalid RFC 8259 JSON constant: {const}")

    try:
        if args.stdin:
            spec = json.load(sys.stdin, parse_constant=_reject_non_rfc_constant)
        elif args.input_file:
            with open(args.input_file, "r", encoding="utf-8") as fh:
                spec = json.load(fh, parse_constant=_reject_non_rfc_constant)
        else:
            parser.error("Provide an input JSON file, --stdin, or --sample")

        if not isinstance(spec, dict):
            raise ValueError("Top-level model specification must be a JSON object")

        for str_key, default_str in (("project", "Project"), ("currency", "$"), ("period_unit", "month")):
            if str_key in spec:
                val = spec[str_key]
                if not isinstance(val, str) or not val.strip():
                    raise ValueError(f"'{str_key}' must be a non-empty string, got {val!r}")
            else:
                spec[str_key] = default_str

        raw_periods = spec.get("periods", 12)
        if isinstance(raw_periods, bool) or not isinstance(raw_periods, int) or raw_periods <= 0:
            raise ValueError(f"'periods' must be a positive integer, got {raw_periods!r}")
        periods = raw_periods

        audit_log: list[dict[str, str]] = []
        upfront_cost = scalar_nonneg(unwrap_param(spec, "upfront_build_cost", 0.0, "project", audit_log), "upfront_build_cost")
        upfront_hours = scalar_nonneg(unwrap_param(spec, "upfront_founder_hours", 0.0, "project", audit_log), "upfront_founder_hours")
        hourly_rate = scalar_nonneg(unwrap_param(spec, "founder_hourly_rate", 0.0, "project", audit_log), "founder_hourly_rate")

        model_type = spec.get("model_type", "subscription")
        scenarios = spec.get("scenarios")
        if not isinstance(scenarios, dict) or not scenarios:
            raise ValueError("'scenarios' must be a non-empty JSON object (for example bear, base, bull)")

        results: dict[str, Any] = {}
        for name, cfg in scenarios.items():
            if model_type == "subscription":
                results[name] = run_subscription_scenario(
                    name, cfg, periods, upfront_cost, upfront_hours, hourly_rate, audit_log
                )
            elif model_type == "onetime":
                results[name] = run_onetime_scenario(
                    name, cfg, periods, upfront_cost, upfront_hours, hourly_rate, audit_log
                )
            else:
                raise ValueError(f"Unsupported model_type '{model_type}'; expected 'subscription' or 'onetime'")
    except (OSError, json.JSONDecodeError, ValueError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if args.format == "json":
        payload = sanitize_for_json({"project": spec.get("project"), "results": results, "audit": audit_log})
        print(json.dumps(payload, indent=2, allow_nan=False))
    else:
        print(render_markdown(spec, results, audit_log))

    if args.strict and any(a["status"] == "MISSING_SOURCE" for a in audit_log):
        print("ERROR: strict mode failed because one or more parameters lack a source tag.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
