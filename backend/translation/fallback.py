"""미번역 제목의 서비스별 재시도."""
from translation.accepted import store_titles
from translation.engines import _tr_fail, _tr_ready
from translation.quality import check_translation
from translation.results import translated_titles


def translate_batch(src, batch, context, new, cache):
    done, pending = False, list(batch)
    for name in [n for n in _tr_ready(context.conf) if n != "claude"]:
        try:
            out = context.call[name](pending, src, context.prompt_of(pending))
            if not isinstance(out, list) or len(out) != len(pending): raise RuntimeError("번역 개수가 원문과 다름")
            good = translated_titles(pending, out)
            check_translation(name, good, context.lang_of)
            if good:
                store_titles(name, good, new, cache)
                done = True
            pending = [t for t in pending if t not in good]
            if not pending: break
        except Exception as e:
            _tr_fail(name, e)
    return done, pending
