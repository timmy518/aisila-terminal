"""대체 서비스의 번역 순서와 대기."""
import time

from translation.engines import _tr_ready
from translation.fallback import translate_batch
from translation.fallback_batches import fallback_batches


def run_fallback(rest, context, giveup, new, cache):
    engines = [n for n in _tr_ready(context.conf) if n != "claude"]
    batches = fallback_batches(engines, rest, context.split, context.lang_of)
    for i, (src, batch) in enumerate(batches):
        if i: time.sleep(1)  # 호출 사이를 조금 띄운다 (10-28 4초→1초: 제미나이는 유료 등급 — 4초는 무료 등급의 분당 한도용이었고 소셜까지 상시 번역하니 밀렸다)
        done, pending = translate_batch(src, batch, context, new, cache)
        for t in pending: giveup[t] = time.time() + 3600  # 쓸 수 있는 엔진을 다 거쳐도 안 된 제목은 한 시간 쉰다 (매 회차 같은 제목에 돈을 쓰지 않게)
        if not done: break
