"""시장 진단의 기술주 쏠림 항목."""
from macro.grades import _grade, scaled


def tech_score(r, k):
    gap = r["QQQ"] - r["SPXT"]
    note = "상승이 기술주에 쏠려 있습니다." if gap > 3 * k else "비기술주가 더 강합니다." if gap < -3 * k else "쏠림은 크지 않습니다."
    return ("tech", "기술 쏠림", _grade(r["SPXT"], scaled(k, -3, -1, 1, 3)),
                  f"기술주(QQQ) {r['QQQ']:+.1f}%, 비기술주(SPXT) {r['SPXT']:+.1f}%. {note}")
