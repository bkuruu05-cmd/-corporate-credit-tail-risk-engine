# Faz 2 — Stokastik CBAM (SKDM) ve Kredi Riski Simülasyon Raporu

**Piyasa Kalibrasyon Tarihi:** FX `2026-12-10`, EUA `2026-12-11` (`1297` ortak işlem günü)  
**Spot Piyasa Verileri:** EUA = `77.40 EUR/t` | `EUR/TRY = 55.4666` | `EUR/USD = 1.0855` | `USD/TRY = 51.0977`  
**Kalibre Edilmiş Yıllık Oynaklık ve Kuyruk:** EUA `%37.80`, EUR/TRY `%20.07`, EUR/USD `%7.62` | Student-t `df` (günlük `= 4.00`, haftalık `= 4.87`)  
**Kuyruk Bağımlılığı (EUA & EUR/TRY ≥95%):** `9` ortak şok günü (bağımsızlıkta beklenen `3.24`, koşullu `%13.8`, binom `p = 0.0061`)  
**Yöntem (Quant v2):** Regülasyon (EU) 2023/956 Madde 31 kademeli geçişi (`2026: %2,5` -> `2034: %100`), haftalık 52 adımlı ortalama fiyatlama (`weekly_average`, Md. 21), `10.000` Monte Carlo yolu (`seed=42`).

---

## 1. Yöneticiler İçin Sade Özet (Bu Sonuçlar Ne Anlama Geliyor?)

- **Statik Excel (80 EUR/t) Neden Yanıltır?** Karbon fiyatı (`%37,80` yıllık oynaklık) ve döviz kuru (`%20,07` oynaklık) sabit durmaz. Özellikle `2030` (%48,5 geçiş) ve `2034` (%100 geçiş) ufuklarında en kötü `%5`'lik senaryolarda (`P95` CBAM-at-Risk) ödenen karbon faturası, klasik 80 EUR Excel hesabının **2 katını aşabilmektedir**.
- **Faiz Karşılama (ICR) ve Borç Servisi (Term DSCR):** `ICR = FAVÖK / Faiz` şirketin faaliyet kârıyla yıllık faizini kaç kez ödediğini; `Term DSCR = FAVÖK / (Faiz + 1 Yıllık Uzun Vadeli Anapara Taksiti)` ise uzun vadeli kredi ana taksitleri dahil borcunu çevirme gücünü gösterir (`1,0x` altı şirketin kendi kârıyla borcunu çeviremediği stres bölgedir).
- **3 BIST Benchmarkının Ayrışması:**
  - **EREGL:** `16,95 mn t` BOF doğrudan emisyonu ve `~783 bin ton` AB ihracatıyla mutlak tutarda en büyük CBAM riskini taşır (`2034` baz P95 senaryoda FAVÖK erimesi çok belirgindir).
  - **KCAER:** Net borç/FAVÖK oranı (`0,65x`) düşük olduğu için borç servisi dirençlidir; ancak kütük prekürsörü dahil `1,87 tCO2e/t` yoğunluk nedeniyle AB geçişi tamamlandığında kâr marjı hassaslaşır.
  - **IZMDC:** EAF üretim sayesinde birim karbon yoğunluğu (`0,465 tCO2e/t`) çok düşük olup AB ihracatı `29.125 ton` ile sınırlıdır. Ancak yüksek kısa/döviz ağırlıklı borç yükü yüzünden asıl kırılganlığı **karbon vergisinden ziyade kur şoku (`tail_stress_regime`)** yaratır; çelik segmenti tek başına ele alındığında borç baskısı çok yüksektir.

---

## 2. Baz Senaryo (`base_student_t`) — 2026, 2030 ve 2034 Özeti
*(Yalnızca saf CBAM etkisi; kur kaynaklı borç yeniden değerlemesi kapalı)*

