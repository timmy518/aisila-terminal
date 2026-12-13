"""기상청 요청 연결과 기본 경로."""
import threading

import requests

HUB = "https://apihub.kma.go.kr"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"}
HTTP = requests.Session()

HUB_LINE, HUB_LAST, HUB_GAP = threading.Lock(), {"at": 0.0}, 0.25

T01, CGI = "/api/typ01/url/", "/api/typ01/cgi-bin/url/"
