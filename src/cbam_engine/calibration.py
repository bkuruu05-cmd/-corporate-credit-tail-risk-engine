"""Empirical calibration of EUA carbon prices and ECB FX co-movements."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from .schemas import MarketCalibration

TRADING_DAYS_PER_YEAR = 252.0


def build_psd_corr(corr_matrix: np.ndarray, override_eua_eurtry: float | None = None) -> np.ndarray:
    """Return a valid PSD 3x3 correlation matrix with unit diagonal.

    Optionally overrides corr(eua_eur, eur_try) at index (0, 1)/(1, 0) for stress regimes,
    and projects non-PSD matrices onto the nearest positive semi-definite cone.
    """
    mat = np.array(corr_matrix, dtype=float, copy=True)
    if mat.shape != (3, 3):
        raise ValueError(f"Expected 3x3 correlation matrix, got {mat.shape}")
    if override_eua_eurtry is not None:
        mat[0, 1] = float(override_eua_eurtry)
        mat[1, 0] = float(override_eua_eurtry)

    mat = 0.5 * (mat + mat.T)
    eigvals, eigvecs = np.linalg.eigh(mat)
    if np.min(eigvals) < 1e-8:
        eigvals = np.maximum(eigvals, 1e-8)
        mat = eigvecs @ np.diag(eigvals) @ eigvecs.T
        inv_std = 1.0 / np.sqrt(np.diag(mat))
        mat = mat * np.outer(inv_std, inv_std)
        mat = 0.5 * (mat + mat.T)
    np.fill_diagonal(mat, 1.0)
    return mat


def calibrate_market_data(market_dir: Path) -> MarketCalibration:
    """Calibrate spot prices, annualized volatilities, correlations, and Student-t tail df."""
    fx_path = market_dir / "fx_ecb_daily.csv"
    eua_path = market_dir / "eua_daily.csv"

    fx = pd.read_csv(fx_path, parse_dates=["date"]).sort_values("date")
    eua = pd.read_csv(eua_path, parse_dates=["date"]).sort_values("date")

    merged = (
        pd.merge(fx[["date", "eur_try", "eur_usd", "usd_try"]], eua[["date", "eua_eur"]], on="date", how="inner")
        .dropna()
        .sort_values("date")
        .reset_index(drop=True)
    )
    if len(merged) < 252:
        raise ValueError(f"Insufficient overlapping market history: {len(merged)} rows")

    cols = ["eua_eur", "eur_try", "eur_usd"]
    log_rets = np.log(merged[cols] / merged[cols].shift(1)).dropna()

    ann_vols = (log_rets.std(ddof=1) * np.sqrt(TRADING_DAYS_PER_YEAR)).to_dict()
    corr_df = log_rets.corr()
    drift = (log_rets.mean() * TRADING_DAYS_PER_YEAR).tolist()

    # Fit Student-t degrees of freedom per standardized daily log-return series; clip to [4, 30]
    # so second moments df/(df-2) remain finite and tail thickness stays empirically grounded.
    fitted_dfs: list[float] = []
    for c in cols:
        series = log_rets[c].to_numpy(dtype=float)
        z = (series - np.mean(series)) / np.std(series, ddof=1)
        df_hat, _, _ = stats.t.fit(z)
        fitted_dfs.append(float(df_hat))
    student_t_df = float(np.clip(np.median(fitted_dfs), 4.0, 30.0))

    # Non-overlapping 5-trading-day weekly log-returns for sub-annual CLT-consistent Student-t df.
    weekly_prices = merged.iloc[::5][cols]
    weekly_rets = np.log(weekly_prices / weekly_prices.shift(1)).dropna()
    weekly_dfs: list[float] = []
    for c in cols:
        series_w = weekly_rets[c].to_numpy(dtype=float)
        z_w = (series_w - np.mean(series_w)) / np.std(series_w, ddof=1)
        df_hat_w, _, _ = stats.t.fit(z_w)
        weekly_dfs.append(float(df_hat_w))
    student_t_df_weekly = float(np.clip(np.median(weekly_dfs), 4.5, 30.0))

    # Empirical upper-tail co-exceedance diagnostics for EUA and EUR/TRY at 95th percentile.
    q95_eua = float(np.quantile(log_rets["eua_eur"], 0.95))
    q95_fx = float(np.quantile(log_rets["eur_try"], 0.95))
    eua_hi = log_rets["eua_eur"] >= q95_eua
    fx_hi = log_rets["eur_try"] >= q95_fx
    joint_95 = int(np.sum(eua_hi & fx_hi))
    expected_indep = float(len(log_rets) * 0.05 * 0.05)
    emp_tail_dep = float(joint_95 / max(1, int(np.sum(eua_hi))))
    tail_dep_p = float(stats.binomtest(joint_95, len(log_rets), 0.0025, alternative="greater").pvalue)

    latest_fx = fx.iloc[-1]
    latest_eua = eua.iloc[-1]

    return MarketCalibration(
        spot_eua_eur=float(latest_eua["eua_eur"]),
        spot_eur_try=float(latest_fx["eur_try"]),
        spot_eur_usd=float(latest_fx["eur_usd"]),
        spot_usd_try=float(latest_fx["usd_try"]),
        ann_vol_eua=float(ann_vols["eua_eur"]),
        ann_vol_eur_try=float(ann_vols["eur_try"]),
        ann_vol_eur_usd=float(ann_vols["eur_usd"]),
        corr_matrix=corr_df.to_numpy(dtype=float).tolist(),
        empirical_drift=[float(x) for x in drift],
        student_t_df=student_t_df,
        overlap_days=int(len(log_rets)),
        fx_date=str(latest_fx["date"].date()),
        eua_date=str(latest_eua["date"].date()),
        student_t_df_weekly=student_t_df_weekly,
        joint_95_shock_days=joint_95,
        expected_indep_95_days=expected_indep,
        empirical_upper_tail_dep_95=emp_tail_dep,
        tail_dep_pvalue=tail_dep_p,
    )
