"""동아시아권 번역 숫자 단위."""

CJK_BIG = {"兆": 1e12, "亿": 1e8, "億": 1e8, "万": 1e4, "萬": 1e4}
CJK_SMALL = {"千": 1e3, "百": 1e2, "十": 10}

LATIN_SCALE = {"thousand": 1e3, "million": 1e6, "mn": 1e6, "billion": 1e9, "bn": 1e9, "trillion": 1e12, "tn": 1e12}  # 중·일 기사에 섞인 영어 단위
