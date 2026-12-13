"""한 회차의 번역 설정과 제목 정보."""
from dataclasses import dataclass
from typing import Callable

from translation.audience import audience_tools
from translation.providers import providers
from translation.title_sources import title_sources


@dataclass(frozen=True)
class TranslationContext:
    conf: dict
    lang_of: dict
    market_titles: set
    prompt_of: Callable
    split: Callable
    call: dict


def prepare_pass(conf):
    lang_of, market_titles, social = title_sources()
    call = providers(conf, lang_of)
    prompt_of, split = audience_tools(social)
    return TranslationContext(conf, lang_of, market_titles, prompt_of, split, call)
