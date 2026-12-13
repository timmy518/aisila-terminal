"""기사 제목 지명 판별."""
import re

KO_UNSURE = {"수단", "오만", "말리", "가나", "차드", "토고", "통가", "기니", "조지아", "요르단", "니제르", "피지", "팔라우", "모나코"}  # 다른 뜻으로도 흔히 쓰이는 이름: 뒤에 나라임을 알 수 있는 말이 있을 때만
RE_KO_SURE = re.compile(r"^\s?(정부|군|대통령|총리|내전|반군|분쟁|난민|쿠데타|사태|수도|외무|국방|에서|과도|왕국|공화국)")
RE_INDIA_NOT = re.compile(r"^(네시아|적|주의|차이나|양\b|\s?(량|대수|물량|실적|지연|일정|시작|개시|예정|받|하[는고기]|되|된|완료|가격|분))")


def locate(title, lang, geo):
    """제목이 가리키는 곳들: [(경도, 위도, 이름), ...] 많아야 두 곳."""
    found = []
    for m in (geo["re_ko"] if lang == "ko" else geo["re_en"]).finditer(title):
        name, rest = m.group(1), title[m.end():]
        if lang == "ko" and ((name in KO_UNSURE and not RE_KO_SURE.match(rest)) or (name == "인도" and RE_INDIA_NOT.match(rest))): continue
        at = (geo["ko"] if lang == "ko" else geo["en"])[name]
        if at not in found: found.append(at)
        if len(found) == 2: break
    return found
