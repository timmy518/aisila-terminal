"""소넷 번역 검증과 재검사 대상."""
from claude_translation.history import note
from claude_translation.numbers import nums_ok
from claude_translation.scripts import ok
from claude_translation.state import LOCK, U


def review_sonnet(titles, sonnet, got, lang_of, out, fails):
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
    return again
