"""Haiku 단독 번역과 다음 엔진 전달."""
import time

from claude_translation.batch import review_batch
from claude_translation.client import _ask
from claude_translation.format import HAIKU_EXTRA
from claude_translation.models import HAIKU
from claude_translation.modes import _haiku_langs
from claude_translation.numbers import nums_ok
from claude_translation.retry_note import record_retry
from claude_translation.scripts import ok
from claude_translation.state import LOCK, U

def _translate_haiku(titles, conf, lang_of, base_prompt, key, fails=None, *, only=False):
    """Haiku 결과를 검사한다. 전용 모드에서는 모든 언어를 받고 실패한 항목은 원문으로 남긴다."""
    destination = "원문 유지" if only else "제미나이"
    out = [None] * len(titles)
    if only:
        idx = range(len(titles))
    else:
        hl = _haiku_langs(conf)
        idx = [i for i, t in enumerate(titles) if t not in lang_of or lang_of.get(t) in hl]
    error = None
    if idx:
        try:
            got = _ask(HAIKU, base_prompt + HAIKU_EXTRA, [titles[i] for i in idx], key)
        except Exception as e:
            got, error = None, e
        if got:  # 묶음 안에서 순서가 밀렸으면 여러 개가 한꺼번에 걸린다 → 그 묶음을 통째로 제미나이로 (멀쩡해 보이는 것도 다른 제목의 번역일 수 있다)
            # 순서 밀림의 신호만 센다: 한글 없음·원문 그대로·외국 글자·깨진 꼴(느슨한 검사) 또는 숫자 불일치. 영어 낱말이 남은 것(엄격 검사)은 밀림이 아니라 그 제목만의 문제라 세지 않는다 (10-28)
            got = review_batch(titles, idx, got, lang_of, destination, strict=False)
        for n, i in enumerate(idx):
            t = got[n] if got else None
            if ok(titles[i], t, strict=True) and nums_ok(titles[i], t, lang_of.get(titles[i])):
                out[i] = t.strip()
            else:
                if error is None and fails is not None: fails.add(i)  # Claude 가 답은 했는데 못 씀 (검사·묶음 통째 버림·거절) — 호출 오류면 아래에서 올린다
                if got:
                    record_retry(titles[i], t, lang_of.get(titles[i]), destination)
    if error is not None:
        with LOCK: U["last_error"] = f"{time.strftime('%H:%M:%S')} {error}"
        raise error  # Claude 가 통째로 안 되면 엔진 실패로 (market.py 가 잠시 쉬고 제미나이로)
    if not only:
        with LOCK: U["to_next"] += sum(1 for x in out if x is None)
    return out
