"""혼합 번역 재시도."""
from claude_translation.mixed_results import review_mixed
import time

from claude_translation.batch import review_batch
from claude_translation.client import _ask
from claude_translation.format import HAIKU_EXTRA
from claude_translation.models import HAIKU, SONNET
from claude_translation.haiku_results import apply_haiku
from claude_translation.retry_numbers import retry_numbers
from claude_translation.selection import split_mixed
from claude_translation.state import LOCK, U


def translate_mixed(titles, conf, lang_of, market_titles, base_prompt, key):
    haiku, sonnet = split_mixed(titles, conf, lang_of, market_titles)
    out = [None] * len(titles)
    error = None
    if haiku:
        try:
            got = _ask(HAIKU, base_prompt + HAIKU_EXTRA, [titles[i] for i in haiku], key)
        except Exception as e:
            got, error = None, e
        if got:  # 묶음 안에서 순서가 밀렸으면 여러 개가 한꺼번에 걸린다 → 그 묶음을 통째로 Sonnet 으로 (멀쩡해 보이는 것도 다른 제목의 번역일 수 있다)
            got = review_batch(titles, haiku, got, lang_of, "Sonnet", strict=True)
        apply_haiku(titles, haiku, got, lang_of, out, sonnet)
    if sonnet:
        try:
            got = _ask(SONNET, base_prompt, [titles[i] for i in sonnet], key)
        except Exception as e:
            if not any(out): raise  # Claude 쪽이 통째로 안 되면 엔진 실패로 (market.py 가 잠시 쉬고 다음 엔진으로)
            got, error = None, e
        again = review_mixed(titles, sonnet, got, lang_of, out)
        if again:
            error = retry_numbers(titles, again, lang_of, base_prompt, key, out, error)
    elif error is not None and not any(out): raise error
    missing = sum(1 for x in out if x is None)
    with LOCK:
        U["to_next"] += missing
        if error is not None: U["last_error"] = f"{time.strftime('%H:%M:%S')} {error}"
    return out
