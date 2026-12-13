"""기사 제목 정리."""
import html
import re

RE_BARE_ENTITY = re.compile(r"(?<![&A-Za-z0-9])(quot|middot|hellip|lsquo|rsquo|ldquo|rdquo|lt|gt|nbsp|amp|apos);")  # '&'가 빠진 채 오는 문자 참조 (프레시안)


def clean_title(text):
    """피드 제목 정리: 문자 참조를 글자로 되돌리고(두 번 감싸였거나 '&'가 빠진 것도), HTML 태그와 겹친 공백을 없앤다. <속보> 같은 꺾쇠 머리표는 남긴다"""
    text = html.unescape(RE_BARE_ENTITY.sub(r"&\1;", html.unescape(text or "")))
    return re.sub(r"\s+", " ", re.sub(r"</?[A-Za-z][^>]*>", "", text)).strip()
