"""뉴스 제목 번역의 숫자 맞춰 보기 (2026-10-27 사용자 "숫자단위는 맞춰봐야할거같은데 영어권뿐만이 아니라 오만나라가 지들나라언어로 숫자단위를 이야기할거아니야").
원문(언어별 큰 수 단위·소수점 습관)과 한국어 번역(조·억·만·천)을 각각 값으로 읽어 견준다:
  ① 원문의 값(10 이상)이 번역에 있어야 한다 (큰 단위가 붙은 값은 3% 안, 그 밖은 같은 값)
  ② 번역에만 있는 큰 값(100 이상)은 원문에 있어야 한다 (원문에 낱말로만 쓴 수를 번역이 지어낸 경우)
  check(src, ko, lang) → (맞음 여부, 사유)"""
import re
import unicodedata

# 큰 수 단위 (소문자, 끝의 마침표 뺌). 언어마다 다른 값은 언어별 표가 먼저
SCALE_ALL = {
    # 천
    "thousand": 1e3, "tausend": 1e3, "tsd": 1e3, "mille": 1e3, "mil": 1e3, "mila": 1e3, "duizend": 1e3, "tusen": 1e3, "tusind": 1e3, "tuhat": 1e3, "tuhatta": 1e3,
    "tys": 1e3, "tysięcy": 1e3, "tysiące": 1e3, "tysiąc": 1e3, "tis": 1e3, "tisíc": 1e3, "tisíce": 1e3, "ezer": 1e3, "mii": 1e3, "bin": 1e3,
    "тыс": 1e3, "тысяч": 1e3, "тысячи": 1e3, "тысяча": 1e3, "тысячам": 1e3, "тысячами": 1e3, "тис": 1e3, "тисяч": 1e3, "тисячі": 1e3, "χιλ": 1e3, "χιλιάδες": 1e3,
    "ribu": 1e3, "nghìn": 1e3, "ngàn": 1e3, "ألف": 1e3, "آلاف": 1e3, "هزار": 1e3, "אלף": 1e3, "אלפים": 1e3, "हज़ार": 1e3, "हजार": 1e3, "พัน": 1e3,
    "mijë": 1e3, "ពាន់": 1e3,  # 알바니아·크메르
    "мянга": 1e3, "мянган": 1e3, "мың": 1e3, "сая": 1e6, "саяар": 1e6, "саяын": 1e6, "тэрбум": 1e9,  # 몽골·카자흐 ('50 сая' = 5천만)
    # 10-28 시험에서 검사기가 못 읽던 것: 하우사·라트비아·아이슬란드
    "dubu": 1e3, "miliyan": 1e6, "biliyan": 1e9, "tūkstoš": 1e3, "tūkst": 1e3, "þúsund": 1e3, "milljón": 1e6, "milljarð": 1e9,
    # 슬로베니아·크로아티아·세르비아·불가리아·마케도니아 (130 milijonov · 5 milijuna · 3 tisoč · 2 хиљаде · 4 милиона)
    "milijon": 1e6, "milijun": 1e6, "milijard": 1e9, "tisoč": 1e3, "tisuć": 1e3, "hiljad": 1e3, "хиљад": 1e3, "хиляд": 1e3, "хил": 1e3, "милион": 1e6, "милијон": 1e6, "милиард": 1e9, "милијард": 1e9,
    # 인도계 lakh(10만)·crore(1,000만) — 영어 약자·여러 문자 (₹3,750 cr · ரூ.13 கோடி)
    "cr": 1e7, "crs": 1e7, "lac": 1e5, "lacs": 1e5, "கோடி": 1e7, "லட்சம்": 1e5, "കോടി": 1e7, "ലക്ഷം": 1e5, "కోటి": 1e7, "కోట్ల": 1e7, "లక్ష": 1e5, "లక్షల": 1e5,
    "কোটি": 1e7, "লাখ": 1e5, "লক্ষ": 1e5, "कोटी": 1e7, "کروڑ": 1e7, "لاکھ": 1e5, "કરોડ": 1e7, "લાખ": 1e5, "ಕೋಟಿ": 1e7, "ಲಕ್ಷ": 1e5, "ਕਰੋੜ": 1e7, "ਲੱਖ": 1e5,
    "همت": 1e12,  # 이란 기사의 'همت' = 1,000 میلیارد (1조 토만)
    # 만 · 10만 (타이·크메르)
    "หมื่น": 1e4, "แสน": 1e5, "ម៉ឺន": 1e4, "សែន": 1e5,
    # 10만 · 1,000만 (인도)
    "लाख": 1e5, "lakh": 1e5, "lakhs": 1e5, "करोड़": 1e7, "करोड": 1e7, "crore": 1e7, "crores": 1e7, "अरब": 1e9, "खरब": 1e11,
    # 백만
    "million": 1e6, "millions": 1e6, "mn": 1e6, "mln": 1e6, "millionen": 1e6, "mio": 1e6, "millón": 1e6, "millones": 1e6, "milhão": 1e6, "milhões": 1e6,
    "milione": 1e6, "milioni": 1e6, "miljoen": 1e6, "miljon": 1e6, "miljoner": 1e6, "miljoona": 1e6, "miljoonaa": 1e6, "milj": 1e6, "milion": 1e6, "milionów": 1e6,
    "miliony": 1e6, "milionů": 1e6, "millió": 1e6, "milioane": 1e6, "milyon": 1e6, "млн": 1e6, "миллион": 1e6, "миллиона": 1e6, "миллионов": 1e6, "мільйон": 1e6,
    "мільйонів": 1e6, "мільйони": 1e6, "εκατ": 1e6, "εκατομμύρια": 1e6, "εκατομμύριο": 1e6, "juta": 1e6, "triệu": 1e6, "مليون": 1e6, "ملايين": 1e6, "میلیون": 1e6,
    "מיליון": 1e6, "मिलियन": 1e6, "ล้าน": 1e6, "milionë": 1e6, "លាន": 1e6,
    # 10억
    "billion": 1e9, "billions": 1e9, "bn": 1e9, "bln": 1e9, "milliarde": 1e9, "milliarden": 1e9, "mrd": 1e9, "milliard": 1e9, "milliards": 1e9, "md": 1e9, "mds": 1e9,
    "millardo": 1e9, "millardos": 1e9, "bilhão": 1e9, "bilhões": 1e9, "miliardo": 1e9, "miliardi": 1e9, "mld": 1e9, "miljard": 1e9, "miljarder": 1e9, "mdr": 1e9,
    "milliarder": 1e9, "mia": 1e9, "miljardi": 1e9, "miljardia": 1e9, "miliard": 1e9, "miliardów": 1e9, "miliardy": 1e9, "miliarda": 1e9, "milliárd": 1e9,
    "miliarde": 1e9, "milyar": 1e9, "mlr": 1e9, "млрд": 1e9, "миллиард": 1e9, "миллиарда": 1e9, "миллиардов": 1e9, "мільярд": 1e9, "мільярдів": 1e9, "мільярди": 1e9,
    "δισ": 1e9, "δις": 1e9, "δισεκατομμύρια": 1e9, "δισεκατομμύριο": 1e9, "miliar": 1e9, "tỷ": 1e9, "tỉ": 1e9, "مليار": 1e9, "مليارات": 1e9, "بليون": 1e9,
    "میلیارد": 1e9, "מיליארד": 1e9, "बिलियन": 1e9, "พันล้าน": 1e9, "หมื่นล้าน": 1e10, "แสนล้าน": 1e11, "miliardë": 1e9, "ប៊ីលាន": 1e9,
    # 1조
    "trillion": 1e12, "trillions": 1e12, "tn": 1e12, "trn": 1e12, "billionen": 1e12, "bio": 1e12, "billón": 1e12, "billones": 1e12, "trilhão": 1e12, "trilhões": 1e12,
    "biljoen": 1e12, "biljon": 1e12, "biljoner": 1e12, "biljoona": 1e12, "bilion": 1e12, "biliony": 1e12, "billió": 1e12, "trilyon": 1e12, "трлн": 1e12, "триллион": 1e12,
    "триллиона": 1e12, "трильйон": 1e12, "τρισ": 1e12, "τρισεκατομμύρια": 1e12, "triliun": 1e12, "تريليون": 1e12, "تریلیون": 1e12, "טריליון": 1e12, "ล้านล้าน": 1e12,
}
# 언어마다 값이 다른 낱말: billion(독·프·스·네·스웨·폴·체·헝·루 등 긴 단위계 = 1조, 영어 = 10억), bilion(폴·체·루 = 1조, 인니 bilion?), mil(스·포 = 천, 체코 mil. = 백만)
SCALE_LANG = {
    "de": {"billion": 1e12, "billionen": 1e12, "mio": 1e6, "mrd": 1e9},
    "fr": {"billion": 1e12, "billions": 1e12, "md": 1e9, "mds": 1e9, "mdh": 1e6, "mmdh": 1e9, "miler": 1e3},  # 모로코 MDH = 백만 디르함
    "nl": {"biljoen": 1e12}, "sv": {"biljon": 1e12, "md": 1e9, "mn": 1e6}, "da": {"billion": 1e12, "mio": 1e6, "mia": 1e9},
    "pl": {"bilion": 1e12, "bln": 1e12}, "cs": {"bilion": 1e12, "mil": 1e6, "mld": 1e9}, "sk": {"bilión": 1e12, "mil": 1e6}, "hu": {"billió": 1e12},
    "ro": {"bilion": 1e12, "mil": 1e6, "mld": 1e9},  # 루마니아어 '144 mil. lei' = 1억 4,400만 (천은 mii)
    "es": {"billón": 1e12, "mil": 1e3, "mdp": 1e6, "mdd": 1e6, "mmdp": 1e9, "mmdd": 1e9},
    "pt": {"bilião": 1e12, "mil": 1e3, "bi": 1e9, "mi": 1e6, "tri": 1e12},  # 브라질 'US$ 63 bi' = 630억 달러
    "it": {"bilione": 1e12},
    "id": {"m": 1e9, "t": 1e12, "jt": 1e6, "rb": 1e3}, "ms": {"bilion": 1e9},  # 'Rp 720 T' = 720조 루피아
    "ca": {"miler": 1e3, "milers": 1e3},
    "tr": {"bini": 1e3, "binin": 1e3, "bine": 1e3, "binde": 1e3, "binden": 1e3, "binlik": 1e3},  # '10 bini aşıyor' (bin 은 3글자라 어미 붙은 꼴을 따로)
    "en": {"mil": 1e6, "mln": 1e6},  # 영어 기사의 '$1mil' 은 백만 (스페인·포르투갈어 mil 은 천)
}
PHRASES = [("mil millones", 1e9), ("mil milhões", 1e9), ("nghìn tỷ", 1e12), ("ngàn tỷ", 1e12), ("هزار میلیارد", 1e12),
           ("lakh crore", 1e12), ("lakh cr", 1e12), ("लाख करोड़", 1e12), ("लाख करोड", 1e12)]  # 두 낱말로 된 단위 (1 lakh crore = 1조)
