"""브이월드 지도 타일 API."""
import re
import time

import requests
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response

from monitoring.cache import ERRORS
from monitoring.config import conf
from monitoring.http import BROWSER

router = APIRouter()

# 대한민국 지도 탭의 바탕 지도: 브이월드(국토교통부 공간정보 오픈플랫폼)의 지도 타일. 주소에 열쇠가 들어가므로 브라우저가 직접 받지 않고 서버가 대신 받아 준다 (사이트는 로그인 뒤에만 열린다).
# 타일은 메모리에 잠깐만 들고 있는다(디스크에 쌓지 않는다). 브라우저에는 하루 동안 다시 묻지 않게 한다
VWORLD_LAYERS = {"Base": ("png", 19), "white": ("png", 18), "midnight": ("png", 18), "Hybrid": ("png", 19), "Satellite": ("jpeg", 19)}  # 층 이름 -> (그림 종류, 가장 가까운 단계). 가장 먼 단계는 6
TILE_HTTP = requests.Session()
TILE_MEM, TILE_MAX = {}, 1500  # 주소 -> (그림, 종류). 오래된 것부터 버린다


@router.get("/tile/vworld/{layer}/{z}/{y}/{x}")
def tile_vworld(layer: str, z: int, y: int, x: int, request: Request):
    spec, key = VWORLD_LAYERS.get(layer), conf("vworld_key")
    if not spec or not (6 <= z <= spec[1]) or not (0 <= x < 2 ** z and 0 <= y < 2 ** z): raise HTTPException(status_code=404, detail="없는 타일")
    if not key: raise HTTPException(status_code=404, detail="vworld_key가 없습니다")
    name = f"{layer}/{z}/{y}/{x}"
    hit = TILE_MEM.pop(name, None)
    if not hit:
        try:  # 브이월드는 열쇠를 쓸 사이트 주소를 등록받는다: 화면이 온 주소(Referer)를 그대로 넘긴다
            res = TILE_HTTP.get(f"https://api.vworld.kr/req/wmts/1.0.0/{key}/{name}.{spec[0]}", headers={"User-Agent": BROWSER["User-Agent"], "Referer": request.headers.get("referer") or ""}, timeout=15)
        except Exception as e:
            ERRORS["vworld"] = f"{time.strftime('%H:%M')} 브이월드 연결 실패 ({type(e).__name__})"
            raise HTTPException(status_code=502, detail="브이월드 연결 실패")
        kind = res.headers.get("Content-Type", "")
        if res.status_code != 200 or not kind.startswith("image/"):  # 열쇠가 틀리면 200에 오류 글(XML)이 온다
            why = re.search(r"<ExceptionText>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</ExceptionText>", res.text, re.S) if "xml" in kind else None
            ERRORS["vworld"] = f"{time.strftime('%H:%M')} 브이월드 HTTP {res.status_code}: {(why.group(1) if why else '').replace(key, '…')[:80]}"
            raise HTTPException(status_code=404, detail="타일 없음")
        hit = (res.content, kind)
        ERRORS.pop("vworld", None)
    TILE_MEM[name] = hit  # 방금 쓴 것을 맨 뒤로
    while len(TILE_MEM) > TILE_MAX: TILE_MEM.pop(next(iter(TILE_MEM)))
    return Response(hit[0], media_type=hit[1], headers={"Cache-Control": "public, max-age=86400"})
