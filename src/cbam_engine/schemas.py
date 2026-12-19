"""Typed dataclasses and validation rules for the CBAM stochastic risk engine."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class CompanyProfile:
    """Financial, debt-service, and CBAM exposure profile for a corporate borrower."""

    company_id: str
    company_name: str
    sector: str
    reporting_currency: str  # "USD" or "TRY"
    ebitda: float
    revenue: float
    net_debt: float
    interest_expense: float
    cpltd: float
    total_st_debt: float
    eu_export_tonnes: float
    embedded_intensity: float
    eu_benchmark: float
    fx_debt_usd: float = 0.0
    fx_debt_eur: float = 0.0
    cash_and_equivalents: float = 0.0
    source_tag: str = "custom"
    scope_note: str = ""

    def validate(self) -> None:
        """Raise ValueError when core modeling bounds are violated."""
        if self.reporting_currency not in {"USD", "TRY"}:
            raise ValueError(f"reporting_currency must be 'USD' or 'TRY', got {self.reporting_currency!r}")
        for name, val in (
            ("revenue", self.revenue),
            ("interest_expense", self.interest_expense),
            ("cpltd", self.cpltd),
            ("total_st_debt", self.total_st_debt),
            ("eu_export_tonnes", self.eu_export_tonnes),
            ("embedded_intensity", self.embedded_intensity),
            ("eu_benchmark", self.eu_benchmark),
            ("fx_debt_usd", self.fx_debt_usd),
            ("fx_debt_eur", self.fx_debt_eur),
            ("cash_and_equivalents", self.cash_and_equivalents),
        ):
            if val < 0:
                raise ValueError(f"{name} must be non-negative, got {val}")


@dataclass(frozen=True)
class MarketCalibration:
    """Empirical market parameters calibrated from ECB FX and CO2.L EUA history."""

    spot_eua_eur: float
    spot_eur_try: float
    spot_eur_usd: float
    spot_usd_try: float
    ann_vol_eua: float
    ann_vol_eur_try: float
    ann_vol_eur_usd: float
    corr_matrix: list[list[float]]  # order: [eua_eur, eur_try, eur_usd]
    empirical_drift: list[float]
    student_t_df: float
    overlap_days: int
    fx_date: str
    eua_date: str
    student_t_df_weekly: float = 6.0
    joint_95_shock_days: int = 0
    expected_indep_95_days: float = 0.0
    empirical_upper_tail_dep_95: float = 0.0
    tail_dep_pvalue: float = 1.0


@dataclass(frozen=True)
class SimulationConfig:
    """Scenario and Monte Carlo engine configuration."""

    years: tuple[int, ...] = (2026, 2027, 2028, 2029, 2030, 2031, 2032, 2033, 2034)
    n_paths: int = 10_000
    seed: int = 42
    distribution: str = "student_t"  # "student_t" | "gaussian"
    allocation_method: str = "benchmark_adjusted"  # "benchmark_adjusted" | "linear_phase_in"
    pass_through_pct: float = 0.0
    tr_ets_price_eur_by_year: dict[int, float] = field(default_factory=dict)
    static_eua_eur: float = 80.0
    eua_drift: float = 0.0
    eur_try_drift: float = 0.0
    eur_usd_drift: float = 0.0
    stress_corr_eua_eurtry: float | None = None
    fx_revalue_debt_interest: bool = False
    steps_per_year: int = 52
    pricing_basis: str = "weekly_average"  # "weekly_average" | "year_end_spot"

    def validate(self) -> None:
        """Raise ValueError on invalid simulation configuration."""
        if self.n_paths < 100:
            raise ValueError(f"n_paths must be >= 100, got {self.n_paths}")
        if self.distribution not in {"student_t", "gaussian"}:
            raise ValueError(f"Invalid distribution: {self.distribution!r}")
        if self.allocation_method not in {"benchmark_adjusted", "linear_phase_in"}:
            raise ValueError(f"Invalid allocation_method: {self.allocation_method!r}")
        if not 0.0 <= self.pass_through_pct <= 1.0:
            raise ValueError(f"pass_through_pct must be in [0, 1], got {self.pass_through_pct}")
        if self.static_eua_eur < 0:
            raise ValueError("static_eua_eur must be non-negative.")
        if self.stress_corr_eua_eurtry is not None and not -0.99 <= self.stress_corr_eua_eurtry <= 0.99:
            raise ValueError("stress_corr_eua_eurtry must be within [-0.99, 0.99].")
        if self.steps_per_year < 1:
            raise ValueError(f"steps_per_year must be >= 1, got {self.steps_per_year}")
        if self.pricing_basis not in {"weekly_average", "year_end_spot"}:
            raise ValueError(f"Invalid pricing_basis: {self.pricing_basis!r}")


@dataclass(frozen=True)
class YearRiskMetrics:
    """Stochastic CBAM and credit-risk summary statistics for one calendar year."""

    year: int
    phase_in_pct: float
    chargeable_tco2_per_t: float
    tr_ets_deduction_eur: float
    static_cbam_eur: float
    static_cbam_ccy: float
    cbam_eur_mean: float
    cbam_eur_p50: float
    cbam_eur_p95: float
    cbam_eur_p99: float
    cbam_eur_cvar95: float
    cbam_ccy_mean: float
    cbam_ccy_p50: float
    cbam_ccy_p90: float
    cbam_ccy_p95: float
    cbam_ccy_p99: float
    cbam_ccy_cvar95: float
    underestimation_gap_p95_pct: float
    ebitda_post_p50: float
    ebitda_post_p95: float
    ebitda_erosion_pct_p50: float
    ebitda_erosion_pct_p95: float
    ebitda_erosion_pct_p99: float
    icr_baseline: float
    icr_p50: float
    icr_p05: float
    term_dscr_baseline: float
    term_dscr_p50: float
    term_dscr_p05: float
    net_debt_to_ebitda_baseline: float
    net_debt_to_ebitda_p50: float
    net_debt_to_ebitda_p95: float
    prob_icr_lt_1_5: float
    prob_icr_lt_1_0: float
    prob_term_dscr_lt_1_0: float
    prob_nd_ebitda_gt_3_5: float
    prob_icr_lt_1_0_cum: float = 0.0
    prob_liquidity_distress_cum: float = 0.0


@dataclass(frozen=True)
class SimulationResult:
    """Container pairing a company profile, scenario config, and simulated annual metrics."""

    profile: CompanyProfile
    config: SimulationConfig
    calibration: MarketCalibration
    annual_metrics: list[YearRiskMetrics]