COMMA_DECIMAL = {"de", "fr", "es", "it", "pt", "nl", "sv", "da", "no", "nb", "fi", "pl", "cs", "sk", "hu", "ro", "tr", "ru", "uk", "el", "id", "vi", "bg", "sr", "hr", "sl",
                 "lt", "lv", "et", "be", "kk", "az", "uz", "ky", "mn", "ka", "hy", "is", "ca", "gl", "eu", "sq", "mk", "bs"}
CJK_BIG = {"兆": 1e12, "亿": 1e8, "億": 1e8, "万": 1e4, "萬": 1e4}
CJK_SMALL = {"千": 1e3, "百": 1e2, "十": 10}
KO_BIG = {"조": 1e12, "억": 1e8, "만": 1e4}
KO_SMALL = {"천": 1e3, "백": 1e2, "십": 10}
LAW_BEFORE = re.compile(r"(?:법|헌장|조약|규약|협약|협정|나토|NATO)\s*$")  # 'N조' 앞에 이런 말이 오면 조항 번호
LINKS = re.compile(r"(?:https?://|www\.)\S+|\b[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}/\S*|@[\w.\-]+|#\w+", re.I)  # 링크·@아이디·#태그 안의 숫자는 보지 않는다 (소셜 글)
NUM = r"\d+(?:[.,]\d+|[   ]\d{3}(?!\d))*"  # 빈칸 구분은 뒤가 정확히 세 자리일 때만 ('1 234' 는 하나, 'Q1 2026'·'2027 4-star' 는 따로)
IMPERIAL = {"feet", "foot", "ft", "mile", "miles", "mph", "pound", "pounds", "lb", "lbs", "ounce", "ounces", "oz", "gallon", "gallons", "inch", "inches", "yard", "yards",
            "fahrenheit", "°f"}  # 번역이 미터법으로 바꿔 쓰는 단위 — 이 수는 견주지 않는다 ('mi'는 포르투갈어 백만이라 뺐다)
