"""화면에 보이는 소셜 글 번역 대상."""
from translation.service import translations_for


def display_posts(picked, tr):
    shown = picked[:max(0, min(tr, len(picked)))]  # 화면에 띄워진 만큼만 번역 (그 아래는 이미 번역돼 있으면 붙이고, 아니면 원문)
    done = translations_for([i["title"] for i in shown if i["lang"] != "ko"])
    missing = any(i["lang"] != "ko" and i["title"] not in done for i in shown)
    out = [dict(i, ko=done[i["title"]]) if i["lang"] != "ko" and i["title"] in done else i for i in picked]
    return out, missing
