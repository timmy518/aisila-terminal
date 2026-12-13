"""소셜 제공처의 요청 제한 표시."""
import time

from social.hosts import _host_val
from social.throttle import SOCIAL_429, SOCIAL_GAP_NOW, SOCIAL_PAUSE, SOCIAL_SEND_GAP


def throttle_status():
    return {h: {"gap": round(max(_host_val(SOCIAL_SEND_GAP, h, 0), SOCIAL_GAP_NOW.get(h, 0.0)), 2), "paused_sec": int(max(0.0, SOCIAL_PAUSE.get(h, 0.0) - time.time())),
                     "429_in_10min": SOCIAL_429.get(h, (0, 0.0))[0] if time.time() - SOCIAL_429.get(h, (0, 0.0))[1] < 600 else 0}
                 for h in sorted(set(SOCIAL_GAP_NOW) | set(SOCIAL_PAUSE))}  # 10-28: 429 로 멈춘 사이트·지금 간격
