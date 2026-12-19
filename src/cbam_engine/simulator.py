"""Vectorized Monte Carlo engine for correlated EUA carbon and FX credit risk."""

from __future__ import annotations

import numpy as np

from .calibration import build_psd_corr
from .cbam_rules import CBAM_PHASE_IN, chargeable_emissions_per_tonne
from .schemas import (
    CompanyProfile,
    MarketCalibration,
    SimulationConfig,
    SimulationResult,
    YearRiskMetrics,
)


def simulate_market_paths(
    calibration: MarketCalibration,
    config: SimulationConfig,
) -> dict[str, np.ndarray]:
    """Generate correlated multi-year paths for EUA (EUR), EUR/TRY, EUR/USD, and USD/TRY.

    Uses a memory-light year-by-year sub-annual loop (`steps_per_year`, default 52) so:
    - Intra-year weekly averaging matches EU CBAM Art. 21 periodic auction pricing.
    - Student-t shocks are drawn at the matching weekly frequency (CLT applies naturally).
    - Balance-sheet FX revaluation can use year-end closing `*_spot` arrays (IAS 21).
    """
    config.validate()
    n_paths = config.n_paths
    n_years = len(config.years)
    steps = config.steps_per_year
    dt = 1.0 / steps
    sqrt_dt = float(np.sqrt(dt))
    rng = np.random.default_rng(config.seed)

    corr_mat = build_psd_corr(
        np.array(calibration.corr_matrix, dtype=float),
        override_eua_eurtry=config.stress_corr_eua_eurtry,
    )
    chol = np.linalg.cholesky(corr_mat)
    df = calibration.student_t_df_weekly if steps >= 12 else calibration.student_t_df

    drifts = np.array([config.eua_drift, config.eur_try_drift, config.eur_usd_drift], dtype=float)
    vols = np.array(
        [calibration.ann_vol_eua, calibration.ann_vol_eur_try, calibration.ann_vol_eur_usd],
        dtype=float,
    )
    spots = np.array(
        [calibration.spot_eua_eur, calibration.spot_eur_try, calibration.spot_eur_usd],
        dtype=float,
    )
    drift_adj = (drifts - 0.5 * vols**2) * dt
    vol_step = vols * sqrt_dt

    eua_eur = np.empty((n_paths, n_years), dtype=float)
    eur_try = np.empty((n_paths, n_years), dtype=float)
    eur_usd = np.empty((n_paths, n_years), dtype=float)
    usd_try = np.empty((n_paths, n_years), dtype=float)

    eua_eur_spot = np.empty((n_paths, n_years), dtype=float)
    eur_try_spot = np.empty((n_paths, n_years), dtype=float)
    eur_usd_spot = np.empty((n_paths, n_years), dtype=float)
    usd_try_spot = np.empty((n_paths, n_years), dtype=float)

    cum_log = np.zeros((n_paths, 3), dtype=float)

    for yr_idx in range(n_years):
        normals = rng.standard_normal((n_paths, steps, 3)) @ chol.T
        if config.distribution == "student_t":
            chi2 = rng.chisquare(df, size=(n_paths, steps, 1)) / df
            # Scale by sqrt((df - 2) / df) so marginal variance equals 1.0 under correlation L
            eps = (normals / np.sqrt(chi2)) * np.sqrt((df - 2.0) / df)
        else:
            eps = normals

        step_log_rets = drift_adj + vol_step * eps
        yr_cum_log = cum_log[:, None, :] + np.cumsum(step_log_rets, axis=1)
        cum_log = yr_cum_log[:, -1, :]

        levels = spots * np.exp(yr_cum_log)
        usd_try_steps = levels[:, :, 1] / levels[:, :, 2]

        eua_eur_spot[:, yr_idx] = levels[:, -1, 0]
        eur_try_spot[:, yr_idx] = levels[:, -1, 1]
        eur_usd_spot[:, yr_idx] = levels[:, -1, 2]
        usd_try_spot[:, yr_idx] = usd_try_steps[:, -1]

        if config.pricing_basis == "weekly_average":
            eua_eur[:, yr_idx] = np.mean(levels[:, :, 0], axis=1)
            eur_try[:, yr_idx] = np.mean(levels[:, :, 1], axis=1)
            eur_usd[:, yr_idx] = np.mean(levels[:, :, 2], axis=1)
            usd_try[:, yr_idx] = np.mean(usd_try_steps, axis=1)
        else:
            eua_eur[:, yr_idx] = eua_eur_spot[:, yr_idx]
            eur_try[:, yr_idx] = eur_try_spot[:, yr_idx]
            eur_usd[:, yr_idx] = eur_usd_spot[:, yr_idx]
            usd_try[:, yr_idx] = usd_try_spot[:, yr_idx]

    return {
        "eua_eur": eua_eur,
        "eur_try": eur_try,
        "eur_usd": eur_usd,
        "usd_try": usd_try,
        "eua_eur_spot": eua_eur_spot,
        "eur_try_spot": eur_try_spot,
        "eur_usd_spot": eur_usd_spot,
        "usd_try_spot": usd_try_spot,
    }


