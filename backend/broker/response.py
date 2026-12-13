"""토스 시각·응답 해석."""
from datetime import datetime, timezone

def safe_json(res):
    try:
        body = res.json()
        return body if isinstance(body, dict) else {}
    except ValueError: return {}


def iso_ms(text):
    """'2026-10-27T05:29:14.000+09:00' → ms (못 읽으면 0)"""
    try:
        parsed = datetime.fromisoformat(str(text))
        if parsed.tzinfo is None:
            parsed = parsed.astimezone()
        delta = parsed - datetime(1970, 1, 1, tzinfo=timezone.utc)
    except (TypeError, ValueError, OverflowError, OSError):
        return 0
    # Keep exact milliseconds even when the binary float falls just below an integer.
    micros = (delta.days * 86400 + delta.seconds) * 1000000 + delta.microseconds
    return micros // 1000 if micros >= 0 else -(abs(micros) // 1000)
