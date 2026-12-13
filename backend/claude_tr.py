"""뉴스 제목 번역 — Claude 엔진.
market.py 의 번역 엔진 줄(TR_ENGINES) 맨 앞에서 불린다. Claude API 키는 암호화 볼트에서 읽는다.

전용 방식 — "haiku_only": 모든 언어를 Haiku로 번역한다. 검사·호출 실패 시 원문을 유지한다.

기본 방식 — "haiku" (기본 · claude_mode 가 비었거나 "haiku" 면 이것, 2026-12-03 사용자 결정: 제미나이 잔액이 바닥나 Haiku 밖 언어가 거의 번역되지 않아서):
  - Haiku 5.5 가 HAIKU_LANGS(또는 claude_haiku_langs) 언어 + 언어를 모르는 제목. 언어는 아는데 허용 목록 밖(어려운 문자 32개·hr·sl·sq·no·fi·ms·lt·lv·is·새 언어 전부)은 Sonnet 5.5.
  - Haiku 번역이 검사(엄격 글자·숫자)에 걸린 제목, 묶음 통째 버림(느슨한 검사 + 숫자, 3개 이상이고 25% 이상)·Haiku 답을 못 쓸 때(거절·깨짐·개수 다름)의 묶음 전부 → Sonnet.
  - Sonnet 결과는 mixed 와 같다: 느슨한 글자 검사 통과면 씀, 숫자가 안 맞으면 생각 켜고 한 번 더(맞으면 바꿈), 글자 실패·거절·오류면 None → market.py 가 제미나이 → Apps Script.
  - Haiku 호출 자체가 예외면 Haiku 몫은 Sonnet 으로 돌리지 않고 엔진 실패로 올린다(같은 호출에서 Sonnet 몫이 번역됐으면 그건 돌려준다). Sonnet 호출 앞에서 이달 상한을 한 번 더 본다.
  - translate(fails=집합): Claude 가 답은 했는데 검사·거절로 못 쓴 제목의 자리를 넣는다 → market.py 가 그 제목은 48시간 Claude 를 건너뛴다(같은 제목에 돈을 되풀이해 쓰지 않게).

옛 방식 — "haiku_gemini" (2026-10-28 ~ 12-03 기본, 사용자 "소넷을 안쓰고 하이쿠단독에 어려운언어만 제미나이로" · "그렇게 바꿔서 진행하고 상시번역으로 하도록해" — 되돌리려면 settings.json claude_mode "haiku_gemini"):
  - Sonnet 은 쓰지 않는다 (10-27 하루 $19 중 Sonnet 이 93%). Haiku 5.5 가 HAIKU_LANGS(시험에서 Haiku 가 괜찮았던 25개 언어) + 언어를 모르는 제목(리서치 종목 뉴스 등 영어).
  - 그 밖의 언어(어려운 문자 언어 SONNET_LANGS + 시험에서 Haiku 가 약했던 hr·sq·lt·is·lv·no·sl·fi·ms 등 + 새 언어)는 route() 가 처음부터 제미나이로 보낸다
    (10-28 시험: 어려운 문자 148개 뜻 틀림 — 제미나이 22% · Haiku 66%(다른 제목 번역 52개) · Sonnet 3%).
  - Haiku 번역이 검사(글자·숫자)에 걸리면 그 제목은 비워 돌려주고 market.py 가 제미나이 → Apps Script 로. 묶음의 25%(3개 이상)가 걸리면 순서 밀림으로 보고 묶음 통째로.
  - settings.json claude_mode 를 "mixed" 로 바꾸면 아래 ② 방식으로 돌아간다(재시작 없이).

예전 ② 방식 ("mixed", 2026-10-27 사용자 "일단 당장은 2번방식을 차용해서 하도록해 · 임시방편"): (시험 근거: 바탕화면 클로드 프로젝트\\번역시험\\언어별_시험_결과.md — 410개, Opus 블라인드 채점: 뜻 틀림 Sonnet 5% · Haiku(보강) 15% · 제미나이 약 15~18%):
  - Sonnet 5.5 (claude-sonnet-5-5, 생각 끔 = between_tools, 서버 지시문 그대로): 시장 탭 기사 · Haiku 허용 목록(HAIKU_LANGS) 밖의 언어(어려운 문자 언어·시험에서 약했던 소량 언어·새 언어) · 뉴스 목록에 없는 제목(리서치 탭 종목 뉴스)
  - Haiku 5.5 (claude-haiku-5-5, 생각 끔, 지시문 보강: 이름·글자 규칙 + 큰 수 단위 환산 + 덧붙이지 않기 + 보통 낱말과 이름 구별): HAIKU_LANGS 의 일반 기사
    한 묶음에서 Haiku 번역이 25% 넘게(3개 이상) 검사에 걸리면 순서 밀림으로 보고 그 묶음을 통째로 Sonnet 으로
  - Haiku 번역이 검사에 걸리면(한글 없음·원문 그대로·외국 글자·로마자 낱말이 남음·한글과 로마자가 한 낱말에 섞임·숫자가 원문과 안 맞음) 그 제목만 Sonnet 으로 다시.
    Sonnet 번역의 숫자가 안 맞으면 Sonnet 이 생각을 켜고(effort medium) 한 번 더 — 그래도 안 맞으면 첫 Sonnet 번역을 쓴다(제미나이로 넘기지 않는다).
    Sonnet 번역이 글자 검사에 걸리거나 거절(refusal)이면 비워 돌려주고 market.py 가 그 제목만 다음 엔진(제미나이 → Apps Script)으로. Claude 가 통째로 멈추면 제미나이가 맡는다.
  - 숫자 맞춰 보기는 numcheck.py (10-27 사용자 "숫자단위는 맞춰봐야할거같은데 영어권뿐만이 아니라 오만나라가 지들나라언어로"): 언어별 큰 수 단위·소수점 습관으로 원문 값을 읽어 번역의 조·억·만과 견준다.
  - 임시방편: 다른 창이 피드를 계속 더하는 중이라 언어 배정은 settings.json 으로 재시작 없이 바꾼다 —
    claude_mode ("haiku" 기본 · "haiku_gemini" = 10-28 옛 방식 · "mixed" = ②) · claude_haiku_langs (Haiku 를 쓸 언어 목록, 없으면 HAIKU_LANGS) · claude_sonnet_langs (② 에서 늘 Sonnet, 없으면 SONNET_LANGS) · claude_sonnet_market (② 에서 시장 탭을 Sonnet 으로, 기본 true) · claude_month_usd (이달 상한 달러, 0·없음 = 상한 없음)
  - 요청은 requests 로 직접 (사용자 선택 "하이쿠 리퀘스트 방식", anthropic-version 2026-10-21 — temperature 등은 보내지 않는다). 쓴 토큰과 어림 비용은 data/claude_usage.json (달마다)."""
