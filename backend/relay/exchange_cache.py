"""거래소 대응표 파일 입출력. 수집은 호출자가 결정한다."""
import json
import os


def load_cache(path):
    try:
        with open(path, encoding="utf-8") as stream:
            return json.load(stream)
    except Exception:
        return {}


def save_cache(path, entries):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as stream:
        json.dump(entries, stream)
    os.replace(path + ".tmp", path)
