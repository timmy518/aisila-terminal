"""번역 문자 검증."""
import re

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