HUNDRED = {"hundred", "hundreds", "сто", "сотня", "сотню", "сотни", "сотні", "сотень", "сотнями", "hundrað", "hundruð", "hundert", "cien", "cento", "cent", "sto", "setki"}  # 낱말로 쓴 100
UNIT_EXTRA = {"mbpd": 1e6, "mmbpd": 1e6, "kbpd": 1e3, "bcm": 1e9, "tcf": 1e12, "bcf": 1e9}  # 업계 약어 (백만 배럴/일 등)
SYM = "$€£¥₩₹₽₺₱₦₴₫₪฿₵₸₼₾₡₲"
WORD = r"[^\s\d.,;:!?()\[\]{}\"'«»“”‘’/\|+=<>%" + SYM + r"\-–—]+"  # 빈칸·숫자·문장부호가 아닌 글자 덩어리 (모음 부호 포함)
LATIN_SCALE = {"thousand": 1e3, "million": 1e6, "mn": 1e6, "billion": 1e9, "bn": 1e9, "trillion": 1e12, "tn": 1e12}  # 중·일 기사에 섞인 영어 단위
CONJ = {"و", "and", "y", "e", "и", "ve", "und", "et", "és", "i", "và", "a"}  # '271 هزار و 500' · '2 milyon 500 bin' 처럼 이어 쓴 수
RANGE = r"\s*(?:[-–~]|to|and|or|y|e|o|ou|und|oder|et|bis|à|a|al|hasta|até|до|и|или)\s*[" + re.escape(SYM) + r"]?\s*"  # '$4-6B' · '4 to 6 billion'


