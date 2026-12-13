"""일본 쓰나미 구역 자료와 출처."""
import os

from app_paths import BASE
from coastal.japan.area_file import _read_areas

HERE = BASE
AREAS_FILE = os.path.join(HERE, "atlas_data", "jp_tsunami", "areas.json")

AREAS = {"data": None}


def areas():
    if AREAS["data"] is None:
        data = _read_areas(AREAS_FILE)
        AREAS["data"] = data
    return AREAS["data"]


# 쓰나미 예보구역 출처는 일본 기상청(気象庁) 「津波予報区」 공식 GIS입니다.
# https://www.data.jma.go.jp/developer/gis.html (20240520_AreaTsunami_GIS.zip)
# AISiLa Terminal에서 미귀속 4건을 제외한 66개 구역의 해안선을 연결·단순화하고 작은 폐곡선을 생략했습니다.
# 좌표는 소수 셋째 자리로 반올림하고 표지 위치와 구역 범위를 계산해 JSON으로 변환했습니다.
