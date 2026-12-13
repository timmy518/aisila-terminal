"""일본 재무성 국채 자료."""
import re

from regional.http import get
from regional.memo import memo

MOF = "https://www.mof.go.jp/english/policy/jgbs/reference/interest_rate/"
JGB_COLS = {"1년": 1, "2년": 2, "5년": 5, "10년": 10, "20년": 12, "30년": 14, "40년": 15}  # 재무성 CSV의 칸: Date,1Y…10Y,15Y,20Y,25Y,30Y,40Y


def jgb():
    """일본 국채 금리 일별: {만기: [(날짜, 값)…]}. 지난달까지는 전체 파일(1MB, 12시간에 한 번), 이번 달은 작은 파일"""
    def rows(url):
        out = []
        for line in get(url, timeout=25).text.splitlines():
            cells = line.split(",")
            if re.fullmatch(r"\d{4}/\d{1,2}/\d{1,2}", cells[0]): out.append(cells)
        return out
    def load():
        merged = {r[0]: r for r in memo("jgb_all", 12 * 3600, lambda: rows(MOF + "historical/jgbcme_all.csv")[-400:]) + rows(MOF + "jgbcme.csv")}
        out = {name: [] for name in JGB_COLS}
        for day, cells in merged.items():
            for name, i in JGB_COLS.items():
                try: out[name].append((day, float(cells[i])))
                except (ValueError, IndexError): pass
        return out
    return memo("jgb", 3600, load)
