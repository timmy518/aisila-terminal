"""Finnhub 이상 체결 판정."""

# 마지막 가격으로 치지 않는 체결의 조건 번호 (Finnhub 문서의 체결 조건표): 평균가·현금·파생 연동·순서 밖 보고·익일·가격 변동·이전 기준가·매도자 조건·취소·정정·사후 보고·조건부.
# 이런 것은 지금 시세와 동떨어진 값으로 찍혀 봉에 가짜 꼬리를 만든다
FH_CODES, FH_RECENT = {}, {}  # 체결 조건 번호 -> 받은 수 (상태에서 본다) / 종목 -> 최근 체결가 15개


def _fh_ok(sym, price):
    """시세와 동떨어진 체결(평균가·순서 밖 보고 같은 것)을 거른다: 최근 체결가들의 가운데 값에서 0.5% 넘게 벗어나면 넘기지 않는다.
    진짜 급변이면 몇 건 뒤 가운데 값이 따라가 다시 넘어간다. (조건 번호 목록으로 거르던 것은 정규장 체결의 3분의 2를 버리고 있어서 그만뒀다)"""
    recent = FH_RECENT.setdefault(sym, [])
    mid = sorted(recent)[len(recent) // 2] if len(recent) >= 5 else None
    recent.append(price)
    if len(recent) > 15: del recent[0]
    return mid is None or abs(price / mid - 1) <= 0.005
