"""관제 열쇠 등록 API."""
import re
import threading

from fastapi import APIRouter, Body, HTTPException

import secret_vault
from monitoring.cache import MEM

router = APIRouter()

# 사용자가 직접 발급해 settings.json에 넣는 무료 열쇠: 이름 -> 무엇이 켜지는지
KEYS = {"aisstream_key": "전 세계 선박", "opensky_client_id": "전 세계 항공 1~2분 간격", "opensky_client_secret": "전 세계 항공 1~2분 간격",
        "its_kr_key": "한국 고속도로·국도 CCTV", "windy_webcams_key": "전 세계 웹캠", "ucdp_token": "분쟁 사건(UCDP)",
        "kma_key": "한국 기상특보 (기상청 API허브)", "seoul_key": "서울 돌발 정보 (서울 열린데이터광장 TOPIS)", "vworld_key": "대한민국 지도 (브이월드)",
        "ioc_slsmf_key": "쓰나미 감시 — 동아시아 해안 조위계 (IOC 해수면 감시 · 2026-10-27 연결, ioc_tide.py)"}

SET_LOCK = threading.Lock()
RE_KEY_VALUE = re.compile(r"^[!-~]{0,512}$")  # 보이는 아스키만 (띄어쓰기·줄바꿈 없음)


@router.post("/keys")
def put_key(body: dict = Body(default={})):
    """관제 화면의 '열쇠 넣기' (2026-10-27 사용자 "그거 열쇠넣는줄 만들어줘봐"): KEYS 에 있는 이름만 data/settings.json 에 쓴다.
    사이트 전체 로그인 뒤에만 닿는다(auth.py · 쿠키 SameSite=Lax 라 다른 사이트에서 몰래 보낸 요청엔 로그인이 실리지 않는다). 넣은 값은 되돌려 주지 않는다. 빈 값 = 지우기"""
    name, value = str(body.get("name") or ""), str(body.get("value") or "").strip()
    if name not in KEYS: raise HTTPException(status_code=400, detail="모르는 열쇠 이름입니다")
    if not RE_KEY_VALUE.match(value): raise HTTPException(status_code=400, detail="열쇠 모양이 이상합니다 (띄어쓰기·한글 없이, 512자 안)")
    with SET_LOCK:
        try:
            secret_vault.set_secret(name, value)
        except secret_vault.VaultError as e:
            raise HTTPException(status_code=503, detail=str(e))
        MEM.pop("settings", None)
    return {"ok": True, "name": name, "set": bool(value)}
