"""국내 실시간 패널 조립."""
import time

from regional.korea.flows import kr_flow
from regional.korea.market import kr_market
from regional.korea.performance import kr_perf
from regional.korea.sectors import kr_sectors
from regional.memo import memo

def kr_live(ctx):
    """한국 화면에서 실시간으로 바뀌는 칸만 다시 만든다: 시장·자산 성적(네이버 실시간, 2초 붙잡음), 수급·시장 폭과 업종 등락(15초 붙잡음)"""
    panels = {}
    for pid, fn in (("market", kr_market), ("perf", kr_perf), ("flow", lambda c: memo("kr_flow_live", 15, lambda: kr_flow(c))), ("sectors", lambda c: memo("kr_sectors_live", 15, lambda: kr_sectors(c)))):
        try: panels[pid] = fn(ctx)
        except Exception as e: print(f"[regions] 한국 실시간 {pid} 실패: {type(e).__name__}: {str(e)[:80]}")
    return {"open": bool((panels.get("market") or {}).get("live")), "ts": time.time(), "panels": panels}
