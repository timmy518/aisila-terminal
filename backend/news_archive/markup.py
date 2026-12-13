# """기사 문자 인코딩 처리."""
# import re

# from bs4 import BeautifulSoup

# RE_UTF8 = re.compile(rb'charset=["\']?utf-?8', re.I)


# def _soup(raw):
#     """페이지가 UTF-8이라고 밝히면 UTF-8로 읽는다. 깨진 글자가 한두 개 섞여 있으면 lxml이 다른 인코딩(windows-1252 등)으로 잘못 짐작해 본문이 비거나 글자가 깨진다 (시사저널·인천일보, 2026-10-11)"""
#     return BeautifulSoup(raw.decode("utf-8", "replace") if RE_UTF8.search(raw[:4000]) else raw, "lxml")
