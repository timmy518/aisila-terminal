"""국제 조위 관측 자료 조회."""
import requests

import secret_vault
from coastal.failures import TideError

API = "https://api.ioc-sealevelmonitoring.org/v2"
HTTP = requests.Session()
HTTP.headers.update({"User-Agent": "Mozilla/5.0 (AISiLa Terminal; personal viewer)", "Accept": "application/json"})


def key():
    return secret_vault.get_secret("ioc_slsmf_key")


def get(path, params):
    k = key()
    if not k: raise TideError("열쇠 없음 (ioc_slsmf_key)")
    res = HTTP.get(API + path, params=params, headers={"X-API-KEY": k}, timeout=90)
    if res.status_code in (401, 403): raise TideError(f"HTTP {res.status_code} · 열쇠를 확인 (gauges_API 승인 · api.php 의 v2 열쇠)")
    if res.status_code != 200: raise TideError(f"HTTP {res.status_code}")
    return res.json()
