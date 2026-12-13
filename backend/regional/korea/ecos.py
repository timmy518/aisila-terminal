"""한국은행 ECOS 요청과 정규화."""
import secret_vault
from regional.http import HTTP

def ecos(service, rest="", rows=1000):
    """한국은행 경제통계 Open API. 주소에 열쇠가 들어가므로, 실패했을 때 원래 오류 글(주소가 들어 있다)은 버리고 종류만 남긴다"""
    key = secret_vault.get_secret("ecos_key")
    if not key: raise RuntimeError("ECOS 열쇠가 없습니다 (암호화 볼트의 ecos_key)")
    try: body = HTTP.get(f"https://ecos.bok.or.kr/api/{service}/{key}/json/kr/1/{rows}" + (f"/{rest}" if rest else ""), timeout=15).json()
    except Exception as e: raise RuntimeError(f"ECOS 연결 실패 ({type(e).__name__})") from None
    first = next(iter(body.values()), None) if isinstance(body, dict) else None
    if not isinstance(first, dict) or "row" not in first: raise RuntimeError("ECOS: " + str((first or {}).get("MESSAGE") or "자료 없음")[:90])
    return first["row"]


def ecos_series(stat, cycle, item, start, end):
    out = []
    for r in ecos("StatisticSearch", f"{stat}/{cycle}/{start}/{end}/{item}"):
        try: out.append((r["TIME"], float(r["DATA_VALUE"])))
        except (TypeError, ValueError): pass
    return out
