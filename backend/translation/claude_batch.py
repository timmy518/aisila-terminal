"""클로드 단일 묶음 처리."""
import time

from translation.claude import claude_tr
from translation.engines import TR


def translate_chunk(chunk, context):
    fails = set()  # Claude 가 답은 했는데 못 쓴 자리 (호출 오류·상한·쉬는 중은 넣지 않는다 — 다음 회차에 다시 Claude 로)
    if TR["skip"].get("claude", 0) > time.time(): return chunk, None, None, fails  # 앞 묶음에서 쉬기 시작했으면 부르지 않는다
    try: return chunk, claude_tr.translate(chunk, context.conf, context.lang_of, context.market_titles, context.prompt_of(chunk), fails=fails), None, fails
    except Exception as e: return chunk, None, e, set()
