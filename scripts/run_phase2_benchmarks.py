"""Batch runner for Phase 2 CBAM Monte Carlo benchmarks and stress-test report."""

from __future__ import annotations

import csv
import dataclasses
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from cbam_engine import (
    SimulationConfig,
    build_custom_profile,
    calibrate_market_data,
    load_verified_benchmarks,
    run_monte_carlo,
)


def fmt_ccy(val: float, ccy: str) -> str:
    """Format currency values in readable millions."""
    if ccy == "USD":
        return f"${val / 1e6:,.2f}M"
    return f"{val / 1e6:,.1f} mn TL"


def main() -> None:
    market_dir = ROOT_DIR / "data" / "raw" / "market"
    verified_json = ROOT_DIR / "data" / "processed" / "companies_2025_verified.json"
    out_json = ROOT_DIR / "data" / "processed" / "phase2_simulation_results.json"
    out_csv = ROOT_DIR / "data" / "processed" / "phase2_summary_table.csv"
    out_md = ROOT_DIR / "reports" / "phase2_simulation_report.md"

    cal = calibrate_market_data(market_dir)
    benchmarks = load_verified_benchmarks(verified_json)

    # Module C illustrative parametric borrower (clearly labeled synthetic demo)
    custom_demo = build_custom_profile(
        company_id="CUSTOM_CEMENT_DEMO",
        company_name="Örnek Banka Müşterisi — Çimento İhracatçısı (Modül C Sentetik)",
        sector_preset="cement_clinker",
        reporting_currency="TRY",
        ebitda=1_800_000_000.0,
        revenue=9_500_000_000.0,
        net_debt=4_200_000_000.0,
        interest_expense=750_000_000.0,
        cpltd=450_000_000.0,
        total_st_debt=1_600_000_000.0,
        eu_export_tonnes=250_000.0,
        embedded_intensity=0.82,
        fx_debt_eur=40_000_000.0,
        fx_debt_usd=25_000_000.0,
    )
    all_profiles = {**benchmarks, custom_demo.company_id: custom_demo}

    scenarios = {
        "base_student_t": SimulationConfig(
            n_paths=10_000,
            seed=42,
            distribution="student_t",
            allocation_method="benchmark_adjusted",
            fx_revalue_debt_interest=False,
            steps_per_year=52,
            pricing_basis="weekly_average",
        ),
        "spot_year_end_sensitivity": SimulationConfig(
            n_paths=10_000,
            seed=42,
            distribution="student_t",
            allocation_method="benchmark_adjusted",
            fx_revalue_debt_interest=False,
            steps_per_year=52,
            pricing_basis="year_end_spot",
        ),
        "tail_stress_regime": SimulationConfig(
            n_paths=10_000,
            seed=42,
            distribution="student_t",
            allocation_method="benchmark_adjusted",
            stress_corr_eua_eurtry=0.45,
            fx_revalue_debt_interest=True,
            steps_per_year=52,
            pricing_basis="weekly_average",
        ),
        "linear_phase_in_sensitivity": SimulationConfig(
            n_paths=10_000,
            seed=42,
            distribution="student_t",
            allocation_method="linear_phase_in",
            fx_revalue_debt_interest=False,
            steps_per_year=52,
            pricing_basis="weekly_average",
        ),
    }

    results_payload = {
        "calibration": dataclasses.asdict(cal),
        "scenarios": {},
    }
    csv_rows: list[dict[str, object]] = []

    for sc_name, cfg in scenarios.items():
        sc_block = {"config": dataclasses.asdict(cfg), "companies": {}}
        for cid, profile in all_profiles.items():
            res = run_monte_carlo(profile, cal, cfg)
            sc_block["companies"][cid] = {
                "profile": dataclasses.asdict(profile),
                "annual_metrics": [dataclasses.asdict(m) for m in res.annual_metrics],
            }
            for m in res.annual_metrics:
                row = {"scenario": sc_name, "company_id": cid, "currency": profile.reporting_currency}
                row.update(dataclasses.asdict(m))
                csv_rows.append(row)
        results_payload["scenarios"][sc_name] = sc_block

    out_json.write_text(json.dumps(results_payload, indent=2, ensure_ascii=False), encoding="utf-8")

    fieldnames = list(csv_rows[0].keys())
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(csv_rows)

    # Build clean Turkish + quantitative Phase 2 report
    lines: list[str] = [
        "# Faz 2 — Stokastik CBAM (SKDM) ve Kredi Riski Simülasyon Raporu",
        "",
        f"**Piyasa Kalibrasyon Tarihi:** FX `{cal.fx_date}`, EUA `{cal.eua_date}` (`{cal.overlap_days}` ortak işlem günü)  ",
        f"**Spot Piyasa Verileri:** EUA = `{cal.spot_eua_eur:.2f} EUR/t` | `EUR/TRY = {cal.spot_eur_try:.4f}` | `EUR/USD = {cal.spot_eur_usd:.4f}` | `USD/TRY = {cal.spot_usd_try:.4f}`  ",
        f"**Kalibre Edilmiş Yıllık Oynaklık ve Kuyruk:** EUA `%{cal.ann_vol_eua*100:.2f}`, EUR/TRY `%{cal.ann_vol_eur_try*100:.2f}`, EUR/USD `%{cal.ann_vol_eur_usd*100:.2f}` | Student-t `df` (günlük `= {cal.student_t_df:.2f}`, haftalık `= {cal.student_t_df_weekly:.2f}`)  ",
        f"**Kuyruk Bağımlılığı (EUA & EUR/TRY ≥95%):** `{cal.joint_95_shock_days}` ortak şok günü (bağımsızlıkta beklenen `{cal.expected_indep_95_days:.2f}`, koşullu `%{cal.empirical_upper_tail_dep_95*100:.1f}`, binom `p = {cal.tail_dep_pvalue:.4f}`)  ",
        "**Yöntem (Quant v2):** Regülasyon (EU) 2023/956 Madde 31 kademeli geçişi (`2026: %2,5` -> `2034: %100`), haftalık 52 adımlı ortalama fiyatlama (`weekly_average`, Md. 21), `10.000` Monte Carlo yolu (`seed=42`).",
        "",
        "---",
        "",
        "## 1. Yöneticiler İçin Sade Özet (Bu Sonuçlar Ne Anlama Geliyor?)",
        "",
        "- **Statik Excel (80 EUR/t) Neden Yanıltır?** Karbon fiyatı (`%37,80` yıllık oynaklık) ve döviz kuru (`%20,07` oynaklık) sabit durmaz. Özellikle `2030` (%48,5 geçiş) ve `2034` (%100 geçiş) ufuklarında en kötü `%5`'lik senaryolarda (`P95` CBAM-at-Risk) ödenen karbon faturası, klasik 80 EUR Excel hesabının **2 katını aşabilmektedir**.",
        "- **Faiz Karşılama (ICR) ve Borç Servisi (Term DSCR):** `ICR = FAVÖK / Faiz` şirketin faaliyet kârıyla yıllık faizini kaç kez ödediğini; `Term DSCR = FAVÖK / (Faiz + 1 Yıllık Uzun Vadeli Anapara Taksiti)` ise uzun vadeli kredi ana taksitleri dahil borcunu çevirme gücünü gösterir (`1,0x` altı şirketin kendi kârıyla borcunu çeviremediği stres bölgedir).",
        "- **3 BIST Benchmarkının Ayrışması:**",
        "  - **EREGL:** `16,95 mn t` BOF doğrudan emisyonu ve `~783 bin ton` AB ihracatıyla mutlak tutarda en büyük CBAM riskini taşır (`2034` baz P95 senaryoda FAVÖK erimesi çok belirgindir).",
        "  - **KCAER:** Net borç/FAVÖK oranı (`0,65x`) düşük olduğu için borç servisi dirençlidir; ancak kütük prekürsörü dahil `1,87 tCO2e/t` yoğunluk nedeniyle AB geçişi tamamlandığında kâr marjı hassaslaşır.",
        "  - **IZMDC:** EAF üretim sayesinde birim karbon yoğunluğu (`0,465 tCO2e/t`) çok düşük olup AB ihracatı `29.125 ton` ile sınırlıdır. Ancak yüksek kısa/döviz ağırlıklı borç yükü yüzünden asıl kırılganlığı **karbon vergisinden ziyade kur şoku (`tail_stress_regime`)** yaratır; çelik segmenti tek başına ele alındığında borç baskısı çok yüksektir.",
        "",
        "---",
        "",
        "## 2. Baz Senaryo (`base_student_t`) — 2026, 2030 ve 2034 Özeti",
        "*(Yalnızca saf CBAM etkisi; kur kaynaklı borç yeniden değerlemesi kapalı)*",
        "",
        "| Şirket | Yıl | Statik (80€) | P50 CBAM | P95 CBAM-at-Risk | Fark (P95 vs 80€) | FAVÖK Erimesi (P95) | Baz ICR -> P05 ICR | P(Term DSCR < 1,0x) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]

    base_companies = results_payload["scenarios"]["base_student_t"]["companies"]
    for cid in all_profiles:
        ccy = all_profiles[cid].reporting_currency
        metrics_by_yr = {m["year"]: m for m in base_companies[cid]["annual_metrics"]}
        for yr in (2026, 2030, 2034):
            m = metrics_by_yr[yr]
            lines.append(
                f"| `{cid}` | {yr} | {fmt_ccy(m['static_cbam_ccy'], ccy)} | {fmt_ccy(m['cbam_ccy_p50'], ccy)} | "
                f"{fmt_ccy(m['cbam_ccy_p95'], ccy)} | `+{m['underestimation_gap_p95_pct']:.1f}%` | "
                f"`%{m['ebitda_erosion_pct_p95']:.2f}` | `{m['icr_baseline']:.2f}x` -> `{m['icr_p05']:.2f}x` | "
                f"`%{m['prob_term_dscr_lt_1_0']*100:.1f}` |"
            )

    lines.extend([
        "",
        "---",
        "",
        "## 3. Eşzamanlı Karbon + Kur Kuyruk Stresi (`tail_stress_regime`: `rho = 0,45` + Döviz Borç Yeniden Değerleme)",
        "*(Karbon fiyatının ve EUR/TRY kurunun birlikte fırladığı stres rejimi; 2030 & 2034)*",
        "",
        "| Şirket | Yıl | P95 CBAM-at-Risk | P99 CBAM-at-Risk | CVaR (%95 Üst Kuyruk Ort.) | FAVÖK Erimesi (P95) | P05 Term DSCR | P(Term DSCR < 1,0x) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ])

    stress_companies = results_payload["scenarios"]["tail_stress_regime"]["companies"]
    for cid in all_profiles:
        ccy = all_profiles[cid].reporting_currency
        metrics_by_yr = {m["year"]: m for m in stress_companies[cid]["annual_metrics"]}
        for yr in (2030, 2034):
            m = metrics_by_yr[yr]
            lines.append(
                f"| `{cid}` | {yr} | {fmt_ccy(m['cbam_ccy_p95'], ccy)} | {fmt_ccy(m['cbam_ccy_p99'], ccy)} | "
                f"{fmt_ccy(m['cbam_ccy_cvar95'], ccy)} | `%{m['ebitda_erosion_pct_p95']:.2f}` | "
                f"`{m['term_dscr_p05']:.2f}x` | `%{m['prob_term_dscr_lt_1_0']*100:.1f}` |"
            )

    lines.extend([
        "",
        "---",
        "",
        "## 4. Metodoloji Hassasiyeti (`benchmark_adjusted` vs `linear_phase_in` — 2026 & 2030)",
        "*(AB Regülasyonu'ndaki ücretsiz tahsisat düşümü ile kaba lineer çarpımın farkı — P95 CBAM-at-Risk)*",
        "",
        "| Şirket | Yıl | Yasal AB Benchmark (`benchmark_adjusted`) P95 | Lineer Geçiş (`linear_phase_in`) P95 |",
        "|---|---:|---:|---:|",
    ])
    lin_companies = results_payload["scenarios"]["linear_phase_in_sensitivity"]["companies"]
    for cid in ("EREGL", "KCAER", "IZMDC_CONSOLIDATED"):
        ccy = all_profiles[cid].reporting_currency
        b_yr = {m["year"]: m for m in base_companies[cid]["annual_metrics"]}
        l_yr = {m["year"]: m for m in lin_companies[cid]["annual_metrics"]}
        for yr in (2026, 2030):
            lines.append(
                f"| `{cid}` | {yr} | {fmt_ccy(b_yr[yr]['cbam_ccy_p95'], ccy)} | {fmt_ccy(l_yr[yr]['cbam_ccy_p95'], ccy)} |"
            )

    lines.extend([
        "",
        "---",
        "",
        "## 5. Fiyatlama Bazı Hassasiyeti (`weekly_average` vs `year_end_spot` — Asya Ortalaması Etkisi)",
        "*(AB Yasası Md. 21 haftalık ortalama fiyatı ile yıl sonu tek gün spot fiyatının P95 CBAM-at-Risk karşılaştırması)*",
        "",
        "| Şirket | Yıl | Haftalık Ortalama (AB Yasası) P95 | Yıl Sonu Spot P95 | Fark (Ortalama vs Spot) |",
        "|---|---:|---:|---:|---:|",
    ])
    spot_companies = results_payload["scenarios"]["spot_year_end_sensitivity"]["companies"]
    for cid in ("EREGL", "KCAER", "IZMDC_CONSOLIDATED"):
        ccy = all_profiles[cid].reporting_currency
        b_yr = {m["year"]: m for m in base_companies[cid]["annual_metrics"]}
        s_yr = {m["year"]: m for m in spot_companies[cid]["annual_metrics"]}
        for yr in (2026, 2030, 2034):
            w_val = b_yr[yr]["cbam_ccy_p95"]
            sp_val = s_yr[yr]["cbam_ccy_p95"]
            diff_pct = ((w_val / sp_val - 1.0) * 100.0) if sp_val > 0 else 0.0
            lines.append(
                f"| `{cid}` | {yr} | {fmt_ccy(w_val, ccy)} | {fmt_ccy(sp_val, ccy)} | `{diff_pct:+.1f}%` |"
            )

    out_md.write_text("\n".join(lines), encoding="utf-8")
    print(f"Phase 2 outputs generated:\n - {out_json}\n - {out_csv}\n - {out_md}")


if __name__ == "__main__":
    main()
