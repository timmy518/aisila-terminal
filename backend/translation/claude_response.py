"""클로드 묶음 결과와 재처리 목록."""
import time

from translation.accepted import store_titles
from translation.engines import _tr_fail
from translation.results import translated_titles


def handle_response(chunk, out, err, fails, no, new, cache):
    if err is not None: _tr_fail("claude", err)
    if not isinstance(out, list) or len(out) != len(chunk):
        return chunk
    for i in fails:
        if out[i] is None: no[chunk[i]] = time.time()
    good = translated_titles(chunk, out)
    if good:
        store_titles("claude", good, new, cache)
    return [t for t in chunk if t not in good]  # 검사에 걸린 것·허용 언어 밖은 다음 엔진으로
