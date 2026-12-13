"""매크로 탭의 지역별 화면: 한국·일본·중국·유럽·크립토. (미국 화면은 market.py의 /macro 그대로다)

화면(terminal.html의 regionPanel)은 여기서 주는 '칸' 목록을 그대로 그린다. 칸의 종류(kind)와 자료:
  cards  지표 카드        items: [{name, value, note, dir, spark, tip}]
  rows   이름·값·변화 줄   rows: [{name, value, chg, cls, note, spark}]
  perf   수익률 표        cols + rows: [{name, sym, vals}]
  bars   막대 줄          cols + rows: [{name, vals}], unit ('%'면 등락률)
  curve  금리 곡선        points: [{name, now, month}], asof
  gauge  공포·탐욕        groups: [{name, source, score, rating, prev, week, month, parts, why}]
칸마다 출처가 달라 따로 받고, 한 칸이 실패해도 나머지는 나온다 (실패한 칸은 kind가 error, 이유는 error에).

전부 무료 출처다. 열쇠가 필요한 것은 한국은행 ECOS 하나뿐 (data/settings.json의 ecos_key).
어디에도 무료 자료가 없어 넣지 못한 것: 미국 밖의 금리 전망(회의별 확률), 공식 공포·탐욕 지수(미국 주식·크립토뿐),
한국·유럽·홍콩의 변동성 지수(VKOSPI는 KRX가 로그인을 요구, VSTOXX·VHSI는 Yahoo에 없음), 닛케이 VI(닛케이가 자료의 재배포를 금한다고 적어 둠).
변동성 지수가 없는 곳은 지수의 최근 20일 실현 변동성을 대신 보여 준다.
"""
from markets.cache import Cache
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from fastapi import APIRouter, HTTPException

from regional.closes import closes
from regional.korea.live import kr_live
from regional.intraday.overview import region_live
from regional.catalog import REGIONS

router = APIRouter(prefix="/region")
# ---------------------------------------------------------------- 공통: 숫자 글, Yahoo 일별 종가로 만드는 줄들

# ---------------------------------------------------------------- 한국: 한국은행 ECOS(열쇠) + 네이버 + Yahoo

# ---- 한국의 실시간 값 (네이버). 지수·환율·종목은 장중에 몇 초마다 바뀐다. 금리(ECOS)는 하루에 한 번, 경제지표는 달마다라 실시간이 없다

# ---- 일본·중국·유럽의 장중 값. 지수·종목은 구글 파이낸스의 일괄 조회(서버가 미국 지수 실시간에 이미 쓰는 곳, market.py의 _g_quotes), 환율은 서버의 Yahoo 시세(10초 갱신).
# 구글이 시장마다 얼마나 늦게 주는지는 일정하지 않다. 그래서 값마다 그 값의 시각을 같이 받아, 장중인데 2분 넘게 묵은 값이면 이름 옆에 '지연 n분'을 붙인다
# (실시간이라고 써 놓고 늦은 값을 보여 주지 않으려고). 이스트머니의 시세 창구(push2)는 몇 번 부르면 502로 막아서 쓰지 않는다 (2026-10-10 확인)

# ---------------------------------------------------------------- 일본: 재무성(국채 금리) + 이스트머니(물가·실업률) + FRED(일본은행 자산) + Yahoo

# ---------------------------------------------------------------- 중국: 이스트머니(지표·국채 금리) + Yahoo

# ---------------------------------------------------------------- 유럽: 유럽중앙은행(금리 곡선·정책금리·자산·스트레스) + Eurostat(실업률·성장률) + FRED(물가) + Yahoo

# ---------------------------------------------------------------- 크립토

# ---------------------------------------------------------------- 지역별 구성: (칸 이름표, 제목, 너비(6칸 중), 만드는 함수)

# ---------------------------------------------------------------- 이번 주 일정 (ForexFactory 주간 일정을 통화로 거른다) · 미 국채 경매 (TreasuryDirect 공개 API, 열쇠 없음) — 2026-10-11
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


CACHES = {}
LIVE = {"lock": threading.Lock()}  # 지역 -> (만든 때, 장중에 바뀌는 칸들)
LIVE_FN = {"kr": kr_live, "jp": lambda ctx: region_live("jp", ctx), "cn": lambda ctx: region_live("cn", ctx), "eu": lambda ctx: region_live("eu", ctx)}


@router.get("/{name}/live")
def get_region_live(name: str):
    """그 지역 화면을 보고 있는 동안 화면이 몇 초마다 부른다. 장이 열려 있으면 한국 3초·그 밖 5초, 닫혀 있으면 30초 동안은 만들어 둔 것을 그대로 준다 (보는 사람이 여럿이어도 출처로는 한 번만 간다)"""
    if name not in LIVE_FN: raise HTTPException(status_code=404, detail="장중 값이 없는 지역입니다")
    with LIVE["lock"]:
        hit = LIVE.get(name)
        if hit and time.time() - hit[0] < ((3 if name == "kr" else 5) if hit[1]["open"] else 30): return hit[1]
        if name not in LAST_CTX: get_region(name)  # 60일 흐름·실현 변동성에 쓰는 일별 종가가 아직 없으면 한 번 만든다
        data = LIVE_FN[name](LAST_CTX.get(name) or {"px": {}})
        LIVE[name] = (time.time(), data)
        return data


@router.get("/{name}")
def get_region(name: str):
    if name not in REGIONS: raise HTTPException(status_code=404, detail="없는 지역입니다")
    cache = CACHES.get(name) or CACHES.setdefault(name, Cache("매크로 " + REGIONS[name]["name"], lambda: build(name), 300))
    data = cache.get()
    if not data: raise HTTPException(status_code=503, detail="자료를 받지 못했습니다" + (f" ({cache.error})" if cache.error else ""))
    return data
