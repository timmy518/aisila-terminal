"""토스 시각·응답 해석."""
from datetime import datetime

def safe_json(res):
    try:
        body = res.json()
        return body if isinstance(body, dict) else {}
    except ValueError: return {}


def iso_ms(text):
    """'2026-10-27T05:29:14.000+09:00' → ms (못 읽으면 0)"""
    try: return int(datetime.fromisoformat(str(text)).timestamp() * 1000)
    except (TypeError, ValueError): return 0
