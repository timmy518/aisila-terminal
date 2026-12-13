"""다국어 속보 판정."""
import re

RE_FLASH_KO = re.compile(r"속보|[\[(<]\s*(?:[1-9]보|긴급)\s*[\])>]")  # 화면(terminal.html)의 속보 판정과 같은 규칙
# 국내가 아닌 기사 전부. 영어 밖의 속보 표시(10-26)는 제목 맨 앞이나 【 】 머리표일 때만 친다 ("中国でも速報"처럼 문장 속 낱말은 아님)
RE_FLASH_EN = re.compile(r"\b(breaking|just in|alert)\b|^\s*[【\[]?\s*(?:速報|速报|快讯|快訊|突发|突發|عاجل|срочно|молния|терміново|pilne)|\beilmeldung\b|última hora|\balerte\b", re.I)
is_flash = lambda i: bool(i.get("flash") or (RE_FLASH_KO if i["lang"] == "ko" else RE_FLASH_EN).search(i["title"]))
