"""번역 최근 오류 기록."""
import time

from claude_translation.state import LOCK

RECENT = []  # 최근에 걸린 것 30개 (서버 상태 화면에서 본다 — 무엇이 Sonnet·다음 엔진으로 갔는지)


def note(kind, src, out, why=""):
    with LOCK:
        RECENT.append({"at": time.strftime("%H:%M:%S"), "kind": kind, "title": str(src)[:120], "out": str(out or "")[:120], "why": str(why)[:100]})
        del RECENT[:-30]
