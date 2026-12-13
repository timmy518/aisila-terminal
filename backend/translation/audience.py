"""뉴스와 소셜의 번역 묶음 분리."""
from translation.batches import _tr_chunks
from translation.prompts import TR_PROMPT, TR_PROMPT_SOCIAL


def audience_tools(social):
    def prompt_of(chunk):
        return TR_PROMPT_SOCIAL if chunk[0] in social else TR_PROMPT

    def split(titles):
        news = _tr_chunks([t for t in titles if t not in social])
        return news + _tr_chunks([t for t in titles if t in social])

    return prompt_of, split
