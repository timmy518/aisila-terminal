"""일본·중국·유럽 실시간 조립."""
import time

from regional.intraday.market import live_market
from regional.intraday.performance import live_perf, live_sectors
from regional.japan.symbols import JP_SECTORS

def region_live(region, ctx):
    """일본·중국·유럽 화면에서 장중에 바뀌는 칸만 다시 만든다"""
    builders = [("market", lambda c: live_market(region, c)), ("perf", lambda c: live_perf(region, c))]
    if region == "jp": builders.append(("sectors", lambda c: live_sectors("jp", c, JP_SECTORS, "TOPIX-17 업종 ETF · 막대는 1일")))
    panels = {}
    for pid, fn in builders:
        try: panels[pid] = fn(ctx)
        except Exception as e: print(f"[regions] {region} 장중 {pid} 실패: {type(e).__name__}: {str(e)[:80]}")
    return {"open": bool((panels.get("market") or {}).get("live")), "ts": time.time(), "panels": panels}
