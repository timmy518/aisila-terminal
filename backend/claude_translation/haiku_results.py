"""하이쿠 번역 결과 분류."""
from claude_translation.numbers import nums_ok
from claude_translation.retry_note import record_retry
from claude_translation.scripts import ok


def apply_haiku(titles, idx, got, lang_of, out, sonnet):
    for n, i in enumerate(idx):
        t = got[n] if got else None
        if ok(titles[i], t, strict=True) and nums_ok(titles[i], t, lang_of.get(titles[i])): out[i] = t.strip()
        else:
            sonnet.append(i)
            if got:
                record_retry(titles[i], t, lang_of.get(titles[i]), "Sonnet")
