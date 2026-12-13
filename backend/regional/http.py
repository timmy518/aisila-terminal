"""지역 지표 HTTP 요청."""
import requests

HTTP = requests.Session()
HTTP.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36", "Accept": "application/json, text/csv, text/plain, */*"})


def get(url, timeout=12, **kw):
    res = HTTP.get(url, timeout=timeout, **kw)
    res.raise_for_status()
    return res
