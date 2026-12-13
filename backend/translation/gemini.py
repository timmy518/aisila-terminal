"""Gemini 번역 요청."""
import json
import time

import requests

from translation.engines import TR
from translation.prepare import _tr_prep
from translation.prompts import TR_PROMPT

# sec_contact: SEC 공시 직접 조회 때 밝히는 연락 이메일. tipranks_api_key: mcp.tipranks.com에서 받은 열쇠 (애널리스트별 의견 목록)
# 설정한 모델이 없어졌거나 그 모델의 무료 한도가 끝났을 때 차례로 시도한다 (무료 한도는 모델마다 따로)
GEMINI_MODELS = ["gemini-3.5-flash-lite", "gemini-2.5-flash-lite", "gemini-3.1-flash-lite", "gemini-2.5-flash", "gemini-3.5-flash"]


def _translate_gemini(titles, key, model, prompt=None):
    body = {"system_instruction": {"parts": [{"text": prompt or TR_PROMPT}]},
            "contents": [{"parts": [{"text": json.dumps(_tr_prep(titles), ensure_ascii=False)}]}],
            "generationConfig": {"temperature": 0.2, "response_mime_type": "application/json", "maxOutputTokens": 16384}}  # 10-28: 긴 소셜 글 묶음의 응답이 잘려 JSON 이 깨졌다
    # 키는 주소가 아니라 헤더로 보낸다 (오류 메시지에 주소가 찍혀도 키가 새지 않게)
    last = "쓸 수 있는 모델 없음"
    for name in dict.fromkeys([TR["model"].get(model, model), model] + GEMINI_MODELS):
        if TR["model_skip"].get(name, 0) > time.time(): continue
        res = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{name}:generateContent",
                            headers={"x-goog-api-key": key}, json=body, timeout=60)
        if res.status_code in (402, 404, 429):  # 결제 필요(무료 한도 소진) · 없는 모델 · 한도 초과: 이 모델은 쉬게 하고 다음 후보로
            last = f"HTTP {res.status_code}"
            TR["model_skip"][name] = time.time() + (86400 if res.status_code == 404 else 3600)
            continue
        if res.status_code != 200: raise RuntimeError(f"HTTP {res.status_code}")
        TR["model"][model] = name
        try: return json.loads(res.json()["candidates"][0]["content"]["parts"][0]["text"])
        except (ValueError, KeyError, IndexError, TypeError): raise RuntimeError("응답 깨짐")  # 잘린 응답 등 — 엔진을 쉬게 하지 않고 이 묶음만 다음 엔진으로 (아래 _translate_pending)
    raise RuntimeError(last)
