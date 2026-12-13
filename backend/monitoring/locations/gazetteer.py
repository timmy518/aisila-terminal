"""뉴스 지명 사전."""
import re

from monitoring.cache import cached
from monitoring.datasets.storage import read_set

# ================================================================ 뉴스가 가리키는 곳
KO_ALIAS = {"한국": "KR", "대한민국": "KR", "북한": "KP", "중국": "CN", "대만": "TW", "타이완": "TW", "미국": "US", "영국": "GB", "호주": "AU", "러시아": "RU", "독일": "DE", "프랑스": "FR", "일본": "JP", "인도": "IN", "이란": "IR",
            "터키": "TR", "튀르키예": "TR", "사우디": "SA", "사우디아라비아": "SA", "아랍에미리트": "AE", "UAE": "AE", "남아공": "ZA", "체코": "CZ", "베트남": "VN", "태국": "TH", "필리핀": "PH", "이스라엘": "IL", "우크라이나": "UA",
            "이탈리아": "IT", "스페인": "ES", "캐나다": "CA", "멕시코": "MX", "브라질": "BR", "인도네시아": "ID", "이집트": "EG", "이라크": "IQ", "시리아": "SY", "레바논": "LB", "예멘": "YE", "파키스탄": "PK", "아프가니스탄": "AF",
            "미얀마": "MM", "폴란드": "PL", "네덜란드": "NL", "스위스": "CH", "스웨덴": "SE", "베네수엘라": "VE", "아르헨티나": "AR", "쿠바": "CU", "카타르": "QA", "싱가포르": "SG", "말레이시아": "MY", "그리스": "GR", "헝가리": "HU"}
KO_POINTS = {"가자": (34.45, 31.5, "가자지구"), "가자지구": (34.45, 31.5, "가자지구"), "백악관": (-77.037, 38.898, "워싱턴"), "크렘린": (37.617, 55.752, "모스크바"), "월가": (-74.009, 40.706, "뉴욕"), "홍콩": (114.17, 22.32, "홍콩"),
             "호르무즈": (56.5, 26.6, "호르무즈 해협"), "대만해협": (119.5, 24.5, "대만 해협"), "남중국해": (114.0, 12.0, "남중국해"), "홍해": (38.5, 20.0, "홍해"), "수에즈": (32.55, 30.0, "수에즈 운하"), "유럽연합": (4.35, 50.85, "브뤼셀"),
             "EU": (4.35, 50.85, "브뤼셀"), "나토": (4.42, 50.88, "브뤼셀"), "유엔": (-73.968, 40.749, "뉴욕"), "연준": (-77.046, 38.893, "워싱턴"), "국회": (126.914, 37.532, "서울"), "용산": (126.978, 37.534, "서울")}

EN_ALIAS = {"United States": "US", "U.S.": "US", "US": "US", "America": "US", "American": "US", "UK": "GB", "Britain": "GB", "British": "GB", "Russia": "RU", "Russian": "RU", "China": "CN", "Chinese": "CN", "Japanese": "JP",
            "South Korea": "KR", "South Korean": "KR", "North Korea": "KP", "North Korean": "KP", "Israeli": "IL", "Iranian": "IR", "Ukrainian": "UA", "German": "DE", "French": "FR", "Indian": "IN", "Taiwan": "TW", "Taiwanese": "TW",
            "Saudi": "SA", "Turkish": "TR", "Syria": "SY", "Syrian": "SY", "Iraqi": "IQ", "Lebanese": "LB", "Pakistani": "PK", "Afghan": "AF", "Venezuelan": "VE", "Mexican": "MX", "Canadian": "CA", "Brazilian": "BR", "Italian": "IT",
            "Spanish": "ES", "Polish": "PL", "Egyptian": "EG", "Yemeni": "YE", "Houthi": "YE", "Vietnamese": "VN", "Philippine": "PH", "Australian": "AU", "Dutch": "NL", "Swiss": "CH", "Iran": "IR", "Vietnam": "VN", "Czech": "CZ"}
EN_POINTS = {"Gaza": (34.45, 31.5, "가자지구"), "White House": (-77.037, 38.898, "워싱턴"), "Kremlin": (37.617, 55.752, "모스크바"), "Wall Street": (-74.009, 40.706, "뉴욕"), "Pentagon": (-77.056, 38.871, "워싱턴"),
             "Hong Kong": (114.17, 22.32, "홍콩"), "Strait of Hormuz": (56.5, 26.6, "호르무즈 해협"), "Hormuz": (56.5, 26.6, "호르무즈 해협"), "Taiwan Strait": (119.5, 24.5, "대만 해협"), "South China Sea": (114.0, 12.0, "남중국해"),
             "Red Sea": (38.5, 20.0, "홍해"), "Suez": (32.55, 30.0, "수에즈 운하"), "EU": (4.35, 50.85, "브뤼셀"), "NATO": (4.42, 50.88, "브뤼셀"), "Latin America": (-60.0, -15.0, "중남미"), "South America": (-60.0, -15.0, "중남미"), "North America": (-100.0, 45.0, "북미"), "Fed": (-77.046, 38.893, "워싱턴"), "Crimea": (34.1, 45.3, "크림반도"), "West Bank": (35.25, 31.95, "서안지구")}
EN_SKIP = {"Nice", "Reading", "Mobile", "Victoria", "Georgia", "Jordan", "Chad", "Guinea", "Niger", "Mali", "Togo", "Tonga", "Male", "Split", "Bar", "Man", "Phoenix", "Columbus", "Buffalo", "Santiago", "San Jose", "Kingston",
           "Valencia", "Cordoba", "Hamilton", "Birmingham", "Manchester", "Salvador", "Santa Cruz", "Barcelona", "Tripoli", "Turkey", "Lincoln", "Madison", "Jackson", "Austin", "Charlotte", "Florence", "Davao", "Fez", "Bursa", "Xi'an"}


def gazetteer():
    """제목에서 지명을 찾는 사전과 정규식. 한글은 낱말 첫머리에서만, 영문은 대소문자까지 맞을 때만 잡는다."""
    def make():
        land = {r[0]: r for r in read_set("countries")["rows"]}
        ko, en = {}, {}
        for r in land.values():
            ko[r[2]], en[r[3]] = (r[4], r[5], r[2]), (r[4], r[5], r[2])
        for name, iso in KO_ALIAS.items():
            if iso in land: ko[name] = (land[iso][4], land[iso][5], land[iso][2])
        for name, iso in EN_ALIAS.items():
            if iso in land: en[name] = (land[iso][4], land[iso][5], land[iso][2])
        for p in read_set("places")["rows"]:
            if p[6] or p[5] >= 1500000:
                if p[3] and len(p[3]) >= 2 and p[3] not in ko: ko[p[3]] = (p[0], p[1], p[3])
                if p[2] and p[2] not in en and p[2] not in EN_SKIP and re.match(r"^[A-Z][A-Za-z .'-]+$", p[2]): en[p[2]] = (p[0], p[1], p[3] or p[2])
        ko.update(KO_POINTS); en.update(EN_POINTS)
        for name in list(ko):
            if len(name) < 2: del ko[name]
        for name in EN_SKIP: en.pop(name, None)
        pick = lambda names: "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True))
        return {"ko": ko, "en": en, "re_ko": re.compile(r"(?<![가-힣A-Za-z0-9])(" + pick(ko) + r")"), "re_en": re.compile(r"(?<![A-Za-z])(" + pick(en) + r")(?![A-Za-z])")}
    return cached("gazetteer", 86400, make)