def _cvar_upper(values: np.ndarray, q: float = 0.95) -> float:
    """Expected value conditional on exceeding upper quantile q."""
    thresh = float(np.quantile(values, q))
    tail = values[values >= thresh]
    return float(np.mean(tail)) if len(tail) > 0 else thresh


def run_monte_carlo_with_samples(
    profile: CompanyProfile,
    calibration: MarketCalibration,
    config: SimulationConfig,
) -> tuple[SimulationResult, dict[str, np.ndarray]]:
    """Run stochastic CBAM-at-Risk simulation and return both metrics and raw path arrays."""
    profile.validate()
    config.validate()

    paths = simulate_market_paths(calibration, config)
    eua_paths = paths["eua_eur"]
    eur_try_paths = paths["eur_try"]
    eur_usd_paths = paths["eur_usd"]
    usd_try_paths = paths["usd_try"]
    eur_try_spot_paths = paths["eur_try_spot"]
    usd_try_spot_paths = paths["usd_try_spot"]

    spot_fx_to_ccy = (
        calibration.spot_eur_usd if profile.reporting_currency == "USD" else calibration.spot_eur_try
    )
    fx_debt_try_spot = (
        profile.fx_debt_usd * calibration.spot_usd_try + profile.fx_debt_eur * calibration.spot_eur_try
    )
    fx_share = (
        min(1.0, fx_debt_try_spot / max(profile.net_debt, profile.total_st_debt, 1.0))
        if (profile.reporting_currency == "TRY" and fx_debt_try_spot > 0)
        else 0.0
    )

    icr_base = profile.ebitda / profile.interest_expense if profile.interest_expense > 0 else 99.9
    term_base_denom = profile.interest_expense + profile.cpltd
    term_dscr_base = profile.ebitda / term_base_denom if term_base_denom > 0 else 99.9
    nd_ebitda_base = profile.net_debt / profile.ebitda if profile.ebitda > 0 else 99.9

    n_years = len(config.years)
    samples = {
        "cbam_eur": np.empty((config.n_paths, n_years), dtype=float),
        "cbam_ccy": np.empty((config.n_paths, n_years), dtype=float),
        "ebitda_erosion_pct": np.empty((config.n_paths, n_years), dtype=float),
        "icr": np.empty((config.n_paths, n_years), dtype=float),
        "term_dscr": np.empty((config.n_paths, n_years), dtype=float),
    }

    ever_icr_lt_1 = np.zeros(config.n_paths, dtype=bool)
    cash_remaining = np.full(config.n_paths, profile.cash_and_equivalents, dtype=float)
    ever_cash_exhausted = np.zeros(config.n_paths, dtype=bool)

    annual_metrics: list[YearRiskMetrics] = []

    for idx, year in enumerate(config.years):
        chargeable = chargeable_emissions_per_tonne(
            embedded_intensity=profile.embedded_intensity,
            year=year,
            eu_benchmark=profile.eu_benchmark,
            method=config.allocation_method,
        )
        tr_ets = float(config.tr_ets_price_eur_by_year.get(year, 0.0))

        net_static_eua = max(0.0, config.static_eua_eur - tr_ets)
        static_eur = profile.eu_export_tonnes * chargeable * net_static_eua * (1.0 - config.pass_through_pct)
        static_ccy = static_eur * spot_fx_to_ccy

        net_eua_y = np.maximum(0.0, eua_paths[:, idx] - tr_ets)
        cbam_eur_y = profile.eu_export_tonnes * chargeable * net_eua_y * (1.0 - config.pass_through_pct)
        fx_to_ccy_y = eur_usd_paths[:, idx] if profile.reporting_currency == "USD" else eur_try_paths[:, idx]
        cbam_ccy_y = cbam_eur_y * fx_to_ccy_y

        ebitda_post = profile.ebitda - cbam_ccy_y

        if config.fx_revalue_debt_interest and profile.reporting_currency == "TRY" and fx_debt_try_spot > 0:
            # P&L flow (interest) uses average annual FX; balance-sheet principal uses year-end spot (IAS 21).
            fx_debt_try_avg = (
                profile.fx_debt_usd * usd_try_paths[:, idx] + profile.fx_debt_eur * eur_try_paths[:, idx]
            )
            debt_mult_flow = (1.0 - fx_share) + fx_share * (fx_debt_try_avg / fx_debt_try_spot)
            fx_debt_try_end = (
                profile.fx_debt_usd * usd_try_spot_paths[:, idx] + profile.fx_debt_eur * eur_try_spot_paths[:, idx]
            )
            debt_mult_bs = (1.0 - fx_share) + fx_share * (fx_debt_try_end / fx_debt_try_spot)
            interest_eff = profile.interest_expense * debt_mult_flow
            cpltd_eff = profile.cpltd * debt_mult_bs
            net_debt_eff = profile.net_debt * debt_mult_bs
        else:
            interest_eff = np.full(config.n_paths, profile.interest_expense, dtype=float)
            cpltd_eff = np.full(config.n_paths, profile.cpltd, dtype=float)
            net_debt_eff = np.full(config.n_paths, profile.net_debt, dtype=float)

        icr_y = np.where(interest_eff > 0, ebitda_post / interest_eff, 99.9)
        term_denom = interest_eff + cpltd_eff
        term_dscr_y = np.where(term_denom > 0, ebitda_post / term_denom, 99.9)
        nd_ebitda_y = np.where(ebitda_post > 1.0, net_debt_eff / ebitda_post, 99.9)

        # Cumulative covenant breach and cash-buffer liquidity exhaustion tracking.
        ever_icr_lt_1 |= icr_y < 1.0
        shortfall_y = np.maximum(0.0, interest_eff - ebitda_post)
        ever_cash_exhausted |= shortfall_y > cash_remaining
        cash_remaining = np.maximum(0.0, cash_remaining - shortfall_y)

        erosion_pct_y = (
            (cbam_ccy_y / profile.ebitda) * 100.0
            if profile.ebitda > 0
            else np.zeros(config.n_paths, dtype=float)
        )

        samples["cbam_eur"][:, idx] = cbam_eur_y
        samples["cbam_ccy"][:, idx] = cbam_ccy_y
        samples["ebitda_erosion_pct"][:, idx] = erosion_pct_y
        samples["icr"][:, idx] = icr_y
        samples["term_dscr"][:, idx] = term_dscr_y

        cbam_ccy_p95 = float(np.quantile(cbam_ccy_y, 0.95))
        gap_p95_pct = ((cbam_ccy_p95 - static_ccy) / static_ccy * 100.0) if static_ccy > 0 else 0.0

        annual_metrics.append(
            YearRiskMetrics(
                year=year,
                phase_in_pct=CBAM_PHASE_IN[year] * 100.0,
                chargeable_tco2_per_t=chargeable,
                tr_ets_deduction_eur=tr_ets,
                static_cbam_eur=float(static_eur),
                static_cbam_ccy=float(static_ccy),
                cbam_eur_mean=float(np.mean(cbam_eur_y)),
                cbam_eur_p50=float(np.quantile(cbam_eur_y, 0.50)),
                cbam_eur_p95=float(np.quantile(cbam_eur_y, 0.95)),
                cbam_eur_p99=float(np.quantile(cbam_eur_y, 0.99)),
                cbam_eur_cvar95=_cvar_upper(cbam_eur_y, 0.95),
                cbam_ccy_mean=float(np.mean(cbam_ccy_y)),
                cbam_ccy_p50=float(np.quantile(cbam_ccy_y, 0.50)),
                cbam_ccy_p90=float(np.quantile(cbam_ccy_y, 0.90)),
                cbam_ccy_p95=cbam_ccy_p95,
                cbam_ccy_p99=float(np.quantile(cbam_ccy_y, 0.99)),
                cbam_ccy_cvar95=_cvar_upper(cbam_ccy_y, 0.95),
                underestimation_gap_p95_pct=float(gap_p95_pct),
                ebitda_post_p50=float(np.quantile(ebitda_post, 0.50)),
                ebitda_post_p95=float(np.quantile(ebitda_post, 0.05)),
                ebitda_erosion_pct_p50=float(np.quantile(erosion_pct_y, 0.50)),
                ebitda_erosion_pct_p95=float(np.quantile(erosion_pct_y, 0.95)),
                ebitda_erosion_pct_p99=float(np.quantile(erosion_pct_y, 0.99)),
                icr_baseline=float(icr_base),
                icr_p50=float(np.quantile(icr_y, 0.50)),
                icr_p05=float(np.quantile(icr_y, 0.05)),
                term_dscr_baseline=float(term_dscr_base),
                term_dscr_p50=float(np.quantile(term_dscr_y, 0.50)),
                term_dscr_p05=float(np.quantile(term_dscr_y, 0.05)),
                net_debt_to_ebitda_baseline=float(nd_ebitda_base),
                net_debt_to_ebitda_p50=float(np.quantile(nd_ebitda_y, 0.50)),
                net_debt_to_ebitda_p95=float(np.quantile(nd_ebitda_y, 0.95)),
                prob_icr_lt_1_5=float(np.mean(icr_y < 1.5)),
                prob_icr_lt_1_0=float(np.mean(icr_y < 1.0)),
                prob_term_dscr_lt_1_0=float(np.mean(term_dscr_y < 1.0)),
                prob_nd_ebitda_gt_3_5=float(np.mean((ebitda_post <= 1.0) | (nd_ebitda_y > 3.5))),
                prob_icr_lt_1_0_cum=float(np.mean(ever_icr_lt_1)),
                prob_liquidity_distress_cum=float(np.mean(ever_cash_exhausted)),
            )
        )

    result = SimulationResult(
        profile=profile,
        config=config,
        calibration=calibration,
        annual_metrics=annual_metrics,
    )
    return result, samples


def run_monte_carlo(
    profile: CompanyProfile,
    calibration: MarketCalibration,
    config: SimulationConfig,
) -> SimulationResult:
    """Run stochastic CBAM-at-Risk and credit-ratio stress simulation across config.years."""
    result, _ = run_monte_carlo_with_samples(profile, calibration, config)
    return result
