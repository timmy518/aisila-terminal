"""뉴스 매체별 예외 규칙."""

# 날짜가 아예 없는 피드: 서버가 켜진 뒤 새로 나타난 기사에 '처음 본 때'를 게시 시각으로 붙인다 (켜질 때 이미 있던 기사는 시각을 알 수 없어 내보내지 않는다)
NO_DATE_FEEDS = {"https://asia.nikkei.com/rss/feed/nar", "https://www.formula1.com/content/fom-website/en/latest/all.xml"}
# 구글 뉴스 검색에 섞여 나오는 자동 생성·광고성 매체
GN_BLOCK = {"MarketBeat", "Simply Wall Street", "Stock Traders Daily", "The Motley Fool", "GuruFocus", "Pluang", "CryptoRank", "IndexBox", "MSN", "AOL.com",
            # 거래소·중개사가 자기 사이트에 올리는 홍보성 글, 구글이 엉뚱하게 붙이는 출처
            "Bitget", "Robinhood", "Binance", "MEXC", "KuCoin", "Bybit", "OKX", "CoinEx", "Yellow.com", "finance.biggo.com", "Calgary Roughnecks", "네이버 프리미엄콘텐츠"}
GN_RENAME = {"v.daum.net": "다음뉴스", "yonhapnewstv.co.kr": "연합뉴스TV", "n.news.naver.com": "네이버뉴스"}  # 출처가 주소로만 오는 경우
NEWS_MAX_AGE = 24 * 3600
FEED_CLOCK_FIX = {"https://www.daejonilbo.com/rss/allArticle.xml": 9 * 3600}  # 시각을 틀리게 적는 피드 -> 더할 초. 대전일보는 9시간 이르게 적는다 (기사 화면의 입력 시각과 견주어 확인, 2026-10-10)

# 속보 전용 피드. 여기서 온 기사는 속보 테이프에 올린다 (국내 것은 증시·전쟁·정치·크립토로 분류된 것만)
FLASH_FEEDS = {"https://www.financialjuice.com/feed.ashx?xy=rss", "https://feeds.content.dowjones.io/public/rss/mw_bulletins", "https://www.newsis.com/RSS/sokbo.xml"}

# 경제지의 전체기사 피드. 사회·스포츠·연예 기사가 섞여 오는데 기사에 구역 표시가 없는 곳도 있다 (헤럴드경제 등)
MIXED_FEEDS = {"https://biz.heraldcorp.com/rss/google/newsAll", "http://rss.edaily.co.kr/edaily_news.xml","https://rss.etoday.co.kr/eto/etoday_news_all.xml", "https://www.newstomato.com/rss/",
               "https://rss.mt.co.kr/mt_news.xml", "https://www.fnnews.com/rss/r20/fn_realnews_all.xml", "https://biz.chosun.com/arc/outboundfeeds/rss/?outputType=xml"}
