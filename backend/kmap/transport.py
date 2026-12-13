"""국내 지도 요청 세션."""
import requests

HTTP = requests.Session()
HTTP.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"})
NAVER_RT = "https://polling.finance.naver.com/api/realtime/domestic/stock/"
