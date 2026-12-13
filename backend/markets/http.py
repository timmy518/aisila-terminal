"""시장 HTTP 연결 풀."""
import requests
from requests.adapters import HTTPAdapter

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
    "Accept": "application/json, application/rss+xml, text/xml, */*",
}

SESSION = requests.Session()  # 연결을 재사용해서 짧은 주기 갱신을 빠르게
SESSION.headers.update(HEADERS)

SESSION.mount("https://", HTTPAdapter(pool_connections=256, pool_maxsize=8, max_retries=1))

PLAIN_UA = {"User-Agent": "python-requests"}  # FRED와 연준은 브라우저인 척하는 요청을 붙잡아 두므로 꾸미지 않은 UA로 보낸다
