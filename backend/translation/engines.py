"""번역 엔진 상태·재시도."""
import time

import secret_vault
from translation.claude import claude_tr

TR = {"cache": None, "busy": False, "engine": None, "errors": {}, "skip": {}, "model": {}, "model_skip": {}}  # skip: 엔진 -> 이 시각까지 쉰다, model: 설정한 모델 -> 실제로 된 모델
TR_ENGINES = ((("claude", "claude_api_key"),) if claude_tr else ()) + (("gemini", "gemini_api_key"), ("apps-script", "translate_gas_url"))  # 앞의 것부터 시도 (claude_api_key 를 비우면 Claude 는 빠진다)


def _tr_has(field):
    return secret_vault.has_secret(field)


def _haiku_only(conf):
    return str(conf.get("claude_mode") or "").strip().lower() == "haiku_only"


def _tr_configured(conf):
    return [name for name, field in TR_ENGINES
            if (name == "claude" or not _haiku_only(conf)) and _tr_has(field)
            and not (name == "claude" and claude_tr.stopped())]  # 12-12 사용자 지시: data/claude_off.json 이 있으면 Claude 는 엔진 목록에서 뺀다 (claude_tr.STOP_FILE)


def _tr_ready(conf):
    """설정돼 있고 지금 쉬는 중이 아닌 엔진 이름들."""
    return [name for name in _tr_configured(conf) if TR["skip"].get(name, 0) <= time.time()]


def _tr_fail(name, e):
    # 주소나 키가 섞일 수 있어 예외 내용은 남기지 않는다. 직접 만든 RuntimeError(HTTP 코드 등)만 그대로 쓴다
    label = str(e) if type(e) is RuntimeError else type(e).__name__
    TR["errors"][name] = label
    if label in ("응답 깨짐", "번역 개수가 원문과 다름"): return  # 그 묶음만의 문제 — 엔진은 쉬지 않는다 (10-28: 이것 때문에 제미나이가 5분씩 쉬고 느린 Apps Script 가 다 맡았다)
    TR["skip"][name] = time.time() + (1800 if label in ("HTTP 429", "HTTP 402") else 300)  # 한도 초과·결제 필요면 30분, 그 밖엔 5분 쉰다
    print(f"[market] 번역 실패 ({name}): {label}")


def _tr_ok(name, n):
    TR["engine"] = name
    TR["errors"].pop(name, None)
    stat = TR.setdefault("stats", {}).setdefault(name, {"calls": 0, "titles": 0, "last_ok": 0.0, "since": time.time()})  # 서버가 켜진 뒤의 호출 수 (엔진 쪽 기록과 견줄 때 본다)
    stat["calls"] += 1; stat["titles"] += n; stat["last_ok"] = time.time()
