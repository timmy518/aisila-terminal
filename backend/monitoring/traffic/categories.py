"""서울 돌발 유형 분류."""
import re

# 돌발 유형 코드 → 이름. 견본 응답(2026-10-12)에서 확인: A04 공사(구조개선공사·누수공사), A10 행사·통제([행사/통제] 축제 전면통제), A11 행사·안내(버스 임시우회). 나머지는 글의 낱말로 알아본다
ACC_KO = {"A04": "공사", "A10": "행사·통제", "A11": "행사·통제"}
ACC_WORDS = [("교통사고", re.compile(r"사고|추돌|충돌|전복|전도")), ("공사", re.compile(r"공사|작업|보수|정비|포장")), ("집회·시위", re.compile(r"집회|시위|행진")), ("행사·통제", re.compile(r"행사|축제|마라톤|통제|우회|퍼레이드")),
             ("고장차량", re.compile(r"고장|견인")), ("낙하물", re.compile(r"낙하물|적재물")), ("기상", re.compile(r"강우|폭우|적설|결빙|강풍|침수")), ("화재", re.compile(r"화재"))]


def acc_kind(code, text):
    if code in ACC_KO: return ACC_KO[code]
    for name, pattern in ACC_WORDS:
        if pattern.search(text): return name
    return code or "돌발"
