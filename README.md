# Corporate Credit & Cash-Flow Tail-Risk Engine (CBAM + FX Stress Testing)

A quantitative corporate credit-risk, tail-stress testing, and treasury decision platform modeling how **correlated commodity (`EUA`) × FX (`EUR/TRY`, `EUR/USD`, `USD/TRY`) shocks** flow through an exporter's income statement, debt-service ratios, credit spread pricing, and capital budgeting.

Starting in 2026, the EU Carbon Border Adjustment Mechanism (**CBAM**) operates as a **variable euro-denominated export tariff**. Traditional deterministic spreadsheets (*"assume €80/t constant"*) hide joint commodity and currency volatility, understating downside EBITDA erosion and covenant breach risk. This engine replaces single-point assumptions with a **52-step weekly multivariate Student-t Monte Carlo framework** calibrated on historical market returns and **102 audited FY2025 corporate financial metrics**.

---

## Core Finance Disciplines Covered

| Discipline | What the Engine Computes |
| :--- | :--- |
| **Quantitative Market & Tail Risk** | 52-step weekly simulation, multivariate Student-t copula (`df_weekly = 4.87`), empirical upper-tail dependence test (`p = 0.0061`), Asian averaging effect (`~-20%` Year-1 P95 vs spot), IAS 21 FX translation (period-average flows vs closing-spot debt), real-world ($\mathbb{P}$) vs risk-neutral ($\mathbb{Q}$) drift controls aligned with TMS 29. |
| **Corporate Credit Risk & Bank Pricing** | Audited FY2025 BIST borrower benchmarks (`EREGL`, `KCAER`, `IZMDC`; strict zero-assumption rejection of `CIMSA`), `ICR`, `Term DSCR`, `Net Debt / EBITDA`, multi-year annualized hazard rate (`1 - (1 - P)^(1/T)`), incremental covenant spread (`+bps`), cash-buffer liquidity distress spread (`cash_and_equivalents`), `3.5x` debt headroom, and performance-linked margin step-down (`-bps`). |
| **Corporate Finance & Treasury Advisory** | Break-even commercial pass-through (`%`) to protect target `ICR` under P95 stress, `0%–100%` forward hedge efficiency curve, and `DCF / WACC` capital budgeting ceiling (`Max CapEx NPV` under P50 and P95 cash-flow savings). |

---

## Use Cases by Finance Desk

- **Kurumsal Kredi Riski & Kredi Komitesi (Corporate Credit / Risk):**
  - Price variable tariff + FX tail exposure into multi-year loan spreads (`+bps`) using annualized incremental hazard rates (`ΔPD_annual × LGD × 10,000`).
  - Separate **temporary covenant stress** (`ICR < 1.0x`) from **cash-exhaustion liquidity distress** using verified balance-sheet cash buffers.
  - Size safe leverage headroom against `3.5x Net Debt / EBITDA` under P95 EBITDA and structure performance-linked margin step-downs (`-bps`).
- **CFO & Kurumsal Hazine (Corporate Finance / Treasury):**
  - Solve the minimum commercial cost pass-through (`%`) required to maintain bankable debt-service coverage in downside regimes.
  - Evaluate forward hedging ratios (`0%–100%`) against P95 cash-flow volatility.
  - Determine the maximum NPV-positive CapEx budget (`DCF / WACC`) for tariff-reduction investments.

---

## Verified Data Policy (Zero-Assumption Rule)

1. **Module B — Audited FY2025 BIST Benchmarks (`102` PDF-cited metrics):**
   - **`PASS`:** `EREGL` (Integrated BOF, USD functional currency, `$2.70B` cash), `KCAER` (Export-heavy rolling mill, TMS 29 TL, `5.18B TL` cash & ST investments), `IZMDC` (EAF, TMS 29 TL, `2.33B TL` cash, Note 3 segment separation isolating steel vs power/port EBITDA).
   - **`FAIL` (Excluded):** `CIMSA` — rejected without imputation because Note 5 omits geographic sales breakdown and FY2025 TSRS consolidates Turkey, Spain, and Ireland operations into a single figure.
2. **Module C — Generic Corporate Stress Tester:**
   - Parametric borrower interface (`cement_clinker`, `bof_hot_metal`, `eaf_carbon_steel`, `aluminum_primary`) allowing credit analysts or CFO teams to stress-test any exporter's balance sheet, FX debt, cash buffer, and tariff exposure instantly.

---

## Empirical Benchmark Results (`base_student_t`, Quant v2 — 10,000 Paths, 52-Week Average)

| Company | Year | Static Tariff (`€80`) | Downside P95 | Static Gap | EBITDA Erosion (P95) | Baseline ICR → P05 ICR |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **EREGL** (USD) | 2026 | `$54.45M` | `$74.83M` | `+37.4%` | `14.94%` | `1.57x` → `1.33x` |
| **EREGL** (USD) | 2030 | `$95.99M` | `$249.04M` | `+159.5%` | `49.71%` | `1.57x` → `0.79x` |
| **EREGL** (USD) | 2034 | `$142.49M` | `$462.62M` | `+224.7%` | `92.34%` | `1.57x` → `0.12x` |
| **KCAER** (TL) | 2030 | `415.1 mn TL` | `1,170.4 mn TL` | `+182.0%` | `37.65%` | `3.70x` → `2.30x` |
| **IZMDC (Consolidated)** | 2034 | `60.1 mn TL` | `207.8 mn TL` | `+245.7%` | `7.39%` | `1.36x` → `1.26x` |
| **IZMDC (Steel Segment)** | 2034 | `60.1 mn TL` | `207.8 mn TL` | `+245.7%` | `52.95%` | `0.19x` → `0.09x` |

