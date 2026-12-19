import csv
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
VERIFIED_JSON = ROOT_DIR / "data" / "processed" / "companies_2025_verified.json"
MARKET_DIR = ROOT_DIR / "data" / "raw" / "market"


def check_metric(path: str, entry: dict, errors: list[str]) -> None:
    if not isinstance(entry, dict):
        errors.append(f"{path}: expected dict, got {type(entry).__name__}")
        return
    if "value" not in entry:
        errors.append(f"{path}: missing 'value'")
        return
    if entry.get("value") is None:
        if entry.get("status") != "NOT_DISCLOSED_IN_REPORT":
            errors.append(f"{path}: null value must carry status='NOT_DISCLOSED_IN_REPORT'")
        if not entry.get("reason"):
            errors.append(f"{path}: null value missing 'reason'")
        if not entry.get("source_file"):
            errors.append(f"{path}: null value missing 'source_file'")
    else:
        if not entry.get("unit"):
            errors.append(f"{path}: non-null value missing 'unit'")
        if not entry.get("source_file"):
            errors.append(f"{path}: non-null value missing 'source_file'")
        pg = entry.get("page")
        if not isinstance(pg, int) or pg < 1:
            errors.append(f"{path}: invalid 1-indexed PDF page={pg!r}")


def main() -> int:
    errors: list[str] = []

    if not VERIFIED_JSON.exists():
        print(f"FAIL: missing {VERIFIED_JSON}")
        return 1

    data = json.loads(VERIFIED_JSON.read_text(encoding="utf-8"))
    companies = data.get("companies", {})
    expected = {"EREGL", "KCAER", "IZMDC", "CIMSA"}
    if set(companies.keys()) != expected:
        errors.append(f"companies keys mismatch: got {set(companies.keys())}, expected {expected}")

    passed = []
    failed = []
    metric_count = 0
    null_count = 0

    for ticker, info in companies.items():
        verdict = info.get("go_no_go")
        if verdict not in {"PASS", "FAIL"}:
            errors.append(f"{ticker}: invalid go_no_go={verdict!r}")
        elif verdict == "PASS":
            passed.append(ticker)
        else:
            failed.append(ticker)

        for section in ("financials", "cbam_and_operations"):
            block = info.get(section, {})
            if not block:
                errors.append(f"{ticker}.{section}: empty or missing")
                continue
            for k, entry in block.items():
                metric_count += 1
                if isinstance(entry, dict) and entry.get("value") is None:
                    null_count += 1
                check_metric(f"{ticker}.{section}.{k}", entry, errors)

    # Check market files
    for fname in ("fx_ecb_daily.csv", "eua_daily.csv", "eua_fetch_status.json", "market_verification_summary.json"):
        fpath = MARKET_DIR / fname
        if not fpath.exists() or fpath.stat().st_size == 0:
            errors.append(f"market file missing or empty: {fpath}")

    fx_rows = sum(1 for _ in csv.reader((MARKET_DIR / "fx_ecb_daily.csv").open(encoding="utf-8"))) - 1
    eua_rows = sum(1 for _ in csv.reader((MARKET_DIR / "eua_daily.csv").open(encoding="utf-8"))) - 1
    if fx_rows < 1500:
        errors.append(f"fx_ecb_daily.csv row count unexpectedly low: {fx_rows}")
    if eua_rows < 1200:
        errors.append(f"eua_daily.csv row count unexpectedly low: {eua_rows}")

    print(f"Audited companies={len(companies)} | PASS={passed} | FAIL={failed}")
    print(f"Verified metrics checked={metric_count} (non-null={metric_count - null_count}, NOT_DISCLOSED={null_count})")
    print(f"Market series verified: fx_rows={fx_rows}, eua_rows={eua_rows}")

    if errors:
        print("ERRORS:")
        for e in errors:
            print(" -", e)
        return 1
    print("AUDIT_STATUS: OK (zero-assumption invariants satisfied)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
