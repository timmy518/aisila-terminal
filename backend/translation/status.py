"""번역 처리 현황."""
from translation.cache import TR_CACHE_MAX, _tr_cache
from translation.claude import claude_tr
from translation.continuous import TR_ALWAYS
from translation.retry_policy import TR_CLAUDE_NO_SEC
from translation.engines import TR, _tr_configured


def translation_status(now, conf):
    status = {}
    engines = [name + (" (쉬는 중)" if TR["skip"].get(name, 0) > now else "") for name in _tr_configured(conf)]
    status["번역"] = {"engines": engines or "번역 꺼짐 (선택한 모드에서 사용할 엔진 키 없음)", "last_engine": TR["engine"],
                    "calls": {name: {"calls": v["calls"], "titles": v["titles"], "last_ok_sec": round(now - v["last_ok"]), "counting_for_min": round((now - v["since"]) / 60)} for name, v in TR.get("stats", {}).items()}, "gemini_model": next(iter(TR["model"].values()), None), "cached": len(_tr_cache()), "error": dict(TR["errors"]) or None}
    status["번역"].update({"busy": TR["busy"], "gave_up_1h": sum(1 for until in TR.get("giveup", {}).values() if until > now),  # 엔진을 다 거쳐도 안 돼 한 시간 쉬는 제목 (10-28)
                          "gemini_numbers_off": TR.get("gemini_num_off", 0), "cache_max": TR_CACHE_MAX, "full_save_age_min": round((now - TR.get("saved_at", now)) / 60)})
    if claude_tr:
        status["번역"]["claude"] = claude_tr.status(conf)  # Claude 엔진 이달 사용량·어림 비용 (claude_tr.py, 10-27)
        status["번역"]["claude"]["skip_48h"] = sum(1 for at in list(TR.get("claude_no", {}).values()) if at > now - TR_CLAUDE_NO_SEC)  # Claude 가 못 해 48시간 건너뛰는 제목 (12-03)
    status["상시번역"] = {"enabled": bool(conf.get("translate_always")), "last_run_sec": round(now - TR_ALWAYS["last"]) if TR_ALWAYS["last"] else None,
                      "waiting": TR_ALWAYS["waiting"], "batches_sent": TR_ALWAYS["sent"]}  # 켜고 끄기: data/settings.json의 translate_always
    return status
