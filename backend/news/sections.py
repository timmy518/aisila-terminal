"""스포츠·연예 섹션 판정."""
import re

from news.relevance import RE_SOFT_KEEP, hard_news
from news.topics import RE_CRYPTO

# 매체가 연예·스포츠 구역에 올린 기사 (주소의 구역 이름. star.mt.co.kr, biz.chosun.com/entertainment/, theguardian.com/sport/ 등)
RE_SOFT_LINK = re.compile(r"/(?:entertainment|arts-entertainment|entertain|enter|ent|celebrity|celeb|showbiz|star|sports?|athletic|_sn)(?:[/_.]|$)", re.I)  # _sn: YTN의 스포츠 구역
SOFT_SECTIONS = {"연예", "스포츠", "entertainment", "celebrity", "celebrities", "showbiz", "sport", "sports", "tv"}  # 피드가 기사에 붙여 보내는 구역 이름
RE_SOFT_TITLE = re.compile(r"♥|열애|근황|컴백|아이돌(?!봄)|걸그룹|보이그룹|팬미팅|예능|시청률|뮤직비디오|신곡|(?<![가-힣])화보|미모|몸매|셀카|득남|득녀|연예인|연예계|소속사|트로트"
                           r"|개그맨|개그우먼|방송인|K팝|케이팝|(?<![가-힣])(?:배우|가수|래퍼)\s[가-힣]{2,4}"
                           r"|celebrit|kardashian|taylor swift|beyonc|red carpet|\bgrammys?\b|\boscars\b|academy awards?|\bemmys?\b|k-pop|pop ?star"
                           r"|reality (?:tv|star|show)|\bactress\b|\brapper\b|showbiz|supermodel|boy band|girl group", re.I)
# 매체마다 구역 이름이 다르다: '연예일반', '연예가화제', '해외축구', '야구(국내)', '방송·연예', '올림픽·아시안게임', '문화·스포츠', 'SPORTS+' …
RE_SOFT_LABEL = re.compile(r"연예|스포츠|야구|축구|농구|배구|골프|올림픽|아시안게임|가요|예능|드라마|대중문화|(?<![a-z])sports?(?![a-z])|(?<![a-z])entertain|^(?:스타|영화|music|k-?pop)$", re.I)
# 구역 표시가 없는 목록(KBS·중앙일보 등의 최신 기사 목록)에서 스포츠 기사를 알아보는 제목 낱말. 다른 뜻으로도 쓰이는 낱말(삼진·세이브·안타·홈런·올림픽·월드컵, 흔한 이름의 선수)은 넣지 않는다
RE_SPORT_TITLE = re.compile(r"프로야구|프로축구|프로농구|프로배구|여자배구|여자농구|한국시리즈|플레이오프|준PO|포스트시즌|스토브리그|KBO|MLB|메이저리그|월드시리즈|K리그|프리미어리그|EPL|라리가|분데스리가|챔피언스리그|유로파리그"
                            r"|(?:축구|야구|농구|배구)\s?(?:국가)?대표팀|홍명보호|태극전사|KBL|WKBL|V리그|(?<![A-Za-z])(?:NBA|PGA|LPGA|KLPGA|KPGA|UFC|WBC|LCK|ATP|WTA)(?![A-Za-z])|롤드컵"
                            r"|세계선수권|금메달|은메달|동메달|메달리스트|해트트릭|멀티골|결승골|선제골|동점골|득점왕|선발승|완봉승|홀인원|언더파|KO승|판정승"
                            r"|손흥민|이강인|황희찬|오타니|이정후|류현진|안세영|신유빈|우상혁|황선우")


def _soft_section(label):
    parts = [p.strip().lower() for p in re.split(r"[/|,]", label)]  # '스포츠|스포츠일반', 'News/Entertainment', 'Asia ,Sport' 같은 묶음 표기
    return parts[0] in SOFT_SECTIONS or parts[-1] in SOFT_SECTIONS or bool(RE_SOFT_LABEL.search(label.strip()))


def _is_soft(title, link, sections):
    if RE_SOFT_LINK.search(link): return True
    # 매체가 연예·스포츠 구역에 올린 기사는 제목에 '순위 전쟁', '대통령배' 같은 낱말이 있어도 그쪽으로 넘기지 않는다. 크립토와 산업 소식(매출·인수·투자 등)만 남긴다
    if any(_soft_section(s) for s in sections): return not (RE_CRYPTO.search(title) or RE_SOFT_KEEP.search(title))
    return not hard_news(title) and bool(RE_SOFT_TITLE.search(title) or RE_SPORT_TITLE.search(title))
