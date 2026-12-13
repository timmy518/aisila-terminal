"""국립해양조사원 관측 자료 조회."""
import urllib.parse

import requests

import secret_vault
from coastal.failures import TideError

URL = "https://apis.data.go.kr/1192136/dtRecent/GetDTRecentApiService"
HTTP = requests.Session()
HTTP.headers.update({"User-Agent": "Mozilla/5.0 (AISiLa Terminal; personal viewer)"})


def key():
    return secret_vault.get_secret("data_go_kr_key")


def fetch(code, day, rows=120, page=1):
    """→ [(시각 'YYYY-MM-DD HH:MM', 조위 cm)] 오래된 것부터"""
    k = key()
    if not k: raise TideError("열쇠 없음 (data_go_kr_key)")
    q = {"serviceKey": k, "type": "json", "pageNo": str(page), "numOfRows": str(rows), "obsCode": code, "reqDate": day, "min": "1"}
    res = HTTP.get(URL + "?" + urllib.parse.urlencode(q), timeout=30)
    if res.status_code != 200:
        raise TideError(f"HTTP {res.status_code}" + (" · 열쇠가 이 API에 등록되지 않음(활용신청 확인)" if "NOT_REGISTERED" in res.text else ""))
    d = res.json(); head = d.get("header") or {}
    if head.get("resultCode") not in ("00", None): raise TideError("조위 관측 자료 응답 오류")
    it = (((d.get("body") or {}).get("items") or {}).get("item")) or []
    return sorted((x["obsrvnDt"], float(x["bscTdlvHgt"])) for x in it if x.get("bscTdlvHgt") is not None)
