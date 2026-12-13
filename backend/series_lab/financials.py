"""랩 기업 재무 지표."""
import time

import requests

from series_lab.observations import series
from series_lab.period import day_of
from series_lab.request import BROWSER

FIN_KO = {"TotalRevenue": "매출", "GrossProfit": "매출총이익", "OperatingIncome": "영업이익", "NetIncome": "순이익", "DilutedEPS": "희석 주당순이익", "EBITDA": "EBITDA", "OperatingCashFlow": "영업현금흐름",
          "FreeCashFlow": "잉여현금흐름", "CapitalExpenditure": "설비투자", "TotalAssets": "총자산", "TotalLiabilitiesNetMinorityInterest": "총부채", "StockholdersEquity": "자기자본",
          "CashAndCashEquivalents": "현금성자산", "LongTermDebt": "장기부채", "ResearchAndDevelopment": "연구개발비"}


def src_fin(code):
    """기업 재무 (Yahoo 재무 시계열): 코드는 종목/항목 (예: AAPL/quarterlyTotalRevenue, 005930.KS/annualNetIncome). 분기는 최근 5개, 연은 4개까지만 준다 (Yahoo의 한계, 2026-10-11)."""
    sym, _, item = code.partition("/")
    if not sym or not item: raise LookupError("기업 재무 코드는 종목/항목 꼴입니다 (예: AAPL/quarterlyTotalRevenue)")
    res = requests.get(f"https://query2.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/{requests.utils.quote(sym, safe='.-')}",
                       params={"type": item, "period1": 493590046, "period2": int(time.time()) + 86400}, headers=BROWSER, timeout=30)
    body = (res.json().get("timeseries") or {}) if res.status_code == 200 else {}
    rows = [r for r in (body.get("result") or []) if isinstance(r.get(item), list)]
    points = [(p["asOfDate"], p["reportedValue"]["raw"]) for r in rows for p in r[item] if isinstance(p, dict) and p.get("asOfDate") and isinstance((p.get("reportedValue") or {}).get("raw"), (int, float))]
    if not points: raise LookupError("Yahoo에 그 종목의 재무 항목이 없음")
    per = "분기" if item.startswith("quarterly") else "연" if item.startswith("annual") else ""
    base = item.replace("quarterly", "", 1).replace("annual", "", 1) if per else item
    return series(f"fin:{code}", f"{sym} {FIN_KO.get(base, base)}" + (f" ({per})" if per else ""), [day_of(d) for d, _ in points], [float(v) for _, v in points],
                  str(((rows[0].get("meta") or {}).get("currency")) or "") if rows else "")
