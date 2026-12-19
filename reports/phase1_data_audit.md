# Faz 1 — Doğrulanabilir Veri ve Fizibilite Denetim Raporu (`cbam-risk-engine`)

**Denetim Tarihi:** 2026-12-11  
**Mimari Karar:** B+C (Doğrulanmış BIST Şirket Benchmarkları + Parametrik Banka/CFO Stres Motoru)  
**Ana İlke ("Zero-Assumption"):** Her şirket rakamı yalnızca resmi FY2025 KAP / Yatırımcı İlişkileri / TSRS PDF raporlarından kaynak dosya adı ve 1-tabanlı PDF sayfa numarasıyla birebir alınmıştır. Raporda yer almayan hiçbir kırılım tahmin edilmemiş, `NOT_DISCLOSED_IN_REPORT` olarak işaretlenmiştir.

---

## 1. Go / No-Go Karar Özeti

| Ticker | Şirket / Üretim Rotası | FY2025 Finansal | FY2025 CBAM Verisi | Karar | Kritik Gerekçe |
|---|---|---|---|---|---|
| **EREGL** | Ereğli Demir Çelik (Entegre BOF) | Tam (USD + TL, TMS 29 yok) | Tam (SKDM ~%10 hacim, Kapsam 1+2 doğrulandı) | **PASS** | Net döviz/USD finansalları, `8,09 mn ton` ham çelik emisyonu ve `~%10` AB SKDM hacim payı eksiksiz. |
| **KCAER** | Kocaer Çelik (Haddehane / Profil) | Tam (TMS 29 TL, Note 33 faiz dahil) | Tam (Kapsam 1+2+3 ürün yoğunluğu `1,87 tCO2e/t`) | **PASS** | Note 33 faiz kırılımı, Note 38 `56,31 mn EUR` ihracat ve `1,87 tCO2e/t` doğrulanmış ürün yoğunluğu mevcut. *(Not: Sunum p6 "Avrupa %15" AB-27 dışı Avrupa'yı ayırmıyor.)* |
| **IZMDC** | İzmir Demir Çelik (100% EAF + Enerji) | Tam (TMS 29 TL + Note 3 Segment ayrımı) | En Yüksek Granülarite (`29.125 t` GTİP 7216, `0,465 tCO2e/t`) | **PASS** | AB SKDM'ye tabi tonaj ve ürün gömülü emisyonu doğrudan beyan edilmiş; Note 3 `Demir-Çelik` EBITDA'sını (`+392,4 mn TL`) `İzdemir Enerji`'den ayırıyor; yüksek kısa vadeli borç ile gerçek DSCR stres örneği. |
| **CIMSA** | Çimsa Çimento (TR + İspanya + İrlanda) | Tam (TMS 29 TL) | **Eksik / Konsolide** | **FAIL** | Dipnot 5 coğrafi satış kırılımını açıkça vermiyor; 2025 TSRS TR+İspanya+İrlanda'yı birleştiriyor; Tablo 10 AB ETS + TR ETS + SKDM'yi tek `216,4 mn TL` kaleminde topluyor. |

> [!IMPORTANT]
> İlk aşamada elenen `BRSAN` (KGK Kapsam 3 muafiyeti + İtalya tesisi ayrıştırılmamış) ve net nakit pozisyonundaki çimentocular (`AKCNS`, `OYAKC`, `NUHCM`) sonrasında incelenen **CIMSA**, sıfır-varsayım kuralı gereği elenmiş ve üçüncü BIST benchmarkı olarak **IZMDC** tam FY2025 verisiyle doğrulanmıştır.

---

## 2. Doğrulanmış FY2025 Finansal ve Borç Servisi Göstergeleri

| Metrik | **EREGL** | **KCAER** | **IZMDC** (Konsolide) | **CIMSA** *(Elendi)* |
|---|---|---|---|---|
| **Para Birimi / Enflasyon Muh.** | USD fonksiyonel (TMS 29 yok) | TL (31.12.2025 TMS 29) | TL (31.12.2025 TMS 29) | TL (31.12.2025 TMS 29) |
| **Hasılat** | `5.298.745 bin USD` (`208.909.904 bin TL`, FIN p10) | `24.111.738.325 TL` (BDR p9) | `63.552.846.992 TL` (FIN p9) | `45.906.819 bin TL` (FIN p64) |
| **Yurt Dışı Satışlar** | `39.828.844` + `4.706.603 bin TL` (FIN p78) / `1.130 mn USD` (Sunum p9) | `18.672.885.264 TL` (%77, BDR p40) | `13.736.819.694 TL` (%21,6, FIN p62) | `32.417.842 bin TL` (brüt yurt dışı, TR+yurt dışı tesisler karışık, FIN p64) |
| **Esas Faaliyet Kârı** | `252.417 bin USD` (`9.951.865 bin TL`, FIN p10) | `2.302.113.464 TL` (BDR p9) | `571.762.330 TL` (`Demir-Çelik`: `-921.399.670 TL`, FIN p9/p36) | `4.927.024 bin TL` (EFR p107) |
| **Amortisman & İtfa (D&A)** | `10.143.868 bin TL` (FIN p78) | `515.307.625 TL` (BDR p12) | `2.238.673.802 TL` (`Demir-Çelik`: `1.313.796.576 TL`, FIN p12/p36) | `4.173.642 bin TL` (EFR p109) |
| **FAVÖK / Düz. FAVÖK** | `501 mn USD` (%9,4 marj, Sunum p9) | `3.108.640 bin TL` (%12,9 marj, FR p27) | `2.810.436.132 TL` (FR p17; `Demir-Çelik` FAVÖK: `+392.396.906 TL`) | `8.238 mn TL` (%17,9 marj, Bülten p1) |
| **Toplam Finansal Borç** | `3.688.961 bin USD` (`158.340.895 bin TL`, FIN p9/p49) | `7.192.498.283 TL` (BDR p8) | `25.989.818.616 TL` (`93,8%` USD, FIN p74) | `~27,97 mlr TL` (FIN/EFR) |
| **Nakit & K.V. Fin. Yatırım** | `2.695.176 bin USD` (`115.476.723 bin TL`, FIN p8) | `4.294.554.808` + `883.196.025 TL` (BDR p7) | `2.330.484.899` + `2.122.699.273 TL` (FIN p8) | `9.736.668 bin TL` nakit (EFR) |
| **Net Borç (Şirket Tanımı)** | `963 mn USD` (`1,92x`, Sunum p11) | `2.014.747.450 TL` (`0,65x`, BDR p45) | `23.659.333.717 TL` (`8,42x` Kons. FAVÖK, FIN p82) | `18.231 mn TL` (`2,21x`, Bülten p1) |
| **< 1 Yıl Borç Anapara Vadesi** | `40.017.071 bin TL` (Not 7, p50) | `5.068.984.366 TL` (Not 8/Bilanço, p8/p29) | `22.869.710.458 TL` (2026 ödeme planı, p75) | `7.261.398 bin TL` (kredi anapara, EFR p124) |
| **< 1 Yıl Sözleşme Nakit Çıkışı** | `43.088.920 bin TL` (Not 36 faiz dahil, p103) | `—` | `23.671.386.417 TL` (Not 35 faiz dahil, p81) | `—` |
| **Faiz Gideri (Gelir Tablosu/Dipnot)** | `9.804.229` banka + `252.129` kira `bin TL` (Not 31, p82; `+3.082.594` aktifleştirilen) | `840.890.937 TL` (`815.945.972` kredi + `24.944.965` TFRS 16, Not 33, p42) | `2.060.949.443 TL` (Not 27, p65; kur farkı `4,90 mlr TL` hariç) | `2.055.964 bin TL` (Not 28, p66) |
| **Ödenen Faiz (Nakit Akış)** | `319.364 bin USD` (`12.657.672 bin TL`, Nakit Akış p13) | Net faiz düzeltmesi `840.890.937 TL` (BDR p12) | `2.350.163.180 TL` (Nakit Akış p12) | `1.344.605 bin TL` (EFR p109) |

---

## 3. Doğrulanmış CBAM / Karbon Emisyon Verileri ve Şerhler

| Şirket | Üretim & Satış Hacmi | AB / SKDM İhracat Payı veya Tonajı | Kapsam 1 / 2 / 3 ve Yoğunluk | Metodolojik Şerhler (Faz 2 için) |
|---|---|---|---|---|
| **EREGL** | `8.089.587 t` ham çelik (%100 BOF, TSRS p28); `7.783 bin t` nihai üretim; `7.830 bin t` satış (`1.555 bin t` ihracat, Sunum p6-8) | **Toplam satış hacminin ~%10'u** (`yaklaşık %10`, TSRS p21) | K1: `16.952.213 tCO2eq`, K2: `829.886 tCO2eq`, Toplam K1+K2: `17.782.099 tCO2eq` (TSRS p28) -> ham çelik bazında `2,198 tCO2/t`; K3: `NOT_DISCLOSED_IN_REPORT` (KGK ilk yıl muafiyeti) | Şirket kendi gölge karbon fiyatını `15-25 EUR/t` (TSRS p24), SKDM FAVÖK etkisini kısa/orta/uzun vadede `%1,6 / %2,0 / %2,4` öngörüyor (TSRS p22). Faz 2 gerçek piyasa EUA (`~77,4 EUR/t`) ve kademeli ücretsiz tahsisat düşüşü (`2026: %2,5` -> `2034: %100`) ile farkı gösterecektir. |
| **KCAER** | `648.105 t` üretim (`Sürd. p34`), `682.873 t` toplam satış (`Sunum p4`) | Yurt dışı payı **%77** (`18,67 mlr TL`), Yurt dışı içinde **Avrupa %15**, BK %5 (`Sunum p6`); Note 38 döviz ihracatı **`56.311.972 EUR`** (`BDR p46`) | Standalone K1: `56.829,70 tCO2e`, K2: `18.587,95 tCO2e`, K3: `1.344.136,40 tCO2e` (Kat.1 satın alınan kütük: `1.308.759 tCO2e`, Sürd. p45/49); **Ürün başına yoğunluk (K1+K2+K3): `1,87 tCO2e/t`** (Sürd. p45/69) | 1) Kocaer çelikhanesi olmayan bir haddehanedir; AB SKDM kuralları kütük prekürsör emisyonlarını zorunlu tuttuğu için haddehane-içi `0,116 tCO2e/t` yerine doğrulanmış `1,87 tCO2e/t` kullanılmalıdır. 2) `Sunum p6`'daki "Avrupa %15" (`~%11,55` toplam pay) AB-27 dışı Avrupa'yı ayrı ayırmadığından üst sınır olarak işaretlenir. |
| **IZMDC** | `2.242.531 t` kütük (%100 EAF), `1.793.005 t` mamul (`FR p18`); `537.146 t` ihracat (`312,7 mn USD`) | **`29.125 ton` yapısal çelik (GTİP 7216)** = ihracatın **%5,4'ü** (TSRS p31, p33) | Doğrulanmış AB SKDM gömülü yoğunluk: **`0,465 tCO2e/ton`** (`13.542 tCO2e` toplam SKDM emisyonu, TSRS p31). İzdemir Enerji hariç Çelik-özel K1: `238.303 tCO2e`, K2: `574.189 tCO2e` (`0,3623 tCO2e/t`, TSRS p61) | `İzdemir Enerji` kömür santralinin emisyonu (`2,43 mn tCO2e`) ve EBITDA'sı (`+2,15 mlr TL`) çelikten ayrıştırılmıştır. Çelik segmenti tek başına zayıf (`+392,4 mn TL` FAVÖK) iken konsolide borç servisi baskısı çok yüksektir -> Kredi/DSCR kırılganlığı açısından literatür düzeyinde stres vakasıdır. |
| **CIMSA** | `6,8 mn t` çimento, `2,9 mn m3` hazır beton (konsolide TR+ES+IE, TSRS p15) | **`NOT_DISCLOSED_IN_REPORT`** (Dipnot 5 coğrafi dağılımı reddediyor, FIN p38) | Konsolide K1: `5,4 mn tCO2e`, yoğunluk `734 kg CO2/t` (TR+ES+IE karışık, TSRS p15/19); Tablo 10 birleşik karbon maliyeti `216,4 mn TL` (TSRS p7) | Sadece 2024 CDP raporunda Mannok öncesi Türkiye K1 (`4.559.462 tCO2e`) ayrılmış, 2025 TSRS'de ayrılmamıştır. Sıfır-varsayım kuralı gereği elendi. |

