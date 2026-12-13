"""조위 관측소 알림 후보 선택."""


def candidates(rows, official):
    # 공식 발표 직후 새 관측을 받기 전에는 기존 조위 이상도 함께 센다.
    over = [r for r in rows if r["state"] == "over" or (official and r["state"] == "anom")]
    return over if len(over) >= (1 if official else 2) else []
