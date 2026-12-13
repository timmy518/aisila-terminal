"""국내 지수 실시간 표시."""
from regional.formats import cls, sign
from regional.korea.naver import naver_fx, naver_rt
from regional.korea.symbols import KR_IDX, KR_RT_INDEX
from regional.memo import memo
from regional.quotes import market_panel

def rt_row(name, r, digits=2, spark=None):
    price, ratio = float(r["closePriceRaw"]), float(r["fluctuationsRatioRaw"])
    note = f"시가 {r.get('openPrice')} · 고가 {r.get('highPrice')} · 저가 {r.get('lowPrice')} · 거래대금 {r.get('accumulatedTradingValue')} · {str(r.get('localTradedAt') or '')[11:19]} 기준 (네이버)"
    return {"name": name, "value": f"{price:,.{digits}f}", "chg": sign(ratio, 2, "%"), "cls": cls(ratio), "note": note, "spark": spark}


def kr_market(ctx):
    """시장 줄을 네이버 실시간 값으로: 코스피·코스닥·코스피 200·코스피 200 선물·원/달러. 60일 흐름과 실현 변동성은 Yahoo 일별 종가에서. 네이버가 안 되면 Yahoo 전일 종가로 대신한다"""
    px = ctx["px"]
    try:
        idx = memo("kr_rt_index", 2, lambda: naver_rt("index", [code for code, *_ in KR_RT_INDEX]))
        if "KOSPI" not in idx: raise RuntimeError("지수 없음")
    except Exception as e:
        print(f"[regions] 한국 실시간 지수 실패: {type(e).__name__}: {str(e)[:80]}")
        return market_panel(px, KR_IDX, ("^KS11", "코스피"))
    spark = lambda sym: [round(c, 4) for _, c in px.get(sym, [])][-60:] or None
    rows = [rt_row(name, idx[code], 2, spark(sym) if sym else None) for code, name, sym in KR_RT_INDEX if code in idx]
    try:
        fx = memo("kr_fx", 15, naver_fx)
        rows.append({"name": "원/달러", "value": f"{fx['price']:,.1f}", "chg": sign(fx["ratio"], 2, "%"), "cls": cls(fx["ratio"]), "note": f"하나은행 고시 환율 · {fx['at']} 기준 (네이버)", "spark": spark("KRW=X")})
    except Exception as e: print(f"[regions] 한국 환율 실패: {type(e).__name__}: {str(e)[:80]}")
    try: rows += market_panel(px, [], ("^KS11", "코스피"))["rows"]  # 실현 변동성 줄
    except Exception: pass
    is_open = any(r.get("marketStatus") == "OPEN" for r in idx.values())
    at = max(str(r.get("localTradedAt") or "")[11:19] for r in idx.values())
    return {"kind": "rows", "sub": f"네이버 실시간 · {'장중' if is_open else '장 마감'} {at}", "rows": rows, "live": is_open}
