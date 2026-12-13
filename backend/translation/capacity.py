"""재시도 제외 목록 크기 제한."""
from translation.retry_policy import TR_CLAUDE_NO_MAX


def limit_rejections(no):
    if len(no) > TR_CLAUDE_NO_MAX:
        for t in sorted(no, key=no.get)[:len(no) - TR_CLAUDE_NO_MAX]: del no[t]
