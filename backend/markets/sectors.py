"""섹터 등락률."""
from markets.cache import Cache
from markets.series import _closes
from markets.spark import yahoo_spark

# weight는 히트맵 칸 크기용 S&P 500 섹터 비중 근사치
SECTORS = [("XLK", "기술", 33), ("XLF", "금융", 13), ("XLC", "커뮤니케이션", 10), ("XLY", "경기소비재", 10),
           ("XLV", "헬스케어", 9), ("XLI", "산업재", 8), ("XLP", "필수소비재", 5), ("XLE", "에너지", 3),
           ("XLU", "유틸리티", 3), ("XLB", "소재", 2), ("XLRE", "리츠·부동산", 2)]


def load_sectors():
    raw = yahoo_spark([s[0] for s in SECTORS], "3mo", "1d")
    rows = []
    for sym, name, weight in SECTORS:
        c = _closes(raw.get(sym, {}))
        if len(c) < 2: continue
        chg = lambda n: round((c[-1] / c[-1 - n] - 1) * 100, 2) if len(c) > n else None
        rows.append({"sym": sym, "name": name, "weight": weight, "d1": chg(1), "d5": chg(5), "d20": chg(20)})
    if not rows: raise RuntimeError("섹터 시세 없음")
    return rows


SECTOR = Cache("섹터", load_sectors, 30)
