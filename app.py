"""Interactive Streamlit & Plotly Dashboard for CBAM Stochastic Credit Risk.

Redesigned for clarity: clean typography (Plus Jakarta Sans), plain-Turkish
explanations via ⓘ popovers and tooltips, de-cluttered charts, and a built-in
30-second pitch guide for non-specialist presenters.
"""

from __future__ import annotations

import dataclasses
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from cbam_engine import (
    EU_ETS_BENCHMARKS,
    SimulationConfig,
    SimulationResult,
    build_custom_profile,
    calibrate_market_data,
    compute_bank_credit_prescription,
    compute_break_even_pass_through,
    compute_carbon_hedge_curve,
    compute_max_green_capex_npv,
    load_verified_benchmarks,
    run_monte_carlo,
    run_monte_carlo_with_samples,
)

MARKET_DIR = ROOT_DIR / "data" / "raw" / "market"
VERIFIED_JSON = ROOT_DIR / "data" / "processed" / "companies_2025_verified.json"
FONT_FAMILY = "Plus Jakarta Sans, -apple-system, BlinkMacSystemFont, sans-serif"

st.set_page_config(
    page_title="Kurumsal Kredi & Nakit Akışı Risk Motoru — CBAM + Kur Stres Testi",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

    html, body, .stApp, .stMarkdown, .stMarkdown p, .stMarkdown li,
    h1, h2, h3, .sec-title, .takeaway-card, .decision-card, .sidebar-card,
    [data-testid="stMetricValue"], [data-testid="stMetricLabel"] p, [data-testid="stMetricDelta"],
    [data-baseweb="tab"], [data-testid="stWidgetLabel"] p, input, textarea {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    }
    /* Protect Streamlit Material Symbols icon fonts from being overridden */
    [data-testid="stIconMaterial"], .material-symbols-rounded, .material-icons {
        font-family: 'Material Symbols Rounded', 'Material Icons' !important;
    }
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2.8rem;
        max-width: 1260px;
    }
    h1 {
        font-size: 1.9rem !important;
        font-weight: 700 !important;
        letter-spacing: -0.02em;
        color: #0F172A !important;
        margin-bottom: 0.25rem !important;
    }
    h2, h3 {
        font-weight: 600 !important;
        letter-spacing: -0.015em;
        color: #0F172A !important;
    }
    /* Sidebar refinement */
    section[data-testid="stSidebar"] {
        background-color: #FFFFFF;
        border-right: 1px solid #E2E8F0;
    }
    /* Clean KPI cards */
    div[data-testid="stMetric"] {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        padding: 16px 18px;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    div[data-testid="stMetricValue"] {
        font-variant-numeric: tabular-nums;
        font-weight: 700 !important;
        color: #0F172A !important;
        font-size: 1.32rem !important;
        line-height: 1.35 !important;
    }
    div[data-testid="stMetricLabel"] p {
        font-size: 0.84rem !important;
        font-weight: 500 !important;
        color: #475569 !important;
    }
    /* Pill-style tabs */
    button[data-baseweb="tab"] {
        font-weight: 600 !important;
        font-size: 0.92rem !important;
        padding: 10px 16px !important;
        border-radius: 10px 10px 0 0 !important;
    }
    /* Takeaway & Decision banners */
    .takeaway-card {
        background: linear-gradient(135deg, #EFF6FF 0%, #F8FAFC 100%);
        border: 1px solid #BFDBFE;
        border-left: 5px solid #2563EB;
        border-radius: 12px;
        padding: 14px 18px;
        margin: 8px 0 18px 0;
        color: #0F172A;
        font-size: 0.96rem;
        line-height: 1.55;
    }
    .decision-card {
        border-radius: 12px;
        padding: 15px 18px;
        margin: 10px 0 18px 0;
        border: 1px solid;
        border-left-width: 5px;
        line-height: 1.55;
    }
    .decision-green { background: #ECFDF5; border-color: #A7F3D0; border-left-color: #10B981; color: #064E3B; }
    .decision-amber { background: #FFFBEB; border-color: #FDE68A; border-left-color: #F59E0B; color: #78350F; }
    .decision-red { background: #FEF2F2; border-color: #FECACA; border-left-color: #EF4444; color: #7F1D1D; }
    .sidebar-card {
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 12px 14px;
        font-size: 0.84rem;
        color: #334155;
        line-height: 1.6;
    }
    .sec-title {
        font-size: 1.08rem;
        font-weight: 600;
        color: #0F172A;
        margin: 6px 0 2px 0;
        letter-spacing: -0.01em;
    }
    .glossary-table {
        width: 100%;
        border-collapse: collapse;
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        overflow: hidden;
        font-size: 0.9rem;
    }
    .glossary-table th {
        background: #F1F5F9;
        color: #0F172A;
        font-weight: 600;
        text-align: left;
        padding: 10px 14px;
        border-bottom: 1px solid #E2E8F0;
    }
    .glossary-table td {
        padding: 10px 14px;
        border-bottom: 1px solid #F1F5F9;
        color: #334155;
        vertical-align: top;
        line-height: 1.45;
    }
    .glossary-table tr:last-child td { border-bottom: none; }
    .glossary-table td.term-col {
        font-weight: 600;
        color: #0F172A;
        width: 28%;
        white-space: nowrap;
    }
    /* Make popover info buttons compact & never clip */
    div[data-testid="stPopover"] > button {
        border: 1px solid #CBD5E1 !important;
        background: #FFFFFF !important;
        color: #334155 !important;
        border-radius: 999px !important;
        font-size: 0.85rem !important;
        font-weight: 600 !important;
        white-space: nowrap !important;
        padding: 4px 10px !important;
    }
    div[data-testid="stPopover"] > button:hover {
        border-color: #2563EB !important;
        color: #2563EB !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def section_header(title: str, info_text: str, pitch_tip: str | None = None) -> None:
    """Render a clean section title with a compact non-clipping ⓘ popover."""
    c_title, c_info = st.columns([0.82, 0.18], vertical_alignment="center")
    with c_title:
        st.markdown(f'<div class="sec-title">{title}</div>', unsafe_allow_html=True)
    with c_info:
        with st.popover("ⓘ", help="Açıklamayı görmek için tıkla"):
            st.markdown(info_text)
            if pitch_tip:
                st.caption(f"💬 Sunumda şöyle söyleyebilirsin: *\"{pitch_tip}\"*")


def apply_chart_theme(fig: go.Figure, height: int = 360) -> go.Figure:
    """Apply consistent calm executive styling and typography across all Plotly charts."""
    fig.update_layout(
        template="plotly_white",
        font=dict(family=FONT_FAMILY, color="#0F172A", size=12.5),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        height=height,
        margin=dict(l=48, r=24, t=54, b=46),
        hoverlabel=dict(font_family=FONT_FAMILY, font_size=12),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.06,
            xanchor="left",
            x=0.0,
            font=dict(size=11.5),
        ),
    )
    fig.update_xaxes(showgrid=False, linecolor="#CBD5E1", tickfont=dict(color="#475569"))
    fig.update_yaxes(gridcolor="#F1F5F9", zeroline=False, linecolor="#E2E8F0", tickfont=dict(color="#475569"))
    return fig


@st.cache_data(show_spinner=False)
def get_calibration():
    return calibrate_market_data(MARKET_DIR)


@st.cache_data(show_spinner=False)
def get_benchmarks():
    return load_verified_benchmarks(VERIFIED_JSON)


@st.cache_data(show_spinner=False)
def get_verified_payload():
    return json.loads(VERIFIED_JSON.read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def get_market_frames():
    fx = pd.read_csv(MARKET_DIR / "fx_ecb_daily.csv", parse_dates=["date"]).sort_values("date")
    eua = pd.read_csv(MARKET_DIR / "eua_daily.csv", parse_dates=["date"]).sort_values("date")
    merged = (
        pd.merge(fx[["date", "eur_try", "eur_usd", "usd_try"]], eua[["date", "eua_eur"]], on="date", how="inner")
        .dropna()
        .sort_values("date")
        .reset_index(drop=True)
    )
    for col in ("eua_eur", "eur_try", "eur_usd", "usd_try"):
        merged[f"ret_{col}"] = np.log(merged[col] / merged[col].shift(1))
    rets = merged.dropna().reset_index(drop=True)
    return fx, eua, rets


def fmt_ccy(val: float, ccy: str) -> str:
    if ccy == "USD":
        return f"${val / 1e6:,.1f}M"
    return f"{val / 1e6:,.0f} mn TL"


def ccy_unit_label(ccy: str) -> str:
    return "Milyon USD" if ccy == "USD" else "Milyon TL"


def results_to_df(result: SimulationResult) -> pd.DataFrame:
    rows = []
    for m in result.annual_metrics:
        d = dataclasses.asdict(m)
        d["company_id"] = result.profile.company_id
        d["currency"] = result.profile.reporting_currency
        rows.append(d)
    return pd.DataFrame(rows)


def build_clean_fan_chart(result: SimulationResult, show_p99: bool = False) -> go.Figure:
    """Clean 3-series trajectory chart with soft uncertainty band."""
    ccy = result.profile.reporting_currency
    scale = 1e6
    years = [m.year for m in result.annual_metrics]
    static = [m.static_cbam_ccy / scale for m in result.annual_metrics]
    p50 = [m.cbam_ccy_p50 / scale for m in result.annual_metrics]
    p95 = [m.cbam_ccy_p95 / scale for m in result.annual_metrics]
    p99 = [m.cbam_ccy_p99 / scale for m in result.annual_metrics]

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=years + years[::-1],
            y=p95 + p50[::-1],
            fill="toself",
            fillcolor="rgba(37, 99, 235, 0.12)",
            line=dict(color="rgba(0,0,0,0)"),
            hoverinfo="skip",
            name="Olası Belirsizlik Alanı",
        )
    )
    if show_p99:
        fig.add_trace(
            go.Scatter(
                x=years,
                y=p99,
                mode="lines",
                name="En Uç %1 (P99)",
                line=dict(color="#9333EA", width=1.8, dash="dot"),
            )
        )
    fig.add_trace(
        go.Scatter(
            x=years,
            y=p95,
            mode="lines+markers",
            name="Kötü Senaryo (%95 / P95)",
            line=dict(color="#2563EB", width=3),
            marker=dict(size=6),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=years,
            y=p50,
            mode="lines",
            name="Orta Beklenti (P50)",
            line=dict(color="#0D9488", width=2.2),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=years,
            y=static,
            mode="lines",
            name=f"Klasik Excel ({result.config.static_eua_eur:.0f}€)",
            line=dict(color="#EF4444", width=2.3, dash="dash"),
        )
    )
    fig.update_layout(
        xaxis_title="Yıl",
        yaxis_title=f"Yıllık Vergi ({ccy_unit_label(ccy)})",
        hovermode="x unified",
    )
    return apply_chart_theme(fig, height=370)


def build_clean_icr_chart(result: SimulationResult) -> go.Figure:
    """Clean interest coverage trajectory with shaded red danger zone below 1.0x."""
    years = [m.year for m in result.annual_metrics]
    base_vals = [m.icr_baseline for m in result.annual_metrics]
    p05_vals = [m.icr_p05 for m in result.annual_metrics]
    y_min = min(0.0, min(p05_vals) - 0.35)
    y_max = max(max(base_vals), 1.6) * 1.18

    fig = go.Figure()
    fig.add_hrect(
        y0=y_min,
        y1=1.0,
        fillcolor="rgba(239, 68, 68, 0.08)",
        line_width=0,
        annotation_text="Tehlike Bölgesi (< 1,0x)",
        annotation_position="bottom right",
        annotation_font=dict(color="#B91C1C", size=11),
    )
    fig.add_hline(y=1.0, line_dash="dash", line_color="#EF4444", line_width=1.6)
    fig.add_trace(
        go.Scatter(
            x=years,
            y=base_vals,
            mode="lines",
            name="Vergi Öncesi (Bugünkü)",
            line=dict(color="#94A3B8", width=2, dash="dot"),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=years,
            y=p05_vals,
            mode="lines+markers",
            name="Kötü %5 Senaryoda (P05)",
            line=dict(color="#2563EB", width=3),
            marker=dict(size=6),
        )
    )
    fig.update_layout(
        xaxis_title="Yıl",
        yaxis_title="Faizi Karşılama (Kat)",
        yaxis_range=[y_min, y_max],
        hovermode="x unified",
    )
    return apply_chart_theme(fig, height=340)


def build_clean_histogram(
    cbam_ccy_samples: np.ndarray,
    ccy: str,
    static_val: float,
    p95_val: float,
    year: int,
) -> go.Figure:
    """De-cluttered histogram with clean legend-based vertical reference lines."""
    scale = 1e6
    vals = cbam_ccy_samples / scale
    clip_hi = float(np.quantile(vals, 0.99))
    clipped = vals[vals <= clip_hi]

    s_val = static_val / scale
    r_val = p95_val / scale

    counts, bin_edges = np.histogram(clipped, bins=34)
    bin_centers = 0.5 * (bin_edges[:-1] + bin_edges[1:])
    y_max = float(np.max(counts)) * 1.12 if len(counts) > 0 else 1.0

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=bin_centers,
            y=counts,
            width=np.diff(bin_edges) * 0.9,
            name="Senaryo Dağılımı",
            marker_color="#3B82F6",
            opacity=0.68,
            hovertemplate="%{x:,.1f} -> %{y} senaryo<extra></extra>",
        )
    )
    if s_val <= clip_hi * 1.1:
        fig.add_trace(
            go.Scatter(
                x=[s_val, s_val],
                y=[0, y_max],
                mode="lines",
                name=f"Klasik Excel ({s_val:,.1f})",
                line=dict(color="#EF4444", width=2.4, dash="dash"),
                hovertemplate=f"Klasik Excel: {s_val:,.1f}<extra></extra>",
            )
        )
    if r_val <= clip_hi * 1.1:
        fig.add_trace(
            go.Scatter(
                x=[r_val, r_val],
                y=[0, y_max],
                mode="lines",
                name=f"Kötü %5 / P95 ({r_val:,.1f})",
                line=dict(color="#1D4ED8", width=2.6),
                hovertemplate=f"Kötü %5 (P95): {r_val:,.1f}<extra></extra>",
            )
        )

    fig.update_layout(
        xaxis_title=f"{year} Yıllık Vergi ({ccy_unit_label(ccy)})",
        yaxis_title="Kaç Senaryoda Görüldü?",
        yaxis_range=[0, y_max],
        showlegend=True,
    )
    return apply_chart_theme(fig, height=340)


cal = get_calibration()
benchmarks = get_benchmarks()
verified_payload = get_verified_payload()
fx_df, eua_df, rets_df = get_market_frames()

# ---------------------------------------------------------------------------
# Simplified 2-Tier Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### ⚙️ Hızlı Ayarlar")
    target_year = st.select_slider(
        "Hangi yıla bakalım?",
        options=list(range(2026, 2035)),
        value=2030,
        help="AB sınırda karbon vergisi 2026'da düşük başlayıp 2034'te %100'e çıkar. Kartlar ve dağılım grafiği seçtiğin yıla göre güncellenir.",
    )
    scenario_mode = st.radio(
        "Senaryo Seçimi",
        options=["Normal Piyasa", "Kriz Stresi (Karbon + Kur)", "İyimser (Maliyet Paylaşımı)"],
        index=0,
        help="Normal: geçmiş oynaklıkla bugünkü kurallar. Kriz: karbon ve kur birlikte sıçrar, döviz borcu ağırlaşır. İyimser: maliyetin %30'u müşteriye yansıtılır.",
    )
    static_eua_eur = st.slider(
        "Klasik Excel Karbon Fiyatı (€/ton)",
        min_value=50,
        max_value=120,
        value=80,
        step=5,
        help="Piyasada şirketlerin tek bir sabit sayı girerek yaptığı klasik hesapla kıyaslamak için kullanılır.",
    )

    # Defaults driven by scenario mode
    default_pt = 30 if scenario_mode == "İyimser (Maliyet Paylaşımı)" else 0
    default_tr_ets = 15 if scenario_mode == "İyimser (Maliyet Paylaşımı)" else 0
    default_corr_on = scenario_mode == "Kriz Stresi (Karbon + Kur)"
    default_fx_rev = scenario_mode == "Kriz Stresi (Karbon + Kur)"

    with st.expander("🔧 Gelişmiş Teknik Ayarlar", expanded=False):
        n_paths = st.slider(
            "Simülasyon Sayısı",
            2_000,
            20_000,
            10_000,
            step=1_000,
            help="Bilgisayarın üreteceği farklı gelecek senaryosu adedi. Yüksek sayı daha kararlı sonuç verir.",
        )
        distribution = st.radio(
            "Şok Modeli",
            options=["student_t", "gaussian"],
            format_func=lambda x: "Kriz Dostu (Student-t)" if x == "student_t" else "Klasik Çan Eğrisi (Normal)",
            index=0,
            help="Student-t dağılımı haftalık kalibre edilmiş kalın kuyruklarla gerçek piyasadaki ani sıçramaları (kriz günlerini) ve ortak kuyruk bağımlılığını yakalar.",
        )
        pricing_basis = st.radio(
            "CBAM Sertifika Fiyatlama",
            options=["weekly_average", "year_end_spot"],
            format_func=lambda x: "Haftalık Ortalama (AB Yasası — 52 Adım)" if x == "weekly_average" else "Yıl Sonu Spot (Muhafazakâr Üst Sınır)",
            index=0,
            help="AB CBAM Tüzüğü Md. 21 gereği sertifika fiyatı dönem ortalamasıdır (Asya etkisi oynaklığı düşürür). Yıl sonu spot ise muhafazakâr üst sınırı gösterir.",
        )
        eua_drift_pct = st.slider(
            "Yıllık EUA Sürüklenme / Drift (%)",
            -5,
            10,
            0,
            step=1,
            help="Gerçek dünya (P) senaryosunda AB karbon fiyatının yıllık beklenen reel eğilimi. 0% saf oynaklık riskini izole eder.",
        )
        eur_try_drift_pct = st.slider(
            "Yıllık EUR/TRY Reel Drift (%)",
            -5,
            15,
            0,
            step=1,
            help="Bilançolar TMS 29 sabit reel TL olduğu için %0 reel kur sabitliği (SAGP) baz çizgisidir. Nominal TL artışı girilirse FAVÖK de enflasyonla büyütülmelidir.",
        )
        allocation_method = st.selectbox(
            "AB Ücretsiz Hak Hesabı",
            options=["benchmark_adjusted", "linear_phase_in"],
            format_func=lambda x: "AB Yasası (Eşik Düşümlü)" if x == "benchmark_adjusted" else "Basit Yüzde Geçişi",
            index=0,
            help="AB yasası sadece en temiz tesis eşiğine kadar ücretsiz hak tanır; fazlası ilk günden vergilendirilir.",
        )
        pass_through_pct = (
            st.slider(
                "Müşteriye Yansıtma (%)",
                0,
                80,
                default_pt,
                step=5,
                help="Karbon faturasının yüzde kaçının Avrupalı alıcıya fiyat artışı olarak yansıtılabileceğini gösterir.",
            )
            / 100.0
        )
        tr_ets_2028_plus = st.slider(
            "TR ETS Mahsubu (2028+ €/ton)",
            0,
            30,
            default_tr_ets,
            step=2,
            help="Türkiye kendi karbon vergisini getirirse bu tutar AB'de ödenecek vergiden düşülür.",
        )
        stress_corr_on = st.toggle(
            "Karbon & Kur Birlikte Sıçrasın",
            value=default_corr_on,
            help="Kriz dönemlerinde Avrupa karbonu ile Euro/TL kurunun aynı anda yükselmesi senaryosunu açar (tarihsel tahmin değil, uzman stres varsayımıdır).",
        )
        stress_corr_val = None
        if stress_corr_on:
            stress_corr_val = st.slider(
                "Birlikte Hareket Gücü (ρ)",
                -0.20,
                0.85,
                0.45,
                step=0.05,
                help="0,45 tarihsel ölçüm değil; küresel enerji şoku / stagflasyon anındaki korelasyon kırılmasını (correlation breakdown) test eden uzman stres parametresidir.",
            )
        fx_revalue = st.toggle(
            "Kur Artınca Döviz Borcu da Artsın",
            value=default_fx_rev,
            help="Sadece TL raporlayan şirketlerde Euro/Dolar yükselişinin mevcut döviz kredilerini ağırlaştırmasını hesaba katar (faizde yıllık ortalama, anaparada yıl sonu kur).",
        )

    st.divider()
    st.markdown(
        f"""
        <div class="sidebar-card">
            <strong>📌 Güncel Piyasa Verisi</strong><br>
            AB Karbon (<code>CO2.L</code>): <b>{cal.spot_eua_eur:.1f} €/t</b><br>
            Euro / TL: <b>{cal.spot_eur_try:.2f}</b><br>
            Euro / USD: <b>{cal.spot_eur_usd:.3f}</b><br>
            <span style="color:#64748B; font-size:0.78rem;">Son veri: {cal.fx_date} • {cal.overlap_days:,} gün • Haftalık df={cal.student_t_df_weekly:.1f}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

tr_ets_map = {y: float(tr_ets_2028_plus) for y in range(2028, 2035)} if tr_ets_2028_plus > 0 else {}
sim_config = SimulationConfig(
    n_paths=int(n_paths),
    seed=42,
    distribution=distribution,
    allocation_method=allocation_method,
    pass_through_pct=float(pass_through_pct),
    tr_ets_price_eur_by_year=tr_ets_map,
    static_eua_eur=float(static_eua_eur),
    eua_drift=float(eua_drift_pct) / 100.0,
    eur_try_drift=float(eur_try_drift_pct) / 100.0,
    stress_corr_eua_eurtry=stress_corr_val,
    fx_revalue_debt_interest=bool(fx_revalue),
    steps_per_year=52,
    pricing_basis=pricing_basis,
)

# ---------------------------------------------------------------------------
# Header & 30-Second Pitch Helper
# ---------------------------------------------------------------------------
st.title("📊 Kurumsal Kredi & Nakit Akışı Risk Motoru")
st.markdown(
    "İhracatçı şirketlerin Euro bazlı değişken tarife (CBAM) ve döviz kuru şokları altındaki **FAVÖK, borç ödeme gücü (ICR/DSCR), kredi risk primi (+bps) ve hazine hedge** kararlarını 10.000 senaryoyla ölçen kantitatif finans aracı."
)

with st.expander("🎤 Bu projeyi bir finans / banka mülakatında 30 saniyede nasıl anlatırsın?", expanded=False):
    st.markdown(
        """
        - **Finansal Sorun:** 2026 itibarıyla AB CBAM, ihracatçıların bilançosunda Euro bazlı **değişken bir maliyet şokuna** dönüştü. Kurumsal krediler ve CFO ekipleri bunu hâlâ tek noktalı *"80€ sabit"* Excel hesabı ile ölçtüğü için eşzamanlı emtia ve kur kuyruk riskini (tail risk) göremiyor.
        - **Kantitatif Çözüm:** `102` doğrulanmış 2025 BIST bilanço metriği ve 5 yıllık piyasa verisiyle **52 haftalık çok değişkenli Student-t Monte Carlo motoru** kurdum. Kuyruk bağımlılığını, haftalık Asya ortalamasını ve IAS 21 kur ayrımını modelliyor.
        - **Karar Çıktısı:** Bankalar için yıllıklandırılmış *hazard rate* üzerinden **kredi risk primi (`+bps`)**, **nakit tamponlu likidite primi** ve `3,5x` güvenli borç limiti; CFO için **başabaş fiyat yansıtma (`%`)**, **forward hedge eğrisi** ve **DCF/WACC CapEx tavanı** üretiyor.
        """
    )

tab_bist, tab_advisor, tab_custom, tab_market, tab_glossary = st.tabs(
    [
        "🏭 Şirketler",
        "🎯 Reçete",
        "🏦 Özel Test",
        "📉 Piyasa",
        "🔍 Sözlük",
    ]
)

# ---------------------------------------------------------------------------
# TAB 1: Real BIST Companies (Module B)
# ---------------------------------------------------------------------------
with tab_bist:
    company_labels = {
        "EREGL": "Erdemir (EREGL) — Büyük entegre çelik üreticisi (USD)",
        "KCAER": "Kocaer Çelik (KCAER) — İhracat ağırlıklı haddehane (TL)",
        "IZMDC_CONSOLIDATED": "İzmir Demir Çelik (IZMDC) — Konsolide / Enerji dahil (TL)",
        "IZMDC_STEEL_SEGMENT": "İzmir Demir Çelik (IZMDC) — Sadece Demir-Çelik bölümü (TL)",
    }
    selected_id = st.selectbox(
        "İncelemek istediğin şirketi seç",
        options=list(benchmarks.keys()),
        format_func=lambda k: company_labels.get(k, k),
        help="Tüm sayılar şirketlerin resmi 2025 KAP ve sürdürülebilirlik PDF raporlarından alınmıştır; tahmin içermez.",
    )
    profile = benchmarks[selected_id]
    ccy = profile.reporting_currency

    with st.spinner("Senaryolar hesaplanıyor..."):
        res, samples = run_monte_carlo_with_samples(profile, cal, sim_config)

    yr_idx = list(sim_config.years).index(target_year)
    m_yr = res.annual_metrics[yr_idx]

    # Dynamic 1-sentence plain-Turkish takeaway
    st.markdown(
        f'<div class="takeaway-card"><strong>💡 Tek Cümlede Özet ({target_year}):</strong> '
        f'Klasik <b>{sim_config.static_eua_eur:.0f}€</b> Excel hesabı <b>{fmt_ccy(m_yr.static_cbam_ccy, ccy)}</b> öngörürken, '
        f'kötü piyasa senaryolarında (en kötü %5) vergi faturası <b>{fmt_ccy(m_yr.cbam_ccy_p95, ccy)}</b> seviyesine çıkabilir; '
        f'bu da şirketin yıllık faaliyet kârının yaklaşık <b>%{m_yr.ebitda_erosion_pct_p95:.1f}</b>\'ini eritme riski taşır.</div>',
        unsafe_allow_html=True,
    )

    k1, k2 = st.columns(2)
    k1.metric(
        "Klasik Excel Hesabı",
        fmt_ccy(m_yr.static_cbam_ccy, ccy),
        f"AB geçiş oranı: %{m_yr.phase_in_pct:.1f}",
        help="Karbon fiyatının ve döviz kurunun sabit kaldığı varsayımıyla yapılan geleneksel tek sayılı hesap.",
    )
    k2.metric(
        "Kötü %5 Senaryo (P95)",
        fmt_ccy(m_yr.cbam_ccy_p95, ccy),
        f"Excel'den %{m_yr.underestimation_gap_p95_pct:+.0f} fazla",
        delta_color="inverse",
        help="10.000 senaryo içinde en kötü %5'lik dilimdeki yıllık karbon vergisi faturası (CBAM-at-Risk).",
    )
    k3, k4 = st.columns(2)
    k3.metric(
        "Faaliyet Kârı Erimesi (P95)",
        f"%{m_yr.ebitda_erosion_pct_p95:.1f}",
        f"Orta senaryo: %{m_yr.ebitda_erosion_pct_p50:.1f}",
        delta_color="inverse",
        help="Kötü %5 senaryoda bu verginin şirketin yıllık faaliyet kârından (FAVÖK) ne kadarını yediğini gösterir.",
    )
    k4.metric(
        "Faiz Ödeme Gücü (ICR)",
        f"{m_yr.icr_baseline:.2f}x → {m_yr.icr_p05:.2f}x",
        f"Taksit krizi riski: %{m_yr.prob_term_dscr_lt_1_0 * 100:.1f}",
        delta_color="inverse",
        help="Şirketin kârıyla yıllık faizini kaç kez ödeyebildiğini gösterir. 1,0x altı şirketin kârı faizine yetmiyor demektir.",
    )

    st.write("")
    section_header(
        "1. Yıllık Karbon Faturası Nereye Gidebilir? (2026–2034)",
        "Kırmızı kesikli çizgi klasik sabit Excel hesabını, mavi çizgi ise karbon ve kurun ters gittiği kötü %5'lik senaryoyu (P95) gösterir. Mavi gölge alan olası belirsizliği temsil eder.",
        pitch_tip="2030'a doğru AB ücretsiz hakları kaldırdıkça, klasik Excel çizgisi ile gerçek piyasa riski arasındaki makas hızla açılıyor.",
    )
    show_p99 = st.checkbox(
        "En uç kriz çizgisini de göster (en kötü %1 / P99)",
        value=False,
        help="Sadece nadir büyük krizlerde görülen en uç %1'lik seviyeyi ekler; varsayılan olarak grafik sade kalsın diye kapalıdır.",
    )
    st.plotly_chart(build_clean_fan_chart(res, show_p99=show_p99), width="stretch")

    section_header(
        "2. Şirket Faizini Ödeyebilir mi?",
        "Üstteki kesikli çizgi bugünkü durumu, mavi çizgi ise kötü %5'lik karbon/kur şokundaki faiz ödeme gücünü (ICR) gösterir. Çizgi kırmızı alana (1,0x altı) inerse şirket faaliyet kârıyla faizini karşılayamaz.",
        pitch_tip="Burada 1,0x çizgisi bankalar için kırmızı alarm seviyesidir; şirket o çizginin altına inerse kredi riski doğar.",
    )
    st.plotly_chart(build_clean_icr_chart(res), width="stretch")

    section_header(
        f"3. {target_year} Yılı Senaryo Dağılımı",
        "Her çubuk, 10.000 gelecek senaryosundan kaç tanesinin o vergi tutarına denk geldiğini gösterir. Kırmızı çizgi klasik Excel tahminini, mavi çizgi ise kötü %5 sınırını işaretler.",
        pitch_tip="Klasik Excel tek bir çizgi verir; biz tüm olasılık dağılımını görüp kuyruk riskini ölçüyoruz.",
    )
    st.plotly_chart(
        build_clean_histogram(
            samples["cbam_ccy"][:, yr_idx],
            ccy,
            m_yr.static_cbam_ccy,
            m_yr.cbam_ccy_p95,
            target_year,
        ),
        width="stretch",
    )

    section_header(
        f"4. Tüm Şirketlerin Özeti ({target_year})",
        "Resmi 2025 raporlarından doğrulanan 3 şirket (İzmir Demir Çelik iki farklı görünümde) yan yana kıyaslanır. Not: Erdemir USD, diğerleri TL raporladığı için her satır kendi para birimindedir.",
    )
    comp_rows = []
    short_names = {
        "EREGL": "Erdemir (USD)",
        "KCAER": "Kocaer (TL)",
        "IZMDC_CONSOLIDATED": "İzmir D.Ç. Kons.",
        "IZMDC_STEEL_SEGMENT": "İzmir D.Ç. Çelik",
    }
    for cid, prof in benchmarks.items():
        r_cmp = res if cid == selected_id else run_monte_carlo(prof, cal, sim_config)
        mc = r_cmp.annual_metrics[yr_idx]
        comp_rows.append(
            f"<tr><td class='term-col'>{short_names.get(cid, cid)}</td>"
            f"<td>{fmt_ccy(mc.static_cbam_ccy, prof.reporting_currency)}</td>"
            f"<td><b>{fmt_ccy(mc.cbam_ccy_p95, prof.reporting_currency)}</b> <span style='color:#B91C1C;font-size:0.8rem'>(+{mc.underestimation_gap_p95_pct:.0f}%)</span></td>"
            f"<td>%{mc.ebitda_erosion_pct_p95:.1f}</td>"
            f"<td>{mc.icr_baseline:.2f}x → {mc.icr_p05:.2f}x</td>"
            f"<td>%{mc.prob_term_dscr_lt_1_0 * 100:.1f}</td></tr>"
        )
    st.markdown(
        "<table class='glossary-table'><thead><tr>"
        "<th>Şirket</th><th>Klasik Excel</th><th>Kötü %5 (P95)</th>"
        "<th>Kâr Erimesi</th><th>Faiz Gücü</th><th>Taksit Riski</th>"
        "</tr></thead><tbody>" + "".join(comp_rows) + "</tbody></table>",
        unsafe_allow_html=True,
    )

    with st.expander("📌 Bu şirket verisi nasıl hesaplandı? (Kaynak notu)"):
        st.write(profile.scope_note)
        st.download_button(
            label=f"⬇️ {profile.company_id} Tüm Yıllar Tablosunu İndir (CSV)",
            data=results_to_df(res).to_csv(index=False).encode("utf-8"),
            file_name=f"cbam_{profile.company_id}_{sim_config.distribution}.csv",
            mime="text/csv",
        )

# ---------------------------------------------------------------------------
# TAB 2: Financial Decision & Prescription Engine (Advisor)
# ---------------------------------------------------------------------------
with tab_advisor:
    section_header(
        "Finansal Karar & Reçete Motoru",
        "Bu ekran sadece riski göstermekle kalmaz; matematiksel motoru tersine çalıştırarak CFO'ya ve banka kredi masasına somut aksiyon rakamları üretir.",
        pitch_tip="Sadece 'risk var' demiyoruz; tam olarak kaç yüzde zam, kaç yüzde hedge, maksimum kaç TL/USD yatırım ve kaç baz puan kredi primi gerektiğini hesaplıyoruz.",
    )
    adv_labels = {
        "EREGL": "Erdemir (EREGL) — USD",
        "KCAER": "Kocaer Çelik (KCAER) — TL",
        "IZMDC_CONSOLIDATED": "İzmir Demir Çelik — Konsolide (TL)",
        "IZMDC_STEEL_SEGMENT": "İzmir Demir Çelik — Sadece Çelik (TL)",
    }
    adv_id = st.selectbox(
        "Reçete hazırlanacak şirket",
        options=list(benchmarks.keys()),
        format_func=lambda k: adv_labels.get(k, k),
        key="adv_company_select",
        help="Reçete hesapları sol panelde seçili yıl ve senaryo ayarına göre canlı güncellenir.",
    )
    adv_role = st.radio(
        "Bakış açısı seç",
        options=["👔 Şirket CFO'su Reçetesi", "🏦 Banka Kredi Masası Reçetesi"],
        horizontal=True,
        key="adv_role_radio",
        help="CFO ekranı fiyatlama, hedge ve yatırım tavanını; Banka ekranı kredi risk primi (+bps) ve güvenli borç limitini gösterir.",
    )

    adv_profile = benchmarks[adv_id]
    adv_ccy = adv_profile.reporting_currency
    default_wacc_pct = 9 if adv_ccy == "USD" else 30

    with st.expander("⚙️ Reçete Parametreleri (İsteğe Bağlı)", expanded=False):
        p_c1, p_c2 = st.columns(2)
        with p_c1:
            icr_target = st.slider(
                "Hedef Faiz Ödeme Gücü (ICR)",
                min_value=1.0,
                max_value=3.0,
                value=1.5,
                step=0.1,
                key="adv_icr_target",
                help="Bankaların güvenli kabul ettiği minimum Faaliyet Kârı / Faiz oranı.",
            )
            wacc_pct = st.slider(
                f"İskonto Oranı / WACC ({adv_ccy}, %)",
                min_value=4,
                max_value=50,
                value=default_wacc_pct,
                step=1,
                key=f"adv_wacc_{adv_ccy}",
                help="Gelecekteki vergi tasarruflarını bugüne indirgemek için kullanılan sermaye maliyeti (USD için ~%9, TL için ~%30).",
            )
            green_red_pct = st.slider(
                "CapEx Maliyet / Karbon Düşüşü (%)",
                min_value=5,
                max_value=60,
                value=25,
                step=5,
                key="adv_green_red",
                help="Yeni tesis/verimlilik yatırımıyla ürün başı değişken tarife yükünün yüzde kaç düşeceğini belirtir.",
            )
        with p_c2:
            lgd_pct = st.slider(
                "Banka Kayıp Oranı / LGD (%)",
                min_value=10,
                max_value=80,
                value=45,
                step=5,
                key="adv_lgd",
                help="Temerrüt halinde bankanın teminat sonrası tahsil edemeyeceği oran (uluslararası standart ~%45).",
            )
            max_lev = st.slider(
                "Maksimum Net Borç / FAVÖK (x)",
                min_value=1.5,
                max_value=5.5,
                value=3.5,
                step=0.25,
                key="adv_max_lev",
                help="Kredi komitesinin izin verdiği en yüksek borçluluk çarpanı.",
            )

    if adv_role == "👔 Şirket CFO'su Reçetesi":
        with st.spinner("CFO reçetesi hesaplanıyor..."):
            pt_rx = compute_break_even_pass_through(
                adv_profile, cal, sim_config, year=target_year, icr_target=icr_target
            )
            hedge_rx = compute_carbon_hedge_curve(
                adv_profile, cal, sim_config, year=target_year, icr_target=icr_target
            )
            capex_rx = compute_max_green_capex_npv(
                adv_profile, cal, sim_config, reduction_pct=green_red_pct / 100.0, wacc=wacc_pct / 100.0
            )

        if pt_rx.status == "SAFE":
            pt_str = "%0 (Güvenli)"
            pt_delta = f"Hedef ICR {icr_target:.1f}x korunuyor"
            summary_line = (
                f"{target_year} kötü %5 senaryoda ek zamma gerek kalmadan hedef ICR korunuyor; "
                f"%{green_red_pct} emisyon düşüren yatırımın bugünkü değeri <b>{fmt_ccy(capex_rx.max_capex_npv_p50_ccy, adv_ccy)}</b>."
            )
            banner_cls = "decision-green"
        elif pt_rx.status == "PRE_EXISTING_STRESS":
            pt_str = "Tek Başına Yetmez"
            pt_delta = f"Baz ICR < {icr_target:.1f}x"
            summary_line = (
                f"Bu şirketin vergi öncesi kârı bile hedef ICR ({icr_target:.1f}x) altında. "
                "Öncelik fiyat artışı değil, <b>borç yapılandırması ve operasyonel kârlılık</b> olmalıdır."
            )
            banner_cls = "decision-red"
        else:
            pt_str = f"%{pt_rx.required_pass_through_pct:.0f}"
            pt_delta = "En az müşteriye yansıt"
            summary_line = (
                f"{target_year} kriz senaryosunda ICR ≥ {icr_target:.1f}x kalmak için maliyetin en az "
                f"<b>%{pt_rx.required_pass_through_pct:.0f}</b>'ini müşteriye yansıtmak veya "
                f"<b>%{hedge_rx.recommended_hedge_pct:.0f} karbon hedge</b> yapmak gerekiyor."
            )
            banner_cls = "decision-amber"

        st.markdown(
            f'<div class="decision-card {banner_cls}"><strong>👔 CFO Aksiyon Özeti ({target_year}):</strong> {summary_line}</div>',
            unsafe_allow_html=True,
        )

        a1, a2 = st.columns(2)
        a1.metric(
            "Başabaş Müşteri Yansıtma",
            pt_str,
            pt_delta,
            help="Kötü %5 krizde faiz ödeme gücünü hedefin üstünde tutmak için vergi maliyetinin en az yüzde kaçının alıcıya yansıtılması gerektiğini gösterir.",
        )
        a2.metric(
            "Önerilen Karbon Hedge",
            f"%{hedge_rx.recommended_hedge_pct:.0f}",
            ("Hedefe ulaşır" if hedge_rx.reaches_target else "Kısmi koruma sağlar"),
            help="Avrupa karbon fiyatını vadeli kontratla (forward) sabitleyerek dalgalanma riskini azaltma oranı.",
        )
        a3, a4 = st.columns(2)
        a3.metric(
            "Max Yatırım (Orta NPV)",
            fmt_ccy(capex_rx.max_capex_npv_p50_ccy, adv_ccy),
            f"-%{green_red_pct} karbon, WACC %{wacc_pct}",
            help="2026–2034 arasında kurtarılan beklenen vergilerin bugünkü değeri. Bu tutarın altındaki yatırım kârlıdır.",
        )
        a4.metric(
            "Max Yatırım (Kriz NPV)",
            fmt_ccy(capex_rx.max_capex_npv_p95_ccy, adv_ccy),
            "P95 sigorta değeri dahil",
            help="Yatırımın en kötü %5 kriz senaryolarında sağladığı vergi korumasının bugünkü değeri.",
        )

        section_header(
            f"Karbon Hedge Oranı vs. {target_year} Kriz Faturası (P95)",
            "Yatay eksende karbon fiyatının yüzde kaçının bugünden sabitlendiğini, dikey eksende kötü %5 senaryodaki vergi faturasını görürsün. Çizgi aşağı indikçe şirket faturasını daha öngörülebilir hale getirir.",
            pitch_tip="Hedge oranını %0'dan %100'e çıkarmanın kriz faturasını kaç milyon TL/USD törpülediğini tek çizgide gösteriyoruz.",
        )
        h_x = [pt.hedge_pct for pt in hedge_rx.curve]
        h_y = [pt.cbam_p95_ccy / 1e6 for pt in hedge_rx.curve]
        fig_h = go.Figure(
            go.Scatter(
                x=h_x,
                y=h_y,
                mode="lines+markers",
                name="Kötü %5 Fatura (P95)",
                line=dict(color="#2563EB", width=3),
                marker=dict(size=7),
                fill="tozeroy",
                fillcolor="rgba(37, 99, 235, 0.08)",
            )
        )
        fig_h.update_layout(
            xaxis_title="Karbon Fiyatı Sabitleme (Hedge) Oranı (%)",
            yaxis_title=f"P95 Fatura ({ccy_unit_label(adv_ccy)})",
            showlegend=False,
        )
        st.plotly_chart(apply_chart_theme(fig_h, height=340), width="stretch")

    else:
        with st.spinner("Banka kredi masası reçetesi hesaplanıyor..."):
            bank_rx = compute_bank_credit_prescription(
                adv_profile,
                cal,
                sim_config,
                year=target_year,
                lgd=lgd_pct / 100.0,
                max_leverage=max_lev,
                green_reduction_pct=green_red_pct / 100.0,
            )

        if bank_rx.debt_headroom_ccy >= 0 and bank_rx.spread_adjustment_bps < 25:
            b_cls, b_head = "decision-green", "Standart Kredi Koşulları Uygun"
        elif bank_rx.debt_headroom_ccy >= 0 or bank_rx.spread_adjustment_bps < 150:
            b_cls, b_head = "decision-amber", "Risk Primi & Yapılandırılmış Kredi (SLL) Teklifi Önerilir"
        else:
            b_cls, b_head = "decision-red", "Sıkı Teminat / Limit Kısıtı Gerekli"

        headroom_txt = (
            f"<b>+{fmt_ccy(bank_rx.debt_headroom_ccy, adv_ccy)}</b> ek güvenli limit mevcut"
            if bank_rx.debt_headroom_ccy >= 0
            else f"<b>{fmt_ccy(abs(bank_rx.debt_headroom_ccy), adv_ccy)}</b> borç fazlası (limit aşımı) var"
        )
        liq_note = (
            f" Nakit tamponu dahil yıllık likidite primi <b>+{bank_rx.liquidity_spread_bps:.0f} baz puan</b>."
            if abs(bank_rx.liquidity_spread_bps - bank_rx.spread_adjustment_bps) >= 0.5
            else ""
        )
        st.markdown(
            f'<div class="decision-card {b_cls}"><strong>🏦 Kredi Komitesi Özeti (2026–{target_year}): {b_head}</strong><br>'
            f'Karbon + kur riski kaynaklı yıllıklandırılmış kovenant risk primi <b>+{bank_rx.spread_adjustment_bps:.0f} baz puan</b>;{liq_note} '
            f'{max_lev:.1f}x kuralına göre {headroom_txt}.</div>',
            unsafe_allow_html=True,
        )

        b1, b2 = st.columns(2)
        b1.metric(
            "Yıllık Kovenant Primi",
            f"+{bank_rx.spread_adjustment_bps:.0f} bps",
            f"2026–{target_year} ({bank_rx.horizon_years}y), LGD %{lgd_pct}",
            delta_color="inverse",
            help="2026'dan hedef yıla kadar kümülatif ICR < 1,0x ihlal olasılığının yıllıklandırılmış hazard rate (1 - (1-P)^(1/T)) üzerinden LGD ile çarpılmış risk primidir.",
        )
        b2.metric(
            "Nakit Tamponlu Likidite Primi",
            f"+{bank_rx.liquidity_spread_bps:.0f} bps",
            f"Nakit: {fmt_ccy(bank_rx.cash_buffer_ccy, adv_ccy)}",
            delta_color="inverse",
            help="Şirketin kasasındaki nakit geçici kâr düşüşlerini karşılayarak gerçek temerrüt olasılığını azaltır. Bu değer yalnızca nakit tamamen tükenirse oluşan yıllıklandırılmış primi gösterir.",
        )
        b3, b4 = st.columns(2)
        b3.metric(
            "Güvenli Borç Alanı (Limit)",
            fmt_ccy(bank_rx.debt_headroom_ccy, adv_ccy),
            ("Ek limit açılabilir" if bank_rx.debt_headroom_ccy >= 0 else "Mevcut borç tavanı aşıyor"),
            delta_color=("normal" if bank_rx.debt_headroom_ccy >= 0 else "off"),
            help=f"Kötü %5 FAVÖK üzerinden {max_lev:.1f}x Net Borç/FAVÖK kuralına göre kalan veya aşılan kredi kapasitesi.",
        )
        b4.metric(
            "Performans Kredisi İndirimi (SLL)",
            f"-{bank_rx.sll_spread_saving_bps:.0f} bps",
            f"Yıllık ΔPD: +%{bank_rx.delta_pd_pct:.1f}",
            help=f"Müşteri değişken tarife yükünü %{green_red_pct} düşürdüğünde kovenant risk priminde açılan faiz indirim alanı (İzleme ICR < 1,5x: %{bank_rx.watch_icr_lt_1_5_pct:.1f}).",
        )

        section_header(
            f"Mevcut Net Borç vs. {target_year} Güvenli Borç Tavanı ({max_lev:.1f}x)",
            "Mavi çubuk şirketin bugünkü gerçek net borcunu, yeşil çubuk ise kötü %5 karbon/kur şokunda bankanın güvenle taşıyabileceği maksimum borç limitini gösterir.",
            pitch_tip="Mavi çubuk yeşili aşıyorsa banka ek limit yerine teminat veya dönüşüm kredisi ister.",
        )
        cur_nd = adv_profile.net_debt / 1e6
        safe_nd = bank_rx.max_safe_net_debt_p95_ccy / 1e6
        fig_dc = go.Figure(
            go.Bar(
                x=["Mevcut Net Borç", f"Güvenli Tavan ({max_lev:.1f}x)"],
                y=[cur_nd, safe_nd],
                marker_color=["#2563EB", "#10B981"],
                text=[f"{cur_nd:,.0f}", f"{safe_nd:,.0f}"],
                textposition="outside",
                constraintext="none",
                textfont=dict(size=12, family=FONT_FAMILY, color="#0F172A"),
                cliponaxis=False,
            )
        )
        fig_dc.update_layout(
            yaxis_title=f"Tutar ({ccy_unit_label(adv_ccy)})",
            yaxis_range=[0, max(cur_nd, safe_nd, 1.0) * 1.24],
            showlegend=False,
        )
        st.plotly_chart(apply_chart_theme(fig_dc, height=340), width="stretch")

# ---------------------------------------------------------------------------
# TAB 3: Bank / CFO Custom Stress Tester (Module C)
# ---------------------------------------------------------------------------
with tab_custom:
    section_header(
        "Herhangi Bir Şirket İçin Canlı Stres Testi (Banka / CFO Aracı)",
        "Buraya bir banka müşterisinin veya kendi şirketinin bilgilerini girerek 2026–2034 karbon riskini anında ölçebilirsin. Örnek hazır sektörlerden biriyle başlayıp sayıları değiştirebilirsin.",
        pitch_tip="Sadece 3 BIST şirketini değil, bankadaki herhangi bir ihracatçı kredi müşterisini tek ekranda test edebiliyoruz.",
    )
    PRESETS = {
        "Çimento İhracatçısı": dict(
            preset="cement_clinker",
            name="Örnek Çimento A.Ş.",
            ccy="TRY",
            ebitda=1_800.0,
            revenue=9_500.0,
            net_debt=4_200.0,
            cash=800.0,
            interest=750.0,
            cpltd=450.0,
            st_debt=1_600.0,
            fx_usd=25.0,
            fx_eur=40.0,
            eu_ton=250_000.0,
            intensity=0.82,
            bench=EU_ETS_BENCHMARKS["cement_clinker"],
        ),
        "Klasik Çelik (BOF)": dict(
            preset="bof_hot_metal",
            name="Örnek Entegre Çelik A.Ş.",
            ccy="USD",
            ebitda=300.0,
            revenue=2_400.0,
            net_debt=600.0,
            cash=150.0,
            interest=120.0,
            cpltd=100.0,
            st_debt=250.0,
            fx_usd=0.0,
            fx_eur=0.0,
            eu_ton=350_000.0,
            intensity=2.05,
            bench=EU_ETS_BENCHMARKS["bof_hot_metal"],
        ),
        "Elektrik Ark Ocağı (EAF)": dict(
            preset="eaf_carbon_steel",
            name="Örnek EAF Çelik A.Ş.",
            ccy="TRY",
            ebitda=2_200.0,
            revenue=18_000.0,
            net_debt=5_500.0,
            cash=900.0,
            interest=900.0,
            cpltd=500.0,
            st_debt=2_800.0,
            fx_usd=60.0,
            fx_eur=20.0,
            eu_ton=180_000.0,
            intensity=0.52,
            bench=EU_ETS_BENCHMARKS["eaf_carbon_steel"],
        ),
        "Alüminyum İhracatçısı": dict(
            preset="aluminum_primary",
            name="Örnek Alüminyum A.Ş.",
            ccy="USD",
            ebitda=140.0,
            revenue=950.0,
            net_debt=320.0,
            cash=70.0,
            interest=48.0,
            cpltd=40.0,
            st_debt=110.0,
            fx_usd=0.0,
            fx_eur=0.0,
            eu_ton=80_000.0,
            intensity=2.35,
            bench=EU_ETS_BENCHMARKS["aluminum_primary"],
        ),
    }

    chosen_preset_label = st.selectbox(
        "Hazır Sektör Şablonu",
        list(PRESETS.keys()),
        help="Sektör seçtiğinde ortalama üretim karbon yoğunluğu ve örnek bilanço sayıları otomatik dolar.",
    )
    pv = PRESETS[chosen_preset_label]
    if st.session_state.get("mc_active_preset") != chosen_preset_label:
        st.session_state["mc_active_preset"] = chosen_preset_label
        st.session_state["mc_name"] = pv["name"]
        st.session_state["mc_ccy"] = pv["ccy"]
        st.session_state["mc_ebitda"] = pv["ebitda"]
        st.session_state["mc_revenue"] = pv["revenue"]
        st.session_state["mc_net_debt"] = pv["net_debt"]
        st.session_state["mc_cash"] = pv["cash"]
        st.session_state["mc_interest"] = pv["interest"]
        st.session_state["mc_cpltd"] = pv["cpltd"]
        st.session_state["mc_st_debt"] = pv["st_debt"]
        st.session_state["mc_fx_usd"] = pv["fx_usd"]
        st.session_state["mc_fx_eur"] = pv["fx_eur"]
        st.session_state["mc_eu_ton"] = pv["eu_ton"]
        st.session_state["mc_intensity"] = pv["intensity"]
        st.session_state["mc_bench"] = pv["bench"]

    with st.expander("📝 Şirket Bilgilerini Düzenle", expanded=True):
        in1, in2 = st.columns(2)
        with in1:
            st.markdown("**Şirket & Kâr**")
            mc_name = st.text_input("Şirket Adı", key="mc_name", help="Raporda ve grafikte görünecek ad.")
            mc_ccy = st.selectbox("Para Birimi", ["TRY", "USD"], key="mc_ccy", help="Şirketin bilanço para birimi.")
            mc_ebitda = st.number_input(
                f"Yıllık Faaliyet Kârı ({ccy_unit_label(mc_ccy)})",
                min_value=1.0,
                key="mc_ebitda",
                help="FAVÖK: Faiz ve vergi öncesi esas faaliyet kârı.",
            )
            mc_revenue = st.number_input(
                f"Yıllık Satış Geliri ({ccy_unit_label(mc_ccy)})",
                min_value=1.0,
                key="mc_revenue",
                help="Şirketin toplam yıllık cirosu.",
            )
            st.markdown("**AB İhracatı & Karbon**")
            mc_eu_ton = st.number_input(
                "AB'ye Yıllık İhracat (ton)",
                min_value=0.0,
                step=10_000.0,
                key="mc_eu_ton",
                help="Avrupa Birliği ülkelerine satılan yıllık ürün miktarı.",
            )
            mc_intensity = st.number_input(
                "1 Ton Ürünün Karbonu (tCO2/t)",
                min_value=0.0,
                max_value=15.0,
                step=0.05,
                key="mc_intensity",
                help="Bu şirketin 1 ton ürün üretirken saldığı sera gazı miktarı. Sayı büyüdükçe vergi artar.",
            )
        with in2:
            st.markdown("**Borç Yükü**")
            mc_net_debt = st.number_input(
                f"Net Borç ({ccy_unit_label(mc_ccy)})",
                min_value=0.0,
                key="mc_net_debt",
                help="Toplam banka/tahvil borcundan eldeki nakit düşüldüğünde kalan net borç.",
            )
            mc_cash = st.number_input(
                f"Nakit & Benzerleri ({ccy_unit_label(mc_ccy)})",
                min_value=0.0,
                key="mc_cash",
                help="Kısa süreli nakit açığını karşılayan likidite tamponu (likidite stresi hesabında kullanılır).",
            )
            mc_interest = st.number_input(
                f"Yıllık Faiz Gideri ({ccy_unit_label(mc_ccy)})",
                min_value=0.1,
                key="mc_interest",
                help="Şirketin bir yılda ödediği toplam kredi faizi.",
            )
            mc_cpltd = st.number_input(
                f"1 Yıllık Ana Para Taksiti ({ccy_unit_label(mc_ccy)})",
                min_value=0.0,
                key="mc_cpltd",
                help="Gelecek 12 ay içinde vadesi gelen uzun vadeli kredi ana para ödemesi.",
            )
            mc_st_debt = st.number_input(
                f"Toplam Kısa Vadeli Borç ({ccy_unit_label(mc_ccy)})",
                min_value=0.0,
                key="mc_st_debt",
                help="Döviz borç oranını belirlemek için kullanılan 1 yıl vadeli toplam finansal borç.",
            )
            mc_bench = st.number_input(
                "AB Temiz Tesis Eşiği (tCO2/t)",
                min_value=0.0,
                max_value=10.0,
                step=0.05,
                key="mc_bench",
                help="Avrupa'da ücretsiz hak hesabında referans alınan sektör ortalaması.",
            )
            mc_fx_usd = st.number_input("Döviz Borç (mn USD)", min_value=0.0, key="mc_fx_usd", help="Kriz kur stresinde yeniden değerlenecek Dolar kredi tutarı.")
            mc_fx_eur = st.number_input("Döviz Borç (mn EUR)", min_value=0.0, key="mc_fx_eur", help="Kriz kur stresinde yeniden değerlenecek Euro kredi tutarı.")

    custom_profile = build_custom_profile(
        company_id="CUSTOM_BORROWER",
        company_name=mc_name or "Özel Müşteri",
        sector_preset=pv["preset"],
        reporting_currency=mc_ccy,
        ebitda=mc_ebitda * 1e6,
        revenue=mc_revenue * 1e6,
        net_debt=mc_net_debt * 1e6,
        interest_expense=mc_interest * 1e6,
        cpltd=mc_cpltd * 1e6,
        total_st_debt=mc_st_debt * 1e6,
        eu_export_tonnes=mc_eu_ton,
        embedded_intensity=mc_intensity,
        eu_benchmark_override=mc_bench,
        fx_debt_usd=mc_fx_usd * 1e6,
        fx_debt_eur=mc_fx_eur * 1e6,
        cash_and_equivalents=mc_cash * 1e6,
    )

    custom_res = run_monte_carlo(custom_profile, cal, sim_config)
    cm_yr = custom_res.annual_metrics[yr_idx]

    p_breach = cm_yr.prob_term_dscr_lt_1_0 * 100.0
    erosion = cm_yr.ebitda_erosion_pct_p95
    if p_breach >= 20.0 or cm_yr.icr_p05 < 1.0 or erosion >= 40.0:
        css_cls, icon, title_txt, desc_txt = (
            "decision-red",
            "🔴",
            "Yüksek Risk — Teminat / Dönüşüm Kredisi Gerekli",
            f"{target_year} kötü %5 senaryoda faaliyet kârının %{erosion:.1f}'i eriyor, taksit krizi olasılığı %{p_breach:.1f}. Banka açısından ek teminat veya tarife düşüşüne bağlı yapılandırılmış dönüşüm kredisi şartı mantıklıdır.",
        )
    elif p_breach >= 5.0 or cm_yr.icr_p05 < 1.5 or erosion >= 15.0:
        css_cls, icon, title_txt, desc_txt = (
            "decision-amber",
            "🟡",
            "Orta Risk — İzleme & Yapılandırılmış Kredi Fırsatı",
            f"{target_year} kötü %5 senaryoda kâr erimesi %{erosion:.1f}, faiz karşılama {cm_yr.icr_p05:.2f}x. Müşteriye düşük maliyetli verimlilik yatırımı finansmanı teklif edilebilir.",
        )
    else:
        css_cls, icon, title_txt, desc_txt = (
            "decision-green",
            "🟢",
            "Düşük Risk — Rahat Ödeme Bölgesi",
            f"{target_year} kötü %5 senaryoda kâr erimesi sadece %{erosion:.1f} ve taksit krizi olasılığı %{p_breach:.1f}.",
        )

    st.markdown(
        f'<div class="decision-card {css_cls}"><strong>{icon} {title_txt}</strong><br>{desc_txt}</div>',
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns(2)
    c1.metric("Klasik Excel Hesabı", fmt_ccy(cm_yr.static_cbam_ccy, mc_ccy), help="Sabit karbon fiyatıyla hesaplanan yıllık fatura.")
    c2.metric(
        "Kötü %5 Senaryo (P95)",
        fmt_ccy(cm_yr.cbam_ccy_p95, mc_ccy),
        f"Excel'den %{cm_yr.underestimation_gap_p95_pct:+.0f} fazla",
        delta_color="inverse",
        help="Olumsuz piyasa koşullarında yıllık maksimum %95'lik fatura.",
    )
    c3, c4 = st.columns(2)
    c3.metric("Kâr Erimesi (P95)", f"%{cm_yr.ebitda_erosion_pct_p95:.1f}", help="Kötü %5 senaryoda eriyen faaliyet kârı yüzdesi.")
    c4.metric(
        "Taksit Ödeme Gücü (DSCR)",
        f"{cm_yr.term_dscr_baseline:.2f}x → {cm_yr.term_dscr_p05:.2f}x",
        f"< 1,0x riski: %{p_breach:.1f}",
        delta_color="inverse",
        help="Faaliyet kârının hem faiz hem de 1 yıllık uzun vadeli ana para taksitini karşılama katı.",
    )

    lever_base = cm_yr.cbam_ccy_p95 / 1e6
    prof_green = dataclasses.replace(custom_profile, embedded_intensity=custom_profile.embedded_intensity * 0.75)
    cfg_pt30 = dataclasses.replace(sim_config, pass_through_pct=min(1.0, max(sim_config.pass_through_pct, 0.30)))
    lever_green = run_monte_carlo(prof_green, cal, sim_config).annual_metrics[yr_idx].cbam_ccy_p95 / 1e6
    lever_pt30 = run_monte_carlo(custom_profile, cal, cfg_pt30).annual_metrics[yr_idx].cbam_ccy_p95 / 1e6
    lever_both = run_monte_carlo(prof_green, cal, cfg_pt30).annual_metrics[yr_idx].cbam_ccy_p95 / 1e6

    section_header(
        "Yıllık Vergi Riski (2026–2034)",
        "Girilen şirketin 2026'dan 2034'e kadar ödeyebileceği yıllık karbon faturasının klasik Excel ile karşılaştırması.",
    )
    st.plotly_chart(build_clean_fan_chart(custom_res, show_p99=False), width="stretch")

    section_header(
        f"Faturayı Nasıl Düşürürüz? ({target_year} P95)",
        "Şirketin karbon yoğunluğunu %25 düşürmesi (yeşil yatırım) ve maliyetin en az %30'unu Avrupalı müşteriye yansıtması halinde vergi faturasının ne kadar azaldığını gösterir.",
        pitch_tip="Bu grafik CFO'ya yeşil yatırımın kendini kaç milyon TL/USD geri ödeyeceğini tek bakışta gösterir.",
    )
    saving_labels = []
    for v in (lever_base, lever_green, lever_pt30, lever_both):
        if lever_base > 0 and v < lever_base:
            pct_save = (1.0 - v / lever_base) * 100.0
            saving_labels.append(f"{v:,.1f} (-%{pct_save:.0f})")
        else:
            saving_labels.append(f"{v:,.1f}")

    lever_fig = go.Figure(
        go.Bar(
            x=["Mevcut", "-%25 Temiz", "%30 Yansıt", "İkisi Birlikte"],
            y=[lever_base, lever_green, lever_pt30, lever_both],
            marker_color=["#EF4444", "#0EA5E9", "#F59E0B", "#10B981"],
            text=saving_labels,
            textposition="outside",
            constraintext="none",
            textfont=dict(size=12, family=FONT_FAMILY, color="#0F172A"),
            cliponaxis=False,
        )
    )
    lever_fig.update_layout(
        yaxis_title=f"Vergi ({ccy_unit_label(mc_ccy)})",
        yaxis_range=[0, max(lever_base, 1.0) * 1.26],
        showlegend=False,
    )
    st.plotly_chart(apply_chart_theme(lever_fig, height=340), width="stretch")

    st.download_button(
        label="⬇️ Özel Test Sonucunu İndir (CSV)",
        data=results_to_df(custom_res).to_csv(index=False).encode("utf-8"),
        file_name=f"cbam_custom_{target_year}.csv",
        mime="text/csv",
    )

# ---------------------------------------------------------------------------
# TAB 3: Market Data (Plain-Turkish Visuals)
# ---------------------------------------------------------------------------
with tab_market:
    st.markdown(
        f'<div class="takeaway-card"><strong>💡 Neden Sabit "80€" Yetmiyor?</strong> '
        f'Son {cal.overlap_days:,} ortak işlem gününde Avrupa karbon fiyatı yıllık <b>%{cal.ann_vol_eua*100:.0f}</b>, '
        f'Euro/TL kuru ise <b>%{cal.ann_vol_eur_try*100:.0f}</b> oynaklık gösterdi. Üstelik iki fiyat her zaman sakin hareket etmiyor.</div>',
        unsafe_allow_html=True,
    )

    section_header(
        "Avrupa Karbon Fiyatı Geçmişi (EUR/ton)",
        "Avrupa Birliği karbon izinlerinin (`CO2.L`) tarihsel günlük fiyatı. Tek başına 80€ gibi bir sayı seçmek bu sert dalgalanmaları görmezden gelir.",
    )
    fig_eua = go.Figure(
        go.Scatter(
            x=eua_df["date"],
            y=eua_df["eua_eur"],
            mode="lines",
            fill="tozeroy",
            fillcolor="rgba(13, 148, 136, 0.08)",
            line=dict(color="#0D9488", width=2),
        )
    )
    fig_eua.update_layout(yaxis_title="EUR / ton CO2")
    st.plotly_chart(apply_chart_theme(fig_eua, height=290), width="stretch")

    section_header(
        "Euro / TL Kuru Geçmişi",
        "Avrupa Merkez Bankası (ECB) günlük Euro/TL referans kuru. Karbon vergisi Euro ile ödendiği için kur artışı TL faturayı doğrudan büyütür.",
    )
    fig_fx = go.Figure(
        go.Scatter(
            x=fx_df["date"],
            y=fx_df["eur_try"],
            mode="lines",
            fill="tozeroy",
            fillcolor="rgba(37, 99, 235, 0.08)",
            line=dict(color="#2563EB", width=2),
        )
    )
    fig_fx.update_layout(yaxis_title="Euro / TL")
    st.plotly_chart(apply_chart_theme(fig_fx, height=290), width="stretch")

    q95_eua = float(rets_df["ret_eua_eur"].quantile(0.95))
    q95_fx = float(rets_df["ret_eur_try"].quantile(0.95))
    is_shock = (rets_df["ret_eua_eur"] >= q95_eua) & (rets_df["ret_eur_try"] >= q95_fx)
    shock_count = int(is_shock.sum())

    section_header(
        f"Hem Karbonun Hem Euro'nun Aynı Gün Sıçradığı Anlar ({cal.joint_95_shock_days} Kriz Günü)",
        (
            f"Her gri nokta normal bir işlem gününü gösterir. Kırmızı elmaslar hem karbon fiyatının hem Euro/TL kurunun aynı gün en yüksek %5'lik sıçramayı yaptığı çifte şok günleridir. "
            f"Tam bağımsızlık altında beklenen sayı **{cal.expected_indep_95_days:.1f} gün** iken gerçek veride **{cal.joint_95_shock_days} gün** görüldü "
            f"(koşullu kuyruk olasılığı **%{cal.empirical_upper_tail_dep_95*100:.1f}** vs %5,0; binom testi `p = {cal.tail_dep_pvalue:.4f}`). "
            f"Bu nedenle sıfır kuyruk bağımlılığı varsayan Gauss kopulası yerine çok değişkenli **Student-t** kullanıyoruz."
        ),
        pitch_tip=f"Doğrusal korelasyon ~0,02 görünse de gerçek veride bağımsızlıkta beklenenin ~{cal.joint_95_shock_days / max(0.1, cal.expected_indep_95_days):.1f} katı çifte şok günü var; Student-t bu kuyruk bağımlılığını yakalıyor.",
    )
    fig_sc = go.Figure()
    normal_df = rets_df[~is_shock]
    shock_df = rets_df[is_shock]
    fig_sc.add_trace(
        go.Scatter(
            x=normal_df["ret_eua_eur"] * 100,
            y=normal_df["ret_eur_try"] * 100,
            mode="markers",
            name="Normal Günler",
            marker=dict(size=5, color="rgba(148, 163, 184, 0.5)"),
        )
    )
    fig_sc.add_trace(
        go.Scatter(
            x=shock_df["ret_eua_eur"] * 100,
            y=shock_df["ret_eur_try"] * 100,
            mode="markers",
            name=f"Çifte Şok Günü ({shock_count} gün)",
            marker=dict(size=10, color="#DC2626", symbol="diamond"),
        )
    )
    fig_sc.update_layout(
        xaxis_title="O gün karbon fiyatı ne kadar değişti? (%)",
        yaxis_title="O gün Euro/TL ne kadar değişti? (%)",
    )
    st.plotly_chart(apply_chart_theme(fig_sc, height=340), width="stretch")

    with st.expander("🔍 Teknik Korelasyon Matrisi (İleri Düzey / İstatistik Meraklıları İçin)", expanded=False):
        corr_cols = ["ret_eua_eur", "ret_eur_try", "ret_eur_usd", "ret_usd_try"]
        nice = ["EUA (EUR)", "EUR/TRY", "EUR/USD", "USD/TRY"]
        corr_mat = rets_df[corr_cols].corr().to_numpy()
        fig_hm = go.Figure(
            go.Heatmap(
                z=np.round(corr_mat, 3),
                x=nice,
                y=nice,
                colorscale="RdBu",
                zmin=-1,
                zmax=1,
                text=np.round(corr_mat, 3),
                texttemplate="%{text}",
            )
        )
        st.plotly_chart(apply_chart_theme(fig_hm, height=340), width="stretch")

# ---------------------------------------------------------------------------
# TAB 4: Plain Glossary & Verified Sources
# ---------------------------------------------------------------------------
with tab_glossary:
    section_header(
        "Sade Terimler Sözlüğü",
        "Projeyi başkasına anlatırken veya ekranı incelerken karşılaştığın tüm kurumsal finans, kredi riski ve tarife terimlerinin 1 cümlelik karşılığı.",
    )
    glossary = [
        ("CBAM (SKDM)", "Avrupa'nın Türkiye'den giden çelik, çimento gibi ürünlere ürettikleri karbon kadar kestiği sınırda karbon vergisi."),
        ("EUA", "Avrupa'da 1 ton karbondioksit salma izninin Euro fiyatı (güncel ~77 EUR/ton)."),
        ("FAVÖK (EBITDA)", "Şirketin faiz ve vergi ödemeden önceki esas faaliyet kârı; kredi taksitini ödeyecek ana para."),
        ("ICR (Faiz Ödeme Gücü)", "Faaliyet kârının yıllık faiz giderine bölümü. 1,0x altı = kâr, faizi bile ödemeye yetmiyor."),
        ("Term DSCR (Taksit Gücü)", "Faaliyet kârının hem faize hem 1 yıllık uzun vadeli ana para taksitine bölümü."),
        ("P95 (Kötü %5 Senaryo)", "Bilgisayarın ürettiği 10.000 gelecek senaryosu içinde en kötü %5'lik dilime denk gelen yüksek fatura."),
        ("Pass-Through (Yansıtma)", "Vergi maliyetinin yüzde kaçını Avrupalı alıcıya fiyat artışı olarak kabul ettirebildiğin."),
        ("AB Temiz Tesis Eşiği", "AB yasasının ücretsiz karbon hakkı hesaplarken kullandığı sektörün verimlilik standardı."),
        ("Student-t Dağılımı", "Piyasalarda normal günlerin yanında ani kriz sıçramalarını ve eşzamanlı kuyruk riskini hesaba katan istatistik modeli."),
        ("Haftalık Ortalama (Asya Etkisi)", "AB yasası gereği karbon vergisi yıl sonu tek gün değil haftalık ortalama fiyattan ödenir; ortalama almak oynaklığı düşürür."),
        ("Kuyruk Bağımlılığı", "Normal günlerde ilgisiz görünen iki riskin (karbon ve kur) kriz günlerinde aynı anda sıçrama eğilimi."),
        ("Yıllıklandırılmış Risk Primi & Nakit Tamponu", "Kümülatif kırılma ihtimalinin kredi vadesine yıllık dağıtılması (hazard rate) ve kasadaki nakdin geçici kâr düşüşlerini emmesi."),
    ]
    glossary_html = "".join(
        f"<tr><td class='term-col'>{term}</td><td>{desc}</td></tr>" for term, desc in glossary
    )
    st.markdown(
        "<table class='glossary-table'><thead><tr>"
        "<th>Terim</th><th>Sade Anlamı</th>"
        "</tr></thead><tbody>" + glossary_html + "</tbody></table>",
        unsafe_allow_html=True,
    )

    with st.expander("📐 Metodoloji & Model Sınırları (Quant Şeffaflık Notu)", expanded=False):
        st.markdown(
            f"""
            1. **Karbon Fiyatı Proxy'si (`CO2.L`):** Fiziki EUA destekli ETC kullanıldığı için futures roll/contango maliyeti yoktur. Yıllık yönetim ücreti (TER) oynaklığı etkilemez; yalnızca borsa alım-satım makası (tracking error) günlük volatiliteyi çok hafif yukarı çekebilir.
            2. **Haftalık Ortalama (Asya Etkisi):** AB CBAM Tüzüğü Md. 21 uyarınca sertifika fiyatı dönemsel ortalamadır. Varsayılan **52 adımlı haftalık ortalama** modu bunu birebir yansıtır; *Yıl Sonu Spot* modu muhafazakâr üst sınır karşılaştırması içindir.
            3. **Gerçek Dünya (ℙ) vs. Risk-Nötr (ℚ) ve `drift = 0`:** Model türev fiyatlama (ℚ) değil, banka kredi riski (ℙ) dünyasındadır. Bilançolar **TMS 29 sabit reel TL** olduğundan `EUR/TRY drift = 0` reel kur sabitliği (SAGP) baz çizgisidir; nominal kur artışı eklenirse FAVÖK de enflasyonla büyütülmelidir.
            4. **Haftalık Student-t ve CLT:** Günlük `df = {cal.student_t_df:.2f}` değerini doğrudan yıllık adıma koymak yıl içi Merkezi Limit Teoremi (CLT) sönümlemesini atlardı. v2 motorunda **52 haftalık alt adım** ve haftalık seriden kalibre edilmiş **`df = {cal.student_t_df_weekly:.2f}`** kullanılır.
            5. **Kuyruk Bağımlılığı ve `ρ = 0,45`:** `1.297` ortak işlem gününde `9` çifte ≥95% şok günü görülmüştür (bağımsızlık altında beklenen `{cal.expected_indep_95_days:.2f}`, binom `p = {cal.tail_dep_pvalue:.4f}`). Çok değişkenli Student-t bu kuyruk bağımlılığını yakalar. `ρ = 0,45` tarihsel tahmin değil, **uzman korelasyon kırılması stres parametresidir**.
            6. **Yıllıklandırılmış Risk Primi ve Nakit Tamponu:** Tek yıl `P(ICR < 1)` değeri gerçek temerrüt olasılığı (PD) değildir. v2 kredi masası `2026–T` kümülatif olasılığını yıllık hazard rate'e (`1 - (1-P)^(1/T)`) çevirir ve **nakit tamponu (`cash_and_equivalents`)** tükenme riskini ayrı bir likidite primi olarak raporlar.
            """
        )

    st.info(
        "**Neden Çimsa (CIMSA) listede yok?**  \n"
        "Çimsa'nın İspanya ve İrlanda'da da fabrikaları var. Resmi 2025 raporlarında *'Türkiye'den Avrupa'ya tam kaç ton sattım ve bunun karbonu ne kadar?'* "
        "bilgisini ayrı ayırmadığı için tahmin yürütmek yerine sıfır-varsayım kuralıyla listeden çıkardık."
    )

    with st.expander("📄 Resmi 2025 PDF Kaynak ve Denetim Tablosu (102 Doğrulanmış Metrik)", expanded=False):
        companies_dict = verified_payload["companies"]
        filter_ticker = st.multiselect(
            "Şirket Filtrele",
            options=list(companies_dict.keys()),
            default=list(companies_dict.keys()),
        )
        audit_rows = []
        for ticker in filter_ticker:
            info = companies_dict[ticker]
            verdict = info["go_no_go"]
            for section in ("financials", "cbam_and_operations"):
                for key, entry in info.get(section, {}).items():
                    val = entry.get("value")
                    audit_rows.append(
                        {
                            "Şirket": ticker,
                            "Durum": verdict,
                            "Metrik": key,
                            "Değer": (
                                f"{val:,.4f}".rstrip("0").rstrip(".")
                                if isinstance(val, (int, float))
                                else str(entry.get("status", val))
                            ),
                            "Birim / Not": entry.get("unit") or entry.get("reason", ""),
                            "Kaynak PDF": entry.get("source_file", ""),
                            "Sayfa": entry.get("page", "—"),
                        }
                    )
        st.dataframe(pd.DataFrame(audit_rows), hide_index=True, width="stretch", height=360)
