"""Verified FY2025 BIST benchmark loader and Module C custom borrower builder."""

from __future__ import annotations

import json
from pathlib import Path

from .cbam_rules import EU_ETS_BENCHMARKS
from .schemas import CompanyProfile


def load_verified_benchmarks(verified_json_path: Path) -> dict[str, CompanyProfile]:
    """Load Go/No-Go PASS corporate profiles verbatim from companies_2025_verified.json."""
    payload = json.loads(verified_json_path.read_text(encoding="utf-8"))
    companies = payload.get("companies", {})
    profiles: dict[str, CompanyProfile] = {}

    if companies.get("EREGL", {}).get("go_no_go") == "PASS":
        eregl = companies["EREGL"]
        fin = eregl["financials"]
        cbam = eregl["cbam_and_operations"]
        total_sales_t = float(cbam["total_sales_t"]["value"])
        eu_share = float(cbam["eu_cbam_share_of_total_sales_pct"]["value"]) / 100.0
        direct_intensity = float(cbam["scope1_tco2e"]["value"]) / float(
            cbam["crude_steel_production_t"]["value"]
        )
        st_usd = float(fin["short_term_borrowings_usd"]["value"]) * 1_000.0
        cpltd_usd = float(fin["current_portion_lt_borrowings_usd"]["value"]) * 1_000.0
        p = CompanyProfile(
            company_id="EREGL",
            company_name=eregl["company_name"],
            sector=eregl["sector"],
            reporting_currency="USD",
            ebitda=float(fin["ebitda_usd"]["value"]) * 1_000_000.0,
            revenue=float(fin["revenue_usd"]["value"]) * 1_000.0,
            net_debt=float(fin["net_debt_usd"]["value"]) * 1_000_000.0,
            interest_expense=float(fin["cash_interest_paid_usd"]["value"]) * 1_000.0,
            cpltd=cpltd_usd,
            total_st_debt=st_usd + cpltd_usd,
            eu_export_tonnes=total_sales_t * eu_share,
            embedded_intensity=direct_intensity,
            eu_benchmark=EU_ETS_BENCHMARKS["bof_hot_metal"],
            cash_and_equivalents=float(fin["cash_usd"]["value"]) * 1_000.0,
            source_tag="companies_2025_verified.json::EREGL",
            scope_note="USD functional currency; CBAM direct BOF Scope 1 intensity (16,952,213 / 8,089,587 t).",
        )
        p.validate()
        profiles[p.company_id] = p

    if companies.get("KCAER", {}).get("go_no_go") == "PASS":
        kcaer = companies["KCAER"]
        fin = kcaer["financials"]
        cbam = kcaer["cbam_and_operations"]
        sales_t = float(cbam["sales_volume_t"]["value"])
        foreign_pct = float(cbam["foreign_sales_share_pct"]["value"]) / 100.0
        europe_pct = float(cbam["europe_share_of_foreign_sales_pct"]["value"]) / 100.0
        p = CompanyProfile(
            company_id="KCAER",
            company_name=kcaer["company_name"],
            sector=kcaer["sector"],
            reporting_currency="TRY",
            ebitda=float(fin["adjusted_ebitda_tl"]["value"]),
            revenue=float(fin["revenue_tl"]["value"]),
            net_debt=float(fin["net_debt_tl"]["value"]),
            interest_expense=float(fin["interest_expense_tl"]["value"]),
            cpltd=float(fin["current_portion_lt_borrowings_tl"]["value"]),
            total_st_debt=float(fin["debt_maturity_lt_1y_tl"]["value"]),
            eu_export_tonnes=sales_t * foreign_pct * europe_pct,
            embedded_intensity=float(cbam["product_ghg_intensity_tco2e_per_t"]["value"]),
            eu_benchmark=EU_ETS_BENCHMARKS["bof_hot_metal"],
            fx_debt_usd=float(fin["fx_loans_usd"]["value"]),
            fx_debt_eur=float(fin["fx_loans_eur"]["value"]),
            cash_and_equivalents=(
                float(fin["cash_and_equivalents_tl"]["value"])
                + float(fin["st_financial_investments_tl"]["value"])
            ),
            source_tag="companies_2025_verified.json::KCAER",
            scope_note=(
                "Europe 15% of 77% foreign sales used as EU upper bound (Pres p6 does not split EU-27 vs non-EU); "
                "1.87 tCO2e/t covers billet precursor Scope 3 Cat 1 alongside BOF precursor benchmark."
            ),
        )
        p.validate()
        profiles[p.company_id] = p

    if companies.get("IZMDC", {}).get("go_no_go") == "PASS":
        izmdc = companies["IZMDC"]
        fin = izmdc["financials"]
        cbam = izmdc["cbam_and_operations"]
        common_kwargs = dict(
            reporting_currency="TRY",
            net_debt=float(fin["net_debt_tl"]["value"]),
            interest_expense=float(fin["interest_expense_tl"]["value"]),
            cpltd=float(fin["current_portion_lt_borrowings_tl"]["value"]),
            total_st_debt=float(fin["debt_maturity_2026_tl"]["value"]),
            eu_export_tonnes=float(cbam["eu_cbam_export_t"]["value"]),
            embedded_intensity=float(cbam["verified_cbam_embedded_intensity_tco2e_per_t"]["value"]),
            eu_benchmark=EU_ETS_BENCHMARKS["eaf_carbon_steel"],
            fx_debt_usd=float(fin["fx_debt_usd"]["value"]),
            fx_debt_eur=float(fin["fx_debt_eur"]["value"]),
            cash_and_equivalents=float(fin["cash_and_equivalents_tl"]["value"]),
        )
        p_cons = CompanyProfile(
            company_id="IZMDC_CONSOLIDATED",
            company_name=f"{izmdc['company_name']} (Konsolide)",
            sector=izmdc["sector"],
            ebitda=float(fin["ebitda_consolidated_tl"]["value"]),
            revenue=float(fin["revenue_consolidated_tl"]["value"]),
            source_tag="companies_2025_verified.json::IZMDC_CONSOLIDATED",
            scope_note="Consolidated FY2025 financials (incl. Energy & Port segments) with verified 29,125 t EU GTIP 7216.",
            **common_kwargs,
        )
        p_cons.validate()
        profiles[p_cons.company_id] = p_cons

        steel_ebitda = float(fin["steel_segment_operating_profit_tl"]["value"]) + float(
            fin["steel_segment_d_and_a_tl"]["value"]
        )
        p_steel = CompanyProfile(
            company_id="IZMDC_STEEL_SEGMENT",
            company_name=f"{izmdc['company_name']} (Sadece Demir-Çelik Segmenti)",
            sector="EAF Steel Segment Standalone (Note 3)",
            ebitda=steel_ebitda,
            revenue=float(fin["steel_segment_revenue_tl"]["value"]),
            source_tag="companies_2025_verified.json::IZMDC_STEEL_SEGMENT",
            scope_note=(
                "Sensitivity view isolating Note 3 Demir-Çelik segment EBITDA (+392.4M TL) against "
                "consolidated debt service; excludes Izdemir Enerji (+2.15B TL) & Port EBITDA."
            ),
            **common_kwargs,
        )
        p_steel.validate()
        profiles[p_steel.company_id] = p_steel

    return profiles


