"""번역 재시도 기록."""
from claude_translation.history import note
from claude_translation.numbers import nums_why
from claude_translation.scripts import ok
from claude_translation.state import LOCK, U


def record_retry(title, t, lang, destination):
    form_ok = ok(title, t, strict=True)
    with LOCK:
        U["retries"] += 1
        if form_ok: U["num_haiku"] += 1  # 글자는 괜찮은데 숫자가 안 맞음
    note(f"Haiku→{destination}", title, t, nums_why(title, t, lang) if form_ok else "글자 검사")