def digits(s):
    """아랍·페르시아·데바나가리·타이·크메르 숫자 글자를 0-9 로. 크메르·타이 글의 보이지 않는 낱말 구분(U+200B)은 빈칸으로"""
    s = unicodedata.normalize("NFC", s.replace("​", " "))  # 'milhões' 가 o + 물결 부호로 따로 온 글도 표의 낱말과 같게
    return "".join(str(unicodedata.decimal(c)) if c.isdigit() and not c.isascii() and unicodedata.decimal(c, None) is not None else c for c in s)


INDIAN = {"lakh crore": 1e12, "lakh cr": 1e12, "l cr": 1e12, "लाख करोड़": 1e12, "लाख करोड": 1e12, "crores": 1e7, "crore": 1e7, "cr": 1e7, "lakhs": 1e5, "lakh": 1e5, "lacs": 1e5, "lac": 1e5,
          "करोड़": 1e7, "करोड": 1e7, "कोटी": 1e7, "लाख": 1e5, "கோடி": 1e7, "லட்சம்": 1e5, "കോടി": 1e7, "ലക്ഷം": 1e5, "కోట్ల": 1e7, "కోటి": 1e7, "లక్షల": 1e5, "లక్ష": 1e5,
          "কোটি": 1e7, "লাখ": 1e5, "লক্ষ": 1e5, "કરોડ": 1e7, "લાખ": 1e5, "ಕೋಟಿ": 1e7, "ಲಕ್ಷ": 1e5, "ਕਰੋੜ": 1e7, "ਲੱਖ": 1e5, "کروڑ": 1e7, "لاکھ": 1e5}
INDIAN_RE = re.compile(r"(?<!\d)(?<!\d[.,])(\d[\d,]*(?:\.\d+)?)\s?-?\s?(" + "|".join(sorted(map(re.escape, INDIAN), key=len, reverse=True)) + r")(?![A-Za-z])", re.I)


def intl_units(text):
    """모델에 보내기 전에 인도식 단위를 국제 단위로 (10-28: Haiku·Sonnet·제미나이 모두 crore 를 10배로 틀리는 일이 잦아 — 지시문으로도 16개 중 Haiku 7개만 맞음).
    'Rs 1,793 crore' → 'Rs 17.93 billion' · '₹86-crore' → '₹860 million' · '99 lakh' → '9.9 million' · '₹1L cr' → '₹1 trillion' · '4000 करोड़' → '40 billion'.
    원래 제목은 그대로 캐시 열쇠·숫자 검사에 쓴다 (검사기는 crore 를 읽는다)"""
    def rep(m):
        try: v = float(digits(m.group(1)).replace(",", "")) * INDIAN[m.group(2).lower()]
        except (ValueError, KeyError): return m.group(0)
        for unit, size in (("trillion", 1e12), ("billion", 1e9), ("million", 1e6), ("thousand", 1e3)):
            if v >= size: return f"{v / size:.3f}".rstrip("0").rstrip(".") + " " + unit
        return f"{v:g}"
    t = digits(text) if any(c.isdigit() and not c.isascii() for c in text) else text
    return INDIAN_RE.sub(rep, t)


def alts(text, comma_decimal):
    """그 수로 읽을 수 있는 값들: 언어 습관대로 읽은 값 + (구분자 하나 뒤 세 자리처럼 애매하면) 반대 습관으로 읽은 값.
    예: 스페인어권에서도 '98.729 %'(소수점)·'23,000'(천 단위)처럼 영어식으로 쓰는 매체가 있다 (10-27 실제 뉴스)"""
    out = [num(text, comma_decimal)]
    t = text.replace(" ", "").replace(" ", "").replace(" ", "")
    seps = [c for c in t if c in ".,"]
    if len(seps) == 1 and len(t.split(seps[0])[1]) == 3:
        other = num(text, not comma_decimal)
        if other not in out: out.append(other)
    return out


