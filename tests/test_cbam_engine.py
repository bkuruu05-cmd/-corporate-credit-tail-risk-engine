"""Unit tests for the CBAM stochastic risk engine."""

from __future__ import annotations

import dataclasses
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from cbam_engine import (
    CBAM_PHASE_IN,
    EU_ETS_BENCHMARKS,
    SimulationConfig,
    build_custom_profile,
    build_psd_corr,
    calibrate_market_data,
    chargeable_emissions_per_tonne,
    compute_bank_credit_prescription,
    compute_break_even_pass_through,
    compute_carbon_hedge_curve,
    compute_max_green_capex_npv,
    load_verified_benchmarks,
    run_monte_carlo,
    run_monte_carlo_with_samples,
    simulate_market_paths,
)


class TestCBAMRules(unittest.TestCase):
    def test_phase_in_milestones(self) -> None:
        self.assertAlmostEqual(CBAM_PHASE_IN[2026], 0.025)
        self.assertAlmostEqual(CBAM_PHASE_IN[2030], 0.485)
        self.assertAlmostEqual(CBAM_PHASE_IN[2034], 1.000)

    def test_benchmark_adjusted_vs_linear(self) -> None:
        # In 2026 (97.5% free allocation shield): free_alloc = 0.975 * 1.328 = 1.2948
        chg_2026 = chargeable_emissions_per_tonne(2.1, 2026, 1.328, method="benchmark_adjusted")
        self.assertAlmostEqual(chg_2026, 2.1 - 0.975 * 1.328, places=6)

        # Cleaner producer below free-allocation shield pays 0 in 2026
        zero_2026 = chargeable_emissions_per_tonne(0.5, 2026, 1.328, method="benchmark_adjusted")
        self.assertEqual(zero_2026, 0.0)

        # In 2034 free allocation is zero -> both methods converge
        self.assertAlmostEqual(
            chargeable_emissions_per_tonne(1.87, 2034, 1.328, "benchmark_adjusted"),
            chargeable_emissions_per_tonne(1.87, 2034, 1.328, "linear_phase_in"),
            places=6,
        )

    def test_invalid_inputs_raise(self) -> None:
        with self.assertRaises(ValueError):
            chargeable_emissions_per_tonne(1.0, 2025, 1.0)
        with self.assertRaises(ValueError):
            chargeable_emissions_per_tonne(-0.1, 2026, 1.0)
        with self.assertRaises(ValueError):
            chargeable_emissions_per_tonne(1.0, 2026, 1.0, method="unknown")


