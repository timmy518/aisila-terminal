"""OpenSky 호출 간격."""

OPENSKY = {"left": None}  # 남은 하루 크레딧 (응답 머리말에서 읽는다)


def _pace(fast, token):
    """OpenSky를 얼마나 자주 부를지: 열쇠가 없으면 15분, 있으면 남은 크레딧에 맞춰 fast초부터 차츰 느리게."""
    if not token: return 900
    left = OPENSKY["left"]
    return fast if left is None or left > 2000 else fast * 2 if left > 800 else fast * 5 if left > 200 else 300
