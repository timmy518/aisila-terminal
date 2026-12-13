"""제목 문자 판정."""
import re

RE_HANGUL = re.compile(r"[가-힣]")
RE_OTHER_SCRIPT = re.compile(r"[぀-ヿ؀-ۿЀ-ӿ฀-๿]")  # 영어 피드에 섞여 오는 일본어·아랍어·러시아어·태국어 제목
RE_HAN = re.compile(r"[一-鿿]")
# 일본어·중국어 등으로 쓰인 제목인가 (국내 매체의 일본어판 기사가 같은 피드에 섞여 온다). 한글이 섞인 제목과 영어 제목은 해당 없음
foreign_script = lambda title: not RE_HANGUL.search(title) and bool(RE_OTHER_SCRIPT.search(title) or len(RE_HAN.findall(title)) >= 3)
