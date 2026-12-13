"""번역 입력 전처리."""
from translation.claude import claude_tr

def _tr_prep(titles):
    """엔진에 보낼 글: 인도식 단위(crore·lakh)를 billion·million 으로 (10-28 — 모델들이 crore 를 자주 10배로 틀림). 캐시 열쇠는 원래 제목"""
    return [claude_tr.prep(t) for t in titles] if claude_tr else list(titles)