def num(text, comma_decimal):
    """'1.234,5' · '1,234.5' · '1 234' · '39' → 값. 구분자 뒤가 정확히 세 자리면 그 언어의 천 단위 습관을 따르고, 아니면 소수점으로 본다"""
    t = re.sub(r"(?<=\d)[   ](?=\d{3}\b)", "", text)
    seps = [c for c in t if c in ".,"]
    if not seps: return float(t)
    if "," in seps and "." in seps:
        dec = t.rfind(",") > t.rfind(".") and "," or "."
        return float(t.replace("." if dec == "," else ",", "").replace(",", "."))
    sep = seps[0]
    parts = t.split(sep)
    if len(parts) > 2: return float(t.replace(sep, ""))  # 여러 번 나오면 천 단위
    if len(parts[1]) == 3 and ((sep == "," and not comma_decimal) or (sep == "." and comma_decimal)): return float(t.replace(sep, ""))
    return float(t.replace(",", "."))


def src_values(src, lang):
    """원문의 수 → [(읽을 수 있는 값들, 큰 단위가 붙었나, 원래 글자)]"""
    s = digits(src)
    lang = (lang or "en").split("-")[0].lower()
    cd = lang in COMMA_DECIMAL
    table = {**SCALE_ALL, **SCALE_LANG.get(lang, {}), **UNIT_EXTRA}
    if lang in ("zh", "ja"):  # 3兆2000億円 · 1.2万亿 · 23万人 · 3.7億円 · 2万5000人 · $35 billion
        items, out = [], []
        for m in re.finditer(r"(\d+(?:[.,]\d+)?)\s*([千百十]?)([兆亿億万萬]*)(?:\s*((?i:thousand|million|billion|trillion|bn|mn|tn))\b)?", s):
            v = num(m.group(1), False) * CJK_SMALL.get(m.group(2), 1)
            for c in m.group(3): v *= CJK_BIG[c]
            if m.group(4): v *= LATIN_SCALE[m.group(4).lower()]
            if not (m.group(2) or m.group(3) or m.group(4)) and re.fullmatch(r"\d{2}", m.group(1)) and s[m.end():m.end() + 1] == "年":
                out.append(([v, 2000 + v, 1900 + v], False, ""))  # '19年以降' = 2019년 이후
                continue
            items.append((v, bool(m.group(2) or m.group(3) or m.group(4)), m.start(), m.end()))
        return out + [([v], sc, "") for v, sc in merge(items, plain_tail=0)]
    low = s.lower()
    if lang == "ha":  # 하우사어는 단위가 숫자 앞: 'Naira dubu 100' = 10만 나이라 · 'miliyan 5' = 500만
        low = re.sub(r"\b(dubu|miliyan|biliyan)\s+(\d+(?:[.,]\d+)?)\b", lambda mm: mm.group(2) + " " + mm.group(1), low)
    if lang in ("es", "pt"):  # '6 mil 400 mdp' = 6,400 (백만 페소) · mdp = millones de pesos · mdd = millones de dólares (멕시코)
        low = re.sub(r"\b(\d{1,3})\s+mil\s+(\d{1,3})\b(?!\s*mil\b)", lambda mm: str(int(mm.group(1)) * 1000 + int(mm.group(2))), low)
    if lang == "ro":  # '40 de miliarde de lei' — 수와 단위 사이의 de
        low = re.sub(r"(\d)\s+de\s+(?=(?:mii|mil|milioane|miliarde|milion|miliard|bilioane)\b)", r"\1 ", low)
    if lang == "fa":  # 이란력 날짜의 날(۲۵ آبان)은 번역이 양력으로 바꿔 쓴다(11월 16일) → 보지 않는다
        low = re.sub(r"\b\d{1,2}(?=\s*(?:فروردین|اردیبهشت|خرداد|تیر|مرداد|شهریور|مهر|آبان|آذر|دی|بهمن|اسفند)\b)", " ", low)
    low = re.sub(r"(\d)\s?l\s?(?=cr\b|crore)", r"\1 lakh ", low)  # '₹1L cr' = 1 lakh crore (1조)
    ents = []  # [값들, 큰 단위가 붙었나, 원래 글자, 수 시작, 수 끝, 단위 값, 단위 낱말]
    for m in re.finditer(r"([" + re.escape(SYM) + r"]?)\s*(" + NUM + r")(?:\s*-?\s*(" + WORD + r"\.?(?:\s" + WORD + r")?))?", low):
        raw = m.group(2).strip()
        if re.match(r"\d{1,2}:\d{2}", low[m.start(2):m.start(2) + 5]) or (m.start(2) > 0 and low[m.start(2) - 1] == ":"): continue  # 시각 19:00
        if re.match(r"\d{1,2}h(\d{2})?\b", low[m.start(2):m.start(2) + 6]): continue  # 시각 21h · 21h30 (번역은 '오후 9시'로 쓸 수 있다)
        try: vals = alts(raw, cd)
        except ValueError: continue
        word = (m.group(3) or "").strip()
        w1 = word.split()[0].rstrip(".") if word else ""
        attached = word and low[m.end(2):m.start(3)] in ("", "-")  # 127m · 100-M · 17-billion
        before = low[max(0, m.start(2) - 2):m.start(2)]
        if len(raw) == 2 and raw.isdigit() and ((attached and w1 == "s") or before.endswith(("'", "’", "‘")) or before in ("fy", "cy")):
            v = int(raw)  # 70s → 1970년대 · ‘25 → 2025년 · FY27 → 2026~27 회계연도 · CY26 → 2026년
            ents.append([[v, 1900 + v, 2000 + v, 1999 + v], False, raw, m.start(2), m.end(2), 1, w1])
            continue
        scale, scaled = 1, False
        for phrase, val in PHRASES:
            if word.startswith(phrase): scale, scaled = val, True; break
        if not scaled and word:
            if w1 in table: scale, scaled = table[w1], True
            elif m.group(1) and w1 in ("k", "m", "b", "t"): scale, scaled = {"k": 1e3, "m": 1e6, "b": 1e9, "t": 1e12}[w1], True  # $22B · £5m (통화 기호가 있을 때만)
            else:  # 어미가 붙은 단위 (milionu · bilionovou) — 남는 꼬리가 4글자 이하일 때만 (milletvekili 는 국회의원). 인도계 문자는 모음 부호가 글자로 세어져 6까지 (हजारांपार)
                tail_max = 4 if w1.isascii() or re.match(r"[\u0000-ɏͰ-ӿ]", w1) else 6
                stem = next((k for k in sorted(table, key=len, reverse=True) if len(k) >= 4 and w1.startswith(k) and len(w1) - len(k) <= tail_max), None)
                if stem: scale, scaled = table[stem], True
        if not scaled and not m.group(1) and attached and w1 in ("k", "m", "b", "t"):
            # 통화 기호 없이 숫자에 붙은 k·m·b·t (127m barrels · 120k seats · 95m youths · P100-M) — 100m(미터)일 수도 있어 두 값을 다 후보로
            mult = {"k": 1e3, "m": 1e6, "b": 1e9, "t": 1e12}[w1]
            ents.append([vals + [v * mult for v in vals], True, raw, m.start(2), m.end(2), mult, w1])
            continue
        if not scaled and m.group(1):  # $22B 처럼 붙여 쓴 것
            tail = low[m.end(2):m.end(2) + 3]
            mm = re.match(r"(bn|mn|tn|k|m|b|t)\b", tail)
            if mm: scale, scaled = {"k": 1e3, "m": 1e6, "b": 1e9, "t": 1e12, "bn": 1e9, "mn": 1e6, "tn": 1e12}[mm.group(1)], True
        ents.append([[v * scale for v in vals], scaled, raw, m.start(2), m.end(2), scale if scaled else 1, w1])
    for a, b in zip(ents, ents[1:]):
        gap = low[a[4]:b[3]]
        if not a[1] and b[1] and re.fullmatch(RANGE, gap):  # 범위 '$4-6B' · '4 to 6 billion': 앞 수에도 뒤 단위를 붙여 본다
            a[0] = a[0] + [v * b[5] for v in a[0]]
        elif a[1] and a[5] >= 1e3 and a[0] and b[0]:  # 이어 쓴 수 '271 هزار و 500' = 271,500 · '2 میلیون و 500 هزار' = 250만 · '271 bin 500'
            toks = gap.replace(".", " ").split()
            small = b[0][0] < a[5] and (b[1] or b[0][0] < 1000)
            if small and toks and toks[0] == a[6] and (len(toks) == 1 or (len(toks) == 2 and toks[1] in CONJ)):
                a[0] = [x + y for x in a[0] for y in b[0]] + a[0]
                b[0] = []
    return [(e[0], e[1], e[2]) for e in ents if e[0]]


