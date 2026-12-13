"""장중 업종·수익률 갱신."""
from regional.china.symbols import CN_PERF
from regional.europe.symbols import EU_PERF
from regional.intraday.quotes import live_now
from regional.intraday.symbols import G_LIVE
from regional.japan.symbols import JP_PERF
from regional.performance import perf_panel, sector_panel

def live_perf(region, ctx):
    """자산 성적의 1일 칸을 장중 등락률로 바꾼다 (나머지 칸과 장중 값이 없는 종목은 Yahoo 일별 종가)"""
    panel = perf_panel(ctx["px"], {"jp": JP_PERF, "cn": CN_PERF, "eu": EU_PERF}[region])
    try:
        q, ids, hit = live_now(region), G_LIVE[region]["perf"], 0
        for row in panel["rows"]:
            x = q.get(ids.get(row["sym"]))
            if x and x.get("pct") is not None: row["vals"][0], hit = round(x["pct"], 2), hit + 1
        if hit: panel["sub"] = f"1일은 장중 값({hit}종목, Yahoo) · 나머지는 Yahoo 일별 종가"
    except Exception as e: print(f"[regions] {region} 장중 등락 실패: {type(e).__name__}: {str(e)[:80]}")
    return panel


def live_sectors(region, ctx, pairs, sub):
    """업종 ETF의 1일 칸을 장중 등락률로 바꾸고 다시 줄 세운다 (장중 값이 있는 지역만: 일본)"""
    panel = sector_panel(ctx["px"], pairs, sub)
    try:
        q, ids, hit = live_now(region), G_LIVE[region]["sectors"], 0
        for row in panel["rows"]:
            x = q.get(ids.get(row["sym"]))
            if x and x.get("pct") is not None: row["vals"][0], hit = round(x["pct"], 2), hit + 1
        if hit:
            panel["rows"].sort(key=lambda r: -r["vals"][0])
            panel["sub"] = sub.replace("막대는 1일", "1일은 장중 값(구글) · 막대는 1일")
    except Exception as e: print(f"[regions] {region} 업종 장중 값 실패: {type(e).__name__}: {str(e)[:80]}")
    return panel
