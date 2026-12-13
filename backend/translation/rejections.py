"""검사에서 제외된 제목의 재시도 시각."""
from translation.engines import TR
from translation.retry_policy import TR_CLAUDE_NO_SEC


def active_rejections(now):
    no = TR.setdefault("claude_no", {})
    for t in [t for t, at in no.items() if at <= now - TR_CLAUDE_NO_SEC]: del no[t]
    return no
