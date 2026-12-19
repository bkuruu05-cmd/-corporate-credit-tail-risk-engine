"""Prescriptive financial decision & optimization layer for CBAM credit risk.

Converts stochastic CBAM-at-Risk distributions into concrete CFO/treasury and
bank credit-committee metrics:
1. Break-even customer pass-through (%) to defend a target ICR under P95 stress.
2. Optimal carbon hedging ratio (%) using simulated EUA paths vs. forward price.
3. Maximum NPV-positive decarbonization CapEx budget (2026–2034 DCF).
4. Bank risk-premium spread adjustment (+bps), safe debt headroom, and SLL discount.
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass

import numpy as np

from .cbam_rules import chargeable_emissions_per_tonne
from .schemas import CompanyProfile, MarketCalibration, SimulationConfig
from .simulator import run_monte_carlo, simulate_market_paths


@dataclass(frozen=True)
class PassThroughPrescription:
    """Minimum customer cost pass-through needed to protect target ICR at P95 stress."""

    status: str  # "SAFE" | "ACTION_REQUIRED" | "PRE_EXISTING_STRESS"
    required_pass_through_pct: float | None
    gross_cbam_p95_ccy: float
    allowed_cbam_budget_ccy: float
    icr_target: float


@dataclass(frozen=True)
class HedgePoint:
    """Single point on the carbon hedge curve (0% to 100%)."""

    hedge_pct: float
    cbam_p95_ccy: float
    icr_p05: float
    prob_icr_lt_target: float


@dataclass(frozen=True)
class HedgePrescription:
    """Optimal EUA forward-hedge recommendation to defend target ICR under P95 stress."""

    recommended_hedge_pct: float
    reaches_target: bool
    p95_unhedged_ccy: float
    p95_full_hedge_ccy: float
    p95_reduction_at_100_pct: float
    forward_eua_eur: float
    curve: list[HedgePoint]


@dataclass(frozen=True)
class GreenCapexPrescription:
    """Maximum profitable decarbonization CapEx (DCF/NPV of avoided CBAM taxes)."""

    reduction_pct: float
    wacc: float
    max_capex_npv_p50_ccy: float
    max_capex_npv_p95_ccy: float
    undiscounted_savings_p50_ccy: float
    undiscounted_savings_p95_ccy: float
    annual_savings: list[dict[str, float]]


@dataclass(frozen=True)
class BankCreditPrescription:
    """Bank credit-committee pricing spread, safe debt headroom, and SLL discount."""

    spread_adjustment_bps: float
    delta_pd_pct: float
    watch_icr_lt_1_5_pct: float
    lgd: float
    max_leverage: float
    max_safe_net_debt_p95_ccy: float
    debt_headroom_ccy: float
    sll_spread_saving_bps: float
    green_reduction_pct: float
    horizon_years: int = 1
    delta_pd_cum_pct: float = 0.0
    delta_pd_liquidity_ann_pct: float = 0.0
    liquidity_spread_bps: float = 0.0
    cash_buffer_ccy: float = 0.0
    single_year_icr_lt_1_pct: float = 0.0


def _annualize_cum_prob(p_cum: float, horizon_years: int) -> float:
    """Convert a cumulative default/breach probability over T years into an annual hazard rate."""
    p = float(np.clip(p_cum, 0.0, 1.0))
    if p <= 0.0:
        return 0.0
    if p >= 1.0:
        return 1.0
    return float(1.0 - (1.0 - p) ** (1.0 / max(1, horizon_years)))


def compute_break_even_pass_through(
    profile: CompanyProfile,
    calibration: MarketCalibration,
    config: SimulationConfig,
    year: int,
    icr_target: float = 1.5,
) -> PassThroughPrescription:
    """Calculate minimum pass-through % so post-CBAM EBITDA keeps ICR >= icr_target at P95."""
    profile.validate()
    config.validate()
    if icr_target <= 0:
        raise ValueError(f"icr_target must be positive, got {icr_target}")
    if year not in config.years:
        raise ValueError(f"year {year} not in config.years={config.years}")

    gross_cfg = dataclasses.replace(config, pass_through_pct=0.0)
    res = run_monte_carlo(profile, calibration, gross_cfg)
    yr_idx = list(config.years).index(year)
    m = res.annual_metrics[yr_idx]

    gross_p95 = m.cbam_ccy_p95
    allowed = profile.ebitda - icr_target * profile.interest_expense

    if allowed <= 0:
        return PassThroughPrescription(
            status="PRE_EXISTING_STRESS",
            required_pass_through_pct=None,
            gross_cbam_p95_ccy=gross_p95,
            allowed_cbam_budget_ccy=allowed,
            icr_target=icr_target,
        )
    if gross_p95 <= allowed:
        return PassThroughPrescription(
            status="SAFE",
            required_pass_through_pct=0.0,
            gross_cbam_p95_ccy=gross_p95,
            allowed_cbam_budget_ccy=allowed,
            icr_target=icr_target,
        )

    req_pct = min(1.0, max(0.0, 1.0 - allowed / gross_p95)) * 100.0
    return PassThroughPrescription(
        status="ACTION_REQUIRED",
        required_pass_through_pct=req_pct,
        gross_cbam_p95_ccy=gross_p95,
        allowed_cbam_budget_ccy=allowed,
        icr_target=icr_target,
    )


def compute_carbon_hedge_curve(
    profile: CompanyProfile,
    calibration: MarketCalibration,
    config: SimulationConfig,
    year: int,
    icr_target: float = 1.5,
    carry_rate: float = 0.0,
) -> HedgePrescription:
    """Scan EUA forward hedge ratios 0%..100% and find minimum ratio meeting target ICR."""
    profile.validate()
    config.validate()
    if year not in config.years:
        raise ValueError(f"year {year} not in config.years={config.years}")

    yr_idx = list(config.years).index(year)
    paths = simulate_market_paths(calibration, config)
    eua_y = paths["eua_eur"][:, yr_idx]
    eur_try_y = paths["eur_try"][:, yr_idx]
    eur_usd_y = paths["eur_usd"][:, yr_idx]
    usd_try_y = paths["usd_try"][:, yr_idx]

    t_carry = (yr_idx + 0.5) if config.pricing_basis == "weekly_average" else (yr_idx + 1.0)
    forward_eua = calibration.spot_eua_eur * ((1.0 + carry_rate) ** t_carry)
    chargeable = chargeable_emissions_per_tonne(
        embedded_intensity=profile.embedded_intensity,
        year=year,
        eu_benchmark=profile.eu_benchmark,
        method=config.allocation_method,
    )
    tr_ets = float(config.tr_ets_price_eur_by_year.get(year, 0.0))
    fx_to_ccy = eur_usd_y if profile.reporting_currency == "USD" else eur_try_y

    fx_debt_try_spot = (
        profile.fx_debt_usd * calibration.spot_usd_try + profile.fx_debt_eur * calibration.spot_eur_try
    )
    fx_share = (
        min(1.0, fx_debt_try_spot / max(profile.net_debt, profile.total_st_debt, 1.0))
        if (profile.reporting_currency == "TRY" and fx_debt_try_spot > 0)
        else 0.0
    )
    if config.fx_revalue_debt_interest and profile.reporting_currency == "TRY" and fx_debt_try_spot > 0:
        fx_debt_try_y = profile.fx_debt_usd * usd_try_y + profile.fx_debt_eur * eur_try_y
        debt_mult = (1.0 - fx_share) + fx_share * (fx_debt_try_y / fx_debt_try_spot)
        interest_eff = profile.interest_expense * debt_mult
    else:
        interest_eff = np.full(config.n_paths, profile.interest_expense, dtype=float)

    curve: list[HedgePoint] = []
    rec_pct: float | None = None

    for h_pct in range(0, 101, 10):
        h = h_pct / 100.0
        eua_eff = h * forward_eua + (1.0 - h) * eua_y
        net_eua = np.maximum(0.0, eua_eff - tr_ets)
        cbam_ccy = (
            profile.eu_export_tonnes * chargeable * net_eua * (1.0 - config.pass_through_pct) * fx_to_ccy
        )
        ebitda_post = profile.ebitda - cbam_ccy
        icr_y = np.where(interest_eff > 0, ebitda_post / interest_eff, 99.9)

        cbam_p95 = float(np.quantile(cbam_ccy, 0.95))
        icr_p05 = float(np.quantile(icr_y, 0.05))
        prob_lt = float(np.mean(icr_y < icr_target))

        curve.append(
            HedgePoint(
                hedge_pct=float(h_pct),
                cbam_p95_ccy=cbam_p95,
                icr_p05=icr_p05,
                prob_icr_lt_target=prob_lt,
            )
        )
        if rec_pct is None and icr_p05 >= icr_target:
            rec_pct = float(h_pct)

    p95_0 = curve[0].cbam_p95_ccy
    p95_100 = curve[-1].cbam_p95_ccy
    red_pct = ((1.0 - p95_100 / p95_0) * 100.0) if p95_0 > 0 else 0.0

    return HedgePrescription(
        recommended_hedge_pct=rec_pct if rec_pct is not None else 100.0,
        reaches_target=rec_pct is not None,
        p95_unhedged_ccy=p95_0,
        p95_full_hedge_ccy=p95_100,
        p95_reduction_at_100_pct=max(0.0, red_pct),
        forward_eua_eur=float(forward_eua),
        curve=curve,
    )


def compute_max_green_capex_npv(
    profile: CompanyProfile,
    calibration: MarketCalibration,
    config: SimulationConfig,
    reduction_pct: float = 0.25,
    wacc: float = 0.09,
) -> GreenCapexPrescription:
    """Compute DCF/NPV ceiling of CapEx that reduces embedded carbon intensity."""
    profile.validate()
    config.validate()
    if not 0.0 < reduction_pct <= 1.0:
        raise ValueError(f"reduction_pct must be in (0, 1], got {reduction_pct}")
    if wacc < 0.0:
        raise ValueError(f"wacc must be non-negative, got {wacc}")

    base_res = run_monte_carlo(profile, calibration, config)
    green_profile = dataclasses.replace(
        profile,
        embedded_intensity=profile.embedded_intensity * (1.0 - reduction_pct),
    )
    green_res = run_monte_carlo(green_profile, calibration, config)

    npv_p50 = 0.0
    npv_p95 = 0.0
    raw_p50 = 0.0
    raw_p95 = 0.0
    annual_savings: list[dict[str, float]] = []

    for mb, mg in zip(base_res.annual_metrics, green_res.annual_metrics):
        t = max(1, mb.year - 2025)
        df_fac = (1.0 + wacc) ** t
        s50 = max(0.0, mb.cbam_ccy_p50 - mg.cbam_ccy_p50)
        s95 = max(0.0, mb.cbam_ccy_p95 - mg.cbam_ccy_p95)
        raw_p50 += s50
        raw_p95 += s95
        npv_p50 += s50 / df_fac
        npv_p95 += s95 / df_fac
        annual_savings.append(
            {
                "year": float(mb.year),
                "saving_p50_ccy": s50,
                "saving_p95_ccy": s95,
                "pv_saving_p50_ccy": s50 / df_fac,
                "pv_saving_p95_ccy": s95 / df_fac,
            }
        )

    return GreenCapexPrescription(
        reduction_pct=reduction_pct,
        wacc=wacc,
        max_capex_npv_p50_ccy=npv_p50,
        max_capex_npv_p95_ccy=npv_p95,
        undiscounted_savings_p50_ccy=raw_p50,
        undiscounted_savings_p95_ccy=raw_p95,
        annual_savings=annual_savings,
    )


def compute_bank_credit_prescription(
    profile: CompanyProfile,
    calibration: MarketCalibration,
    config: SimulationConfig,
    year: int,
    lgd: float = 0.45,
    max_leverage: float = 3.5,
    green_reduction_pct: float = 0.25,
) -> BankCreditPrescription:
    """Estimate bank credit risk-premium spread (+bps), debt headroom, and SLL discount."""
    profile.validate()
    config.validate()
    if not 0.0 <= lgd <= 1.0:
        raise ValueError(f"lgd must be in [0, 1], got {lgd}")
    if max_leverage <= 0.0:
        raise ValueError(f"max_leverage must be positive, got {max_leverage}")
    if not 0.0 < green_reduction_pct <= 1.0:
        raise ValueError(f"green_reduction_pct must be in (0, 1], got {green_reduction_pct}")
    if year not in config.years:
        raise ValueError(f"year {year} not in config.years={config.years}")

    yr_idx = list(config.years).index(year)
    horizon = yr_idx + 1

    res_cbam = run_monte_carlo(profile, calibration, config)
    # Counterfactual with pass_through_pct=1.0 isolates pure incremental CBAM risk under identical FX paths.
    no_cbam_cfg = dataclasses.replace(config, pass_through_pct=1.0)
    res_no_cbam = run_monte_carlo(profile, calibration, no_cbam_cfg)

    m = res_cbam.annual_metrics[yr_idx]
    m0 = res_no_cbam.annual_metrics[yr_idx]

    delta_cov_cum = max(0.0, m.prob_icr_lt_1_0_cum - m0.prob_icr_lt_1_0_cum)
    delta_cov_ann = _annualize_cum_prob(delta_cov_cum, horizon)
    spread_bps = delta_cov_ann * lgd * 10_000.0

    delta_liq_cum = max(0.0, m.prob_liquidity_distress_cum - m0.prob_liquidity_distress_cum)
    delta_liq_ann = _annualize_cum_prob(delta_liq_cum, horizon)
    liquidity_spread_bps = delta_liq_ann * lgd * 10_000.0

    max_safe_nd = max(0.0, max_leverage * max(0.0, m.ebitda_post_p95))
    headroom = max_safe_nd - profile.net_debt

    green_profile = dataclasses.replace(
        profile,
        embedded_intensity=profile.embedded_intensity * (1.0 - green_reduction_pct),
    )
    mg = run_monte_carlo(green_profile, calibration, config).annual_metrics[yr_idx]
    delta_cov_cum_green = max(0.0, mg.prob_icr_lt_1_0_cum - m0.prob_icr_lt_1_0_cum)
    spread_green_bps = _annualize_cum_prob(delta_cov_cum_green, horizon) * lgd * 10_000.0
    sll_saving = max(0.0, spread_bps - spread_green_bps)

    return BankCreditPrescription(
        spread_adjustment_bps=spread_bps,
        delta_pd_pct=delta_cov_ann * 100.0,
        watch_icr_lt_1_5_pct=m.prob_icr_lt_1_5 * 100.0,
        lgd=lgd,
        max_leverage=max_leverage,
        max_safe_net_debt_p95_ccy=max_safe_nd,
        debt_headroom_ccy=headroom,
        sll_spread_saving_bps=sll_saving,
        green_reduction_pct=green_reduction_pct,
        horizon_years=horizon,
        delta_pd_cum_pct=delta_cov_cum * 100.0,
        delta_pd_liquidity_ann_pct=delta_liq_ann * 100.0,
        liquidity_spread_bps=liquidity_spread_bps,
        cash_buffer_ccy=profile.cash_and_equivalents,
        single_year_icr_lt_1_pct=m.prob_icr_lt_1_0 * 100.0,
    )
