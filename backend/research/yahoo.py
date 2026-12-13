"""Yahoo 종목 요약 조회."""
from urllib.parse import quote

from research.yahoo_session import _yahoo_session

def yahoo_summary(sym, modules):
    for attempt in (0, 1):
        s, crumb = _yahoo_session(renew=attempt == 1)
        res = s.get(f"https://query1.finance.yahoo.com/v10/finance/quoteSummary/{quote(sym)}", params={"modules": modules, "crumb": crumb}, timeout=15)
        if res.status_code in (401, 403) and attempt == 0: continue  # 인증값이 만료됐으면 새로 받아 한 번 더
        if res.status_code == 404: raise RuntimeError("Yahoo에 없는 종목")
        res.raise_for_status()
        result = (res.json().get("quoteSummary") or {}).get("result")
        if not result: raise RuntimeError("Yahoo에 없는 종목")
        return result[0]
