"""번역 언어별 첫 모델 선택."""
from claude_translation.modes import _haiku_langs
from claude_translation.state import LOCK, U


def split_languages(titles, conf, lang_of):
    hl = _haiku_langs(conf)
    out = [None] * len(titles)
    idx = [i for i, t in enumerate(titles) if t not in lang_of or lang_of.get(t) in hl]
    picked = set(idx)
    sonnet = [i for i in range(len(titles)) if i not in picked]  # 언어는 아는데 Haiku 허용 밖 → 처음부터 Sonnet
    if sonnet:
        with LOCK: U["sonnet_lang"] += len(sonnet)
    return out, idx, sonnet
