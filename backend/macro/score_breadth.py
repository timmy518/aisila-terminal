"""시장 진단의 상승 종목 비율."""
from macro.grades import _grade


def breadth_score(breadth, period):
    share = breadth["above20"] if period == "d20" else breadth["adv"] / max(breadth["total"], 1) * 100
    basis = "20거래일 전보다 높습니다" if period == "d20" else "최근 거래일에 올랐습니다"
    return ("breadth", "시장 폭", _grade(share, [30, 45, 55, 70]),
                  f"S&P 500 종목의 {share:.0f}%가 {basis}. 최근 거래일은 상승 {breadth['adv']} · 하락 {breadth['dec']}.")
