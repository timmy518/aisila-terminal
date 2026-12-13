"""시장 진단 이력 저장."""
import csv
import os
import threading
from datetime import datetime

from markets.hours import KST
from markets.settings import DATA_DIR

SCORE_FILE = os.path.join(DATA_DIR, "score_history.csv")
SCORE_LOCK = threading.Lock()


def _read_scores():
    if not os.path.exists(SCORE_FILE): return []
    with open(SCORE_FILE, "r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def record_score(score, gauges, breadth, fomc, indicators):
    """거래일마다 한 줄. 같은 날짜가 이미 있으면 덮어쓴다 (장중에는 값이 계속 바뀌고 마감 뒤 값이 남는다)."""
    if not gauges or not gauges.get("asof") or any(not score[p] or len(score[p]["parts"]) < 6 for p in ("d1", "d20")): return
    row = {"date": gauges["asof"], "saved_at": datetime.now(KST).strftime("%Y-%m-%d %H:%M")}
    for period, tag in (("d1", "1d"), ("d20", "20d")):
        row[f"score_{tag}"], row[f"label_{tag}"] = score[period]["total"], score[period]["label"]
        for part in score[period]["parts"]: row[f"{part['key']}_{tag}"] = part["score"]
    for sym, r in gauges["ret"].items():  # 나중에 다시 계산해 볼 수 있게 점수의 근거 수치도 같이 남긴다
        row[f"{sym.lower()}_1d"], row[f"{sym.lower()}_20d"] = r["d1"], r["d20"]
    path = fomc["path"]
    row.update(adv=breadth["adv"], dec=breadth["dec"], above20_pct=breadth["above20"], next_meeting=path[0]["date"],
               rate_now=path[0]["before"], rate_after_4_meetings=path[:4][-1]["after"],
               hy_spread=(indicators or {}).get("hy_spread"), effr=(indicators or {}).get("effr"))
    row = {k: "" if v is None else str(v) for k, v in row.items()}
    try:
        with SCORE_LOCK:
            rows = _read_scores()
            same = lambda a, b: {k: v for k, v in a.items() if k != "saved_at"} == {k: v for k, v in b.items() if k != "saved_at"}
            if any(r.get("date") == row["date"] and same(r, row) for r in rows): return  # 바뀐 게 없으면 쓰지 않는다
            rows = sorted([r for r in rows if r.get("date") != row["date"]] + [row], key=lambda r: r.get("date", ""))
            fields = list(dict.fromkeys(k for r in rows for k in r))
            os.makedirs(DATA_DIR, exist_ok=True)
            with open(SCORE_FILE + ".tmp", "w", encoding="utf-8-sig", newline="") as f:  # 엑셀에서 한글이 깨지지 않게 BOM을 붙인다
                writer = csv.DictWriter(f, fieldnames=fields)
                writer.writeheader()
                writer.writerows(rows)
            os.replace(SCORE_FILE + ".tmp", SCORE_FILE)
    except Exception as e:
        print(f"[market] 진단 점수 기록 실패 ({SCORE_FILE}): {e}")


def score_history():
    try:
        with SCORE_LOCK:
            rows = _read_scores()
        return [{"date": r["date"], "d1": float(r["score_1d"]), "d20": float(r["score_20d"])} for r in rows[-250:]]
    except Exception as e:
        print(f"[market] 진단 점수 기록 읽기 실패: {e}")
        return []
