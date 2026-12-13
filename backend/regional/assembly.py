"""지역 화면 병렬 조립."""
import time
from concurrent.futures import ThreadPoolExecutor

from regional.catalog import REGIONS
from regional.closes import closes

LAST_CTX = {}  # 지역 -> 마지막으로 받은 Yahoo 일별 종가 (한국의 실시간 칸이 흐름 그림과 실현 변동성에 다시 쓴다)


def build(region):
    spec = REGIONS[region]
    try: px = closes(spec["symbols"], "5d" if region == "crypto" else "1y") if spec["symbols"] else {}
    except Exception as e:
        px = {}
        print(f"[regions] {region} 시세 실패: {type(e).__name__}: {str(e)[:80]}")
    ctx = LAST_CTX[region] = {"px": px}

    def run(item):
        pid, title, width, fn = item
        try: panel = fn(ctx)
        except Exception as e:
            panel = {"kind": "error", "error": f"{type(e).__name__}: {e}"[:160]}
            print(f"[regions] {region}/{pid} 실패: {panel['error']}")
        return {"id": pid, "title": title, "w": width, **panel}

    with ThreadPoolExecutor(max_workers=6) as pool: panels = list(pool.map(run, spec["panels"]))
    if all(p["kind"] == "error" for p in panels): raise RuntimeError("모든 칸을 받지 못함: " + panels[0]["error"])
    return {"region": region, "name": spec["name"], "note": spec["note"], "ts": time.time(), "panels": panels}
