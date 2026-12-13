"""링크 전용 글 판정."""
import re

TR_LINK_MARK = re.compile(r"https?:|www\.|\b[\w-]+\.[a-z]{2,}/", re.I)  # 진짜 주소가 있다는 표시
TR_URL_PART = re.compile(r"https?:|www\.|://|\w\.[a-z]{2,}(?:/|$)|[/=?&%_]", re.I)  # 주소 조각 (빈칸으로 끊겨 온 조각까지)
TR_URL_SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]*)+")  # 주소 끝의 소문자-하이픈 꼬리 (rally-in-south-carolina-…)
TR_LINK_KO = "(링크)"


def _link_only(t):
    """링크만 올린 글인가 (10-28 사용자 "링크만 올라와있는건 (링크)로 거르고 번역로직으로 안넘어가게 · 내용중에 링크가있는거말고 링크만 있는 게시물들만").
    'RT: https://truthsocial.com/…' · 'https:// events.gop.com/events/midterm- rally-in-…'(주소 안에 빈칸이 끼어 온 것) · '👉️ bit.ly/…' — 낱말이 모두 주소 조각이거나 RT·via·이모지·문장부호뿐이고, 주소가 하나는 있을 때"""
    if not TR_LINK_MARK.search(t): return False
    for tok in t.split():
        if not re.search(r"[^\W\d_]", tok): continue  # 이모지·숫자·문장부호뿐인 조각
        if re.fullmatch(r"(?:rt|via):?", tok, re.I) or TR_URL_PART.search(tok) or TR_URL_SLUG.fullmatch(tok): continue
        return False  # 주소가 아닌 낱말이 하나라도 있으면 내용이 있는 글 → 번역
    return True
