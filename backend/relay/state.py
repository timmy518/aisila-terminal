"""중계 시세 공유 상태."""
import threading

LOCK = threading.Lock()
NEWS = threading.Condition()  # 새 값이 들어오면 기다리는 요청을 깨운다
LAST = {}  # 종목 -> [seq, 가격, 장 구분(없으면 None), 시각 ms]
STATE = {"seq": 0, "conns": [], "msgs": 0, "errors": 0, "error": "", "started": 0, "open_at": 0.0}  # started: 살아 있는 연결이 없다가 새로 붙기 시작한 때(want) · open_at: Yahoo 연결이 마지막으로 열려 있던 때
WANTED = {}  # 종목 -> 마지막으로 화면이 부른 때 (구글 예비 경로가 물을 종목)
GOOGLE = {"thread": None, "polls": 0, "rows": 0, "error": "", "exch": None}
EXTRA = {}  # 다른 출처 -> [마지막으로 넣은 때, 넣은 수] (토스 데이마켓 — toss.py)
