import csv
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

import requests
from urllib3.exceptions import InsecureRequestWarning

requests.packages.urllib3.disable_warnings(category=InsecureRequestWarning)

ROOT_DIR = Path(__file__).resolve().parents[1]
REPORTS_DIR = ROOT_DIR / "data" / "raw" / "reports"
MARKET_DIR = ROOT_DIR / "data" / "raw" / "market"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
}

DIRECT_VERIFIED_PDFS = {
    "EREGL": [
        "https://www.erdemir.com.tr/uploads/rapor-ve-sunumlar/589aa24b0caf7d9673e90c7f44a28614.pdf",
        "https://www.erdemir.com.tr/uploads/rapor-ve-sunumlar/b0aa609e9190613bcc65971badc0e644.pdf",
        "https://www.erdemir.com.tr/uploads/rapor-ve-sunumlar/88f63a414833208d0a38324d6df56ecb.pdf",
        "https://www.erdemir.com.tr/uploads/rapor-ve-sunumlar/78c4ac4843ed356e9cb8ad95bfe59e67.pdf",
        "https://www.erdemir.com.tr/uploads/rapor-ve-sunumlar/fb53dcbadb4b96bafcec38fecb3d92d0.pdf",
    ],
    "KCAER": [
        "https://www.kocaersteel.com/images/ir/sustainability/2025-tsrs-uyumlu-surdurulebilirlik-raporu.pdf",
        "https://www.kocaersteel.com/images/ir/sustainability/2025-surdurulebilirlik-raporu-tr.pdf",
        "https://www.kocaersteel.com/images/ir/reports/activity-reports/2025/kocaer-faaliyet-raporu-2025.pdf",
        "https://www.kocaersteel.com/images/ir/reports/financial-reports/2025/kocaer-celik-konsolide-bdr-31122025.pdf",
        "https://www.kocaersteel.com/images/ir/presentations/financial-results-presentations/2025/4q/kocaer-celik-2025-finansallar-sunumu.pdf",
    ],
    "IZMDC": [
        "https://www.izdemir.com.tr/uploads/file/dad4a58ec9d6875f53f74a433cbfebc1-1787117105627.pdf",
        "https://www.izdemir.com.tr/uploads/file/935b33ec682aeeb472812b4d3e8b36ac-1773294116741.pdf",
        "https://www.izdemir.com.tr/uploads/file/1b6c28e609ef905f672c779b75eff218-1773294141579.pdf",
    ],
    "CIMSA": [
        "https://cimsa.com.tr/wp-content/uploads/2026/03/cimsa-efr-2025-tr.pdf",
        "https://cimsa.com.tr/wp-content/uploads/2026/02/Cimsa-Cimento-31.12.2025-Finansal-Tablo-ve-Dipnotlar.pdf",
        "https://cimsa.com.tr/wp-content/uploads/2026/02/2025-Finansal-Sonuclar-Bilgilendirme-Bulteni.pdf",
        "https://cimsa.com.tr/wp-content/uploads/2026/04/Cimsa-TSRS-Uyumlu-Surdurulebilirlik-Raporu-2025.pdf",
    ],
}


def safe_filename(url: str, prefix: str) -> str:
    name = unquote(Path(urlparse(url).path).name)
    name = re.sub(r"[^a-zA-Z0-9._-]+", "_", name)
    if not name.lower().endswith(".pdf"):
        name += ".pdf"
    return f"{prefix}__{name}"


def download_file(session: requests.Session, url: str, dest: Path) -> dict:
    if dest.exists() and dest.stat().st_size > 10_000:
        return {"url": url, "file": dest.name, "status": "SKIPPED_EXISTS", "size": dest.stat().st_size}
    resp = session.get(url, headers=HEADERS, timeout=60, verify=False)
    if resp.status_code == 200 and resp.content[:4] == b"%PDF":
        dest.write_bytes(resp.content)
        return {"url": url, "file": dest.name, "status": "DOWNLOADED", "size": len(resp.content)}
    return {"url": url, "file": dest.name, "status": f"HTTP_{resp.status_code}", "size": len(resp.content)}


def fetch_fx_ecb(session: requests.Session) -> dict:
    fx_path = MARKET_DIR / "fx_ecb_daily.csv"
    if fx_path.exists() and fx_path.stat().st_size > 5_000:
        return {"status": "SKIPPED_EXISTS", "file": str(fx_path)}
    url = "https://api.frankfurter.app/2021-01-01..2026-12-11?from=EUR&to=TRY,USD"
    r = session.get(url, headers={"User-Agent": HEADERS["User-Agent"]}, timeout=30)
    r.raise_for_status()
    rates = r.json().get("rates", {})
    rows = []
    for dt in sorted(rates.keys()):
        eur_try = rates[dt].get("TRY")
        eur_usd = rates[dt].get("USD")
        usd_try = round(eur_try / eur_usd, 6) if (eur_try and eur_usd) else ""
        rows.append([dt, eur_try, eur_usd, usd_try])
    with fx_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["date", "eur_try", "eur_usd", "usd_try"])
        w.writerows(rows)
    return {"status": "DOWNLOADED", "rows": len(rows), "file": str(fx_path)}


def fetch_eua(session: requests.Session) -> dict:
    eua_path = MARKET_DIR / "eua_daily.csv"
    if eua_path.exists() and eua_path.stat().st_size > 2_000:
        return {"status": "SKIPPED_EXISTS", "file": str(eua_path)}
    y_url = "https://query1.finance.yahoo.com/v8/finance/chart/CO2.L?period1=1609459200&period2=1797033600&interval=1d"
    r = session.get(y_url, headers={"User-Agent": HEADERS["User-Agent"]}, timeout=30)
    r.raise_for_status()
    res = r.json()["chart"]["result"][0]
    ts = res["timestamp"]
    closes = res["indicators"]["quote"][0]["close"]
    rows = []
    for t, c in zip(ts, closes):
        if c is not None:
            dt = datetime.fromtimestamp(t, tz=timezone.utc).strftime("%Y-%m-%d")
            rows.append([dt, round(float(c), 4), "CO2.L"])
    with eua_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["date", "eua_eur", "source_ticker"])
        w.writerows(rows)
    return {"status": "DOWNLOADED", "rows": len(rows), "file": str(eua_path)}


def main():
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    MARKET_DIR.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    manifest = {"fx": fetch_fx_ecb(session), "eua": fetch_eua(session), "reports": {}}
    for ticker, urls in DIRECT_VERIFIED_PDFS.items():
        manifest["reports"][ticker] = []
        for u in urls:
            try:
                manifest["reports"][ticker].append(download_file(session, u, REPORTS_DIR / safe_filename(u, ticker)))
            except Exception as e:
                manifest["reports"][ticker].append({"url": u, "error": str(e)})
    (REPORTS_DIR / "download_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Phase 1 download manifest saved.")


if __name__ == "__main__":
    main()
