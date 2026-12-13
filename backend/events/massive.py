"""Massive 달력 요청과 페이지 제한."""
import time
from urllib.parse import urlparse

import secret_vault
from markets.http import SESSION

# 배당락·분할 보탬: 나스닥 일정표는 나스닥 상장 종목만 준다 — 뉴욕증권거래소 종목(XOM·JNJ·KO 등)과 NYSE Arca ETF(SPY·SCHD 등)가 빠진다.
# 그래서 Massive(옛 Polygon.io) 배당·분할 API 로 같은 기간을 통째로 받아 보탠다(받기 _refresh_extra · 화면에 낼 때 _with_extra 로 합침).
# 열쇠는 .env 의 POLYGON_API_KEY(main.py 현금흐름 계산과 같은 열쇠) — 없거나 못 받으면 지금처럼 나스닥 것만 나간다.
MASSIVE_API = "https://api.massive.com"
CAL_EXTRA = {"div": [], "splits": [], "ts": 0.0, "tried": 0.0, "error": None, "calls": 0}  # calls: 서버가 뜬 뒤 Massive 를 부른 횟수


def _massive(path, params):
    """Massive 조회 → results 목록. 열쇠는 주소가 아니라 머리글로 보낸다(오류 글·기록에 열쇠가 남지 않게).
    다음 쪽(next_url)은 https 의 Massive 주소일 때만 15초 띄워(무료 한도 분당 5번) 4쪽까지 따라가고, 더 있으면 실패로 본다
    — 이 기간 배당락은 미국 전체 약 3,300줄이라 한 쪽(최대 5,000줄)에 든다."""
    head = {"Authorization": "Bearer " + secret_vault.get_secret("POLYGON_API_KEY"), "Accept": "application/json"}
    url, rows = MASSIVE_API + path, []
    for page in range(4):
        if page: time.sleep(15)
        CAL_EXTRA["calls"] += 1
        res = SESSION.get(url, params=None if page else params, headers=head, timeout=30)
        res.raise_for_status()
        data = res.json()
        rows += data.get("results") or []
        url = data.get("next_url") or ""
        if not url: return rows
        if urlparse(url).scheme != "https" or urlparse(url).hostname not in ("api.massive.com", "api.polygon.io"): raise RuntimeError("다음 쪽 주소가 Massive 가 아님")
    raise RuntimeError(f"{path}: 4쪽이 넘음")
