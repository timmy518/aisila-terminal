"""기상청 자료실 응답 보관 공간."""
import threading

LAB_MEM, LAB_LOCK = {}, threading.Lock()  # 방금 받은 응답을 2분 동안 (같은 것을 두 번 부르지 않게: 표로 보고 → 그림으로 다시 볼 때)
