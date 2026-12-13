"""언어별 숫자 어순 정리."""
import re


def normalize_text(s, lang):
    low = s.lower()
    if lang == "ha":  # 하우사어는 단위가 숫자 앞: 'Naira dubu 100' = 10만 나이라 · 'miliyan 5' = 500만
        low = re.sub(r"\b(dubu|miliyan|biliyan)\s+(\d+(?:[.,]\d+)?)\b", lambda mm: mm.group(2) + " " + mm.group(1), low)
    if lang in ("es", "pt"):  # '6 mil 400 mdp' = 6,400 (백만 페소) · mdp = millones de pesos · mdd = millones de dólares (멕시코)
        low = re.sub(r"\b(\d{1,3})\s+mil\s+(\d{1,3})\b(?!\s*mil\b)", lambda mm: str(int(mm.group(1)) * 1000 + int(mm.group(2))), low)
    if lang == "ro":  # '40 de miliarde de lei' — 수와 단위 사이의 de
        low = re.sub(r"(\d)\s+de\s+(?=(?:mii|mil|milioane|miliarde|milion|miliard|bilioane)\b)", r"\1 ", low)
    if lang == "fa":  # 이란력 날짜의 날(۲۵ آبان)은 번역이 양력으로 바꿔 쓴다(11월 16일) → 보지 않는다
        low = re.sub(r"\b\d{1,2}(?=\s*(?:فروردین|اردیبهشت|خرداد|تیر|مرداد|شهریور|مهر|آبان|آذر|دی|بهمن|اسفند)\b)", " ", low)
    low = re.sub(r"(\d)\s?l\s?(?=cr\b|crore)", r"\1 lakh ", low)  # '₹1L cr' = 1 lakh crore (1조)
    return low
