"""클로드 우선 처리와 미번역 제목 전달."""
from concurrent.futures import ThreadPoolExecutor

from translation.capacity import limit_rejections
from translation.claude import claude_tr
from translation.claude_batch import translate_chunk
from translation.claude_response import handle_response
from translation.retry_policy import TR_CLAUDE_PAR


def run_claude(todo, context, no, new, cache):
    mine, rest = claude_tr.route([t for t in todo if t not in no], context.conf, context.lang_of)
    rest += [t for t in todo if t in no]  # 전에 Claude 가 못 한 제목은 처음부터 제미나이 → Apps Script
    chunks = context.split(mine)

    def one(chunk):
        return translate_chunk(chunk, context)
    with ThreadPoolExecutor(max_workers=TR_CLAUDE_PAR) as pool:
        for chunk, out, err, fails in pool.map(one, chunks):
            rest += handle_response(chunk, out, err, fails, no, new, cache)
    limit_rejections(no)
    return rest
