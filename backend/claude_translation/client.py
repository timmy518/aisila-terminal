"""번역 요청과 응답 처리."""
import json

import requests

from claude_translation.accounting import _count
from claude_translation.files import stopped
from claude_translation.format import SCHEMA
from claude_translation.models import HAIKU
from claude_translation.numbers import prep
from claude_translation.state import LOCK, U

API_URL = "https://api.anthropic.com/v1/messages"


def _ask(model, system, titles, key, careful=False):
    """한 번 부르기 → 번역 목록(개수가 다르거나 거절이면 None). careful: Sonnet 이 생각을 켜고 다시 (숫자가 안 맞을 때)"""
    if stopped(): raise RuntimeError("Claude 사용 중지 (data/claude_off.json)")  # Claude API 를 부르는 곳은 여기 하나 — 스위치가 켜져 있으면 요청을 보내지 않는다 (12-12)
    thinking = {"type": "disabled"} if model == HAIKU else {"type": "adaptive"} if careful else {"type": "between_tools"}  # 보통은 생각 끔 (Sonnet 5.5 는 disabled 대신 between_tools)
    res = requests.post(API_URL, timeout=180 if careful else 120, headers={"x-api-key": key, "anthropic-version": "2026-10-21", "content-type": "application/json"},
                        json={"model": model, "max_tokens": 16000 if careful else 12000, "system": system, "thinking": thinking,
                              "output_config": {"effort": "medium" if careful else "low", "format": {"type": "json_schema", "schema": SCHEMA}},
                              "messages": [{"role": "user", "content": json.dumps([prep(t) for t in titles], ensure_ascii=False)}]})
    if res.status_code != 200: raise RuntimeError(f"HTTP {res.status_code}")  # 열쇠가 섞일 수 있어 본문은 남기지 않는다
    d = res.json()
    _count(model, d.get("usage") or {}, len(titles))
    if d.get("stop_reason") == "refusal":
        with LOCK: U["refusals"] += 1
        return None
    try: out = json.loads("".join(b.get("text", "") for b in d.get("content", []) if b.get("type") == "text"))["translations"]
    except (ValueError, KeyError, TypeError): return None
    return out if isinstance(out, list) and len(out) == len(titles) else None
