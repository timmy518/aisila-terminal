"""시장 진단의 금리 전망 항목."""
from macro.grades import _grade


def rate_score(fomc):
    path = fomc["path"][:4]
    change = path[-1]["after"] - path[0]["before"]
    direction = "거의 그대로일" if abs(change) < 0.125 else f"{abs(change) * 100:.0f}bp {'오를' if change > 0 else '내릴'}"
    return ("rate", "금리 전망", _grade(-change, [-0.375, -0.125, 0.125, 0.375]),
                  f"선물 시장은 앞으로 회의 {len(path)}번 동안 기준금리가 {direction} 것으로 보고 있습니다.")
