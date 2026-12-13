"""서울 열린데이터 요청."""
import requests

from monitoring.http import BROWSER

SEOUL_API = "http://openapi.seoul.go.kr:8088/"


def seoul_raw(key, service, start=1, end=1000, fmt="json"):
    """서울 열린데이터광장 공개 API의 응답 글 (열쇠는 지운다). 열쇠가 주소 경로에 들어가므로 오류 글에서 주소를 뺀다"""
    try: res = requests.get(f"{SEOUL_API}{key}/{fmt}/{service}/{start}/{end}/", headers=BROWSER, timeout=30)
    except Exception as e: raise RuntimeError(f"서울 열린데이터 연결 실패 ({type(e).__name__})") from None
    text = res.content.decode("utf-8", "replace").replace(key, "…")
    if res.status_code != 200: raise RuntimeError(f"서울 열린데이터 HTTP {res.status_code}: {' '.join(text.split())[:120]}")
    return text
