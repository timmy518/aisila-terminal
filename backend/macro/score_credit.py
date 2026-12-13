"""시장 진단의 신용 지표 항목."""
from macro.grades import _grade, scaled


def credit_score(r, indicators, k):
    gap = r["HYG"] - r["IEF"]
    spread = f" 스프레드는 {indicators['hy_spread']:.2f}%p." if indicators and indicators.get("hy_spread") is not None else ""
    note = "신용 위험을 꺼리지 않는 분위기입니다." if gap > 0.5 * k else "신용 위험을 피하는 움직임이 있습니다." if gap < -0.5 * k else "신용 시장은 잠잠합니다."
    return ("credit", "하이일드", _grade(gap, scaled(k, -1.5, -0.5, 0.5, 1.5)),
                  f"하이일드 채권(HYG)이 국채(IEF)보다 {gap:+.1f}%p.{spread} {note}")
