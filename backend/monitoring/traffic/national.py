"""국가교통정보센터 요청."""
import requests

import its_quota
from monitoring.http import BROWSER

# ================================================================ 카메라 · 그 밖
def its(path, key, use="map", **params):
    """국가교통정보센터 오픈API. 주소에 열쇠가 들어가므로, 실패했을 때 원래 오류 글(주소가 들어 있다)은 버리고 종류만 남긴다 (오류 글은 상태 화면에 나간다).
    부르기 전에 이달 몫을 센다(its_quota — 한도 가까이면 QuotaStop). use: 'map'(지도) · 'cctv'(내 PC의 연구 수집)"""
    its_quota.take(use, path)
    try:
        res = requests.get("https://openapi.its.go.kr:9443/" + path, headers=BROWSER, timeout=30, params={"apiKey": key, **params, "getType": "json"})
        if res.status_code != 200 and its_quota.is_refusal(res):
            its_quota.refused(path)
            raise its_quota.QuotaStop(its_quota.REFUSED_TEXT)
        res.raise_for_status()
        return res
    except its_quota.QuotaStop: raise
    except requests.HTTPError as e: raise RuntimeError(f"국가교통정보센터 HTTP {e.response.status_code if e.response is not None else '?'}") from None
    except Exception as e: raise RuntimeError(f"국가교통정보센터 연결 실패 ({type(e).__name__})") from None
