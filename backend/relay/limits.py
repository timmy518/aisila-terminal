"""중계 연결 및 대체 조회 한도."""

PER_CONN, IDLE, MAX_SYMS = 100, 60, 900  # 한 연결의 종목 수 · 안 부르면 닫는 초 · 모두 합한 종목 수 상한

GOOGLE_EVERY, GOOGLE_AFTER, GOOGLE_PAIRS = 5, 20, 300  # 초 간격 · Yahoo가 이만큼(초) 못 붙으면 켠다 · 한 번에 보내는 짝 수
