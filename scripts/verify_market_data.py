import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[1]
MARKET_DIR = ROOT_DIR / "data" / "raw" / "market"


def main():
    fx = pd.read_csv(MARKET_DIR / "fx_ecb_daily.csv", parse_dates=["date"]).sort_values("date")
    eua = pd.read_csv(MARKET_DIR / "eua_daily.csv", parse_dates=["date"]).sort_values("date")

    print("=== FX ECB DAILY ===")
    print(f"Rows: {len(fx)}, Date range: {fx['date'].min().date()} -> {fx['date'].max().date()}")
    print("Missing values:", fx.isna().sum().to_dict())
    print("Latest row:", fx.iloc[-1].to_dict())

    print("\n=== EUA DAILY (CO2.L, EUR) ===")
    print(f"Rows: {len(eua)}, Date range: {eua['date'].min().date()} -> {eua['date'].max().date()}")
    print("Missing values:", eua.isna().sum().to_dict())
    print(
        f"Min: {eua['eua_eur'].min():.2f}, Max: {eua['eua_eur'].max():.2f}, "
        f"Mean: {eua['eua_eur'].mean():.2f}, Latest: {eua.iloc[-1]['eua_eur']:.2f} "
        f"({eua.iloc[-1]['date'].date()})"
    )

    merged = pd.merge(fx, eua[["date", "eua_eur"]], on="date", how="inner").dropna().sort_values("date")
    for col in ["eua_eur", "eur_try", "eur_usd", "usd_try"]:
        merged[f"ret_{col}"] = np.log(merged[col] / merged[col].shift(1))
    rets = merged[["ret_eua_eur", "ret_eur_try", "ret_eur_usd", "ret_usd_try"]].dropna()

    ann_vol = (rets.std() * np.sqrt(252)).to_dict()
    corr = rets.corr().round(4)

    q95_eua = rets["ret_eua_eur"].quantile(0.95)
    q95_fx = rets["ret_eur_try"].quantile(0.95)
    joint_tail = int(((rets["ret_eua_eur"] >= q95_eua) & (rets["ret_eur_try"] >= q95_fx)).sum())

    summary = {
        "fx_rows": int(len(fx)),
        "fx_start": str(fx["date"].min().date()),
        "fx_end": str(fx["date"].max().date()),
        "eua_rows": int(len(eua)),
        "eua_start": str(eua["date"].min().date()),
        "eua_end": str(eua["date"].max().date()),
        "eua_source": "Yahoo Finance CO2.L (SparkChange Physical Carbon EUA ETC, EUR)",
        "eua_min_eur": round(float(eua["eua_eur"].min()), 4),
        "eua_max_eur": round(float(eua["eua_eur"].max()), 4),
        "eua_latest_eur": round(float(eua.iloc[-1]["eua_eur"]), 4),
        "fx_latest": {
            "date": str(fx.iloc[-1]["date"].date()),
            "eur_try": round(float(fx.iloc[-1]["eur_try"]), 4),
            "eur_usd": round(float(fx.iloc[-1]["eur_usd"]), 4),
            "usd_try": round(float(fx.iloc[-1]["usd_try"]), 4),
        },
        "overlap_return_days": int(len(rets)),
        "annualized_volatility": {k.replace("ret_", ""): round(float(v), 4) for k, v in ann_vol.items()},
        "correlation_matrix": {
            r.replace("ret_", ""): {c.replace("ret_", ""): float(corr.loc[r, c]) for c in corr.columns}
            for r in corr.index
        },
        "joint_95pct_shock_days": joint_tail,
    }
    (MARKET_DIR / "market_verification_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    print("\n=== OVERLAP RETURN STATS ===")
    print("Overlap days:", len(rets))
    print("Annualized volatility:", summary["annualized_volatility"])
    print("Correlation matrix:\n", corr)
    print("Joint >=95th pct shock days (EUA & EUR/TRY):", joint_tail)


if __name__ == "__main__":
    main()
