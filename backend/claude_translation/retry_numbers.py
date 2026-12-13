"""번역 숫자 재검사."""
from claude_translation.client import _ask
from claude_translation.history import note
from claude_translation.models import SONNET
from claude_translation.numbers import nums_ok, nums_why
from claude_translation.scripts import ok
from claude_translation.state import LOCK, U


def retry_numbers(titles, again, lang_of, base_prompt, key, out, error):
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
    return error
