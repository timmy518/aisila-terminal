"""교통정보 요청과 응답 확인."""
import time

import its_quota
import secret_vault
from traffic_kr.connection import HTTP, URL
from traffic_kr.feed_errors import FeedError
from traffic_kr.feed_state import ERRORS
from traffic_kr.items import _items


def fetch(api, use, params):
    key = secret_vault.get_secret("its_kr_key")
    if not key: raise FeedError("its_kr_key가 없습니다")
    its_quota.take(use, api)
    try: res = HTTP.get(URL + api, params={"apiKey": key, **params, "getType": "json"}, headers={"User-Agent": "Mozilla/5.0"}, timeout=40)
    except Exception as e:
        ERRORS[api] = f"{time.strftime('%H:%M')} 연결 실패 ({type(e).__name__})"
        raise FeedError(f"국가교통정보센터 연결 실패 ({type(e).__name__})") from None
    if res.status_code != 200:
        if its_quota.is_refusal(res):
            its_quota.refused(api); ERRORS[api] = f"{time.strftime('%H:%M')} 월 한도 초과"
            raise its_quota.QuotaStop(its_quota.REFUSED_TEXT)
        ERRORS[api] = f"{time.strftime('%H:%M')} HTTP {res.status_code}"
        raise FeedError(f"국가교통정보센터 HTTP {res.status_code}")
    try: body = res.json()
    except ValueError:
        ERRORS[api] = f"{time.strftime('%H:%M')} JSON이 아닌 답"
        raise FeedError("국가교통정보센터의 답이 JSON이 아닙니다") from None
    head = body.get("header") or {}
    if str(head.get("resultCode")) == "4001":
        its_quota.refused(api); ERRORS[api] = f"{time.strftime('%H:%M')} 월 한도 초과"
        raise its_quota.QuotaStop(its_quota.REFUSED_TEXT)
    if str(head.get("resultCode", "0")) not in ("0", "", "None"):
        # 공급자 메시지는 인증값이나 요청 주소를 그대로 돌려줄 수 있다.
        code = str(head.get("resultCode") or "")
        detail = "응답 오류"
        if code.isascii() and code.isdigit() and len(code) <= 6 and key not in code:
            detail += f" ({code})"
        ERRORS[api] = f"{time.strftime('%H:%M')} {detail}"
        raise FeedError(f"국가교통정보센터 {detail}")
    items = _items(body)
    return items
