"""옵션 API 경로."""
import time

from fastapi import APIRouter, Body, HTTPException

import secret_vault
from options.cache import _opt_ttl
from options.catalog import OPT_KEYS, OPT_NAMES, RE_OPT_KEY
from options.fallback import _opt_order
from options.quota import OPT_SRC
from options.service import load_stock_options
from options.sessions import _md_session
from research.cache import STOCK_CACHE, stock_cached
from research.symbols import clean_symbol

router = APIRouter()

@router.get("/stock/{sym}/options")
def get_stock_options(sym: str):
    sym = clean_symbol(sym)
    try: return stock_cached("옵션", sym, load_stock_options, lambda: _opt_ttl(sym))
    except HTTPException as e:  # 처음부터 못 받으면 출처마다 까닭(열쇠 없음·한도·오류 — 열쇠 값은 들어 있지 않다)을 붙여 준다
        c = STOCK_CACHE.get(("옵션", sym))
        why = (c.stale() or {}).get("error", "") if c else ""
        raise HTTPException(status_code=e.status_code, detail=(e.detail + " — " + why if why else e.detail)[:600]) from None


@router.get("/options/status")
def options_status():
    """설정 창 '옵션 자료' 칸: 열쇠가 들어갔는지(값은 안 내보냄) · 출처별 마지막 결과·한도 · 차례 · 기억 중인 종목"""
    session, nxt = _md_session()
    now = time.time()
    keep = ("calls", "ok", "error", "last", "limit", "remaining", "reset", "consumed", "last_cost", "day_left", "day_reset")
    cached = [{"sym": k[1], "source": (c.data or {}).get("source"), "session": (c.data or {}).get("session"), "at": round(c.ts), "next": (c.data or {}).get("next")}
              for k, c in list(STOCK_CACHE.items()) if k[0] == "옵션" and c.data]
    return {"keys": {k: secret_vault.has_secret(k) for k in OPT_KEYS}, "order": _opt_order(), "md_session": session.isoformat(), "md_next": round(nxt),
            "sources": {k: {**{f: v for f, v in st.items() if f in keep}, "name": OPT_NAMES[k], "paused_sec": round(max(0.0, st["pause"] - now))} for k, st in OPT_SRC.items()},
            "cached": sorted(cached, key=lambda x: -x["at"])[:40]}


@router.post("/options/keys")
def options_put_key(body: dict = Body(default={})):
    """설정 창 '옵션 자료' 칸의 열쇠 넣기 — OPT_KEYS 의 이름만 암호화 볼트에 쓴다 (사이트 전체 로그인 뒤에만 닿는다). 넣은 값은 되돌려 주지 않는다. 빈 값 = 지우기"""
    name, value = str(body.get("name") or ""), str(body.get("value") or "").strip()
    if name not in OPT_KEYS: raise HTTPException(status_code=400, detail="모르는 열쇠 이름입니다")
    if not RE_OPT_KEY.match(value): raise HTTPException(status_code=400, detail="열쇠 모양이 이상합니다 (띄어쓰기·한글 없이, 512자 안)")
    try: secret_vault.set_secret(name, value)
    except secret_vault.VaultError as e: raise HTTPException(status_code=503, detail=str(e)) from None
    OPT_SRC[OPT_KEYS[name]].update(pause=0.0, error="")
    for k in [k for k in STOCK_CACHE if k[0] == "옵션"]: STOCK_CACHE.pop(k, None)  # 새 열쇠로 바로 다시 받게
    return {"ok": True, "name": name, "set": bool(value)}
