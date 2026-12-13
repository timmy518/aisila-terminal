"""Schedule market background work after the application has finished importing."""
from events.service import calendar_data
from markets.names import NAMES
from markets.settings import settings
from macro.daily import _record_daily
from news.service import NEWS
from social.service import SOCIAL
from translation.continuous import _translate_always


backup = None
# # 국내 뉴스 백업은 news_backup.py에 따로 있다. 백업 폴더가 컨테이너에 이어져 있을 때만 돈다 (docker-compose의 볼륨, 기본 /news_backup)
# try:
#     import news_backup as backup
# except Exception as e:
#     backup = None
#     print(f"[market] 뉴스 백업을 켜지 못함: {type(e).__name__}: {e}")

# 랩 탭과 무관하게 백업 사용 여부를 결정한다.


def warm(stop, *loaders):
    for load in loaders:
        if stop.is_set():
            break
        load()


def register(workers):
    workers.add("social-warmup", warm, SOCIAL.get)
    workers.add("market-warmup", warm, NAMES.get, calendar_data, NEWS.get)
    workers.add("daily-score", _record_daily)
    workers.add("continuous-translation", _translate_always)
    if backup is not None:
        workers.add("news-backup", backup.run, NEWS.get, settings)