def bare_scales(src, lang):
    """원문에 숫자 없이 나온 큰 단위 낱말들의 값 (예: drie miljoen → 1e6)"""
    lang = (lang or "en").split("-")[0].lower()
    table = {**SCALE_ALL, **SCALE_LANG.get(lang, {})}
    found = set()
    if lang in ("zh", "ja"):
        for c in digits(src):
            if c in CJK_BIG: found.add(CJK_BIG[c])
        return found
    words = []
    for w in re.findall(WORD, digits(src).lower()):
        w = w.rstrip(".")
        words.append(w)
        if lang in ("ar", "fa", "ur", "he") and len(w) > 4:  # 앞에 붙은 전치사·관사 (بمليون · والمليار · ومليار · במיליון)
            for pre in ("وبال", "بال", "وال", "ال", "وب", "ب", "ل", "و", "ف", "ك", "ב", "ו", "ה", "ל"):
                if w.startswith(pre) and len(w) - len(pre) >= 4: words.append(w[len(pre):])
    for w in words:
        if w in HUNDRED or w.startswith("сотн"): found.add(100); continue  # 'понад сто років' → 100년 넘은 · 'сотню дронів' → 100기
        if w in table and table[w] >= 1e3: found.add(table[w])
        else:
            stem = next((k for k in sorted(table, key=len, reverse=True) if (len(k) >= 4 and w.startswith(k)) or (len(k) >= 6 and k in w)), None)  # egymillió · Milliardenhilfe
            if stem and table[stem] >= 1e3: found.add(table[stem])
    return found


