"""시장 데이터 캐시."""
import json
import os
import threading
import time

from markets.settings import DATA_DIR

# 뉴스 매체가 많아서 호스트별 연결을 넉넉히 유지한다. 상대가 먼저 끊은 연결을 재사용하다 실패하면 한 번 다시 시도
class Cache:
    """TTL 캐시. 만료된 뒤 첫 요청이 직접 갱신한다. 실패하면 기존 값을 돌려주고 재시도 간격을 늘린다."""

    def __init__(self, name, loader, ttl, keep=None):
        self.name, self.loader = name, loader
        self.ttl = ttl if callable(ttl) else (lambda: ttl)
        self.data, self.ts, self.tried, self.wait, self.error = None, 0.0, 0.0, 0, None
        self.lock = threading.Lock()
        # keep = 파일 이름: 받은 값을 디스크에 남겨 두고, 재시작 뒤 출처가 막혀 있어도 그 값을 쓴다 (2026-10-22 — FRED 점검 중 재시작으로 미국 매크로 네 칸이 비었다)
        # saved = 지금 값이 디스크에서 꺼낸 묵은 값이면 그 값을 받은 시각 (새로 받으면 None)
        self.keep, self.saved = keep, None
        if keep:
            try:
                with open(os.path.join(KEEP_DIR, keep), encoding="utf-8") as f: j = json.load(f)
                self.data, self.saved = j["data"], j["ts"]  # ts는 0으로 둬 첫 요청 때 새로 받아 본다
            except (OSError, ValueError, KeyError, TypeError): pass

    def _load(self):
        try:
            self.data, self.ts, self.wait, self.error = self.loader(), time.time(), 0, None
            self.saved = None
            if self.keep:
                try:
                    os.makedirs(KEEP_DIR, exist_ok=True)
                    tmp = os.path.join(KEEP_DIR, self.keep + ".tmp")
                    with open(tmp, "w", encoding="utf-8") as f: json.dump({"ts": self.ts, "data": self.data}, f, ensure_ascii=False)
                    os.replace(tmp, os.path.join(KEEP_DIR, self.keep))
                except (OSError, TypeError, ValueError) as e: print(f"[market] {self.name} 저장 실패: {e}")
        except Exception as e:
            self.wait = min(max(self.wait * 2, 10), 300)  # 차단당하지 않게 10초에서 최대 5분까지 늘린다
            self.error = f"{type(e).__name__}: {e}"
            print(f"[market] {self.name} 갱신 실패: {self.error}")
        self.tried = time.time()

    def stale(self):
        """화면에 알릴 것: 새로 받지 못하고 있으면 {error, saved(디스크 값을 받은 시각 or None)} · 괜찮으면 None"""
        if not self.error: return None
        return {"error": self.error.split(": ", 1)[-1], "saved": self.saved if self.saved is not None else (self.ts or None)}

    def get(self):
        if time.time() - self.ts > self.ttl():
            with self.lock:  # 요청이 겹쳐도 갱신은 한 번만
                now = time.time()
                if now - self.ts > self.ttl() and now - self.tried >= self.wait: self._load()
        return self.data


KEEP_DIR = os.path.join(DATA_DIR, "keep")  # Cache(keep=…)가 마지막으로 받은 값을 두는 곳
