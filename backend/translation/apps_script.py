"""Apps Script 언어별 요청."""
import time

import requests

from translation.prepare import _tr_prep

# 번역 대상은 국내(ko)가 아닌 모든 기사다 (2026-10-26 사용자: "일본 중국 아랍 등등 전세계 매체를 가리지 않아도 돼").
# Apps Script(LanguageApp)는 원문 언어를 알려 줘야 해서 언어별로 묶어 보낸다. 피드의 언어 이름이 구글 번역 코드와 다른 것만 여기 적는다
GAS_LANG = {"zh": "zh-CN", "he": "iw"}  # 10-27 히브리어 추가


def _translate_gas(titles, url, src="en"):
    """구글 Apps Script 웹앱(LanguageApp.translate)에 맡긴다. src: 원문 언어 (한 번에 한 언어만)"""
    res = requests.post(url, json={"texts": _tr_prep(titles), "from": GAS_LANG.get(src, src), "to": "ko"}, timeout=60)
    if res.status_code != 200: raise RuntimeError(f"HTTP {res.status_code}")
    return res.json()["translations"]


def _translate_gas_mixed(titles, url, lang_of):
    """언어가 섞인 묶음(제미나이용으로 만든 것)을 Apps Script가 대신 받을 때: 언어별로 나눠 보내고 원래 차례로 되돌린다"""
    out = {}
    for n, src in enumerate(dict.fromkeys(lang_of.get(t, "en") for t in titles)):
        if n: time.sleep(1)
        part = [t for t in titles if lang_of.get(t, "en") == src]
        got = _translate_gas(part, url, src)
        if not isinstance(got, list) or len(got) != len(part): raise RuntimeError("번역 개수가 원문과 다름")
        out.update(zip(part, got))
    return [out[t] for t in titles]
