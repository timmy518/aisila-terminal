"""혼합 번역 응답 검사."""
from claude_translation.history import note
from claude_translation.numbers import nums_ok
from claude_translation.scripts import ok


def review_mixed(titles, sonnet, got, lang_of, out):
    again = []  # 글자는 괜찮은데 숫자가 안 맞는 Sonnet 번역 → 생각을 켜고 한 번 더 (제미나이로 넘기지 않는다 — 10-27 사용자 "제미나이가 소넷보다 못한데")
    for n, i in enumerate(sonnet):
        t = got[n] if got else None
        if ok(titles[i], t, strict=False):
            out[i] = t.strip()
            if not nums_ok(titles[i], t, lang_of.get(titles[i])): again.append(i)
        elif got: note("Sonnet→다음 엔진", titles[i], t, "글자 검사")
        else: note("Sonnet→다음 엔진", titles[i], "", "거절·오류·개수 다름")
    return again
