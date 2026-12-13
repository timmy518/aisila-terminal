"""뉴스 제목 번역의 숫자 맞춰 보기 (2026-10-27 사용자 "숫자단위는 맞춰봐야할거같은데 영어권뿐만이 아니라 오만나라가 지들나라언어로 숫자단위를 이야기할거아니야").
원문(언어별 큰 수 단위·소수점 습관)과 한국어 번역(조·억·만·천)을 각각 값으로 읽어 견준다:
  ① 원문의 값(10 이상)이 번역에 있어야 한다 (큰 단위가 붙은 값은 3% 안, 그 밖은 같은 값)
  ② 번역에만 있는 큰 값(100 이상)은 원문에 있어야 한다 (원문에 낱말로만 쓴 수를 번역이 지어낸 경우)
  check(src, ko, lang) → (맞음 여부, 사유)"""
import re
from translation_numbers.digits import digits
from translation_numbers.indian import intl_units
from translation_numbers.decimal import alts, num
from translation_numbers.combine import merge
from translation_numbers.korean import ko_values
from translation_numbers.scales import COMMA_DECIMAL, HUNDRED, PHRASES, SCALE_ALL, SCALE_LANG, UNIT_EXTRA

CJK_BIG = {"兆": 1e12, "亿": 1e8, "億": 1e8, "万": 1e4, "萬": 1e4}
CJK_SMALL = {"千": 1e3, "百": 1e2, "十": 10}
LINKS = re.compile(r"(?:https?://|www\.)\S+|\b[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}/\S*|@[\w.\-]+|#\w+", re.I)  # 링크·@아이디·#태그 안의 숫자는 보지 않는다 (소셜 글)
NUM = r"\d+(?:[.,]\d+|[   ]\d{3}(?!\d))*"  # 빈칸 구분은 뒤가 정확히 세 자리일 때만 ('1 234' 는 하나, 'Q1 2026'·'2027 4-star' 는 따로)
IMPERIAL = {"feet", "foot", "ft", "mile", "miles", "mph", "pound", "pounds", "lb", "lbs", "ounce", "ounces", "oz", "gallon", "gallons", "inch", "inches", "yard", "yards",
            "fahrenheit", "°f"}  # 번역이 미터법으로 바꿔 쓰는 단위 — 이 수는 견주지 않는다 ('mi'는 포르투갈어 백만이라 뺐다)
SYM = "$€£¥₩₹₽₺₱₦₴₫₪฿₵₸₼₾₡₲"
WORD = r"[^\s\d.,;:!?()\[\]{}\"'«»“”‘’/\|+=<>%" + SYM + r"\-–—]+"  # 빈칸·숫자·문장부호가 아닌 글자 덩어리 (모음 부호 포함)
LATIN_SCALE = {"thousand": 1e3, "million": 1e6, "mn": 1e6, "billion": 1e9, "bn": 1e9, "trillion": 1e12, "tn": 1e12}  # 중·일 기사에 섞인 영어 단위
CONJ = {"و", "and", "y", "e", "и", "ve", "und", "et", "és", "i", "và", "a"}  # '271 هزار و 500' · '2 milyon 500 bin' 처럼 이어 쓴 수
RANGE = r"\s*(?:[-–~]|to|and|or|y|e|o|ou|und|oder|et|bis|à|a|al|hasta|até|до|и|или)\s*[" + re.escape(SYM) + r"]?\s*"  # '$4-6B' · '4 to 6 billion'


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
