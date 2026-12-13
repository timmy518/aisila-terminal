"""토스 설정 저장 경로."""
from fastapi import APIRouter, Body, HTTPException

import secret_vault
from broker.config import KEYS, RE_KEY_VALUE
from broker.state import SET_LOCK, STATE, TOKEN, TOKEN_LOCK

router = APIRouter()

@router.post("/keys")
def put_key(body: dict = Body(default={})):
    """설정 창의 '토스증권 Open API' 칸. KEYS 의 이름만 data/settings.json 에 쓴다 (사이트 전체 로그인 뒤에만 닿는다). 넣은 값은 되돌려 주지 않는다. 빈 값 = 지우기"""
    name, value = str(body.get("name") or ""), str(body.get("value") or "").strip()
    if name not in KEYS: raise HTTPException(status_code=400, detail="모르는 열쇠 이름입니다")
    if not RE_KEY_VALUE.match(value): raise HTTPException(status_code=400, detail="열쇠 모양이 이상합니다 (띄어쓰기·한글 없이, 512자 안)")
    with SET_LOCK:
        try:
            secret_vault.set_secret(name, value)
        except secret_vault.VaultError as e:
            raise HTTPException(status_code=503, detail=str(e))
    STATE["settings"] = (0.0, {})  # 바로 다시 읽게
    with TOKEN_LOCK: TOKEN.update(value="", until=0.0, fail_at=0.0, fail="", at=0.0)  # 열쇠가 바뀌면 토큰도 새로
    return {"ok": True, "name": name, "set": bool(value)}