| Şirket | Yıl | Statik (80€) | P50 CBAM | P95 CBAM-at-Risk | Fark (P95 vs 80€) | FAVÖK Erimesi (P95) | Baz ICR -> P05 ICR | P(Term DSCR < 1,0x) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `EREGL` | 2026 | $54.45M | $51.21M | $74.83M | `+37.4%` | `%14.94` | `1.57x` -> `1.33x` | `%100.0` |
| `EREGL` | 2030 | $95.99M | $67.59M | $249.04M | `+159.5%` | `%49.71` | `1.57x` -> `0.79x` | `%100.0` |
| `EREGL` | 2034 | $142.49M | $73.65M | $462.62M | `+224.7%` | `%92.34` | `1.57x` -> `0.12x` | `%100.0` |
| `KCAER` | 2026 | 201.3 mn TL | 188.4 mn TL | 287.4 mn TL | `+42.8%` | `%9.24` | `3.70x` -> `3.36x` | `%0.0` |
| `KCAER` | 2030 | 415.1 mn TL | 273.2 mn TL | 1,170.4 mn TL | `+182.0%` | `%37.65` | `3.70x` -> `2.30x` | `%1.0` |
| `KCAER` | 2034 | 654.5 mn TL | 295.3 mn TL | 2,262.7 mn TL | `+245.7%` | `%72.79` | `3.70x` -> `1.01x` | `%5.7` |
| `IZMDC_CONSOLIDATED` | 2026 | 33.0 mn TL | 30.9 mn TL | 47.1 mn TL | `+42.8%` | `%1.68` | `1.36x` -> `1.34x` | `%100.0` |
| `IZMDC_CONSOLIDATED` | 2030 | 45.8 mn TL | 30.1 mn TL | 129.1 mn TL | `+182.0%` | `%4.59` | `1.36x` -> `1.30x` | `%100.0` |
| `IZMDC_CONSOLIDATED` | 2034 | 60.1 mn TL | 27.1 mn TL | 207.8 mn TL | `+245.7%` | `%7.39` | `1.36x` -> `1.26x` | `%100.0` |
| `IZMDC_STEEL_SEGMENT` | 2026 | 33.0 mn TL | 30.9 mn TL | 47.1 mn TL | `+42.8%` | `%12.01` | `0.19x` -> `0.17x` | `%100.0` |
| `IZMDC_STEEL_SEGMENT` | 2030 | 45.8 mn TL | 30.1 mn TL | 129.1 mn TL | `+182.0%` | `%32.90` | `0.19x` -> `0.13x` | `%100.0` |
| `IZMDC_STEEL_SEGMENT` | 2034 | 60.1 mn TL | 27.1 mn TL | 207.8 mn TL | `+245.7%` | `%52.95` | `0.19x` -> `0.09x` | `%100.0` |
| `CUSTOM_CEMENT_DEMO` | 2026 | 160.1 mn TL | 149.8 mn TL | 228.6 mn TL | `+42.8%` | `%12.70` | `2.40x` -> `2.10x` | `%0.0` |
| `CUSTOM_CEMENT_DEMO` | 2030 | 513.7 mn TL | 338.1 mn TL | 1,448.5 mn TL | `+182.0%` | `%80.47` | `2.40x` -> `0.47x` | `%25.4` |
| `CUSTOM_CEMENT_DEMO` | 2034 | 909.7 mn TL | 410.4 mn TL | 3,145.0 mn TL | `+245.7%` | `%174.72` | `2.40x` -> `-1.79x` | `%38.1` |

---

## 3. Eşzamanlı Karbon + Kur Kuyruk Stresi (`tail_stress_regime`: `rho = 0,45` + Döviz Borç Yeniden Değerleme)
*(Karbon fiyatının ve EUR/TRY kurunun birlikte fırladığı stres rejimi; 2030 & 2034)*

