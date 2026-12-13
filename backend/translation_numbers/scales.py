"""언어별 큰 수 사전."""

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

HUNDRED = {"hundred", "hundreds", "сто", "сотня", "сотню", "сотни", "сотні", "сотень", "сотнями", "hundrað", "hundruð", "hundert", "cien", "cento", "cent", "sto", "setki"}  # 낱말로 쓴 100
UNIT_EXTRA = {"mbpd": 1e6, "mmbpd": 1e6, "kbpd": 1e3, "bcm": 1e9, "tcf": 1e12, "bcf": 1e9}  # 업계 약어 (백만 배럴/일 등)
