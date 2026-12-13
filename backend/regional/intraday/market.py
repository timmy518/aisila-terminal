"""장중 지수 패널과 대체 시세."""
import time

from regional.china.symbols import CN_IDX
from regional.europe.symbols import EU_IDX
from regional.formats import cls, sign
from regional.intraday.quotes import live_now
from regional.intraday.symbols import G_LIVE
from regional.japan.symbols import JP_IDX
from regional.quotes import market_panel
from regional.sessions import in_session, local_time

def live_row(name, q, digits, market, spark=None):
    at, ratio, now = q.get("at") or 0, q.get("pct") or 0.0, time.time()
    live = in_session(market)
    same_day = market == "fx" or bool(at and local_time(market, at).date() == local_time(market).date())  # 오늘 날짜의 값이 없으면 휴일이거나 개장 전이다
    lag = f" (지연 {int((now - at) // 60)}분)" if live and at and same_day and now - at >= 120 else ""
    clock = time.strftime("%H:%M:%S", time.gmtime(at + 9 * 3600)) if at else "–"
    return {"name": name + lag, "value": f"{float(q['price']):,.{digits}f}", "chg": sign(ratio, 2, "%"), "cls": cls(ratio), "note": f"{clock} 기준(한국 시각) · {'서버의 Yahoo 시세' if market == 'fx' else '구글 파이낸스'}",
            "spark": spark, "live": bool(live and same_day), "at": at}


def live_market(region, ctx):
    """시장 줄을 장중 값으로. 60일 흐름·실현 변동성·장중 값이 없는 줄은 Yahoo 일별 종가에서. 출처가 안 되면 통째로 Yahoo 전일 종가로 대신한다"""
    spec, px = G_LIVE[region], ctx["px"]
    try:
        q = live_now(region)
        if not any(r[0] in q for r in spec["rows"]): raise RuntimeError("값 없음")
    except Exception as e:
        print(f"[regions] {region} 장중 시세 실패: {type(e).__name__}: {str(e)[:80]}")
        return market_panel(px, {"jp": JP_IDX, "cn": CN_IDX, "eu": EU_IDX}[region], spec["vol"])
    spark = lambda sym: [round(c, 4) for _, c in px.get(sym, [])][-60:] or None
    rows = [live_row(name, q[ident], digits, market, spark(sym) if sym else None) for ident, name, digits, market, sym in spec["rows"] if ident in q]
    missing = [(sym, name, digits) for ident, name, digits, market, sym in spec["rows"] if ident not in q and sym]  # 장중 값을 못 받은 줄은 Yahoo 전일 종가로
    try: rows += market_panel(px, missing)["rows"] if missing else []
    except Exception: pass
    for extra in (lambda: market_panel(px, spec["static"])["rows"] if spec["static"] else [], lambda: market_panel(px, [], spec["vol"])["rows"] if spec["vol"] else []):
        try: rows += extra()
        except Exception: pass
    is_open, late = any(r.get("live") for r in rows), any("(지연" in r["name"] for r in rows)
    newest = max((r.get("at") or 0) for r in rows if r.get("at") and "서버의 Yahoo" not in r["note"]) if any(r.get("at") and "서버의 Yahoo" not in r["note"] for r in rows) else 0
    return {"kind": "rows", "sub": f"Yahoo · {'장중' if is_open else '장 마감'} {time.strftime('%H:%M:%S', time.gmtime(newest + 9 * 3600)) if newest else ''}{' · 일부 지연' if late else ''}", "rows": rows, "live": is_open}
