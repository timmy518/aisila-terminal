"""시장 상태 API."""
import time

from fastapi import APIRouter

import secret_vault
from events.status import calendar_status
from macro.history import SCORE_FILE, score_history
from markets.cache_status import cache_status
from markets.settings import settings
from news.status import feed_status
from research.status import research_status
from streaming.status import stream_status
from translation.status import translation_status

router = APIRouter()

@router.get("/status")
def get_status():
    """소스별 마지막 갱신 시각과 오류. NAS에서 외부 접속이 되는지 확인할 때 쓴다."""
    now = time.time()
    status = cache_status(now)
    status.update(calendar_status(now))
    status.update(translation_status(now, settings()))
    status["점수기록"] = {"file": SCORE_FILE, "rows": len(score_history())}
    from market_jobs import backup
    status["뉴스백업"] = {k: (round(v, 1) if isinstance(v, float) else v) for k, v in backup.STATE.items()} if backup else "게시본에서 원문 수집 중지"  # 국내 뉴스 백업 (news_backup.py). today 뒤의 수는 오늘 치
    status.update(stream_status(now))
    status.update(research_status(now))
    status["보안볼트"] = secret_vault.status()
    status.update(feed_status())
    return status
