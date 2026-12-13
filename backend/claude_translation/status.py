"""번역 방식·사용량 상태."""
from claude_translation.files import stopped
from claude_translation.history import RECENT
from claude_translation.modes import MODE_NOW, MODE_TEXT, mode
from claude_translation.restore import _load
from claude_translation.state import LOCK, U

def status(conf=None):
    selected = mode(conf) if conf is not None else MODE_NOW["mode"]
    with LOCK:
        _load()
        st = {"mode": MODE_TEXT[selected],
              "month": U["month"], "month_usd": round(U["usd"], 4), "models": U["models"],
              "haiku_failed": U["retries"], "haiku_failed_numbers": U["num_haiku"], "to_next_engine": U["to_next"], "refusals": U["refusals"],
              "haiku_batch_redo": U["batch_redo"], "last_error": U["last_error"], "recent": list(RECENT), "stopped": stopped()}
        if U["num_sonnet"] or selected in ("haiku", "mixed"): st["sonnet_numbers"] = {"retried": U["num_sonnet"], "still_off": U["num_left"]}
        if U["sonnet_lang"] or U["sonnet_failed"] or selected == "haiku":  # 12-03: 허용 밖 언어로 Sonnet 에 보낸 제목 · Sonnet 도 못 해 다음 엔진으로 간 제목
            st["sonnet"] = {"lang_outside_haiku": U["sonnet_lang"], "failed_to_next": U["sonnet_failed"]}
        return st
