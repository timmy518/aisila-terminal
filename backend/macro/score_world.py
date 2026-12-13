"""시장 진단의 해외 시장 항목."""
from macro.grades import _grade, scaled


def world_score(r, k):
    world = (r["EFA"] + r["EEM"]) / 2
    note = "미국이 해외보다 강합니다." if r["SPY"] - world > k else "해외가 미국보다 강합니다." if r["SPY"] - world < -k else "미국과 해외가 비슷하게 움직입니다."
    return ("global", "글로벌", _grade(world, scaled(k, -3, -1, 1, 3)),
                  f"미국(SPY) {r['SPY']:+.1f}%, 선진국(EFA) {r['EFA']:+.1f}%, 신흥국(EEM) {r['EEM']:+.1f}%. {note}")
