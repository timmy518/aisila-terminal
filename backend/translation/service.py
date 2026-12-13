"""화면 번역 요청."""
import threading

from markets.settings import settings
from translation.cache import _tr_cache
from translation.dispatch import _translate_pending
from translation.engines import TR, _tr_configured, _tr_ready

def translations_for(titles):
    """서버 번역이 설정돼 있으면 새 제목을 뒤에서 번역시키고, 지금까지 번역된 것을 돌려준다."""
    conf = settings()
    if not _tr_configured(conf): return {}
    cache = _tr_cache()
    if not TR["busy"] and _tr_ready(conf) and any(t not in cache for t in titles):
        TR["busy"] = True
        threading.Thread(target=_translate_pending, args=(titles,), daemon=True).start()
    return cache
