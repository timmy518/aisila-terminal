"""국내외 문화·스포츠 피드."""
from news.sources.schedule import NORMAL, SLOW

KOREAN_CULTURE = [
    # 국내 연예·스포츠 (2026-10-10 추가): 경제·정치 구역만 받던 매체들의 연예·스포츠 구역. 기본 분류가 soft인 피드의 기사는 통째로 연예·스포츠로 치고 '뉴스' 탭에만 나간다
    ("연합뉴스", "https://www.yna.co.kr/rss/entertainment.xml", "ko", "soft", SLOW),
    ("연합뉴스", "https://www.yna.co.kr/rss/sports.xml", "ko", "soft", SLOW),
    ("매일경제", "https://www.mk.co.kr/rss/30000023/", "ko", "soft", SLOW),
    ("매일경제", "https://www.mk.co.kr/rss/71000001/", "ko", "soft", SLOW),
    ("뉴시스", "https://www.newsis.com/RSS/entertain.xml", "ko", "soft", SLOW),
    ("뉴시스", "https://www.newsis.com/RSS/sports.xml", "ko", "soft", SLOW),
    ("조선일보", "https://www.chosun.com/arc/outboundfeeds/rss/category/entertainments/?outputType=xml", "ko", "soft", 600),
    ("조선일보", "https://www.chosun.com/arc/outboundfeeds/rss/category/sports/?outputType=xml", "ko", "soft", 600),
    ("동아일보", "https://rss.donga.com/sports.xml", "ko", "soft", 600),
    ("스포츠동아", "https://rss.donga.com/sportsdonga/entertainment.xml", "ko", "soft", 600),
    ("경향신문", "https://www.khan.co.kr/rss/rssdata/kh_entertainment.xml", "ko", "soft", 600),
    ("경향신문", "https://www.khan.co.kr/rss/rssdata/kh_sports.xml", "ko", "soft", 600),
    ("SBS", "https://news.sbs.co.kr/news/SectionRssFeed.do?sectionId=14&plink=RSSREADER", "ko", "soft", 600),
    ("SBS", "https://news.sbs.co.kr/news/SectionRssFeed.do?sectionId=09&plink=RSSREADER", "ko", "soft", 600),
    ("세계일보", "https://www.segye.com/Articles/RSSList/segye_entertainment.xml", "ko", "soft", 600),
    ("세계일보", "https://www.segye.com/Articles/RSSList/segye_sports.xml", "ko", "soft", 600),
    ("서울신문", "https://www.seoul.co.kr/xml/rss/rss_entertainment.xml", "ko", "soft", 600),
    ("서울신문", "https://www.seoul.co.kr/xml/rss/rss_sports.xml", "ko", "soft", 600),
    ("서울경제", "https://www.sedaily.com/rss/entertainment", "ko", "soft", 600),
    ("서울경제", "https://www.sedaily.com/rss/sports", "ko", "soft", 600),
    ("뉴스핌", "http://rss.newspim.com/news/category/110", "ko", "soft", 600),
    ("뉴스핌", "http://rss.newspim.com/news/category/111", "ko", "soft", 600),
    ("연합뉴스TV", "https://www.yonhapnewstv.co.kr/category/news/culture/feed/", "ko", "soft", SLOW),
    ("연합뉴스TV", "https://www.yonhapnewstv.co.kr/category/news/sports/feed/", "ko", "soft", SLOW),
    ("국민일보", "https://www.kmib.co.kr/rss/data/kmibEntRss.xml", "ko", "soft", 600),
    ("국민일보", "https://www.kmib.co.kr/rss/data/kmibSpoRss.xml", "ko", "soft", 600),
    ("JTBC", "https://news-ex.jtbc.co.kr/v1/get/rss/section/entertainment", "ko", "soft", SLOW),
    ("JTBC", "https://news-ex.jtbc.co.kr/v1/get/rss/section/sports", "ko", "soft", 600),
]

