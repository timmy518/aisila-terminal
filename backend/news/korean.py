"""국내 기사 구역 분류."""
import re

# 시장 탭에 내보내는 국내 기사는 경제·증시, 전쟁·외교, 정치, 크립토와 관련된 것뿐이다 (사회·문화·생활 기사가 너무 많이 섞여 들어와서).
# 1) 기사 자체의 구역(주소·이름표)으로 기본 분류를 바로잡는다: 전체기사 피드는 기본 분류를 믿을 수 없다
KO_SECTION_LINK = [("market", re.compile(r"/(?:economy|business|stocks?|financ(?:e|ial)|money|markets?|industry|realestate|real_estate|realty|estate|tech|technology|it)(?:[/_.-]|$)", re.I)),
                   ("politics", re.compile(r"/politics?(?:[/_.-]|$)", re.I)),
                   ("general", re.compile(r"/(?:society|culture|living|life|lifestyle|people|travel|health|topics|world|international|inter|global|opinion)(?:[/_.-]|$)", re.I))]
KO_SECTION_LABEL = [("market", re.compile(r"경제|증권|금융|산업|부동산|IT|주식|펀드|국제시황|자동차|생활경제|재테크|기업|마켓|시황|재계|통상|유통|과학|테크")),
                    ("politics", re.compile(r"정치|정당|대통령실|국회|국방|외교|북한")),
                    ("general", re.compile(r"사회|법조|문화|영화|공연|전시|여행|레저|교육|의료|의학|건강|전국|지역|인물|사람|포토|날씨|라이프|국제|사설|칼럼|외부칼럼|오피니언"))]
# 2) 그래도 종합으로 남는 기사는 제목에 아래 낱말이 있어야 남긴다 (RE_GENERAL보다 넓게 잡은 국내용 낱말)
KO_RELEVANT = [
    ("war", re.compile(r"젤렌스키|푸틴|네타냐후|김정은|시진핑|테러|쿠데타|남중국해|대만|중동|걸프|예멘|시리아|레바논|이라크|파키스탄|아프간|쿠바|베네수엘라|아람코"
                       r"|폭음|사살|격추|국경수비대|미군|전투기|군함|항모|잠수함|F-\d\d|회담|APEC|G7|G20|미중|한미|한일|한중|북미|미러|유엔|안보리")),
    ("market", re.compile(r"경제|금융|은행|증권|보험사|보험료|카드사|대출|부채|채권|펀드|배당|공모주|공모가|공모\s?청약|수주|공시|기술수출|기술이전|출시|상장|주식|(?<!민)주주(?!의)|자사주|시총|시가총액|매출|영업익|영업이익|순이익|흑자|적자|투자"
                          r"|수출|수입|무역|통상협상|통상정책|공급망|반도체|배터리|이차전지|전기차|자동차|조선업|조선사|원전|데이터센터|인공지능|삼성전자|하이닉스|현대차|LG전자|엔비디아|테슬라|(?<!파인)애플|TSMC"
                          r"|기업|산업|부동산|아파트|집값|전세(?![계기])|분양|재건축|세금|세제|감세|증세|예산|재정|한은|한국은행|금통위|기준금리|고용|일자리|실업률|임금|소비|내수|인플레|성장률"
                          r"|경기\s?(?:침체|둔화|회복|부양|전망)|달러|엔화|위안화|원화|금값|원자재|원유|석유|정유|천연가스|전기요금|한전|철강|석유화학|건설사|건설업|해운업|해운사|항공사|유통|이커머스"
                          r"|플랫폼|스타트업|로봇|바이오|제약사|신약|임상|통신사|클라우드|해킹|개인정보|인수|합병|규제|공정위|금융위|금감원|기재부|산업부|국세청"
                          r"|기금|연금|추경|기획처|노조|파업|임단협"
                          r"|(?<![A-Za-z])(?:AI|ETF|GDP|LNG|M&A|IPO)(?![A-Za-z])")),
    ("politics", re.compile(r"민주당|국민의힘|국힘|여야|與|野|尹|정부|장관|특검|탄핵|대통령실|청와대|국무회의|국회의원|총선|대선|지방선거|공천|국정감사|국감|헌재|개헌|총재|자민당|내각")),
]


def _ko_default(link, sections, default):
    if default == "crypto": return default
    label = re.split(r"[/|,>]", sections[0])[0].strip() if sections else ""
    for cat, pattern in KO_SECTION_LINK:
        if pattern.search(link): return cat
    for cat, pattern in KO_SECTION_LABEL:
        if label and pattern.match(label): return cat
    return default
