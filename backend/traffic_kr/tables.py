"""교통정보 표의 열 정의."""

VMS_COLS = ["lon", "lat", "name", "road", "dir", "msg", "lines", "id"]
INCIDENT_COLS = ["lon", "lat", "name", "kind", "road", "dir", "lanes", "detail", "ts", "until"]  # atlas.py의 돌발 레이어와 같은 칸 ('사건' 목록이 같은 식으로 읽는다)
