"""도로 돌발 표시 기간."""


def active_incident(accidents, start, end, now):
    if accidents and (not start or now - start > 2 * 86400 or (end and end < now)): return False
    if not accidents and ((end and end < now) or (not end and now - start > 365 * 86400)): return False  # 끝났거나, 끝나는 때 없이 1년 넘게 남아 있는 것
    return True
