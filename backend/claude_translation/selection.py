"""번역 모델별 분배."""
from claude_translation.models import HAIKU_LANGS, SONNET_LANGS


def split_mixed(titles, conf, lang_of, market_titles):
    langs = conf.get("claude_sonnet_langs")
    sonnet_langs = set(SONNET_LANGS if langs is None else langs)  # (옛 설정) 이 언어들은 늘 Sonnet
    hl = conf.get("claude_haiku_langs")
    haiku_langs = set(HAIKU_LANGS if hl is None else hl) - sonnet_langs  # Haiku 허용 목록 밖은 Sonnet
    to_market = conf.get("claude_sonnet_market", True) is not False
    sonnet = [i for i, t in enumerate(titles) if lang_of.get(t) not in haiku_langs or t not in lang_of or (to_market and t in market_titles)]
    picked = set(sonnet)
    haiku = [i for i in range(len(titles)) if i not in picked]
    return haiku, sonnet
