# """기사 보관 상태."""

# STATE = {"state": "시작 전", "dir": "", "queue": 0, "today": "", "saved": 0, "failed": 0, "skipped": 0, "in_mb": 0.0, "out_mb": 0.0, "last": "", "last_at": 0.0, "total_saved": 0, "resting": {}, "error": ""}
# HOST_NEXT, HOST_REST, HOST_FAILS = {}, {}, {}  # 사이트 -> 다음에 받아도 되는 때 / 막혀서 쉬는 끝 시각 / 잇달아 연결에 실패한 횟수
# HOST_BLOCKS = {}  # 사이트 -> 잇달아 막힌 횟수. 막힐 때마다 쉬는 시간을 두 배로 늘린다 (30분, 1시간, 2시간 … 길어도 12시간)
