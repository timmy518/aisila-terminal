"""SEC 상장사 식별자."""
import time

from research.sec import SEC, sec_get

def sec_cik(sym):
    now = time.time()
    if not SEC["ciks"] or now - SEC["ciks_ts"] > 86400:  # 종목 코드 -> SEC 회사 번호(CIK) 목록. 하루에 한 번 받는다
        rows = sec_get("https://www.sec.gov/files/company_tickers.json").values()
        SEC["ciks"], SEC["ciks_ts"] = {str(r["ticker"]).upper(): int(r["cik_str"]) for r in rows}, now
    return SEC["ciks"].get(sym.replace(".", "-"))