KOREAN_SPORTS = [
    # ---- 2026-10-11 추가 (조사: scratchpad/probe_feeds.py). 사용자: "국내·해외 가리지 말고 출처를 최대한 늘려라, 번역 호출은 얼마나 늘든 상관없다"
    # 국내 연예·스포츠 전문지 (통째로 연예·스포츠)
    ("TV리포트", "https://www.tvreport.co.kr/feed", "ko", "soft", 600),
    ("스포츠한국", "https://sports.hankooki.com/rss/allArticle.xml", "ko", "soft", SLOW),
    ("헤럴드POP", "https://pop.heraldcorp.com/rss/google/newsAll", "ko", "soft", 600),
    ("스포츠동아", "https://rss.donga.com/sportsdonga/sports.xml", "ko", "soft", 600),
    ("동아일보", "https://rss.donga.com/entertainment.xml", "ko", "soft", 600),
    ("싱글리스트", "https://www.slist.kr/rss/allArticle.xml", "ko", "soft", 600),
    ("파이낸셜뉴스", "https://www.fnnews.com/rss/r20/fn_realnews_sports.xml", "ko", "soft", 600),
    ("뉴스1", "https://www.news1.kr/api/feeds/news-sitemap/section/entertain/", "ko", "soft", 900),  # 사이트맵이 700KB쯤이라 15분
    ("뉴스1", "https://www.news1.kr/api/feeds/news-sitemap/section/sports/", "ko", "soft", 900),
]

WORLD_CULTURE = [
    # 해외 연예·스포츠 (통째로 연예·스포츠, 뉴스 탭에만)
    ("BBC", "https://feeds.bbci.co.uk/news/entertainment_and_arts/rss.xml", "en", "soft", SLOW),
    ("BBC Sport", "https://feeds.bbci.co.uk/sport/rss.xml", "en", "soft", NORMAL),
    ("BBC Sport", "https://feeds.bbci.co.uk/sport/football/rss.xml", "en", "soft", SLOW),
    ("The Guardian", "https://www.theguardian.com/sport/rss", "en", "soft", SLOW),
    ("The Guardian", "https://www.theguardian.com/film/rss", "en", "soft", SLOW),
    ("The Guardian", "https://www.theguardian.com/music/rss", "en", "soft", SLOW),
    ("The Guardian", "https://www.theguardian.com/culture/rss", "en", "soft", SLOW),
    ("NYT", "https://rss.nytimes.com/services/xml/rss/nyt/Arts.xml", "en", "soft", SLOW),
    ("NYT", "https://rss.nytimes.com/services/xml/rss/nyt/Movies.xml", "en", "soft", SLOW),
    ("Variety", "https://variety.com/feed/", "en", "soft", NORMAL),
    ("Hollywood Reporter", "https://www.hollywoodreporter.com/feed/", "en", "soft", NORMAL),
    ("Deadline", "https://deadline.com/feed/", "en", "soft", NORMAL),
    ("Billboard", "https://www.billboard.com/feed/", "en", "soft", SLOW),
    ("Rolling Stone", "https://www.rollingstone.com/feed/", "en", "soft", SLOW),
    ("Pitchfork", "https://pitchfork.com/feed/feed-news/rss", "en", "soft", SLOW),
    ("NME", "https://www.nme.com/feed", "en", "soft", SLOW),
    ("E! News", "https://www.eonline.com/syndication/feeds/rssfeeds/topstories.xml", "en", "soft", SLOW),
    ("TMZ", "https://www.tmz.com/rss.xml", "en", "soft", SLOW),
    ("IndieWire", "https://www.indiewire.com/feed/", "en", "soft", SLOW),
    ("Soompi", "https://www.soompi.com/feed", "en", "soft", SLOW),
    ("Koreaboo", "https://www.koreaboo.com/feed/", "en", "soft", SLOW),
    ("Sky Sports", "https://www.skysports.com/rss/12040", "en", "soft", SLOW),
    ("Sky Sports", "https://www.skysports.com/rss/11095", "en", "soft", SLOW),
    ("CBS Sports", "https://www.cbssports.com/rss/headlines/", "en", "soft", NORMAL),
    ("Yahoo Sports", "https://sports.yahoo.com/rss/", "en", "soft", SLOW),
    ("The Athletic", "https://www.nytimes.com/athletic/rss/news/", "en", "soft", NORMAL),
    ("MLB", "https://www.mlb.com/feeds/news/rss.xml", "en", "soft", SLOW),
    ("Formula 1", "https://www.formula1.com/content/fom-website/en/latest/all.xml", "en", "soft", SLOW),  # 날짜가 없는 피드 (NO_DATE_FEEDS)
]
