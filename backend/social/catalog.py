"""소셜 계정 목록."""
from social.sources.analysis import OSINT
from social.sources.announcements import ALERT
from social.sources.companies import CORP
from social.sources.figures import FIGURES
from social.sources.finance import FINANCE
from social.sources.media import MEDIA
from social.sources.monitoring import MONITOR
from social.sources.partisan import PARTISAN

FEEDS_SOCIAL = [
    *FIGURES,
    *ALERT,
    *OSINT,
    *MONITOR,
    *FINANCE,
    *CORP,
    *MEDIA,
    *PARTISAN,
]
