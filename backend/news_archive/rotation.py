# """기사 보관 일자 변경."""
# from news_archive.state import STATE


# def rotate(today, day, now, seen):
#     if day != today:  # 날이 바뀌면 그날의 셈을 새로 한다
#         today = STATE["today"] = day
#         STATE.update({"saved": 0, "failed": 0, "skipped": 0, "in_mb": 0.0, "out_mb": 0.0})
#         for old in [k for k, at in seen.items() if now - at > 3 * 86400]: del seen[old]
#     return today
