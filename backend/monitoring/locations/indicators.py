"""세계은행 국가별 지표."""
from monitoring.cache import cached
from monitoring.http import fetch

WB_IND = [("NY.GDP.MKTP.CD", "GDP", "usd"), ("NY.GDP.MKTP.KD.ZG", "성장률", "%"), ("NY.GDP.PCAP.CD", "1인당 GDP", "usd"), ("FP.CPI.TOTL.ZG", "물가상승률", "%"), ("SL.UEM.TOTL.ZS", "실업률", "%"),
          ("MS.MIL.XPND.GD.ZS", "군사비 (GDP 대비)", "%"), ("GC.DOD.TOTL.GD.ZS", "정부부채 (GDP 대비)", "%"), ("NE.EXP.GNFS.ZS", "수출 (GDP 대비)", "%")]


def wb_country(iso):
    """나라 하나의 주요 통계 (World Bank, 지표마다 가장 최근 값)."""
    def make():
        body = fetch(f"https://api.worldbank.org/v2/country/{iso}/indicator/{';'.join(i[0] for i in WB_IND)}?source=2&format=json&mrnev=1&per_page=50", timeout=30).json()
        got = {r["indicator"]["id"]: r for r in (body[1] if isinstance(body, list) and len(body) > 1 and body[1] else []) if r.get("value") is not None}
        return [{"name": name, "value": got[code]["value"], "unit": unit, "year": got[code]["date"]} for code, name, unit in WB_IND if code in got]
    return cached(f"wb:{iso}", 86400, make)
