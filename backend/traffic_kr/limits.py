"""교통정보 호출 정책."""

DEFAULT_LIMIT = 60_000
STOP_AT = {"cctv": 0.90, "map": 0.99, "nav": 0.99}  # 쓰는 곳별로 그 API 이달 한도의 몇 %에서 멈추나
WHAT = {"cctv": "CCTV 영상 모으기(연구)", "map": "관제 지도의 레이어", "nav": "길 찾기"}
API_KO = {"trafficInfo": "교통소통정보", "eventInfo": "돌발상황정보", "cctvInfo": "CCTV 화상자료", "bypassFCastInfo": "교통예측정보", "vdsInfo": "차량검지기(VDS)",
          "vmsInfo": "도로전광표지(VMS)", "vslInfo": "가변형 속도제한표지(VSL)", "dangerousCarInfo": "위험물질 운송차량 사고정보", "disasterInfo": "재난상황정보"}
REST = 3600  # 그쪽이 '한도 초과'라고 답한 뒤 쉬는 초
