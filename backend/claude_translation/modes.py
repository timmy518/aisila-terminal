"""번역 방식과 언어별 대상 선택."""
from claude_translation.models import HAIKU_LANGS

MODE_NOW = {"mode": "haiku"}  # 마지막으로 본 설정 (상태 화면용)


def mode(conf):
    """설정된 번역 모드. 비어 있거나 알 수 없는 값이면 기존 기본 모드 haiku를 쓴다."""
    m = str(conf.get("claude_mode") or "").strip().lower()
    selected = m if m in MODE_TEXT else "haiku"
    MODE_NOW["mode"] = selected
    return selected


def _haiku_langs(conf):
    hl = conf.get("claude_haiku_langs")
    return set(HAIKU_LANGS if hl is None else hl)


def route(titles, conf, lang_of):
    """market.py 가 묶기 전에 나눈다 → (Claude 에 보낼 제목, 처음부터 다음 엔진(제미나이)으로 보낼 제목).
    haiku_gemini(옛 방식): Haiku 허용 언어와 언어를 모르는 제목(종목 뉴스 등)만 Claude. haiku·mixed: 전부 Claude (안에서 Haiku·Sonnet 으로 나눈다)"""
    if mode(conf) != "haiku_gemini": return list(titles), []
    hl = _haiku_langs(conf)
    mine = [t for t in titles if t not in lang_of or lang_of.get(t) in hl]
    picked = set(mine)
    return mine, [t for t in titles if t not in picked]


MODE_TEXT = {"haiku_only": "haiku_only (모든 언어 Haiku 전용 · 실패 시 원문 유지)",
             "haiku": "haiku (Haiku + 허용 밖 언어·Haiku 검사 실패는 Sonnet · Sonnet 도 못 하면 제미나이)",
             "haiku_gemini": "haiku_gemini (옛 방식 · Sonnet 안 씀 · 허용 언어 밖은 제미나이)", "mixed": "mixed (② Sonnet 섞음)"}