def merge(items, plain_tail=None):
    """이어 쓴 큰 단위(2조 5천억 · 3兆2000億)를 하나로. plain_tail: 큰 단위 뒤에 단위 없이 이어 쓴 수도 더한다 — 값은 사이에 허용하는 글자 수
    (한국어 '9만 4,600' · '88만 4751' 은 1, 중·일 '2万5000' 은 0: '3億 2025年' 을 더하지 않게)"""
    out, prev = [], None
    for v, scaled, a, b in items:
        if prev and prev[1] and 0 <= a - prev[3] <= 1 and v < prev[4] and (scaled or (plain_tail is not None and v < prev[5] and a - prev[3] <= plain_tail)):
            prev = (prev[0] + v, True, prev[2], b, v, prev[5])
            out[-1] = prev; continue
        prev = (v, scaled, a, b, v, _unit_of(v) if scaled else 0)
        out.append(prev)
    return [(p[0], p[1]) for p in out]


def _unit_of(v):
    """큰 단위 값의 단위 (9만 → 1e4 · 2조 → 1e12 · 5천억 → 1e8): 뒤에 이어 쓴 단위 없는 수는 이보다 작아야 더한다"""
    for u in (1e12, 1e8, 1e4, 1e3):
        if v >= u: return u
    return 0


def ko_values(ko):
    """한국어 번역의 수 → [(값, 큰 단위가 붙었나)] — 2조5천억 · 1조2,000억 · 6억4천만 · 390억 · 6만 · 9만 4,600 · 115.81 · 0.78%.
    단위는 숫자에 붙여 쓴 것만 ('Q4 조정'의 '조'를 1조로 읽지 않게)"""
    items = []
    COUNTER = r"(?=$|[\s,.)·…~\-]|원|엔|달러|유로|위안|파운드|루블|루피|페소|바트|리라|명|개|건|톤|배|대|채|마리|가구|주|회)"
    kd = digits(ko)
    kd = re.sub(r"(?<!\d)(\d{4})[./-](\d{1,2})[./-](\d{1,2})(?!\d)", r"\1 \2 \3", kd)  # 날짜 2026.10.27 은 세 수로
    # '9천700만' · '2천800만' · '3천500억' = (9천+700)만 — 천 뒤에 이어 쓴 수가 같은 만·억·조 단위에 들어간다 (10-28: 9천과 700만으로 따로 읽어 바른 번역을 잡았다)
    kd = re.sub(r"(\d+)천\s?(\d{1,3})(?=\s?[만억조])", lambda mm: str(int(mm.group(1)) * 1000 + int(mm.group(2))), kd)
    for m in re.finditer(r"(\d+(?:[.,]\d+)*)(?:\s([조억만])" + COUNTER + r"|([천백십]?)([조억만]?))", kd):
        try: v = num(m.group(1), False)
        except ValueError: continue
        small, big = m.group(3) or "", m.group(2) or m.group(4) or ""
        if big == "조" and not small and (kd[max(0, m.start() - 1):m.start()] == "제" or LAW_BEFORE.search(kd[max(0, m.start() - 8):m.start()])
                                         or re.match(r"\s?\d+항", kd[m.end():m.end() + 5])):
            big = ""  # 조항: 제2조 · 수정헌법 5조 · 나토 헌장 5조 · 3조 2항 (1조 원이 아니다)
        elif m.start() > 0 and kd[m.start() - 1] == "제": small = big = ""  # 제3차 같은 차례 말
        items.append((v * KO_SMALL.get(small, 1) * KO_BIG.get(big, 1), bool(small or big), m.start(), m.end()))
    return merge(items, plain_tail=1)


def close(a, b, scaled):
    if a == b: return True
    return scaled and a > 0 and abs(a - b) / max(a, b) <= 0.03