import json
import os
import re
import threading
import time

import requests
import secret_vault

API_URL = "https://api.anthropic.com/v1/messages"
DATA_DIR = os.getenv("TERMINAL_DATA_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
USAGE_FILE = os.path.join(DATA_DIR, "claude_usage.json")
# 사용 중지 스위치 (2026-12-12 사용자 지시: 이 프로젝트의 Claude API 이용을 전부 중지 — 사용자가 다시 가동을 지시할 때까지).
#   data/claude_off.json 이 있으면 Claude API 를 한 번도 부르지 않는다: _ask·_check_cap 에서 막고, market.py 는 번역 엔진 목록에서 뺀다.
#   부를 때마다 파일이 있는지만 보므로 켜고 끄는 데 재시작이 필요 없다. 사용자가 다시 켜라고 지시하기 전에는 이 파일을 지우지 않는다.
STOP_FILE = os.path.join(DATA_DIR, "claude_off.json")


def stopped():
    """Claude 사용 중지 스위치가 켜져 있는지 (data/claude_off.json 이 있으면 중지)"""
    return os.path.exists(STOP_FILE)
HAIKU, SONNET = "claude-haiku-5-5", "claude-sonnet-5-5"
PRICE = {HAIKU: (0.10, 0.50), SONNET: (2.0, 10.0)}  # 100만 토큰당 달러 (입력, 출력) — Haiku 는 프롬프트 10만 토큰 이하 값
# 어려운 문자 언어 (① — 시험에서 Haiku 가 약했던 히브리어 등 + 같은 갈래의 문자들)
SONNET_LANGS = ["he", "yi", "ar", "fa", "ur", "ps", "ku", "ckb", "sd", "ug", "dv", "hi", "mr", "ne", "bn", "pa", "gu", "or", "as", "ta", "te", "kn", "ml", "si",
                "th", "lo", "km", "my", "am", "ti", "ka", "hy"]
# Haiku 를 쓰는 언어 (허용 목록) — 이 밖의 언어는 전부 Sonnet (10-27 사용자 "시험하지 않은 소량언어는 하이쿠로 시험을 해보고 지금 로직그에 맞춰서 수정해").
#   410개 시험(20개 언어) + 소량 언어 298개 시험(바탕화면 번역시험\소량언어_시험.json): Haiku 뜻 틀림이 지금 Haiku 평균(15%)보다 나쁘지 않은 소량 언어만 더함 —
#   bs 0/20 · sk 1/20 · bg 1/20 · da 1/11 · sr 3/20. Sonnet 으로: hr 5/20 · sq 5/20 · lt 5/20 · is 4/19 · lv 3/11 · no 6/20 · sl 7/20 · fi 9/20 · ms 10/20 · 10개 미만 표본 언어 · 새 언어.
#   어려운 문자 언어는 Haiku 가 148개 중 52개를 다른 제목 번역·조지아어로 냄(순서 밀림) → 늘 Sonnet. settings.json claude_haiku_langs 로 재시작 없이 바꾼다
HAIKU_LANGS = ["en", "ru", "es", "uk", "de", "tr", "pt", "fr", "ja", "ro", "zh", "hu", "nl", "pl", "it", "cs", "vi", "el", "sv", "id",
               "sr", "bs", "bg", "sk", "da"]
HAIKU_BATCH_REDO = 0.25  # 한 번 부른 Haiku 묶음에서 이만큼(그리고 3개 이상)이 검사에 걸리면 그 묶음을 통째로 Sonnet 으로 (순서가 밀렸을 수 있어서)
HAIKU_EXTRA = (" Write every person, team, place and organization name in Hangul the way Korean media do (e.g. Emmanuel Macron=에마뉘엘 마크롱, "
               "Real Madrid=레알 마드리드, Bundesliga=분데스리가); keep in Latin letters only tickers and acronyms Korean media also leave in English (e.g. NATO, EU, AI). "
               "Never leave Chinese characters, kana, Cyrillic, Arabic, Hebrew or other non-Korean script in the output. "
               "If you are unsure how a name is written in Korean, transliterate it by sound - never replace it with a different name. "
               "Translate every item; do not return any item untranslated. "
               "Return exactly one translation per input item, in the same order - never merge, split, skip or reorder items, and never add notes or corrections."
               " Convert large numbers into Korean units exactly, keeping the value: thousand=천, million=100만, billion=10억, trillion=1조 "
               "(e.g. $3.2 billion=32억 달러, €450 billion=4,500억 유로, 2.5 trillion yen=2조5천억 엔, 640 million=6억4천만). "
               "In many European and other languages miliard/mld/Mrd/milyar/milliárd/miliar means billion (10억) and bilion/billió/biljon/Billion(de) means trillion (1조). "
               "Keep multipliers, percentages and counts exactly as written (a 15-fold rise stays 15배). "
               "Do not add anything the headline does not say - no country names, outlets, reasons or context of your own. "
               "Translate common nouns, job titles and ordinary words as words, not as names (e.g. German Bauer=농민, French maire=시장, Spanish juez=판사); "
               "transliterate only real proper names. When a word has several meanings, choose the one that fits a news headline.")
SCHEMA = {"type": "object", "properties": {"translations": {"type": "array", "items": {"type": "string"}}}, "required": ["translations"], "additionalProperties": False}
HANGUL = re.compile(r"[가-힣]")
FOREIGN = re.compile(r"[Ͱ-ϿЀ-ӿ֐-׿؀-ۿ܀-ࣿऀ-෿฀-໿က-႟Ⴀ-ჿሀ-፿"
                     r"ក-៿԰-֏぀-ヿ]")  # 그리스·키릴·히브리·아랍·인도계·타이·라오·미얀마·조지아·에티오피아·크메르·아르메니아·가나 (한자는 아래 따로)
HAN = re.compile(r"[㐀-鿿豈-﫿]")
# 한국 언론 제목이 쓰는 한자 약자는 괜찮다 (美·中·前·區 등 — 10-27 시험에서 Sonnet 의 바른 번역 5개가 이것 때문에 걸렸다). 그 밖의 한자(职·军 같은 간체 등)는 덜 번역된 것으로 본다
HANJA_OK = set("美中日韓北南英佛獨伊印露濠加臺台越泰比西亞阿歐與野靑青前現新舊故號億兆萬株證銀軍檢警法女男外內大小上下對尹文朴李金崔習區道市郡社院黨半全非反親無再第初最高低長子父母王"
               "美國國民官民自公私副總統領相省州府局部館")
UNITS = {"km", "kg", "mm", "cm", "ml", "kwh", "mwh", "gwh", "mph", "bps", "vs", "ft", "lb", "lbs", "oz", "mbps", "gbps", "ghz", "mhz", "nm", "pm", "am"}
LATIN_WORD = re.compile(r"(?<![0-9A-Za-z])[A-Za-z]*[a-z][A-Za-z]*")  # 숫자에 붙은 꼬리(49ers·3rd)는 빼고


def mixed(t):
    """한글 바로 뒤에 소문자 섞인 로마자가 붙은 깨진 꼴 (마luma · 다angote · 가line). AI를·SNS에·40km를은 괜찮다.
    로마자 뒤에 조사가 붙은 것(iMac에 · OpenAI가 · ChatGPT를)은 한국 기사에서도 흔한 꼴이라 걸지 않는다 (10-28: 이것 때문에 멀쩡한 번역이 걸려 묶음째 제미나이로 갔다)"""
    for m in re.finditer(r"[A-Za-z]+", t):
        run, a = m.group(), t[m.start() - 1:m.start()]
        if HANGUL.match(a) and any(c.islower() for c in run) and run.lower() not in UNITS: return True
    return False
LOCK = threading.Lock()
U = {"month": "", "usd": 0.0, "models": {}, "retries": 0, "to_next": 0, "refusals": 0, "num_haiku": 0, "num_sonnet": 0, "num_left": 0, "batch_redo": 0,
     "sonnet_lang": 0, "sonnet_failed": 0, "last_error": "", "loaded": False}  # sonnet_lang: 허용 밖 언어라 Sonnet 으로 보낸 제목 · sonnet_failed: Sonnet 도 검사·거절로 못 해 다음 엔진으로 (12-03)
COUNTERS = ("month", "usd", "models", "retries", "to_next", "refusals", "num_haiku", "num_sonnet", "num_left", "batch_redo", "sonnet_lang", "sonnet_failed")
try:
    import numcheck  # 숫자 맞춰 보기 (언어별 큰 수 단위, 10-27 사용자 "숫자단위는 맞춰봐야할거같은데 … 오만나라가 지들나라언어로")
except Exception as e:
    numcheck = None
    print(f"[claude_tr] numcheck 불러오기 실패: {e}")


def _load():
    if U["loaded"]: return
    U["loaded"] = True
    try:
        with open(USAGE_FILE, "r", encoding="utf-8") as f: U.update({k: v for k, v in json.load(f).items() if k in COUNTERS})
    except (OSError, ValueError): pass


def _count(model, usage, titles):
    month = time.strftime("%Y-%m")
    with LOCK:
        _load()
        if U["month"] != month: U.update(month=month, usd=0.0, models={}, retries=0, to_next=0, refusals=0, num_haiku=0, num_sonnet=0, num_left=0, batch_redo=0, sonnet_lang=0, sonnet_failed=0)
        m = U["models"].setdefault(model, {"calls": 0, "titles": 0, "in": 0, "out": 0, "usd": 0.0})
        i, o = int(usage.get("input_tokens") or 0), int(usage.get("output_tokens") or 0)
        cost = (i * PRICE[model][0] + o * PRICE[model][1]) / 1e6
        m["calls"] += 1; m["titles"] += titles; m["in"] += i; m["out"] += o; m["usd"] = round(m["usd"] + cost, 6)
        U["usd"] = round(U["usd"] + cost, 6)
        try:
            with open(USAGE_FILE + ".tmp", "w", encoding="utf-8") as f: json.dump({k: U[k] for k in COUNTERS}, f)
            os.replace(USAGE_FILE + ".tmp", USAGE_FILE)
        except OSError: pass


LINKS = re.compile(r"(?:https?://|www\.)\S+|\b[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}/?\S*|@[\w.\-]+|#\w+", re.I)  # 링크·도메인·@아이디·#태그


def ok(src, out, strict):
    """번역 검사. strict(Haiku)면 로마자 낱말이 남은 것도 걸러 다음 엔진으로 보낸다.
    링크·@아이디·#태그는 원문 그대로 두는 게 맞으니 빼고 본다 (10-28: 소셜 글 Haiku 번역이 'bit.ly/…' 때문에 거의 다 걸려 제미나이로 갔다)"""
    if not isinstance(out, str): return False
    t = out.strip()
    if not t or not HANGUL.search(t) or t == src.strip(): return False
    t = LINKS.sub(" ", t)
    if FOREIGN.search(t) or mixed(t): return False
    if any(c not in HANJA_OK for c in HAN.findall(t)): return False
    # Haiku 만: 번역 안 된 보통 낱말(share class · scheme · activism)이 남으면 걸린다 — 소문자로만 된 낱말만 본다.
    # 대문자가 섞인 이름·상표(OpenAI · iMac · ChatGPT · AfD · Sebi)는 한국 언론도 그대로 쓰니 통과 (10-28: 이것들 때문에 묶음째 제미나이로 가던 것)
    if strict and any(w.islower() and w not in UNITS for w in LATIN_WORD.findall(t) if len(w) >= 3): return False
    return True


RECENT = []  # 최근에 걸린 것 30개 (서버 상태 화면에서 본다 — 무엇이 Sonnet·다음 엔진으로 갔는지)


def note(kind, src, out, why=""):
    with LOCK:
        RECENT.append({"at": time.strftime("%H:%M:%S"), "kind": kind, "title": str(src)[:120], "out": str(out or "")[:120], "why": str(why)[:100]})
        del RECENT[:-30]


def nums_why(src, out, lang):
    """숫자가 안 맞는 까닭 (맞으면 빈 글)"""
    if numcheck is None or not isinstance(out, str): return ""
    try: good, why = numcheck.check(src, out, lang or "en")
    except Exception: return ""
    return "" if good else why


def nums_ok(src, out, lang):
    """숫자 맞춰 보기 (numcheck.py — 언어별 큰 수 단위). 검사기를 못 불러왔으면 통과"""
    if numcheck is None: return True
    try: return numcheck.check(src, out, lang or "en")[0]
    except Exception: return True  # 검사기 오류로 번역을 버리지 않는다


def prep(title):
    """모델에 보낼 글: 인도식 단위(crore·lakh)를 billion·million 으로 바꿔서 (numcheck.intl_units, 10-28). 캐시 열쇠·검사는 원래 제목으로"""
    if numcheck is None: return title
    try: return numcheck.intl_units(title)
    except Exception: return title


def _ask(model, system, titles, key, careful=False):
    """한 번 부르기 → 번역 목록(개수가 다르거나 거절이면 None). careful: Sonnet 이 생각을 켜고 다시 (숫자가 안 맞을 때)"""
    if stopped(): raise RuntimeError("Claude 사용 중지 (data/claude_off.json)")  # Claude API 를 부르는 곳은 여기 하나 — 스위치가 켜져 있으면 요청을 보내지 않는다 (12-12)
    thinking = {"type": "disabled"} if model == HAIKU else {"type": "adaptive"} if careful else {"type": "between_tools"}  # 보통은 생각 끔 (Sonnet 5.5 는 disabled 대신 between_tools)
    res = requests.post(API_URL, timeout=180 if careful else 120, headers={"x-api-key": key, "anthropic-version": "2026-10-21", "content-type": "application/json"},
                        json={"model": model, "max_tokens": 16000 if careful else 12000, "system": system, "thinking": thinking,
                              "output_config": {"effort": "medium" if careful else "low", "format": {"type": "json_schema", "schema": SCHEMA}},
                              "messages": [{"role": "user", "content": json.dumps([prep(t) for t in titles], ensure_ascii=False)}]})
    if res.status_code != 200: raise RuntimeError(f"HTTP {res.status_code}")  # 열쇠가 섞일 수 있어 본문은 남기지 않는다
    d = res.json()
    _count(model, d.get("usage") or {}, len(titles))
    if d.get("stop_reason") == "refusal":
        with LOCK: U["refusals"] += 1
        return None
    try: out = json.loads("".join(b.get("text", "") for b in d.get("content", []) if b.get("type") == "text"))["translations"]
    except (ValueError, KeyError, TypeError): return None
    return out if isinstance(out, list) and len(out) == len(titles) else None


MODE_NOW = {"mode": "haiku"}  # 마지막으로 본 설정 (상태 화면용)


def mode(conf):
    """설정된 번역 모드. 비어 있거나 알 수 없는 값이면 기존 기본 모드 haiku를 쓴다."""
    m = str(conf.get("claude_mode") or "").strip().lower()
    selected = m if m in MODE_TEXT else "haiku"
    MODE_NOW["mode"] = selected
    return selected


def _haiku_langs(conf):
    hl = conf.get("claude_haiku_langs")
    return set(HAIKU_LANGS if hl is None else hl)


def route(titles, conf, lang_of):
    """market.py 가 묶기 전에 나눈다 → (Claude 에 보낼 제목, 처음부터 다음 엔진(제미나이)으로 보낼 제목).
    haiku_gemini(옛 방식): Haiku 허용 언어와 언어를 모르는 제목(종목 뉴스 등)만 Claude. haiku·mixed: 전부 Claude (안에서 Haiku·Sonnet 으로 나눈다)"""
    if mode(conf) != "haiku_gemini": return list(titles), []
    hl = _haiku_langs(conf)
    mine = [t for t in titles if t not in lang_of or lang_of.get(t) in hl]
    picked = set(mine)
    return mine, [t for t in titles if t not in picked]


def _check_cap(conf):
    if stopped(): raise RuntimeError("Claude 사용 중지 (data/claude_off.json)")  # 12-12
    key = secret_vault.get_secret("claude_api_key")
    if not key: raise RuntimeError("열쇠 없음")
    cap = float(conf.get("claude_month_usd") or 0)
    with LOCK:
        _load()
        if cap > 0 and U["month"] == time.strftime("%Y-%m") and U["usd"] >= cap: raise RuntimeError(f"이달 상한 ${cap:g} 도달")
    return key


def translate(titles, conf, lang_of, market_titles, base_prompt, fails=None):
    """titles 를 번역해 같은 길이의 목록으로. 못 한 것은 None (market.py 가 다음 엔진으로 넘긴다).
    lang_of: 제목 → 언어 코드 (뉴스·소셜 목록에서) · market_titles: 시장 탭 기사 제목들 (mixed 에서만 쓴다)
    fails: 집합을 주면 Claude 가 답은 했는데 검사·거절·깨진 답으로 못 쓴 제목의 자리(번호)를 넣는다 (12-03 — market.py 가 그 제목은 48시간 Claude 를 건너뛴다).
      호출 오류·상한처럼 일시적인 까닭, 옛 방식에서 허용 밖이라 안 보낸 것은 넣지 않는다. mixed 는 넣지 않는다(손대지 않음)"""
    key = _check_cap(conf)
    m = mode(conf)
    if m == "haiku": return _translate_haiku_sonnet(titles, conf, lang_of, base_prompt, key, fails)
    if m in ("haiku_gemini", "haiku_only"):
        return _translate_haiku(titles, conf, lang_of, base_prompt, key, fails, only=m == "haiku_only")
    langs = conf.get("claude_sonnet_langs")
    sonnet_langs = set(SONNET_LANGS if langs is None else langs)  # (옛 설정) 이 언어들은 늘 Sonnet
    hl = conf.get("claude_haiku_langs")
    haiku_langs = set(HAIKU_LANGS if hl is None else hl) - sonnet_langs  # Haiku 허용 목록 밖은 Sonnet
    to_market = conf.get("claude_sonnet_market", True) is not False
    out = [None] * len(titles)
    sonnet = [i for i, t in enumerate(titles) if lang_of.get(t) not in haiku_langs or t not in lang_of or (to_market and t in market_titles)]
    picked = set(sonnet)
    haiku = [i for i in range(len(titles)) if i not in picked]
    error = None
    if haiku:
        try:
            got = _ask(HAIKU, base_prompt + HAIKU_EXTRA, [titles[i] for i in haiku], key)
        except Exception as e:
            got, error = None, e
        if got:  # 묶음 안에서 순서가 밀렸으면 여러 개가 한꺼번에 걸린다 → 그 묶음을 통째로 Sonnet 으로 (멀쩡해 보이는 것도 다른 제목의 번역일 수 있다)
            bad = sum(1 for n, i in enumerate(haiku) if not (ok(titles[i], got[n], strict=True) and nums_ok(titles[i], got[n], lang_of.get(titles[i]))))
            if bad >= 3 and bad >= HAIKU_BATCH_REDO * len(haiku):
                with LOCK: U["batch_redo"] += 1
                note("Haiku 묶음 통째로→Sonnet", f"{len(haiku)}개 중 {bad}개 걸림", "", "순서 밀림 의심")
                got = None
        for n, i in enumerate(haiku):
            t = got[n] if got else None
            if ok(titles[i], t, strict=True) and nums_ok(titles[i], t, lang_of.get(titles[i])): out[i] = t.strip()
            else:
                sonnet.append(i)
                if got:
                    form_ok = ok(titles[i], t, strict=True)
                    with LOCK:
                        U["retries"] += 1
                        if form_ok: U["num_haiku"] += 1  # 글자는 괜찮은데 숫자가 안 맞아 Sonnet 으로
                    note("Haiku→Sonnet", titles[i], t, nums_why(titles[i], t, lang_of.get(titles[i])) if form_ok else "글자 검사")
    if sonnet:
        try:
            got = _ask(SONNET, base_prompt, [titles[i] for i in sonnet], key)
        except Exception as e:
            if not any(out): raise  # Claude 쪽이 통째로 안 되면 엔진 실패로 (market.py 가 잠시 쉬고 다음 엔진으로)
            got, error = None, e
        again = []  # 글자는 괜찮은데 숫자가 안 맞는 Sonnet 번역 → 생각을 켜고 한 번 더 (제미나이로 넘기지 않는다 — 10-27 사용자 "제미나이가 소넷보다 못한데")
        for n, i in enumerate(sonnet):
            t = got[n] if got else None
            if ok(titles[i], t, strict=False):
                out[i] = t.strip()
                if not nums_ok(titles[i], t, lang_of.get(titles[i])): again.append(i)
            elif got: note("Sonnet→다음 엔진", titles[i], t, "글자 검사")
            else: note("Sonnet→다음 엔진", titles[i], "", "거절·오류·개수 다름")
        if again:
            with LOCK: U["num_sonnet"] += len(again)
            try: got2 = _ask(SONNET, base_prompt, [titles[i] for i in again], key, careful=True)
            except Exception as e: got2, error = None, e
            for n, i in enumerate(again):
                t = got2[n] if got2 else None
                if ok(titles[i], t, strict=False) and nums_ok(titles[i], t, lang_of.get(titles[i])):
                    note("Sonnet 숫자 재번역 → 맞음", titles[i], t)
                    out[i] = t.strip()
                else:
                    with LOCK: U["num_left"] += 1  # 두 번 다 숫자가 안 맞음 — 첫 Sonnet 번역을 그대로 쓴다 (검사기가 못 읽는 꼴일 수 있음)
                    note("Sonnet 숫자 두 번 다 안 맞음 → 첫 번역 씀", titles[i], out[i], nums_why(titles[i], out[i], lang_of.get(titles[i])))
    elif error is not None and not any(out): raise error
    missing = sum(1 for x in out if x is None)
    with LOCK:
        U["to_next"] += missing
        if error is not None: U["last_error"] = f"{time.strftime('%H:%M:%S')} {error}"
    return out


def _translate_haiku(titles, conf, lang_of, base_prompt, key, fails=None, *, only=False):
    """Haiku 결과를 검사한다. 전용 모드에서는 모든 언어를 받고 실패한 항목은 원문으로 남긴다."""
    destination = "원문 유지" if only else "제미나이"
    out = [None] * len(titles)
    if only:
        idx = range(len(titles))
    else:
        hl = _haiku_langs(conf)
        idx = [i for i, t in enumerate(titles) if t not in lang_of or lang_of.get(t) in hl]
    error = None
    if idx:
        try:
            got = _ask(HAIKU, base_prompt + HAIKU_EXTRA, [titles[i] for i in idx], key)
        except Exception as e:
            got, error = None, e
        if got:  # 묶음 안에서 순서가 밀렸으면 여러 개가 한꺼번에 걸린다 → 그 묶음을 통째로 제미나이로 (멀쩡해 보이는 것도 다른 제목의 번역일 수 있다)
            # 순서 밀림의 신호만 센다: 한글 없음·원문 그대로·외국 글자·깨진 꼴(느슨한 검사) 또는 숫자 불일치. 영어 낱말이 남은 것(엄격 검사)은 밀림이 아니라 그 제목만의 문제라 세지 않는다 (10-28)
            bad = sum(1 for n, i in enumerate(idx) if not (ok(titles[i], got[n], strict=False) and nums_ok(titles[i], got[n], lang_of.get(titles[i]))))
            if bad >= 3 and bad >= HAIKU_BATCH_REDO * len(idx):
                with LOCK: U["batch_redo"] += 1
                note(f"Haiku 묶음 통째로→{destination}", f"{len(idx)}개 중 {bad}개 걸림", "", "순서 밀림 의심")
                got = None
        for n, i in enumerate(idx):
            t = got[n] if got else None
            if ok(titles[i], t, strict=True) and nums_ok(titles[i], t, lang_of.get(titles[i])):
                out[i] = t.strip()
            else:
                if error is None and fails is not None: fails.add(i)  # Claude 가 답은 했는데 못 씀 (검사·묶음 통째 버림·거절) — 호출 오류면 아래에서 올린다
                if got:
                    form_ok = ok(titles[i], t, strict=True)
                    with LOCK:
                        U["retries"] += 1
                        if form_ok: U["num_haiku"] += 1  # 글자는 괜찮은데 숫자가 안 맞음
                    note(f"Haiku→{destination}", titles[i], t, nums_why(titles[i], t, lang_of.get(titles[i])) if form_ok else "글자 검사")
    if error is not None:
        with LOCK: U["last_error"] = f"{time.strftime('%H:%M:%S')} {error}"
        raise error  # Claude 가 통째로 안 되면 엔진 실패로 (market.py 가 잠시 쉬고 제미나이로)
    if not only:
        with LOCK: U["to_next"] += sum(1 for x in out if x is None)
    return out


def _translate_haiku_sonnet(titles, conf, lang_of, base_prompt, key, fails=None):
    """haiku 방식 (12-03 기본): Haiku 허용 언어·언어 모르는 제목은 Haiku, 언어는 아는데 허용 밖은 Sonnet. Haiku 검사에 걸린 것도 Sonnet.
    Sonnet 도 못 한 것(글자 검사·거절·깨진 답)은 None + fails → market.py 가 제미나이 → Apps Script 로 (그리고 48시간 Claude 를 건너뜀)"""
    hl = _haiku_langs(conf)
    out = [None] * len(titles)
    idx = [i for i, t in enumerate(titles) if t not in lang_of or lang_of.get(t) in hl]
    picked = set(idx)
    sonnet = [i for i in range(len(titles)) if i not in picked]  # 언어는 아는데 Haiku 허용 밖 → 처음부터 Sonnet
    if sonnet:
        with LOCK: U["sonnet_lang"] += len(sonnet)
    herr = error = None
    if idx:
        try:
            got = _ask(HAIKU, base_prompt + HAIKU_EXTRA, [titles[i] for i in idx], key)
        except Exception as e:
            got, herr = None, e  # 호출 자체가 실패 — 검사 실패가 아니고 Sonnet 은 값이 20배라 Haiku 몫은 Sonnet 으로 돌리지 않는다
        if herr is None:
            if got:  # 순서 밀림 판정은 haiku_gemini 와 같다: 느슨한 검사 + 숫자, 3개 이상이고 25% 이상이면 묶음 통째로 Sonnet
                bad = sum(1 for n, i in enumerate(idx) if not (ok(titles[i], got[n], strict=False) and nums_ok(titles[i], got[n], lang_of.get(titles[i]))))
                if bad >= 3 and bad >= HAIKU_BATCH_REDO * len(idx):
                    with LOCK: U["batch_redo"] += 1
                    note("Haiku 묶음 통째로→Sonnet", f"{len(idx)}개 중 {bad}개 걸림", "", "순서 밀림 의심")
                    got = None
            else: note("Haiku 답 못 씀→Sonnet", f"{len(idx)}개", "", "거절·응답 깨짐·개수 다름")
            for n, i in enumerate(idx):
                t = got[n] if got else None
                if ok(titles[i], t, strict=True) and nums_ok(titles[i], t, lang_of.get(titles[i])): out[i] = t.strip()
                else:
                    sonnet.append(i)
                    if got:
                        form_ok = ok(titles[i], t, strict=True)
                        with LOCK:
                            U["retries"] += 1
                            if form_ok: U["num_haiku"] += 1  # 글자는 괜찮은데 숫자가 안 맞아 Sonnet 으로
                        note("Haiku→Sonnet", titles[i], t, nums_why(titles[i], t, lang_of.get(titles[i])) if form_ok else "글자 검사")
    if sonnet:
        try:
            _check_cap(conf)  # 같은 묶음의 Haiku 호출로 이달 상한에 닿았을 수 있다 — Sonnet 을 부르기 전에 한 번 더
            got = _ask(SONNET, base_prompt, [titles[i] for i in sonnet], key)
        except Exception as e:
            got, error = None, e  # 호출 오류·상한 — 일시적이라 fails 에 넣지 않는다
        if error is None:
            again = []  # 글자는 괜찮은데 숫자가 안 맞는 Sonnet 번역 → 생각을 켜고 한 번 더 (mixed 와 같다)
            for n, i in enumerate(sonnet):
                t = got[n] if got else None
                if ok(titles[i], t, strict=False):
                    out[i] = t.strip()
                    if not nums_ok(titles[i], t, lang_of.get(titles[i])): again.append(i)
                else:
                    if fails is not None: fails.add(i)
                    with LOCK: U["sonnet_failed"] += 1
                    note("Sonnet→다음 엔진", titles[i], t, "글자 검사" if got else "거절·응답 깨짐·개수 다름")
            if again:
                with LOCK: U["num_sonnet"] += len(again)
                try: got2 = _ask(SONNET, base_prompt, [titles[i] for i in again], key, careful=True)
                except Exception as e: got2, error = None, e
                for n, i in enumerate(again):
                    t = got2[n] if got2 else None
                    if ok(titles[i], t, strict=False) and nums_ok(titles[i], t, lang_of.get(titles[i])):
                        note("Sonnet 숫자 재번역 → 맞음", titles[i], t)
                        out[i] = t.strip()
                    else:
                        with LOCK: U["num_left"] += 1  # 두 번 다 숫자가 안 맞음 — 첫 Sonnet 번역을 그대로 쓴다
                        note("Sonnet 숫자 두 번 다 안 맞음 → 첫 번역 씀", titles[i], out[i], nums_why(titles[i], out[i], lang_of.get(titles[i])))
    err = herr if herr is not None else error
    if err is not None:
        with LOCK: U["last_error"] = f"{time.strftime('%H:%M:%S')} {err}"
        if not any(x is not None for x in out): raise err  # 하나도 못 했으면 엔진 실패로 (market.py 가 잠시 쉬고 제미나이로). 일부라도 했으면 그것은 돌려준다
    with LOCK: U["to_next"] += sum(1 for x in out if x is None)
    return out


MODE_TEXT = {"haiku_only": "haiku_only (모든 언어 Haiku 전용 · 실패 시 원문 유지)",
             "haiku": "haiku (Haiku + 허용 밖 언어·Haiku 검사 실패는 Sonnet · Sonnet 도 못 하면 제미나이)",
             "haiku_gemini": "haiku_gemini (옛 방식 · Sonnet 안 씀 · 허용 언어 밖은 제미나이)", "mixed": "mixed (② Sonnet 섞음)"}


def status(conf=None):
    selected = mode(conf) if conf is not None else MODE_NOW["mode"]
    with LOCK:
        _load()
        st = {"mode": MODE_TEXT[selected],
              "month": U["month"], "month_usd": round(U["usd"], 4), "models": U["models"],
              "haiku_failed": U["retries"], "haiku_failed_numbers": U["num_haiku"], "to_next_engine": U["to_next"], "refusals": U["refusals"],
              "haiku_batch_redo": U["batch_redo"], "last_error": U["last_error"], "recent": list(RECENT), "stopped": stopped()}
        if U["num_sonnet"] or selected in ("haiku", "mixed"): st["sonnet_numbers"] = {"retried": U["num_sonnet"], "still_off": U["num_left"]}
        if U["sonnet_lang"] or U["sonnet_failed"] or selected == "haiku":  # 12-03: 허용 밖 언어로 Sonnet 에 보낸 제목 · Sonnet 도 못 해 다음 엔진으로 간 제목
            st["sonnet"] = {"lang_outside_haiku": U["sonnet_lang"], "failed_to_next": U["sonnet_failed"]}
        return st
