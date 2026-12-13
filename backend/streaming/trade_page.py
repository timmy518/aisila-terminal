"""체결 내역 페이지 조회."""
from streaming.trades import FH, FH_COND


def get_rows(after):
    with FH_COND:
        first = FH["trades"][0][0] if FH["trades"] else 0
        rows = FH["trades"][max(0, after + 1 - first):][:1500] if FH["trades"] else []
    return rows
