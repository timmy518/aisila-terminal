"""OpenDART 요청."""
import requests

import secret_vault

def dart_request(resource, *, stream=False, **params):
    key = secret_vault.get_secret("DART_API_KEY")
    if not key: raise RuntimeError("OpenDART 인증키를 사용할 수 없습니다")
    try:
        res = requests.get("https://opendart.fss.or.kr/api/" + resource, params={**params, "crtfc_key": key},
                           timeout=(5, 25), allow_redirects=False, stream=stream)
    except requests.RequestException:
        # 요청 URL에는 인증키가 있으므로 예외 문자열을 캐시·로그에 남기지 않는다.
        raise RuntimeError("OpenDART 연결 실패") from None
    if res.status_code != 200:
        res.close()
        raise RuntimeError(f"OpenDART HTTP {res.status_code}")
    return res
