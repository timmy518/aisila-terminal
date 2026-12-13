"""공공기관·운송·산업 피드."""
from news.sources.schedule import NORMAL

POLICY_TRANSPORT = [
    # 북한 전문·국방
    ("38 North", "https://www.38north.org/feed/", "en", "war", 1800),
    ("Daily NK English", "https://www.dailynk.com/english/feed/", "en", "war", 1800),
    ("Beyond Parallel", "https://beyondparallel.csis.org/feed/", "en", "war", 3600),
    ("The Diplomat", "https://thediplomat.com/feed/", "en", "general", 1800),
    ("USNI News", "https://news.usni.org/feed", "en", "war", 1800),
    ("Defense One", "https://www.defenseone.com/rss/all/", "en", "war", 1800),
    ("연합뉴스", "https://www.yna.co.kr/rss/northkorea.xml", "ko", "war", NORMAL),
    ("통일뉴스", "https://www.tongilnews.com/rss/allArticle.xml", "ko", "general", 600),
    # 항공 (외항사 운항 중단·노선 변경)
    ("AeroRoutes", "https://www.aeroroutes.com/eng?format=rss", "en", "general", 600),
    ("Simple Flying", "https://simpleflying.com/feed/", "en", "general", 600),
    ("One Mile at a Time", "https://onemileatatime.com/feed/", "en", "general", 1800),
    ("Airline Geeks", "https://airlinegeeks.com/feed/", "en", "general", 1800),
    # 해운·보험 (전쟁보험·JWC·선사 할증료)
    ("gCaptain", "https://gcaptain.com/feed/", "en", "general", 1800),
    ("Splash247", "https://splash247.com/feed/", "en", "general", 1800),
    ("Hellenic Shipping News", "https://www.hellenicshippingnews.com/feed/", "en", "general", 600),
    ("The Loadstar", "https://theloadstar.com/feed/", "en", "general", 1800),
    ("Insurance Journal", "https://www.insurancejournal.com/rss/news/", "en", "general", 1800),
    ("Reinsurance News", "https://www.reinsurancene.ws/feed/", "en", "general", 1800),
    ("Artemis", "https://www.artemis.bm/feed/", "en", "general", 1800),
    ("한국해운신문", "https://www.maritimepress.co.kr/rss/allArticle.xml", "ko", "general", 1800),
    ("쉬핑뉴스넷", "https://www.shippingnewsnet.com/rss/allArticle.xml", "ko", "general", 1800),
    # 정부 공식
    ("영국 외무부", "https://www.gov.uk/foreign-travel-advice/south-korea.atom", "en", "war", 1800),  # 한국 여행 권고가 바뀔 때만 새 항목
    ("주한 미국대사관", "https://kr.usembassy.gov/feed/", "en", "general", 600),  # 영사 안내가 섞여 와서 기본은 일반 — 분쟁 낱말이 걸린 것만 시장 탭
]

MARITIME = [
    # 공식
    ("UN News", "https://news.un.org/feed/subscribe/en/news/all/rss.xml", "en", "general", 1200),
    ("미 국방부", "https://www.defense.gov/DesktopModules/ArticleCS/RSS.ashx?max=10&ContentType=1&Site=945", "en", "general", 1200),
    ("ReliefWeb", "https://reliefweb.int/updates/rss.xml", "en", "general", 1800),
    # 국방
    ("War on the Rocks", "https://warontherocks.com/feed/", "en", "war", 1800),
    ("Task & Purpose", "https://taskandpurpose.com/feed/", "en", "war", 1800),
    ("Responsible Statecraft", "https://responsiblestatecraft.org/feed/", "en", "war", 1800),
    # 해운
    ("Marine Insight", "https://www.marineinsight.com/feed/", "en", "general", 1800),
]