class TestCalibrationAndSimulation(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.cal = calibrate_market_data(ROOT_DIR / "data" / "raw" / "market")
        cls.benchmarks = load_verified_benchmarks(
            ROOT_DIR / "data" / "processed" / "companies_2025_verified.json"
        )

    def test_calibration_sanity(self) -> None:
        self.assertGreater(self.cal.ann_vol_eua, 0.25)
        self.assertGreater(self.cal.ann_vol_eur_try, 0.10)
        self.assertTrue(4.0 <= self.cal.student_t_df <= 30.0)
        self.assertGreater(self.cal.overlap_days, 1200)
        eigvals = np.linalg.eigvalsh(np.array(self.cal.corr_matrix))
        self.assertTrue(np.all(eigvals > 0))

    def test_build_psd_corr_extreme_override(self) -> None:
        psd = build_psd_corr(np.array(self.cal.corr_matrix), override_eua_eurtry=0.95)
        eigvals = np.linalg.eigvalsh(psd)
        self.assertTrue(np.all(eigvals > 0))
        self.assertTrue(np.allclose(np.diag(psd), 1.0))

    def test_benchmarks_exclude_failed_cimsa(self) -> None:
        self.assertNotIn("CIMSA", self.benchmarks)
        self.assertEqual(
            set(self.benchmarks.keys()),
            {"EREGL", "KCAER", "IZMDC_CONSOLIDATED", "IZMDC_STEEL_SEGMENT"},
        )

    def test_fx_cross_rate_no_arbitrage_and_determinism(self) -> None:
        cfg = SimulationConfig(n_paths=1000, seed=123, distribution="student_t")
        p1 = simulate_market_paths(self.cal, cfg)
        p2 = simulate_market_paths(self.cal, cfg)
        # Exact machine-precision no-arbitrage holds on closing spot paths and annual 1-step paths.
        self.assertTrue(np.allclose(p1["usd_try_spot"], p1["eur_try_spot"] / p1["eur_usd_spot"]))
        self.assertTrue(np.array_equal(p1["eua_eur"], p2["eua_eur"]))

        cfg_1step = SimulationConfig(
            n_paths=1000, seed=123, distribution="student_t", steps_per_year=1, pricing_basis="year_end_spot"
        )
        p_1 = simulate_market_paths(self.cal, cfg_1step)
        self.assertTrue(np.allclose(p_1["usd_try"], p_1["eur_try"] / p_1["eur_usd"]))

    def test_student_t_fatter_tails_than_gaussian(self) -> None:
        # 1) Multivariate Student-t copula produces strictly more joint upper-tail shocks
        #    than Gaussian copula even at zero linear correlation (positive tail dependence).
        cfg_t0 = SimulationConfig(
            n_paths=10_000,
            seed=7,
            distribution="student_t",
            steps_per_year=1,
            pricing_basis="year_end_spot",
            stress_corr_eua_eurtry=0.0,
        )
        cfg_g0 = dataclasses.replace(cfg_t0, distribution="gaussian")
        pt = simulate_market_paths(self.cal, cfg_t0)
        pg = simulate_market_paths(self.cal, cfg_g0)
        q95_eua_t = np.quantile(pt["eua_eur_spot"][:, 0], 0.95)
        q95_fx_t = np.quantile(pt["eur_try_spot"][:, 0], 0.95)
        q95_eua_g = np.quantile(pg["eua_eur_spot"][:, 0], 0.95)
        q95_fx_g = np.quantile(pg["eur_try_spot"][:, 0], 0.95)
        joint_t = int(np.sum((pt["eua_eur_spot"][:, 0] >= q95_eua_t) & (pt["eur_try_spot"][:, 0] >= q95_fx_t)))
        joint_g = int(np.sum((pg["eua_eur_spot"][:, 0] >= q95_eua_g) & (pg["eur_try_spot"][:, 0] >= q95_fx_g)))
        self.assertGreater(joint_t, joint_g)

        # 2) CLT check: 52-step weekly Student-t eliminates explosive 9-year annual df=4 CVaR95.
        profile = self.benchmarks["EREGL"]
        cfg_annual_t = SimulationConfig(
            n_paths=8_000, seed=7, distribution="student_t", steps_per_year=1, pricing_basis="year_end_spot"
        )
        cfg_weekly_t = SimulationConfig(
            n_paths=8_000, seed=7, distribution="student_t", steps_per_year=52, pricing_basis="year_end_spot"
        )
        res_ann = run_monte_carlo(profile, self.cal, cfg_annual_t)
        res_wk = run_monte_carlo(profile, self.cal, cfg_weekly_t)
        self.assertLess(res_wk.annual_metrics[-1].cbam_eur_cvar95, res_ann.annual_metrics[-1].cbam_eur_cvar95)

    def test_weekly_average_asian_effect_lowers_p95(self) -> None:
        profile = self.benchmarks["EREGL"]
        cfg_avg = SimulationConfig(n_paths=5_000, seed=42, steps_per_year=52, pricing_basis="weekly_average")
        cfg_spot = SimulationConfig(n_paths=5_000, seed=42, steps_per_year=52, pricing_basis="year_end_spot")
        res_avg = run_monte_carlo(profile, self.cal, cfg_avg)
        res_spot = run_monte_carlo(profile, self.cal, cfg_spot)
        # 2026 (idx 0) and 2030 (idx 4): intra-year averaging strictly lowers P95 vs year-end spot.
        for idx in (0, 4):
            self.assertLess(res_avg.annual_metrics[idx].cbam_eur_p95, res_spot.annual_metrics[idx].cbam_eur_p95)

    def test_empirical_tail_dependence_stats(self) -> None:
        self.assertEqual(self.cal.joint_95_shock_days, 9)
        self.assertLess(self.cal.tail_dep_pvalue, 0.01)
        self.assertTrue(4.5 <= self.cal.student_t_df_weekly <= 30.0)

    def test_module_c_monotonicity_and_zero_boundaries(self) -> None:
        base_kw = dict(
            company_id="TEST_CUSTOM",
            company_name="Test Custom",
            sector_preset="steel_eaf",
            reporting_currency="TRY",
            ebitda=500_000_000.0,
            revenue=4_000_000_000.0,
            net_debt=1_000_000_000.0,
            interest_expense=200_000_000.0,
            cpltd=100_000_000.0,
            total_st_debt=400_000_000.0,
            eu_export_tonnes=100_000.0,
            embedded_intensity=0.80,
            eu_benchmark_override=EU_ETS_BENCHMARKS["eaf_carbon_steel"],
        )
        p_low = build_custom_profile(**base_kw)
        p_high_vol = build_custom_profile(**{**base_kw, "eu_export_tonnes": 200_000.0})

        cfg = SimulationConfig(n_paths=1000, seed=99)
        res_low = run_monte_carlo(p_low, self.cal, cfg)
        res_high = run_monte_carlo(p_high_vol, self.cal, cfg)
        self.assertGreater(res_high.annual_metrics[-1].cbam_eur_p95, res_low.annual_metrics[-1].cbam_eur_p95)

        # Full cost pass-through zeroes CBAM liability
        cfg_pt100 = SimulationConfig(n_paths=500, seed=99, pass_through_pct=1.0)
        res_pt = run_monte_carlo(p_low, self.cal, cfg_pt100)
        self.assertEqual(res_pt.annual_metrics[-1].cbam_ccy_p95, 0.0)

        # Negative post-CBAM EBITDA triggers leverage breach rather than negative ratio
        p_distressed = build_custom_profile(
            **{**base_kw, "ebitda": 10_000_000.0, "eu_export_tonnes": 500_000.0, "embedded_intensity": 2.0}
        )
        res_dist = run_monte_carlo(p_distressed, self.cal, SimulationConfig(n_paths=500, seed=99))
        self.assertEqual(res_dist.annual_metrics[-1].prob_nd_ebitda_gt_3_5, 1.0)

    def test_run_monte_carlo_with_samples_consistency(self) -> None:
        profile = self.benchmarks["KCAER"]
        cfg = SimulationConfig(n_paths=1200, seed=55)
        res_plain = run_monte_carlo(profile, self.cal, cfg)
        res_samp, samples = run_monte_carlo_with_samples(profile, self.cal, cfg)
        expected_shape = (cfg.n_paths, len(cfg.years))
        for key in ("cbam_eur", "cbam_ccy", "ebitda_erosion_pct", "icr", "term_dscr"):
            self.assertIn(key, samples)
            self.assertEqual(samples[key].shape, expected_shape)
        self.assertAlmostEqual(
            res_plain.annual_metrics[-1].cbam_ccy_p95,
            res_samp.annual_metrics[-1].cbam_ccy_p95,
            places=6,
        )
        self.assertAlmostEqual(
            float(np.quantile(samples["cbam_ccy"][:, -1], 0.95)),
            res_samp.annual_metrics[-1].cbam_ccy_p95,
            places=6,
        )


class TestFinancialAdvisor(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.cal = calibrate_market_data(ROOT_DIR / "data" / "raw" / "market")
        cls.benchmarks = load_verified_benchmarks(
            ROOT_DIR / "data" / "processed" / "companies_2025_verified.json"
        )
        cls.cfg = SimulationConfig(n_paths=2000, seed=42)

    def test_break_even_pass_through_statuses(self) -> None:
        # SAFE: low exposure relative to EBITDA headroom
        p_safe = self.benchmarks["IZMDC_CONSOLIDATED"]
        rx_safe = compute_break_even_pass_through(p_safe, self.cal, self.cfg, year=2026, icr_target=1.2)
        self.assertEqual(rx_safe.status, "SAFE")
        self.assertEqual(rx_safe.required_pass_through_pct, 0.0)

        # ACTION_REQUIRED: EREGL 2030 needs pass-through to keep ICR >= 1.5x at P95
        p_eregl = self.benchmarks["EREGL"]
        rx_act = compute_break_even_pass_through(p_eregl, self.cal, self.cfg, year=2030, icr_target=1.5)
        self.assertEqual(rx_act.status, "ACTION_REQUIRED")
        self.assertIsNotNone(rx_act.required_pass_through_pct)
        self.assertTrue(0.0 < rx_act.required_pass_through_pct <= 100.0)

        # PRE_EXISTING_STRESS: IZMDC steel segment baseline ICR (~0.19x) < 1.5x
        p_steel = self.benchmarks["IZMDC_STEEL_SEGMENT"]
        rx_pre = compute_break_even_pass_through(p_steel, self.cal, self.cfg, year=2030, icr_target=1.5)
        self.assertEqual(rx_pre.status, "PRE_EXISTING_STRESS")
        self.assertIsNone(rx_pre.required_pass_through_pct)

    def test_carbon_hedge_curve_reduces_p95_risk(self) -> None:
        p_eregl = self.benchmarks["EREGL"]
        hx = compute_carbon_hedge_curve(p_eregl, self.cal, self.cfg, year=2030, icr_target=1.5)
        self.assertEqual(len(hx.curve), 11)
        self.assertLess(hx.p95_full_hedge_ccy, hx.p95_unhedged_ccy)
        self.assertGreater(hx.p95_reduction_at_100_pct, 0.0)

    def test_max_green_capex_npv_wacc_monotonicity(self) -> None:
        p_eregl = self.benchmarks["EREGL"]
        gx_low = compute_max_green_capex_npv(p_eregl, self.cal, self.cfg, reduction_pct=0.25, wacc=0.06)
        gx_high = compute_max_green_capex_npv(p_eregl, self.cal, self.cfg, reduction_pct=0.25, wacc=0.14)
        self.assertGreater(gx_low.max_capex_npv_p50_ccy, 0.0)
        self.assertGreater(gx_low.max_capex_npv_p50_ccy, gx_high.max_capex_npv_p50_ccy)
        self.assertGreater(gx_low.max_capex_npv_p95_ccy, gx_low.max_capex_npv_p50_ccy)

    def test_bank_credit_prescription_lgd_scaling_and_zero_floor(self) -> None:
        # Full pass-through eliminates CBAM shock -> exact 0 bps spread adjustment
        cfg_pt100 = dataclasses.replace(self.cfg, pass_through_pct=1.0)
        bx_zero = compute_bank_credit_prescription(
            self.benchmarks["KCAER"], self.cal, cfg_pt100, year=2026, lgd=0.45
        )
        self.assertEqual(bx_zero.spread_adjustment_bps, 0.0)

        # Low-leverage KCAER in 2026 has minimal tail spread (< 25 bps)
        bx_kcaer = compute_bank_credit_prescription(
            self.benchmarks["KCAER"], self.cal, self.cfg, year=2026, lgd=0.45
        )
        self.assertLess(bx_kcaer.spread_adjustment_bps, 25.0)

        # Stressed EREGL in 2034 -> positive delta_pd scales linearly with LGD
        bx_l40 = compute_bank_credit_prescription(
            self.benchmarks["EREGL"], self.cal, self.cfg, year=2034, lgd=0.40
        )
        bx_l80 = compute_bank_credit_prescription(
            self.benchmarks["EREGL"], self.cal, self.cfg, year=2034, lgd=0.80
        )
        self.assertGreater(bx_l40.spread_adjustment_bps, 0.0)
        self.assertAlmostEqual(bx_l80.spread_adjustment_bps, bx_l40.spread_adjustment_bps * 2.0, places=4)
        self.assertGreaterEqual(bx_l40.sll_spread_saving_bps, 0.0)

    def test_cash_buffer_reduces_liquidity_distress_and_annualized_spread(self) -> None:
        eregl = self.benchmarks["EREGL"]
        self.assertGreater(eregl.cash_and_equivalents, 2_000_000_000.0)
        bx_cash = compute_bank_credit_prescription(eregl, self.cal, self.cfg, year=2034, lgd=0.45)
        self.assertEqual(bx_cash.horizon_years, 9)
        self.assertLess(bx_cash.liquidity_spread_bps, bx_cash.spread_adjustment_bps)

        # With zero cash buffer, liquidity distress equals covenant breach probability.
        eregl_nocash = dataclasses.replace(eregl, cash_and_equivalents=0.0)
        bx_nocash = compute_bank_credit_prescription(eregl_nocash, self.cal, self.cfg, year=2034, lgd=0.45)
        self.assertAlmostEqual(bx_nocash.liquidity_spread_bps, bx_nocash.spread_adjustment_bps, places=4)


if __name__ == "__main__":
    unittest.main()
