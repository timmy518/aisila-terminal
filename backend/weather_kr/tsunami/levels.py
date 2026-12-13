"""기상청 지진해일 발표 분류."""

TSU_KO = {3: "지진해일경보", 2: "지진해일주의보", 1: "지진해일정보", 0: "지진해일특보 해제"}  # 단계 → 이름 (레이어 색·사건 목록 이름표가 이 이름을 쓴다)
TSU_CAT = (("warn", 3, "경보"), ("adv", 2, "주의보"), ("warn_off", 0, "경보 해제"), ("adv_off", 0, "주의보 해제"))  # 지역 칸 → (단계, 표지 글)


def tsu_level(r):
    """기록 → 단계: 3 경보 · 2 주의보 · 1 정보 · 0 해제. 경보·주의보 지역 칸을 먼저 보고, 비었으면 해제 지역 칸·정보 종류 이름으로"""
    if r.get("warn"): return 3
    if r.get("adv"): return 2
    msg = r.get("msg") or ""
    if "해제" in msg or r.get("warn_off") or r.get("adv_off"): return 0
    if "경보" in msg: return 3
    if "주의보" in msg: return 2
    return 1
