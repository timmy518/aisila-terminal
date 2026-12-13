"""외부 번역이 필요 없는 제목."""
import re

from translation.links import TR_LINK_KO, _link_only
from translation.tokens import TR_NOWORDS


def keep_local(todo, new):
    for t in todo:  # 번역할 낱말이 없는 글은 엔진에 보내지 않는다 (엔진마다 검사에 걸려 돈만 쓰고 매 회차 다시 부르는 일이 없게)
        letters = re.findall(r"[^\W\d_]", TR_NOWORDS.sub(" ", t))
        if _link_only(t): new[t] = TR_LINK_KO  # 링크만 올린 글 → '(링크)' (10-28 사용자)
        elif not letters: new[t] = t  # 이모지·숫자·@·#뿐
        elif all("가" <= c <= "힣" or "ㄱ" <= c <= "ㅣ" for c in letters): new[t] = t  # 이미 한국어 ('(사진·영상)' 등)
    todo = [t for t in todo if t not in new]
    # 원문 언어 (뉴스 목록에 없는 제목 — 종목 뉴스 등 — 은 영어로 본다). 캐시를 다시 읽지 않게 이미 모아 둔 목록만 본다
    return todo