---

## 4. Piyasa Risk Verisi Doğrulaması (`data/raw/market/`)

* **Döviz Kurları (`fx_ecb_daily.csv` — ECB / Frankfurter API):** `1.524` işlem günü (`2020-12-31` — `2026-12-10`), `0` eksik veri. Son gözlem (`2026-12-10`): `EUR/TRY = 55,4666`, `EUR/USD = 1,0855`, `USD/TRY = 51,0977`.
* **AB Karbon Fiyatı (`eua_daily.csv` — Yahoo Finance `CO2.L`, SparkChange Physical Carbon EUA ETC, EUR):** `1.302` işlem günü (`2021-10-18` — `2026-12-11`), `0` eksik veri. Min: `49,67 EUR`, Maks: `96,42 EUR`, Ortalama: `74,62 EUR`, Son: `77,40 EUR`.
* **Ortak Örneklem Risk İstatistikleri (`1.297` günlük getiri gözlemi):**
  * Yıllıklandırılmış Volatilite: `EUA (EUR) = %37,80`, `EUR/TRY = %20,07`, `EUR/USD = %7,62`, `USD/TRY = %18,90`.
  * Korelasyonlar: `corr(EUA, EUR/TRY) = 0,0183`, `corr(EUA, EUR/USD) = 0,0337`, `corr(EUR/TRY, USD/TRY) = 0,9252`.
  * Tarihsel Ortak Kuyruk Olayları: Hem `EUA` hem `EUR/TRY` log getirisinin aynı gün 95. yüzdelik dilimi (`>= 95th pct`) aştığı gün sayısı: **`9` gün** (Student-t / eşzamanlı stres kopulası gerekliliğini kanıtlıyor).

---

## 5. Faz 2 Onayı İçin Tavsiye Edilen Mimari

1. **Modül B (Doğrulanmış 3 BIST Çelik Benchmarkı):** `EREGL` (Entegre BOF / USD), `KCAER` (Katma Değerli Haddehane / Prekürsör K3 dahil), `IZMDC` (EAF / Ayrıştırılmış Çelik vs Konsolide + Yüksek Kaldıraç).
2. **Modül C (Genel Banka / CFO Stres Test Motoru):** İhracatçı herhangi bir firmanın kendi finansal/karbon girdileriyle 2026–2034 CBAM geçiş takvimi (`%2,5` -> `%100`) boyunca Monte Carlo + ortak kuyruk şoku (Student-t / Copula) altında `DSCR < 1,0x` ve `Net Borç / FAVÖK` erimesini ölçen motor.
