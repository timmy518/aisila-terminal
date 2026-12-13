"""항공 구간의 고도 값 구분."""


def low(p):
    return p[3] == "ground" or (isinstance(p[3], (int, float)) and p[3] < 6000)  # 공항 가까이(낮은 고도)인가
