"""토스 국내 체결 전달."""
import sys

from broker.channels import KR_ROUTE

def _send_kr(rows):
    """국내 체결 넘기기 (11-06): 한국 지도 때문에만 받는 종목은 kr_map.push(지도 전용 줄)로, 그 밖은 streaming.trades._emit(시세 합류 줄 — 예전 그대로).
    테이프·차트와 지도에 다 든 종목은 둘 다. 지도를 안 보면 KR_ROUTE['map'] 이 비어 전부 예전처럼 시세 합류 줄로 간다"""
    if not rows: return
    mapc, watch = KR_ROUTE["map"], KR_ROUTE["watch"]
    if mapc and "kr_map" in sys.modules:
        from kmap.ticks import push
        push([r for r in rows if r[0][:6] in mapc])
        rows = [r for r in rows if r[0][:6] not in mapc or r[0][:6] in watch]
    if rows:
        from streaming.trades import _emit
        _emit(rows)
