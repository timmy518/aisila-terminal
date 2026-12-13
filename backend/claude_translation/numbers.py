"""번역 수치 검사 연결."""

try:
    import numcheck  # 숫자 맞춰 보기 (언어별 큰 수 단위, 10-27 사용자 "숫자단위는 맞춰봐야할거같은데 … 오만나라가 지들나라언어로")
except Exception as e:
    numcheck = None
    print(f"[claude_tr] numcheck 불러오기 실패: {e}")


def nums_why(src, out, lang):
    """숫자가 안 맞는 까닭 (맞으면 빈 글)"""
    if numcheck is None or not isinstance(out, str): return ""
    try: good, why = numcheck.check(src, out, lang or "en")
    except Exception: return ""
    return "" if good else why


def nums_ok(src, out, lang):
    """숫자 맞춰 보기 (numcheck.py — 언어별 큰 수 단위). 검사기를 못 불러왔으면 통과"""
    if numcheck is None: return True
    try: return numcheck.check(src, out, lang or "en")[0]
    except Exception: return True  # 검사기 오류로 번역을 버리지 않는다


def prep(title):
    """모델에 보낼 글: 인도식 단위(crore·lakh)를 billion·million 으로 바꿔서 (numcheck.intl_units, 10-28). 캐시 열쇠·검사는 원래 제목으로"""
    if numcheck is None: return title
    try: return numcheck.intl_units(title)
    except Exception: return title
