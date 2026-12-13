"""기상 관측값과 풍향 변환."""

def f(x, low=-0.5):
    """숫자로. low 이하(기상청의 '자료 없음' 표시: -9, -99, -999 …)이면 None. 음수가 있을 수 있는 값(기온)은 low를 낮춰 부른다"""
    try: v = float(x)
    except (TypeError, ValueError): return None
    return None if v != v or v <= low else v


def temp(x): return f(x, -90.0)


def turn(wd): return None if wd is None else round((wd + 180) % 360, 1)  # 바람이 불어 가는 쪽 (화살표를 돌릴 각도)
