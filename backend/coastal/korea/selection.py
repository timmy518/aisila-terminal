"""국내 조위 후보 조회."""
from coastal.candidates import candidates
from coastal.korea.snapshot import state

def suspect(official=False):
    """쓰나미 의심인 관측소 목록 (세는 관측소에서 기준을 3분 넘게 넘는 곳). 2곳 이상, 공식 쓰나미 정보가 있으면 1곳 이상일 때만 돌려준다"""
    return candidates(state()["rows"], official)
