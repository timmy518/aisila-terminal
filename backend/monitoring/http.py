"""관제 HTTP 조회."""
import requests

BROWSER = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"}
POLITE = {"User-Agent": "AISiLa-terminal/1.0 (personal dashboard)"}


def fetch(url, timeout=30, headers=None, **kw):
    res = requests.get(url, headers=headers or BROWSER, timeout=timeout, **kw)
    res.raise_for_status()
    return res
