"""Bluesky 계정 식별자 저장."""
import json
import os
import threading

from markets.settings import DATA_DIR

BSKY_DID_FILE = os.path.join(DATA_DIR, "bsky_did.json")  # 목록의 이름 -> did. 한 번 받은 계정은 did 로 부른다(이름을 바꿔도 끊기지 않게 — 소셜 창 제안)


def _read_identities(path):
    """Make a complete snapshot or start empty if the local cache is unreadable."""
    try:
        with open(path, encoding="utf-8") as source:
            return dict(json.load(source))
    except (OSError, TypeError, ValueError):
        return {}


BSKY_DID = _read_identities(BSKY_DID_FILE)
BSKY_DID_LOCK = threading.Lock()


def _bsky_did_keep(handle, did):
    if not did or BSKY_DID.get(handle) == did: return
    with BSKY_DID_LOCK:
        BSKY_DID[handle] = did
        try:
            with open(BSKY_DID_FILE + ".tmp", "w", encoding="utf-8") as f: json.dump(BSKY_DID, f, ensure_ascii=False)
            os.replace(BSKY_DID_FILE + ".tmp", BSKY_DID_FILE)
        except Exception as e:
            print("[market] 블루스카이 did 저장 실패:", e)
