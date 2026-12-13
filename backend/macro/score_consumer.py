"""시장 진단의 소비 방향 항목."""
from macro.grades import _grade, scaled


def consumer_score(r, k):
    gap = r["XLY"] - r["XLP"]
    note = "위험을 감수하는 쪽으로 기울어 있습니다." if gap > k else "방어적인 쪽으로 기울어 있습니다." if gap < -k else "뚜렷한 쏠림이 없습니다."
    return ("consumer", "소비 방향", _grade(gap, scaled(k, -3, -1, 1, 3)),
                  f"경기소비재(XLY)가 필수소비재(XLP)보다 {gap:+.1f}%p. {note}")
