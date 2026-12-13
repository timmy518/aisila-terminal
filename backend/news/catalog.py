"""뉴스 구독 목록 조립."""
from news.sources.asia import ASIA_LOCAL, ASIA_NEWS, ASIA_SECTIONS
from news.sources.broadcast import BROADCAST_NEWS, INTERNATIONAL_RADIO, PUBLIC_BROADCASTS, WIRE_SERVICES
from news.sources.culture import KOREAN_CULTURE, KOREAN_SPORTS, WORLD_CULTURE
from news.sources.domestic import KOREAN_NEWS, KOREAN_SECTIONS, KOREAN_SITEMAPS, KOREAN_SPECIALTIES
from news.sources.editions import (
    EDITION_SEARCH,
    KOREA_WATCH,
    NEWS_TOPICS,
    TOPIC_CHANNELS,
    TOPIC_EDITIONS,
    TOPIC_SEARCH,
)
from news.sources.europe import EUROPE_LOCAL, EUROPE_NEWS, EUROPE_SECTIONS
from news.sources.institutions import (
    AVIATION_ENERGY,
    INSTITUTIONS,
    MARITIME,
    POLICY_TRANSPORT,
    PUBLIC_SOURCES,
)
from news.sources.international import NEWS_SEARCH, WORLD_NEWS, WORLD_SECTIONS
from news.sources.markets import BUSINESS, DIGITAL_ASSETS, FINANCE
from news.sources.overseas import (
    AFRICA_AMERICAS,
    OVERSEAS_LOCAL,
    OVERSEAS_NEWS,
    OVERSEAS_SECTIONS,
    RESTORED_SOURCES,
)
from news.sources.policy import POLICY_NEWS
from news.sources.regional import AMERICAS_AFRICA, ASIA_PACIFIC, MIDDLE_EAST_EUROPE, SOUTH_EAST_ASIA
from news.sources.specialties import ECONOMY, ENVIRONMENT_HEALTH, SOCIETY_CULTURE, TECH_SCIENCE

# (출처, 주소, 언어, 기본 분류, 수집 주기). 기본 분류가 soft면 연예·스포츠 구역 피드다. 출처가 None이면 구글 뉴스처럼 항목마다 매체가 다른 피드. 주소가 RSS·Atom이 아니라 뉴스 사이트맵이어도 된다 (_fetch_feed가 같이 읽는다)
FEEDS = [
    *KOREAN_NEWS,
    *KOREAN_CULTURE,
    *KOREAN_SITEMAPS,
    *KOREAN_SPECIALTIES,
    *BUSINESS,
    *WORLD_NEWS,
    *DIGITAL_ASSETS,
    *NEWS_SEARCH,
    *KOREAN_SPORTS,
    *KOREAN_SECTIONS,
    *FINANCE,
    *WORLD_SECTIONS,
    *WORLD_CULTURE,
]
FEEDS_WORLD = [
    *ASIA_PACIFIC,
    *POLICY_TRANSPORT,
    *KOREA_WATCH,
    *BROADCAST_NEWS,
    *MIDDLE_EAST_EUROPE,
    *AMERICAS_AFRICA,
    *SOUTH_EAST_ASIA,
    *MARITIME,
    *NEWS_TOPICS,
    *WIRE_SERVICES,
    *ASIA_NEWS,
    *EUROPE_NEWS,
    *OVERSEAS_NEWS,
    *INSTITUTIONS,
    *TOPIC_SEARCH,
    *INTERNATIONAL_RADIO,
    *ASIA_SECTIONS,
    *EUROPE_SECTIONS,
    *OVERSEAS_SECTIONS,
    *AVIATION_ENERGY,
    *POLICY_NEWS,
    *EDITION_SEARCH,
    *PUBLIC_BROADCASTS,
    *OVERSEAS_LOCAL,
    *ASIA_LOCAL,
    *EUROPE_LOCAL,
    # 중동
    ("Evrensel", "https://www.evrensel.net/rss/haber.xml", "tr", "general", 1800),
    ("Sözcü", "https://www.sozcu.com.tr/feeds/rsssubpub", "tr", "general", 1800),
    ("Jewish Press", "https://www.jewishpress.com/feed/", "en", "general", 1800),
    ("Janoubia", "https://janoubia.com/feed/", "ar", "general", 1800),
    ("Syria TV", "https://www.syria.tv/rss2", "ar", "general", 1800),
    ("Baghdad Today", "https://baghdadtoday.news/rss.xml", "ar", "general", 1800),
]
_LOCAL_POS = len(FEEDS) + len(FEEDS_WORLD)
FEEDS_WORLD += [
    ("Javan", "https://www.javanonline.ir/fa/rss/allnews", "fa", "general", 1800),
    ("Defa Press", "https://defapress.ir/fa/rss/allnews", "fa", "war", 1800),
    ("Mashregh", "https://www.mashreghnews.ir/rss", "fa", "general", 1800),
    ("YJC", "https://www.yjc.ir/fa/rss/allnews", "fa", "general", 1800),
    ("Libya Review", "https://libyareview.com/feed/", "en", "general", 1800),
    ("Hespress 프랑스어", "https://fr.hespress.com/feed", "fr", "general", 1800),
    *AFRICA_AMERICAS,
    *ECONOMY,
    *TECH_SCIENCE,
    *ENVIRONMENT_HEALTH,
    *SOCIETY_CULTURE,
    *TOPIC_CHANNELS,
    *PUBLIC_SOURCES,
    *TOPIC_EDITIONS,
    *RESTORED_SOURCES,
]
FEEDS += FEEDS_WORLD
WIDE_FEEDS = {f[1] for f in FEEDS_WORLD if f[2] != "ko"}
# 구글 뉴스 나라별 판의 주제 피드(10-27)는 서버가 켜질 때 한꺼번에 몰리지 않게 첫 수집을 10분 안에서 흩는다 (같은 곳에 수십 건이 동시에 가면 막힐 수 있어서)
STAGGER_FEEDS = {f[1] for f in FEEDS_WORLD if "/headlines/section/topic/" in f[1]}  # 10-27 4차부터 세계 말고 국내·분야 주제도


def include_local_sources(entries):
    """Add deployment-only subscriptions in catalog order before polling starts."""
    known = {entry[1] for entry in FEEDS}
    pending = []
    for entry in entries:
        url = entry[1]
        if url in known:
            continue
        known.add(url)
        pending.append(entry)
        if entry[2] != "ko":
            WIDE_FEEDS.add(url)
        if "/headlines/section/topic/" in url:
            STAGGER_FEEDS.add(url)
    FEEDS[_LOCAL_POS:_LOCAL_POS] = pending