### Key Quantitative Findings
- **Deterministic Underestimation:** With empirical annualized volatility of **`37.80%`** (`EUA`) and **`20.07%`** (`EUR/TRY`), P95 tariff cash outflows reach **`2.6x–3.5x`** the static €80 benchmark over `2030–2034`.
- **Asian Averaging Effect (Art. 21):** Intra-year 52-week averaging lowers Year-1 (`2026`) P95 outflows by **`~20%`** versus year-end spot pricing (`EREGL`: `$74.83M` vs `$93.25M`, `-19.7%`; `KCAER`: `287.4 mn TL` vs `363.1 mn TL`, `-20.9%`; `IZMDC`: `47.1 mn TL` vs `59.5 mn TL`, `-20.9%`). By `2034`, cumulative multi-year diffusion dominates intra-year averaging.
- **Empirical Tail Dependence:** Across **`1,297`** overlapping daily return observations, `EUA` and `EUR/TRY` jointly exceeded their 95th percentiles on **`9` days** versus **`3.24` expected** under independence (`13.8%` conditional vs `5.0%`; exact binomial test **`p = 0.0061`**). Multivariate Student-t captures this joint tail clustering where a Gaussian copula assigns zero asymptotic tail dependence.

---

## Model Validation & Quantitative Rigor

| Assumption / Design Point | Validation & Choice |
| :--- | :--- |
| **1. Commodity Proxy (`CO2.L`)** | Uses SparkChange **Physical** Carbon EUA ETC (physically backed, not futures-rolling) → zero contango/roll-yield drag. Management fee (TER) slightly shifts drift without distorting volatility; minor bid-ask tracking noise is slightly conservative on daily vol. |
| **2. Weekly Average vs Spot (Asian Payoff)** | Default `weekly_average` mode averages 52 sub-annual steps per year to match periodic auction settlement (CBAM Art. 21). `year_end_spot` remains available as a conservative upper bound. |
| **3. $\mathbb{P}$ vs $\mathbb{Q}$ and `drift = 0`** | Credit stress testing operates under the real-world measure ($\mathbb{P}$), not derivative pricing ($\mathbb{Q}$). Because TL financials are reported in **TMS 29 constant real purchasing power**, `EUR/TRY drift = 0` represents a constant real FX baseline (avoiding nominal FX vs real EBITDA mismatch). Both `EUA` and `EUR/TRY` drifts are adjustable in the UI. |
| **4. Weekly Student-t & CLT** | Rather than plugging daily `df = 4.00` into single annual steps (which bypasses intra-year CLT aggregation), v2 calibrates **`df_weekly = 4.87`** on non-overlapping 5-day returns and simulates **52 weekly steps per year**. |
| **5. Tail Dependence vs `ρ = 0.45`** | Linear correlation is near zero (`0.0183`), yet joint 95th-pct shocks occur at `2.8x` the independence rate (`p = 0.0061`). The `ρ = 0.45` toggle is explicitly labeled as an **expert correlation-breakdown stress scenario**, not a historical estimate. |
| **6. Hazard-Rate Spread & Cash Buffer** | Single-year `P(ICR < 1)` is not a 1-year PD. The credit desk isolates incremental CBAM risk via a `pass_through = 1.0` counterfactual, annualizes cumulative `2026–T` probability via `1 - (1 - P)^(1/T)`, and reports **cash-buffer liquidity distress** separately from covenant breaches. |

---

## Quick Start

```bash
pip install -r requirements.txt
streamlit run app.py
```

On Windows, launch directly with `baslat.bat`.

### Data Verification, Tests & Batch Report

```bash
python scripts/audit_reports.py
python scripts/verify_market_data.py
python -m unittest discover -s tests -v    # 17 unit & model-validation tests
python scripts/run_phase2_benchmarks.py
```

---

## Project Structure

```text
cbam-risk-engine/
├── app.py                              # Interactive Streamlit & Plotly risk/advisory dashboard
├── baslat.bat                          # One-click Windows launcher
├── requirements.txt
├── src/cbam_engine/
│   ├── cbam_rules.py                   # EU 2023/956 Art. 31 phase-in schedule & sector benchmarks
│   ├── schemas.py                      # Typed dataclasses and strict input validation
│   ├── calibration.py                  # ECB FX & CO2.L volatility, weekly df, tail-dependence test
│   ├── benchmarks.py                   # Audited FY2025 loader (Module B) & custom builder (Module C)
│   ├── simulator.py                    # 52-step weekly Student-t Monte Carlo, IAS 21 FX & cash runway
│   └── advisor.py                      # Pass-through, hedge curve, DCF/WACC CapEx & bps credit spreads
├── scripts/
│   ├── download_phase1.py              # Market series & official filing fetcher
│   ├── verify_market_data.py           # Return calibration & joint shock diagnostics
│   ├── audit_reports.py                # Zero-assumption JSON audit verifier
│   └── run_phase2_benchmarks.py        # Scenario runner & technical report generator
├── data/
│   ├── raw/market/                     # Historical daily ECB FX & CO2.L EUA CSVs
│   └── processed/                      # Verified FY2025 corporate JSON & benchmark outputs
├── reports/                            # Phase 1 data audit & Phase 2 simulation reports
└── tests/test_cbam_engine.py           # 17 unit, Asian-effect, CLT, tail-dep & spread tests
```

---

## Disclaimer

This repository is an open-source quantitative corporate credit-risk and treasury modeling project built exclusively from publicly disclosed FY2025 corporate filings and historical market data. It does not constitute investment, credit, or legal advice.