WON_AMOUNT = re.compile(r"\d(?:[\d,.]|\s?[조억만천])*\s?원(?![가-힣])")  # 번역의 '16조 원' · '13억 원'
WON_SRC = re.compile(r"₩|krw|\bwon\b|원|ウォン|韓元|韩元|вон", re.I)  # 원문이 원화를 말하는가 (영어 'won'(이겼다)도 걸리지만 그러면 검사를 건너뛸 뿐)
OTHER_CUR = re.compile(r"[$€£¥₹₽₺₱₦₪₫฿]|円|元|\brs\.?\s?\d|rupee|\byen\b|dollar|euro|pound|peso|рубл|руб\.|dirham|درهم|ريال|ریال|تومان|रुपये|रुपए|ரூ|lira|\blei\b|zł|forint|koruna|\breais?\b|baht|บาท|naira|shekel|frank|franc", re.I)


def check(src, ko, lang):
    src, ko = LINKS.sub(" ", src), LINKS.sub(" ", ko)
    if WON_AMOUNT.search(ko) and not WON_SRC.search(src) and OTHER_CUR.search(src):  # 10-28: 16兆円 → '16조 원', ரூ.13 கோடி → '13억 원' (통화를 원으로 바꿈)
        return False, "통화가 원으로 바뀜"
    s, k = src_values(src, lang), ko_values(ko)
    kv = [v for v, _ in k]
    ints = {round(v) for v in kv if v == int(v)} | {int(g) for g in re.findall(r"\d+", digits(ko))}  # '2026.10.27' 처럼 이어 쓴 날짜의 조각도
    ko_years = any(1900 <= x <= 2100 and x == int(x) for x in kv)
    pm = "오후" in ko or "밤 " in ko or "저녁" in ko
    imp = set()  # 10 feet → 3m · 35 miles → 56km: 번역이 미터법으로 바꿔 쓸 수 있는 수 (원문 쪽에서만 봐준다 — 번역에 그대로 남겨도 맞다)
    for m in re.finditer(r"(" + NUM + r")\s*-?\s*(" + "|".join(sorted(map(re.escape, IMPERIAL), key=len, reverse=True)) + r")\b", digits(src).lower()):
        try: imp.update(alts(m.group(1).strip(), (lang or "en").split("-")[0].lower() in COMMA_DECIMAL))
        except ValueError: pass
    persian_year = lang in ("fa", "ps", "ku", "ckb") and re.search(r"(?<!\d)1[34]\d\d(?!\d)", digits(src))
    for vals, scaled, raw in s:
        if max(vals) < 10 and not scaled: continue
        if any(close(v, x, scaled or xs) for v in vals for x, xs in k): continue
        if not scaled and any(v in imp for v in vals): continue
        if not scaled and re.fullmatch(r"(19|20)\d\d", raw or "") and not ko_years: continue  # 연도를 뺀 번역('26 October 2026' → '10월 26일')은 괜찮다 — 다른 연도로 바꾼 것만 잡는다
        if not scaled and lang in ("fa", "ps", "ku", "ckb") and re.fullmatch(r"1[34]\d\d", raw or "") \
                and not any(1300 <= x <= 1500 and x == int(x) for x in kv): continue  # 이란력 연도(۴ آبان ۱۴۰۵ → 빼거나 양력 2026년으로 바꿔 쓴 번역) — 다른 이란력 연도로 바꾼 것은 잡는다
        if not scaled and pm and len(vals) == 1 and vals[0] == int(vals[0]) and 13 <= vals[0] <= 24 and int(vals[0]) - 12 in ints: continue  # 'alle 20' · 'do 20 sati' → 오후 8시
        groups = [int(g) for g in re.split(r"[.,\u00a0\u202f ]", raw) if g.isdigit()] if raw and not scaled else []
        if len(groups) > 1 and all(g in ints or g < 10 for g in groups): continue  # 날짜·판 번호 (27.10 → 10월 27일 · 26.10.2026)
        return False, f"원문 {vals[0]:g} 이 번역에 없음 (번역 수: {', '.join(f'{x:g}' for x in kv[:6]) or '없음'})"
    sv, bare = [v for vals, _, _ in s for v in vals], bare_scales(src, lang)
    src_groups = {int(g) for _, sc, raw in s if raw and not sc for g in re.split(r"[.,   ]", raw) if g.isdigit()}  # 26.10.2026 의 2026 같은 조각
    for x, xs in k:
        if x < 100: continue
        if any(close(x, v, True) for v in sv): continue
        if x == int(x) and int(x) in src_groups: continue
        if persian_year and x == int(x) and 1900 <= x <= 2100: continue  # 이란력 날짜를 양력 연도로 바꿔 쓴 번역 (۱۴۰۵ → 2026년)
        if any(x % (b / 4 if b >= 1e3 else b) == 0 and x / b < 1000 for b in bare): continue  # 원문이 '세 백만'·'pół miliona'(50만)·'полтриллиона'처럼 낱말로 쓴 수
        return False, f"번역의 {x:g} 이 원문에 없음"
    return True, ""