| Şirket | Yıl | P95 CBAM-at-Risk | P99 CBAM-at-Risk | CVaR (%95 Üst Kuyruk Ort.) | FAVÖK Erimesi (P95) | P05 Term DSCR | P(Term DSCR < 1,0x) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `EREGL` | 2030 | $248.05M | $440.99M | $373.97M | `%49.51` | `0.36x` | `%100.0` |
| `EREGL` | 2034 | $462.59M | $989.05M | $812.84M | `%92.33` | `0.06x` | `%100.0` |
| `KCAER` | 2030 | 1,445.1 mn TL | 3,033.8 mn TL | 2,469.6 mn TL | `%46.49` | `1.03x` | `%4.8` |
| `KCAER` | 2034 | 3,092.7 mn TL | 8,229.2 mn TL | 6,824.4 mn TL | `%99.49` | `0.01x` | `%11.8` |
| `IZMDC_CONSOLIDATED` | 2030 | 159.4 mn TL | 334.6 mn TL | 272.4 mn TL | `%5.67` | `0.44x` | `%64.2` |
| `IZMDC_CONSOLIDATED` | 2034 | 284.0 mn TL | 755.6 mn TL | 626.6 mn TL | `%10.10` | `0.36x` | `%55.0` |
| `IZMDC_STEEL_SEGMENT` | 2030 | 159.4 mn TL | 334.6 mn TL | 272.4 mn TL | `%40.62` | `0.04x` | `%100.0` |
| `IZMDC_STEEL_SEGMENT` | 2034 | 284.0 mn TL | 755.6 mn TL | 626.6 mn TL | `%72.37` | `0.02x` | `%100.0` |
| `CUSTOM_CEMENT_DEMO` | 2030 | 1,788.5 mn TL | 3,754.6 mn TL | 3,056.4 mn TL | `%99.36` | `0.01x` | `%34.9` |
| `CUSTOM_CEMENT_DEMO` | 2034 | 4,298.6 mn TL | 11,438.0 mn TL | 9,485.3 mn TL | `%238.81` | `-1.33x` | `%41.3` |

---

## 4. Metodoloji Hassasiyeti (`benchmark_adjusted` vs `linear_phase_in` — 2026 & 2030)
*(AB Regülasyonu'ndaki ücretsiz tahsisat düşümü ile kaba lineer çarpımın farkı — P95 CBAM-at-Risk)*

| Şirket | Yıl | Yasal AB Benchmark (`benchmark_adjusted`) P95 | Lineer Geçiş (`linear_phase_in`) P95 |
|---|---:|---:|---:|
| `EREGL` | 2026 | $74.83M | $4.90M |
| `EREGL` | 2030 | $249.04M | $179.30M |
| `KCAER` | 2026 | 287.4 mn TL | 23.4 mn TL |
| `KCAER` | 2030 | 1,170.4 mn TL | 895.0 mn TL |
| `IZMDC_CONSOLIDATED` | 2026 | 47.1 mn TL | 2.1 mn TL |
| `IZMDC_CONSOLIDATED` | 2030 | 129.1 mn TL | 82.2 mn TL |

---

## 5. Fiyatlama Bazı Hassasiyeti (`weekly_average` vs `year_end_spot` — Asya Ortalaması Etkisi)
*(AB Yasası Md. 21 haftalık ortalama fiyatı ile yıl sonu tek gün spot fiyatının P95 CBAM-at-Risk karşılaştırması)*

| Şirket | Yıl | Haftalık Ortalama (AB Yasası) P95 | Yıl Sonu Spot P95 | Fark (Ortalama vs Spot) |
|---|---:|---:|---:|---:|
| `EREGL` | 2026 | $74.83M | $93.25M | `-19.7%` |
| `EREGL` | 2030 | $249.04M | $258.86M | `-3.8%` |
| `EREGL` | 2034 | $462.62M | $470.17M | `-1.6%` |
| `KCAER` | 2026 | 287.4 mn TL | 363.1 mn TL | `-20.9%` |
| `KCAER` | 2030 | 1,170.4 mn TL | 1,214.7 mn TL | `-3.6%` |
| `KCAER` | 2034 | 2,262.7 mn TL | 2,256.9 mn TL | `+0.3%` |
| `IZMDC_CONSOLIDATED` | 2026 | 47.1 mn TL | 59.5 mn TL | `-20.9%` |
| `IZMDC_CONSOLIDATED` | 2030 | 129.1 mn TL | 134.0 mn TL | `-3.6%` |
| `IZMDC_CONSOLIDATED` | 2034 | 207.8 mn TL | 207.2 mn TL | `+0.3%` |