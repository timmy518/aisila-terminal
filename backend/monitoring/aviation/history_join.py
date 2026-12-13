"""항공 이력의 같은 편 연결."""
from monitoring.aviation.history_altitude import low


def join_intervals(legs):
    name = lambda leg: next((p[5] for p in leg if p[5]), "")
    joined = []  # 수신소가 없는 구간에서 끊긴 조각들은 한 비행으로 잇는다: 앞 조각이 높은 데서 끝나고 뒤 조각이 높은 데서 시작하며 편명이 같을 때
    for leg in legs:
        prev = joined[-1] if joined else None
        if prev and not low(prev[-1]) and not low(leg[0]) and leg[0][0] - prev[-1][0] < 14 * 3600 and (not name(prev) or not name(leg) or name(prev) == name(leg)): prev.extend(leg)
        else: joined.append(list(leg))
    return joined
