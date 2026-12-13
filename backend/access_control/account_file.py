"""계정 파일 읽기와 저장."""
import json
import os

from access_control.paths import AUTH_FILE, DATA_DIR

SEEN = {"stamp": None, "text": "{}"}  # auth.json을 요청마다 다시 읽지 않게 (바뀐 때만)


def load():
    """파일이 없으면 빈 것. 있는데 읽지 못하면(잠깐 잠김·깨짐) 오류를 그대로 낸다 — 빈 것으로 여기면 계정을 새로 써 버리게 된다"""
    try: st = os.stat(AUTH_FILE)
    except FileNotFoundError: return {}
    stamp = (st.st_mtime_ns, st.st_size)
    if SEEN["stamp"] != stamp:
        with open(AUTH_FILE, "r", encoding="utf-8") as f: text = f.read()
        if not isinstance(json.loads(text), dict): raise ValueError("auth.json")
        SEEN["text"], SEEN["stamp"] = text, stamp
    return json.loads(SEEN["text"])


def save(state):
    os.makedirs(DATA_DIR, exist_ok=True)
    tmp = AUTH_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f: json.dump(state, f, ensure_ascii=False, indent=1)
    os.replace(tmp, AUTH_FILE)
