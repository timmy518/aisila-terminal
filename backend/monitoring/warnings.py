"""기상청 특보 수집."""
import kma as kma_hub
from monitoring.cache import cached
from monitoring.config import conf
from monitoring.records import table
from monitoring.warning_areas import wrn_place
from monitoring.warning_display import warning_rows
from monitoring.warning_records import kma_records

# ================================================================ 한국 기상특보 (기상청 API허브) · 서울 돌발 정보 (서울 열린데이터광장 TOPIS) — 2026-10-11
# 열쇠(kma_key, seoul_key)는 사용자가 settings.json에 넣는다. 둘 다 주소에 열쇠가 들어가므로 오류 글에서 주소를 뺀다 (오류 글은 상태 화면에 나간다).
# 응답 꼴은 열쇠 없이 볼 수 없어 공개 문서대로 짰다 — 열쇠를 넣은 뒤 /status와 화면으로 확인하고 맞출 것
KMA_API = "https://apihub.kma.go.kr/api/typ01/url/"


def kma(path, key, **params):
    """응답 글을 돌려준다 (UTF-8, 안 되면 CP949). 실패하면 상태 코드와 응답 머리를 (열쇠는 지우고) 오류 글에 남긴다"""
    return kma_hub.hub_text("/api/typ01/url/" + path, params, "warn")  # 하루 한도를 세는 길로 부른다 (kma.py). key는 거기서 다시 읽는다


KMA_PATHS = [("wrn_now_data_new.php", {"fe": "f", "tm": "", "disp": "0", "help": "0"}), ("wrn_now_data.php", {"fe": "f", "tm": "", "disp": "0", "help": "1"})]  # 앞의 것부터 시도. 2026-10-12 실제 응답으로 확인: 쉼표로 나뉜 REG_UP,REG_UP_KO,REG_ID,REG_KO,TM_FC,TM_EF,WRN(호우),LVL(주의),CMD(발표),ED_TM
KMA_COLS = ["lon", "lat", "name", "kind", "level", "area", "ts", "from", "cmd"]


def kma_fetch_warnings(key):
    """주소 후보를 차례로 시도해 (주소, 응답 글)을 돌려준다. 전부 실패하면 마지막 오류"""
    last = None
    for path, params in KMA_PATHS:
        try:
            text = kma(path, key, **params)
            if "<html" in text[:300].lower(): raise RuntimeError(f"{path}: 자료 대신 웹 페이지가 왔습니다")
            return path, text
        except RuntimeError as e: last = e
    raise last


def live_kma_warn(q):
    """지금 발효 중인 한국 기상특보 (기상청 API허브). 구역은 이름으로 대략의 자리에 찍고, 같은 자리의 특보는 조금씩 비켜 찍는다. ?raw=1 이면 열쇠를 지운 응답 글을 그대로 (꼴 확인용)"""
    key = conf("kma_key")
    if not key: return table(KMA_COLS, [], need="kma_key")
    if q.get("raw"):
        path, text = kma_fetch_warnings(key)
        return {"cols": [], "rows": [], "path": path, "raw": text[:4000]}
    def make():
        path, text = kma_fetch_warnings(key)
        rows, unplaced = warning_rows(kma_records(text), wrn_place)
        note = "" if rows else "읽은 특보가 없습니다 (발효 중인 특보가 없거나 응답 꼴이 다릅니다 — ?raw=1 로 확인): " + " ".join(text.split())[:160]
        return table(KMA_COLS, rows, unplaced=unplaced, path=path, note=note)
    return cached("kma_warn", 300, make)
