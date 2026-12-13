"""번역 통화 표기."""
import re

WON_AMOUNT = re.compile(r"\d(?:[\d,.]|\s?[조억만천])*\s?원(?![가-힣])")  # 번역의 '16조 원' · '13억 원'
WON_SRC = re.compile(r"₩|krw|\bwon\b|원|ウォン|韓元|韩元|вон", re.I)  # 원문이 원화를 말하는가 (영어 'won'(이겼다)도 걸리지만 그러면 검사를 건너뛸 뿐)
OTHER_CUR = re.compile(r"[$€£¥₹₽₺₱₦₪₫฿]|円|元|\brs\.?\s?\d|rupee|\byen\b|dollar|euro|pound|peso|рубл|руб\.|dirham|درهم|ريال|ریال|تومان|रुपये|रुपए|ரூ|lira|\blei\b|zł|forint|koruna|\breais?\b|baht|บาท|naira|shekel|frank|franc", re.I)
