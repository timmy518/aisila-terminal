"""Haiku 후 Sonnet 재번역."""
import time

from claude_translation.batch import review_batch
from claude_translation.budget import _check_cap
from claude_translation.client import _ask
from claude_translation.format import HAIKU_EXTRA
from claude_translation.history import note
from claude_translation.models import HAIKU, SONNET
from claude_translation.modes import _haiku_langs
from claude_translation.numbers import nums_ok
from claude_translation.retry_note import record_retry
from claude_translation.retry_numbers import retry_numbers
from claude_translation.scripts import ok
from claude_translation.state import LOCK, U

def _translate_haiku_sonnet(titles, conf, lang_of, base_prompt, key, fails=None):
    """haiku 방식 (12-03 기본): Haiku 허용 언어·언어 모르는 제목은 Haiku, 언어는 아는데 허용 밖은 Sonnet. Haiku 검사에 걸린 것도 Sonnet.
    Sonnet 도 못 한 것(글자 검사·거절·깨진 답)은 None + fails → market.py 가 제미나이 → Apps Script 로 (그리고 48시간 Claude 를 건너뜀)"""
    hl = _haiku_langs(conf)
    out = [None] * len(titles)
    idx = [i for i, t in enumerate(titles) if t not in lang_of or lang_of.get(t) in hl]
    picked = set(idx)
    sonnet = [i for i in range(len(titles)) if i not in picked]  # 언어는 아는데 Haiku 허용 밖 → 처음부터 Sonnet
    if sonnet:
        with LOCK: U["sonnet_lang"] += len(sonnet)
    herr = error = None
    if idx:
        try:
            got = _ask(HAIKU, base_prompt + HAIKU_EXTRA, [titles[i] for i in idx], key)
        except Exception as e:
            got, herr = None, e  # 호출 자체가 실패 — 검사 실패가 아니고 Sonnet 은 값이 20배라 Haiku 몫은 Sonnet 으로 돌리지 않는다
        if herr is None:
            if got:  # 순서 밀림 판정은 haiku_gemini 와 같다: 느슨한 검사 + 숫자, 3개 이상이고 25% 이상이면 묶음 통째로 Sonnet
                got = review_batch(titles, idx, got, lang_of, "Sonnet", strict=False)
            else: note("Haiku 답 못 씀→Sonnet", f"{len(idx)}개", "", "거절·응답 깨짐·개수 다름")
            for n, i in enumerate(idx):
                t = got[n] if got else None
                if ok(titles[i], t, strict=True) and nums_ok(titles[i], t, lang_of.get(titles[i])): out[i] = t.strip()
                else:
                    sonnet.append(i)
                    if got:
                        record_retry(titles[i], t, lang_of.get(titles[i]), "Sonnet")
    if sonnet:
        try:
            _check_cap(conf)  # 같은 묶음의 Haiku 호출로 이달 상한에 닿았을 수 있다 — Sonnet 을 부르기 전에 한 번 더
            got = _ask(SONNET, base_prompt, [titles[i] for i in sonnet], key)
        except Exception as e:
            got, error = None, e  # 호출 오류·상한 — 일시적이라 fails 에 넣지 않는다
        if error is None:
            again = []  # 글자는 괜찮은데 숫자가 안 맞는 Sonnet 번역 → 생각을 켜고 한 번 더 (mixed 와 같다)
            for n, i in enumerate(sonnet):
                t = got[n] if got else None
                if ok(titles[i], t, strict=False):
                    out[i] = t.strip()
                    if not nums_ok(titles[i], t, lang_of.get(titles[i])): again.append(i)
                else:
                    if fails is not None: fails.add(i)
                    with LOCK: U["sonnet_failed"] += 1
                    note("Sonnet→다음 엔진", titles[i], t, "글자 검사" if got else "거절·응답 깨짐·개수 다름")
            if again:
                error = retry_numbers(titles, again, lang_of, base_prompt, key, out, error)
    err = herr if herr is not None else error
    if err is not None:
        with LOCK: U["last_error"] = f"{time.strftime('%H:%M:%S')} {err}"
        if not any(x is not None for x in out): raise err  # 하나도 못 했으면 엔진 실패로 (market.py 가 잠시 쉬고 제미나이로). 일부라도 했으면 그것은 돌려준다
    with LOCK: U["to_next"] += sum(1 for x in out if x is None)
    return out
