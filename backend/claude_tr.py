"""번역 방식 선택과 외부 인터페이스.

번역 중지 설정과 한도를 확인한 후 선택한 방식에 전달한다.
문자·숫자 검사는 다른 번역 엔진에서도 공유한다.
"""
from claude_translation.budget import _check_cap
from claude_translation.cascade import _translate_haiku_sonnet
from claude_translation.files import stopped
from claude_translation.history import note
from claude_translation.mixed import translate_mixed
from claude_translation.modes import mode, route
from claude_translation.numbers import nums_ok, nums_why, prep
from claude_translation.scripts import ok
from claude_translation.single import _translate_haiku
from claude_translation.status import status

__all__ = ["note", "nums_ok", "nums_why", "ok", "prep", "route", "status", "stopped", "translate"]


def translate(titles, conf, lang_of, market_titles, base_prompt, fails=None):
    """titles 를 번역해 같은 길이의 목록으로. 못 한 것은 None (번역 작업이 다음 엔진으로 넘긴다).
    lang_of: 제목 → 언어 코드 (뉴스·소셜 목록에서) · market_titles: 시장 탭 기사 제목들 (mixed 에서만 쓴다)
    fails: 집합을 주면 Claude 가 답은 했는데 검사·거절·깨진 답으로 못 쓴 제목의 자리(번호)를 넣는다 (12-03 — 번역 작업이 그 제목은 48시간 Claude 를 건너뛴다).
      호출 오류·상한처럼 일시적인 까닭, 옛 방식에서 허용 밖이라 안 보낸 것은 넣지 않는다. mixed 는 넣지 않는다(손대지 않음)"""
    key = _check_cap(conf)
    m = mode(conf)
    if m == "haiku": return _translate_haiku_sonnet(titles, conf, lang_of, base_prompt, key, fails)
    if m in ("haiku_gemini", "haiku_only"):
        return _translate_haiku(titles, conf, lang_of, base_prompt, key, fails, only=m == "haiku_only")
    return translate_mixed(titles, conf, lang_of, market_titles, base_prompt, key)


