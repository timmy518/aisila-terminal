"""번역 요청·진행률 API."""
import threading

from fastapi import APIRouter

from markets.settings import settings
from news.service import NEWS
from translation.cache import _tr_cache
from translation.dispatch import _translate_pending
from translation.engines import TR, _tr_configured

router = APIRouter()

def _untranslated():
    cache = _tr_cache()
    return [t for t in dict.fromkeys(i["title"] for i in (NEWS.get() or []) if i["lang"] != "ko") if t not in cache]


@router.post("/translate")
def request_translation():
    """자동 번역이 안 된 제목만 골라 지금 다시 번역한다. 쉬고 있던 엔진·모델도 깨워서 시도한다 (화면의 번역 버튼)."""
    conf = settings()
    if not _tr_configured(conf):
        return {"ok": False, "message": "번역 엔진이 설정되지 않았습니다 (암호화 볼트)"}
    todo = _untranslated()
    if todo and not TR["busy"]:
        TR["busy"] = True
        TR["skip"].clear(); TR["model_skip"].clear()
        threading.Thread(target=_translate_pending, args=(todo, len(todo)), daemon=True).start()
    return {"ok": True, "busy": TR["busy"], "pending": len(todo)}


@router.get("/translate")
def translation_progress():
    return {"busy": TR["busy"], "pending": len(_untranslated()), "errors": dict(TR["errors"]), "engine": TR["engine"]}