INSTITUTIONS = [
    # 공식
    ("영국 외무부 여행권고", "https://www.gov.uk/foreign-travel-advice.atom", "en", "general", 1800),
    ("미 국무부", "https://www.state.gov/rss-feed/press-releases/feed/", "en", "general", 1800),
    ("백악관", "https://www.whitehouse.gov/news/feed/", "en", "general", 1800),
    # 국방
    ("Naval News", "https://www.navalnews.com/feed/", "en", "war", 1800),
    ("The Aviationist", "https://theaviationist.com/feed/", "en", "war", 1800),
    ("Long War Journal", "https://www.longwarjournal.org/feed", "en", "war", 1800),
    ("Air & Space Forces", "https://www.airandspaceforces.com/feed/", "en", "war", 1800),
    ("C4ISRNet", "https://www.c4isrnet.com/arc/outboundfeeds/rss/?outputType=xml", "en", "war", 1800),
    ("UK Defence Journal", "https://ukdefencejournal.org.uk/feed/", "en", "war", 1800),
    ("Defence Blog", "https://defence-blog.com/feed/", "en", "war", 1800),
    ("Just Security", "https://www.justsecurity.org/feed/", "en", "general", 1800),
    ("Atlantic Council", "https://www.atlanticcouncil.org/feed/", "en", "general", 1800),
    # 해운
    ("Seatrade Maritime", "https://www.seatrade-maritime.com/rss.xml", "en", "general", 1800),
    ("MarineLink", "https://www.marinelink.com/news/rss", "en", "general", 1800),
    ("Offshore Energy", "https://www.offshore-energy.biz/feed/", "en", "general", 1800),
    ("Container News", "https://container-news.com/feed/", "en", "general", 1800),
    # 에너지
    ("World Nuclear News", "https://www.world-nuclear-news.org/rss", "en", "general", 1800),
    # 사이버
    ("The Record", "https://therecord.media/feed/", "en", "general", 1800),
    ("BleepingComputer", "https://www.bleepingcomputer.com/feed/", "en", "general", 1800),
    ("CyberScoop", "https://cyberscoop.com/feed/", "en", "general", 1800),
    ("The Hacker News", "https://feeds.feedburner.com/TheHackersNews", "en", "general", 1800),
]

AVIATION_ENERGY = [
    # 항공
    ("AeroTime", "https://www.aerotime.aero/feed", "en", "general", 1800),
    ("Paddle Your Own Kanoo", "https://www.paddleyourownkanoo.com/feed/", "en", "general", 1800),
    ("View from the Wing", "https://viewfromthewing.com/feed/", "en", "general", 1800),
    ("Skift", "https://skift.com/feed/", "en", "general", 1800),
    ("EASA", "https://www.easa.europa.eu/en/newsroom-and-events/news/feed.xml", "en", "general", 1800),
    # 해운
    ("FreightWaves", "https://www.freightwaves.com/news/feed", "en", "general", 1800),
    ("Baird Maritime", "https://www.bairdmaritime.com/feed/", "en", "general", 1800),
    # 에너지
    ("LNG Prime", "https://lngprime.com/feed/", "en", "general", 1800),
    # 재난
    ("GDACS", "https://www.gdacs.org/xml/rss.xml", "en", "general", 1800),
    # 보건
    ("STAT", "https://www.statnews.com/feed/", "en", "general", 1800),
    # 사이버
    ("Dark Reading", "https://www.darkreading.com/rss.xml", "en", "general", 1800),
    ("SecurityWeek", "https://www.securityweek.com/feed/", "en", "general", 1800),
    ("Cloudflare 블로그", "https://blog.cloudflare.com/rss/", "en", "general", 1800),
]

PUBLIC_SOURCES = [
    # 공식
    ("영국 국방부", "https://www.gov.uk/government/organisations/ministry-of-defence.atom", "en", "war", 1800),
    ("영국 외무부 발표", "https://www.gov.uk/government/organisations/foreign-commonwealth-development-office.atom", "en", "general", 1800),
    ("영국 총리실", "https://www.gov.uk/government/organisations/prime-ministers-office-10-downing-street.atom", "en", "general", 1800),
    ("미 국방부 보도자료", "https://www.defense.gov/DesktopModules/ArticleCS/RSS.ashx?ContentType=9&Site=945&max=10", "en", "war", 1800),
    ("캐나다 외무부", "https://api.io.canada.ca/io-server/gc/news/en/v2?dept=departmentofforeignaffairstradeanddevelopment&sort=publishedDate&orderBy=desc&pick=50&format=atom", "en", "general", 1800),
    # 경제 당국
    ("연준", "https://www.federalreserve.gov/feeds/press_all.xml", "en", "market", 1800),
    ("ECB", "https://www.ecb.europa.eu/rss/press.html", "en", "market", 1800),
    ("영란은행", "https://www.bankofengland.co.uk/rss/news", "en", "market", 1800),
    ("일본은행", "https://www.boj.or.jp/rss/whatsnew.xml", "ja", "market", 1800),
    ("인도 중앙은행", "https://www.rbi.org.in/pressreleases_rss.xml", "en", "market", 1800),
    ("BIS", "https://www.bis.org/doclist/all_pressrels.rss", "en", "market", 1800),
    ("SEC", "https://www.sec.gov/news/pressreleases.rss", "en", "market", 1800),
    ("WTO", "https://www.wto.org/library/rss/latest_news_e.xml", "en", "general", 1800),
]
