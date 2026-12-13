"""소셜 출처별 재조회 순서."""
from social.throttle import SOCIAL_SEND_GAP
from social.turns import turn_delay


def order_by_delay(due):
    # 줄 세우기: 보낼 시각(사이트마다 k번째 × 간격) 순으로 넣어, 간격을 기다리는 블루스카이 일꾼들 뒤에 트루스소셜·블로그가 오래 묶이지 않게
    # (30분 쉰 계정 151곳이 한꺼번에 풀리면 블루스카이만 2분 넘게 줄을 선다)
    turn, keyed = {}, []
    for feed in due:
        delay = turn_delay(feed[1], turn, SOCIAL_SEND_GAP)
        keyed.append((delay, len(keyed), feed))
    return [f for _, _, f in sorted(keyed)]
