"""국내 장중 수익률 반영."""
import re

from regional.korea.naver import naver_fx, naver_rt
from regional.korea.symbols import KR_PERF, KR_RT_INDEX
from regional.memo import memo
from regional.performance import perf_panel

def kr_perf(ctx):
    """자산 성적의 1일 칸을 네이버 실시간 등락률로 바꾼다 (나머지 칸은 Yahoo 일별 종가)"""
    panel = perf_panel(ctx["px"], KR_PERF)
    try:
        idx = memo("kr_rt_index", 2, lambda: naver_rt("index", [code for code, *_ in KR_RT_INDEX]))
        stocks = memo("kr_rt_stock", 2, lambda: naver_rt("stock", [sym[:6] for sym, _ in KR_PERF if re.fullmatch(r"\d{6}\.K[SQ]", sym)]))
        live = {"^KS11": idx.get("KOSPI"), "^KQ11": idx.get("KOSDAQ")}
        for row in panel["rows"]:
            r = live.get(row["sym"]) or stocks.get(row["sym"][:6])
            if r: row["vals"][0] = round(float(r["fluctuationsRatioRaw"]), 2)
            elif row["sym"] == "KRW=X": row["vals"][0] = round(memo("kr_fx", 15, naver_fx)["ratio"], 2)
        panel["sub"] = "1일은 네이버 실시간 · 나머지는 Yahoo 일별 종가"
    except Exception as e: print(f"[regions] 한국 실시간 종목 실패: {type(e).__name__}: {str(e)[:80]}")
    return panel
