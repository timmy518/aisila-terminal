"""지진과 조위 알림 안내."""
import ioc_tide
import kr_tide
import tsunami_gate
from seismic.alerts.criteria import KR_LAND, KR_SEA

RULES = [f"한국(기상청 재난문자 기준): 육지 규모 {KR_LAND} 이상 · 바다 규모 {KR_SEA} 이상 · 국외 지진은 국내 진도가 있을 때",
         "한국 기상청 지진해일 특보·정보: 경보·주의보는 발효 중인 동안 · 정보는 발표 뒤 30분 안 (해제는 알리지 않음)",
         "일본 기상청 발표: 관측 최대 진도 5약 이상 · 쓰나미 주의보 이상",
         f"한국 해안 조위(국립해양조사원 18곳): 관측소마다 평소 흔들림(상위 0.1%)의 {kr_tide.FACTOR}배를 {kr_tide.RUN_MIN}분 넘게 넘는 곳이 2곳 이상 — 공식 쓰나미 정보가 있으면 1곳",
         f"동아시아 해안 조위(IOC 해수면 감시 — 일본·러시아·부산·사이판): 같은 규칙 ({ioc_tide.FACTOR}배 · {ioc_tide.RUN_MIN}분 · 2곳, 공식 정보가 있으면 1곳)",
         "조위 두 규칙 공통 (2026-11-02): " + tsunami_gate.RULE]
