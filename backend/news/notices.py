"""기사 안내문·홍보 필터."""
import re

from news.relevance import hard_news
from news.scripts import foreign_script

# 기사 거르기는 두 단계다.
# - 어느 화면에도 내보내지 않는 것(_is_junk): 일정·운세·날씨·부고 같은 안내성 기사, 상품 홍보성 기사, 국내 매체의 외국어판 기사
# - 시장 탭에는 내보내지 않고 주제와 관계없이 다 보는 '뉴스' 탭에만 내보내는 것: 연예·스포츠 기사(분류 soft), 증시·분쟁·정치와 무관한 국내 기사(분류 general)
RE_NOTICE = re.compile(r"[\[(<【]\s*(?:(?:오늘의\s*)?주요\s*일정|알림|부고|부음|인사|동정|게시판|(?:오늘|내일|주말|이번\s*주)\s*(?:의\s*)?날씨)\s*[\])>】]|오늘의\s*운세")
RE_PROMO_LINK = re.compile(r"/(?:startup_story|sponsored|advertorial)/", re.I)  # 상품 홍보 구역 (조선일보 startup_story 등)
RE_PROMO_TITLE = re.compile(r"특가|공동구매|타임세일|사은품")


def _is_junk(title, link, lang="ko"):
    # 외국 문자 제목은 국내·영어 피드에 섞여 온 것만 버린다. 일본어·중국어·아랍어 등 그 언어 피드(10-26 추가)의 기사는 남긴다
    return bool(RE_NOTICE.search(title) or RE_PROMO_LINK.search(link) or (lang in ("ko", "en") and foreign_script(title))
                or (RE_PROMO_TITLE.search(title) and not hard_news(title)))