def build_custom_profile(
    company_id: str,
    company_name: str,
    sector_preset: str,
    reporting_currency: str,
    ebitda: float,
    revenue: float,
    net_debt: float,
    interest_expense: float,
    cpltd: float,
    total_st_debt: float,
    eu_export_tonnes: float,
    embedded_intensity: float,
    eu_benchmark_override: float | None = None,
    fx_debt_usd: float = 0.0,
    fx_debt_eur: float = 0.0,
    cash_and_equivalents: float = 0.0,
) -> CompanyProfile:
    """Construct and validate a Module C generic bank/CFO borrower profile."""
    if eu_benchmark_override is not None:
        benchmark = float(eu_benchmark_override)
    elif sector_preset in EU_ETS_BENCHMARKS:
        benchmark = EU_ETS_BENCHMARKS[sector_preset]
    else:
        raise ValueError(
            f"Unknown sector_preset {sector_preset!r} and no eu_benchmark_override supplied. "
            f"Valid presets: {sorted(EU_ETS_BENCHMARKS)}"
        )

    profile = CompanyProfile(
        company_id=company_id,
        company_name=company_name,
        sector=f"Module C Parametric ({sector_preset})",
        reporting_currency=reporting_currency,
        ebitda=float(ebitda),
        revenue=float(revenue),
        net_debt=float(net_debt),
        interest_expense=float(interest_expense),
        cpltd=float(cpltd),
        total_st_debt=float(total_st_debt),
        eu_export_tonnes=float(eu_export_tonnes),
        embedded_intensity=float(embedded_intensity),
        eu_benchmark=benchmark,
        fx_debt_usd=float(fx_debt_usd),
        fx_debt_eur=float(fx_debt_eur),
        cash_and_equivalents=float(cash_and_equivalents),
        source_tag="module_c_parametric",
        scope_note="Synthetic/bank-entered borrower stress-test parameters.",
    )
    profile.validate()
    return profile
