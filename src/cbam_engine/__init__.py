"""CBAM Stochastic Credit-Risk & Financial Decision Engine package."""

from .advisor import (
    BankCreditPrescription,
    GreenCapexPrescription,
    HedgePoint,
    HedgePrescription,
    PassThroughPrescription,
    compute_bank_credit_prescription,
    compute_break_even_pass_through,
    compute_carbon_hedge_curve,
    compute_max_green_capex_npv,
)
from .benchmarks import build_custom_profile, load_verified_benchmarks
from .calibration import build_psd_corr, calibrate_market_data
from .cbam_rules import CBAM_PHASE_IN, EU_ETS_BENCHMARKS, chargeable_emissions_per_tonne
from .schemas import (
    CompanyProfile,
    MarketCalibration,
    SimulationConfig,
    SimulationResult,
    YearRiskMetrics,
)
from .simulator import run_monte_carlo, run_monte_carlo_with_samples, simulate_market_paths

__all__ = [
    "BankCreditPrescription",
    "CBAM_PHASE_IN",
    "CompanyProfile",
    "EU_ETS_BENCHMARKS",
    "GreenCapexPrescription",
    "HedgePoint",
    "HedgePrescription",
    "MarketCalibration",
    "PassThroughPrescription",
    "SimulationConfig",
    "SimulationResult",
    "YearRiskMetrics",
    "build_custom_profile",
    "build_psd_corr",
    "calibrate_market_data",
    "chargeable_emissions_per_tonne",
    "compute_bank_credit_prescription",
    "compute_break_even_pass_through",
    "compute_carbon_hedge_curve",
    "compute_max_green_capex_npv",
    "load_verified_benchmarks",
    "run_monte_carlo",
    "run_monte_carlo_with_samples",
    "simulate_market_paths",
]
