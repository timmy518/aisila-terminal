"""한국어 수와 조문 구분."""
import re

from translation_numbers.combine import merge
from translation_numbers.decimal import num
from translation_numbers.digits import digits

KO_BIG = {"조": 1e12, "억": 1e8, "만": 1e4}
KO_SMALL = {"천": 1e3, "백": 1e2, "십": 10}
LAW_BEFORE = re.compile(r"(?:법|헌장|조약|규약|협약|협정|나토|NATO)\s*$")  # 'N조' 앞에 이런 말이 오면 조항 번호


def ko_values(ko):
    """한국어 번역의 수 → [(값, 큰 단위가 붙었나)] — 2조5천억 · 1조2,000억 · 6억4천만 · 390억 · 6만 · 9만 4,600 · 115.81 · 0.78%.
    단위는 숫자에 붙여 쓴 것만 ('Q4 조정'의 '조'를 1조로 읽지 않게)"""
    items = []
    COUNTER = r"(?=$|[\s,.)·…~\-]|원|엔|달러|유로|위안|파운드|루블|루피|페소|바트|리라|명|개|건|톤|배|대|채|마리|가구|주|회)"
    kd = digits(ko)
    kd = re.sub(r"(?<!\d)(\d{4})[./-](\d{1,2})[./-](\d{1,2})(?!\d)", r"\1 \2 \3", kd)  # 날짜 2026.10.27 은 세 수로
    # '9천700만' · '2천800만' · '3천500억' = (9천+700)만 — 천 뒤에 이어 쓴 수가 같은 만·억·조 단위에 들어간다 (10-28: 9천과 700만으로 따로 읽어 바른 번역을 잡았다)
    kd = re.sub(r"(\d+)천\s?(\d{1,3})(?=\s?[만억조])", lambda mm: str(int(mm.group(1)) * 1000 + int(mm.group(2))), kd)
    for m in re.finditer(r"(\d+(?:[.,]\d+)*)(?:\s([조억만])" + COUNTER + r"|([천백십]?)([조억만]?))", kd):
        try: v = num(m.group(1), False)
        except ValueError: continue
        small, big = m.group(3) or "", m.group(2) or m.group(4) or ""
        if big == "조" and not small and (kd[max(0, m.start() - 1):m.start()] == "제" or LAW_BEFORE.search(kd[max(0, m.start() - 8):m.start()])
                                         or re.match(r"\s?\d+항", kd[m.end():m.end() + 5])):
            big = ""  # 조항: 제2조 · 수정헌법 5조 · 나토 헌장 5조 · 3조 2항 (1조 원이 아니다)
        elif m.start() > 0 and kd[m.start() - 1] == "제": small = big = ""  # 제3차 같은 차례 말
        items.append((v * KO_SMALL.get(small, 1) * KO_BIG.get(big, 1), bool(small or big), m.start(), m.end()))
    return merge(items, plain_tail=1)
