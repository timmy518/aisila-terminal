"""관제 탭(실시간 모니터링 지도)의 서버 쪽. market.py가 이 라우터를 끼워 넣어 /api/mkt/atlas/... 이 된다.

레이어 목록과 그리는 방법은 atlas_layers.json에 있다(요청마다 읽으므로 고치면 바로 반영). 여기는 자료를 받아 오는 쪽이다.
- LIVE: 자주 바뀌는 자료. 이름 -> 받는 함수(요청의 물음표 뒤 값들을 dict로 받는다). /atlas/live/이름?...
- SETS: 거의 안 바뀌는 자료. 이름 -> (만드는 함수, 다시 만들기까지의 일수). atlas_data/이름.json에 저장해 두고 그 파일을 내보낸다. /atlas/set/이름
  atlas_data/에 json 파일을 그냥 넣어 두어도 /atlas/set/파일이름 으로 나간다 (서버를 다시 켜지 않고 레이어를 더할 때).
새 출처를 더하려면 함수를 하나 만들어 LIVE나 SETS에 한 줄 넣고, atlas_layers.json에 레이어를 한 줄 적는다.
열쇠가 필요한 출처는 data/settings.json에서 읽는다(KEYS). 열쇠가 비어 있으면 그 출처만 건너뛴다.
점 자료는 {"cols": [...], "rows": [[...]]} 모양으로 내보낸다. 앞의 두 칸은 언제나 경도, 위도."""
import base64
import csv
import html
import io
import json
import math
import os
import re
import socket
import ssl
import struct
import threading
import time
from array import array
from concurrent.futures import ThreadPoolExecutor
import zipfile
import zlib
from datetime import datetime, timedelta, timezone
from urllib.parse import quote, urlparse
from xml.etree import ElementTree as ET

import requests
from fastapi import APIRouter, Body, HTTPException, Request
from fastapi.responses import Response

import kma as kma_hub  # 기상청 API허브: 호출 예산, 대한민국 탭의 기상청 레이어, 자료실 (kma.py)
import its_quota  # 국가교통정보센터 호출의 달 단위 셈과 멈춤 — 지도·길 찾기·CCTV 연구 수집이 열쇠 하나를 같이 쓴다 (its_quota.py, 2026-10-16 · API별 2026-10-17)
import its_feeds  # 국가교통정보센터의 VMS·VSL·재난상황·위험물질 운송차량 사고·교통예측 (its_feeds.py, 2026-10-17 — 길 찾기도 같이 쓴다)

import jp_quake  # 일본 기상청 지진 발표 (jp_quake.py, 2026-10-22)
import jp_tsunami  # 일본 쓰나미: 기상청 경보·주의보·예보 구역 선 · NOAA DART 부표 (jp_tsunami.py, 2026-10-27)
import quake_alerts  # 한국·일본 지진 알림(다른 창에서도) · 한국 탭 일본 기상청 진원 비교 · 일본 지진의 한국 영향 (quake_alerts.py, 2026-10-27)
import kr_tide  # 한국 해안 조위계(국립해양조사원 1분 조위) — 쓰나미 의심 감지 (kr_tide.py, 2026-10-27)
import ioc_tide  # 동아시아 해안 조위계(IOC 해수면 감시 1분 자료, 일본·러시아·부산·사이판 39곳) — 쓰나미 의심 감지 (ioc_tide.py, 2026-10-27)
import secret_vault
router = APIRouter(prefix="/atlas")
BASE = os.path.dirname(os.path.abspath(__file__))
ASSET_DIR = os.path.join(BASE, "atlas_assets")
SET_DIR = os.path.join(BASE, "atlas_data")
SETTINGS_FILE = os.path.join(os.getenv("TERMINAL_DATA_DIR") or os.path.join(BASE, "data"), "settings.json")
BROWSER = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"}
POLITE = {"User-Agent": "AISiLa-terminal/1.0 (personal dashboard)"}
RE_FILE = re.compile(r"^atlas[\w.-]*\.(js|css)$")
# 사용자가 직접 발급해 settings.json에 넣는 무료 열쇠: 이름 -> 무엇이 켜지는지
KEYS = {"aisstream_key": "전 세계 선박", "opensky_client_id": "전 세계 항공 1~2분 간격", "opensky_client_secret": "전 세계 항공 1~2분 간격",
        "its_kr_key": "한국 고속도로·국도 CCTV", "windy_webcams_key": "전 세계 웹캠", "ucdp_token": "분쟁 사건(UCDP)",
        "kma_key": "한국 기상특보 (기상청 API허브)", "seoul_key": "서울 돌발 정보 (서울 열린데이터광장 TOPIS)", "vworld_key": "대한민국 지도 (브이월드)",
        "ioc_slsmf_key": "쓰나미 감시 — 동아시아 해안 조위계 (IOC 해수면 감시 · 2026-10-27 연결, ioc_tide.py)"}
MEM, LOCKS, GUARD, ERRORS, FAILED = {}, {}, threading.Lock(), {}, {}  # 캐시: 이름 -> (받은 시각, 값) · 방금 실패한 것: 이름 -> (시각, 사유)


def conf(name):
    if secret_vault.is_secret_key(name):
        return secret_vault.get_secret(name)
    def read():
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f: return json.load(f)
        except Exception: return {}
    return str(cached("settings", 10, read).get(name) or "").strip()


def fetch(url, timeout=30, headers=None, **kw):
    res = requests.get(url, headers=headers or BROWSER, timeout=timeout, **kw)
    res.raise_for_status()
    return res


def cached(key, ttl, make):
    """ttl초 안에는 받아 둔 값을 준다. 새로 받다가 실패하면 전에 받아 둔 값을 잠시 더 쓴다."""
    with GUARD: lock = LOCKS.setdefault(key, threading.Lock())
    with lock:
        hit, now = MEM.get(key), time.time()
        if hit and now - hit[0] < ttl: return hit[1]
        bad = FAILED.get(key)
        if bad and now - bad[0] < 30 and not hit: raise RuntimeError(bad[1])
        try: value = make()
        except Exception as e:
            ERRORS[key.split(":")[0]] = f"{time.strftime('%H:%M')} {type(e).__name__}: {str(e)[:100]}"
            FAILED[key] = (now, f"{type(e).__name__}: {str(e)[:80]}")
            if len(FAILED) > 300: FAILED.clear()
            if not hit: raise
            MEM[key] = (now - ttl + min(60, ttl), hit[1])
            return hit[1]
        MEM[key] = (now, value)
        ERRORS.pop(key.split(":")[0], None)
        if len(MEM) > 500:
            for old in sorted(MEM, key=lambda k: MEM[k][0])[:120]: del MEM[old]
        return value


def table(cols, rows, **extra): return {"cols": cols, "rows": rows, **extra}
def num(text, default=None):
    try: return float(text)
    except (TypeError, ValueError): return default
def stamp(text, pattern):
    try: return int(datetime.strptime(text, pattern).replace(tzinfo=timezone.utc).timestamp())
    except (TypeError, ValueError): return 0
def rfc_time(text):
    try: return int(datetime.strptime(text.strip()[:25].strip(), "%a, %d %b %Y %H:%M:%S").replace(tzinfo=timezone.utc).timestamp())
    except (AttributeError, ValueError): return 0
def bbox(q):
    try: return [float(q[k]) for k in ("w", "s", "e", "n")]
    except (KeyError, ValueError): return None
def inside(lon, lat, box): return box[1] <= lat <= box[3] and (box[0] <= lon <= box[2] if box[0] <= box[2] else (lon >= box[0] or lon <= box[2]))


# ================================================================ 거의 안 바뀌는 자료 (SETS)
NE = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
def _iso(p): return next((p.get(k) for k in ("ISO_A2", "ISO_A2_EH", "WB_A2") if p.get(k) and p.get(k) != "-99"), "")


KO_SHORT = {"KR": "한국", "KP": "북한", "CN": "중국", "TW": "대만", "AU": "호주", "US": "미국", "GB": "영국", "AE": "아랍에미리트", "ZA": "남아프리카공화국", "CD": "콩고민주공화국", "CG": "콩고공화국", "TR": "튀르키예", "CZ": "체코",
            "RU": "러시아", "VN": "베트남", "LA": "라오스", "SY": "시리아", "IR": "이란", "MM": "미얀마", "DO": "도미니카공화국", "CF": "중앙아프리카공화국", "MK": "북마케도니아", "BA": "보스니아 헤르체고비나"}
def build_countries():
    """나라 표: [두 글자 코드, 세 글자 코드, 한글 이름, 영문 이름, 수도 경도, 수도 위도, 인구, 대륙, 수도 이름]. 수도가 없으면 나라 가운데."""
    caps = {}
    for f in fetch(NE + "ne_10m_populated_places.geojson", timeout=120).json()["features"]:
        p = f["properties"]
        if p.get("ADM0CAP") == 1 and p.get("ADM0_A3") not in caps: caps[p["ADM0_A3"]] = (round(p["LONGITUDE"], 3), round(p["LATITUDE"], 3), p.get("NAME_KO") or p.get("NAME"))
    rows = []
    for f in fetch(NE + "ne_50m_admin_0_countries.geojson", timeout=120).json()["features"]:
        p = f["properties"]
        if not _iso(p): continue
        lon, lat, cap = caps.get(p["ADM0_A3"]) or (round(p.get("LABEL_X") or 0, 3), round(p.get("LABEL_Y") or 0, 3), "")
        rows.append([_iso(p), p["ADM0_A3"], KO_SHORT.get(_iso(p)) or p.get("NAME_KO") or p["NAME"], p.get("NAME_EN") or p["NAME"], lon, lat, int(p.get("POP_EST") or 0), p.get("CONTINENT") or "", cap])
    return table(["iso", "a3", "ko", "en", "lon", "lat", "pop", "continent", "capital"], rows)


def build_countries_poly():
    """나라 경계(색을 칠하는 레이어용). 좌표는 소수 둘째 자리까지."""
    def trim(c): return [round(c[0], 2), round(c[1], 2)] if isinstance(c[0], (int, float)) else [trim(x) for x in c]
    body = fetch(NE + "ne_110m_admin_0_countries.geojson", timeout=120).json()
    return {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"iso": _iso(f["properties"]), "ko": KO_SHORT.get(_iso(f["properties"])) or f["properties"].get("NAME_KO") or f["properties"]["NAME"]},
                                                       "geometry": {"type": f["geometry"]["type"], "coordinates": trim(f["geometry"]["coordinates"])}} for f in body["features"]]}


def build_places():
    """뉴스 제목에서 지명을 찾을 때 쓰는 도시 사전: 수도와 인구 50만 이상."""
    rows = []
    for f in fetch(NE + "ne_10m_populated_places.geojson", timeout=120).json()["features"]:
        p = f["properties"]
        if p.get("ADM0CAP") == 1 or (p.get("POP_MAX") or 0) >= 500000:
            rows.append([round(p["LONGITUDE"], 3), round(p["LATITUDE"], 3), p.get("NAME_EN") or p["NAME"], p.get("NAME_KO") or "", p.get("ISO_A2") or "", int(p.get("POP_MAX") or 0), 1 if p.get("ADM0CAP") == 1 else 0])
    return table(["lon", "lat", "en", "ko", "iso", "pop", "cap"], rows)


def build_airports():
    text = fetch("https://davidmegginson.github.io/ourairports-data/airports.csv", timeout=120).content.decode("utf-8", "replace")
    rows = [[round(float(r["longitude_deg"]), 4), round(float(r["latitude_deg"]), 4), r["name"], r["iata_code"], r["gps_code"] or r["ident"], "L" if r["type"] == "large_airport" else "M", r["iso_country"], r["municipality"]]
            for r in csv.DictReader(io.StringIO(text)) if r["type"] in ("large_airport", "medium_airport") and r["latitude_deg"]]
    return table(["lon", "lat", "name", "iata", "icao", "size", "iso", "city"], rows)


def build_plants():
    text = fetch("https://raw.githubusercontent.com/wri/global-power-plant-database/master/output_database/global_power_plant_database.csv", timeout=120).content.decode("utf-8", "replace")
    rows = [[round(float(r["longitude"]), 3), round(float(r["latitude"]), 3), r["name"], r["primary_fuel"], round(num(r["capacity_mw"], 0)), r["country_long"]] for r in csv.DictReader(io.StringIO(text)) if r["latitude"]]
    return table(["lon", "lat", "name", "fuel", "mw", "country"], rows)


def build_ports():
    def deg(text):
        m = re.match(r"(\d+)\D+(\d+)\D+(\d+)?\D*([NSEW])", text or "")
        return round((int(m.group(1)) + int(m.group(2)) / 60 + int(m.group(3) or 0) / 3600) * (-1 if m.group(4) in "SW" else 1), 4) if m else None
    rows = [[deg(p.get("longitude")), deg(p.get("latitude")), p.get("portName") or "", p.get("countryName") or "", p.get("harborSize") or ""] for p in fetch("https://msi.nga.mil/api/publications/world-port-index?output=json", timeout=120).json()["ports"]]
    return table(["lon", "lat", "name", "country", "size"], [r for r in rows if r[0] is not None and r[1] is not None])


def build_cables():
    # 게시용에서는 웹 지도 내부 자료를 수집하지 않습니다.
    return {"type": "FeatureCollection", "features": []}
    # def trim(c): return [round(c[0], 2), round(c[1], 2)] if isinstance(c[0], (int, float)) else [trim(x) for x in c]
    # body = fetch("https://www.submarinecablemap.com/api/v3/cable/cable-geo.json", timeout=120).json()
    # return {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"name": f["properties"].get("name") or "", "id": f["properties"].get("id") or "", "color": f["properties"].get("color") or "#00bfff"},
    #                                                    "geometry": {"type": f["geometry"]["type"], "coordinates": trim(f["geometry"]["coordinates"])}} for f in body["features"] if f.get("geometry")]}


def build_landing():
    # 게시용에서는 웹 지도 내부 자료를 수집하지 않습니다.
    return table(["lon", "lat", "name"], [])
    # body = fetch("https://www.submarinecablemap.com/api/v3/landing-point/landing-point-geo.json", timeout=120).json()
    # return table(["lon", "lat", "name"], [[round(f["geometry"]["coordinates"][0], 3), round(f["geometry"]["coordinates"][1], 3), f["properties"].get("name") or ""] for f in body["features"] if f.get("geometry")])


def sparql(query):
    res = requests.get("https://query.wikidata.org/sparql", params={"format": "json", "query": query}, headers=POLITE, timeout=120)
    res.raise_for_status()
    return [{k: v["value"] for k, v in b.items()} for b in res.json()["results"]["bindings"]]
def _point(wkt):
    m = re.match(r"Point\(([-\d.]+) ([-\d.]+)\)", wkt or "")
    return (round(float(m.group(1)), 4), round(float(m.group(2)), 4)) if m else None


GOV_KINDS = [("Q245016", "군 기지"), ("Q695850", "공군 기지"), ("Q1324633", "해군 기지"), ("Q192350", "정부 부처"), ("Q481289", "관저"), ("Q66344", "중앙은행"),
             ("Q47913", "정보기관"), ("Q7138926", "의회"), ("Q194188", "우주 기지"), ("Q11691", "증권거래소"), ("Q3917681", "대사관")]
def build_gov():
    """정부·군 시설의 위치 (Wikidata). 종류를 늘리려면 GOV_KINDS에 (Wikidata 번호, 이름)을 더한다."""
    rows, seen = [], set()
    for qid, kind in GOV_KINDS:
        found = sparql("SELECT ?x ?ko ?en ?coord ?iso WHERE { ?x wdt:P31 wd:%s ; wdt:P625 ?coord . OPTIONAL { ?x wdt:P17 ?c . ?c wdt:P297 ?iso } "
                       "OPTIONAL { ?x rdfs:label ?ko FILTER(lang(?ko) = 'ko') } OPTIONAL { ?x rdfs:label ?en FILTER(lang(?en) = 'en') } }" % qid)
        for b in found:
            at, name = _point(b.get("coord")), b.get("ko") or b.get("en")
            if at and name and b["x"] not in seen:
                seen.add(b["x"]); rows.append([at[0], at[1], name, kind, b.get("iso") or "", b["x"].rsplit("/", 1)[1]])
        time.sleep(1.5)
    return table(["lon", "lat", "name", "kind", "iso", "qid"], rows)


MINISTERS = [("Q7330070", "외무장관", 0.7), ("Q2518691", "국방장관", 1.05), ("Q7614320", "재무장관", 1.4)]  # (Wikidata의 직책 종류, 이름, 수도에서 옆으로 비켜 놓을 경도)
def build_people():
    """나라별 국가원수·정부수반과 외무·국방·재무장관 (Wikidata). 자리는 그 나라의 수도. 사람의 실제 위치가 아니다.
    장관은 Wikidata에 끝난 임기가 남아 있는 일이 많아, 지금 정부수반의 취임일보다 먼저 시작한 임기는 싣지 않는다 (그래서 빠지는 나라가 있다)."""
    land = {r[0]: r for r in read_set("countries")["rows"]}
    rows, seen = [], set()
    for prop, role in (("P35", "국가원수"), ("P6", "정부수반")):
        found = sparql("SELECT ?iso ?p ?ko ?en ?img WHERE { ?c wdt:P31 wd:Q3624078 ; wdt:P297 ?iso ; wdt:%s ?p . OPTIONAL { ?p rdfs:label ?ko FILTER(lang(?ko) = 'ko') } "
                       "OPTIONAL { ?p rdfs:label ?en FILTER(lang(?en) = 'en') } OPTIONAL { ?p wdt:P18 ?img } }" % prop)
        for b in found:
            c, key = land.get(b.get("iso")), (b.get("iso"), role, b["p"])
            if not c or key in seen or not (b.get("ko") or b.get("en")): continue
            seen.add(key)
            rows.append([round(c[4] + (0.0 if role == "국가원수" else 0.35), 3), c[5], b.get("ko") or b["en"], role, c[2], c[0], b.get("en") or "", b.get("img") or "", b["p"].rsplit("/", 1)[1]])
        time.sleep(1.5)
    try:
        since = {}  # 나라 -> 지금 정부수반(없으면 국가원수)의 취임일
        for prop in ("P35", "P6"):  # 국가원수의 취임일을 먼저 적고, 정부수반이 있으면 그것으로 덮는다
            latest = {}
            for b in sparql("SELECT ?iso ?start WHERE { ?c wdt:P31 wd:Q3624078 ; wdt:P297 ?iso ; p:%s ?st . ?st pq:P580 ?start . FILTER NOT EXISTS { ?st pq:P582 ?e } }" % prop):
                latest[b["iso"]] = max(latest.get(b["iso"], ""), b["start"])
            since.update(latest)
            time.sleep(1.5)
        for qid, role, shift in MINISTERS:
            best = {}
            for rel, where in (("P279", "P1001"), ("P31", "P1001"), ("P31", "P17")):
                try:
                    found = sparql("SELECT ?iso ?p ?ko ?en ?img ?start WHERE { ?pos wdt:%s wd:%s ; wdt:%s ?c . ?c wdt:P31 wd:Q3624078 ; wdt:P297 ?iso . ?p p:P39 ?st . ?st ps:P39 ?pos ; pq:P580 ?start . "
                                   "FILTER NOT EXISTS { ?st pq:P582 ?e } FILTER NOT EXISTS { ?p wdt:P570 ?d } FILTER(?start > '2016-01-01T00:00:00Z'^^xsd:dateTime) "
                                   "OPTIONAL { ?p rdfs:label ?ko FILTER(lang(?ko) = 'ko') } OPTIONAL { ?p rdfs:label ?en FILTER(lang(?en) = 'en') } OPTIONAL { ?p wdt:P18 ?img } }" % (rel, qid, where))
                except Exception: found = []
                for b in found:
                    if b["iso"] not in best or b["start"] > best[b["iso"]]["start"]: best[b["iso"]] = b
                time.sleep(1.5)
            for iso, b in best.items():
                c = land.get(iso)
                if not c or not (b.get("ko") or b.get("en")) or b["start"][:10] < (since.get(iso) or "9999")[:10]: continue
                rows.append([round(c[4] + shift, 3), c[5], b.get("ko") or b["en"], role, c[2], iso, b.get("en") or "", b.get("img") or "", b["p"].rsplit("/", 1)[1]])
    except Exception as e: print(f"[atlas] 장관 목록을 받지 못함: {type(e).__name__}: {e}")
    return table(["lon", "lat", "name", "role", "country", "iso", "en", "img", "qid"], rows)


def build_cams():
    """기관이 공개한 교통·도로 카메라. kind: img(정지 영상 주소) / hls(영상 주소). 출처를 늘리려면 여기에 묶음을 하나 더한다."""
    rows, errors = [], []
    def source(name, fn):
        try: before = len(rows); fn(); print(f"[atlas] 카메라 {name}: {len(rows) - before}대")
        except Exception as e: errors.append(f"{name} {type(e).__name__}")
    def usa():
        for state, areas in fetch("https://raw.githubusercontent.com/AidanWelch/OpenTrafficCamMap/master/cameras/USA.json", timeout=120).json().items():
            for cams in areas.values():
                for c in cams:
                    if c.get("latitude") and c.get("url"): rows.append([round(float(c["longitude"]), 4), round(float(c["latitude"]), 4), c.get("description") or "", "hls" if c.get("format") == "M3U8" else "img", c["url"], f"미국 {state}", "US"])
    def london():
        for c in fetch("https://api.tfl.gov.uk/Place/Type/JamCam", timeout=60).json():
            extra = {p["key"]: p["value"] for p in c.get("additionalProperties") or []}
            if extra.get("imageUrl") and extra.get("available") != "false": rows.append([round(c["lon"], 4), round(c["lat"], 4), c.get("commonName") or "", "img", extra["imageUrl"], "런던 교통국", "GB"])
    def finland():
        for f in fetch("https://tie.digitraffic.fi/api/weathercam/v1/stations", timeout=60, headers={**BROWSER, "Digitraffic-User": "AISiLa-terminal"}).json()["features"]:
            preset = next((p["id"] for p in f["properties"].get("presets") or [] if p.get("inCollection")), None)
            if preset: rows.append([round(f["geometry"]["coordinates"][0], 4), round(f["geometry"]["coordinates"][1], 4), f["properties"].get("name") or "", "img", f"https://weathercam.digitraffic.fi/{preset}.jpg", "핀란드 교통청", "FI"])
    def hongkong():
        for m in re.finditer(r"<image>(.*?)</image>", fetch("https://static.data.gov.hk/td/traffic-snapshot-images/code/Traffic_Camera_Locations_En.xml", timeout=60).content.decode("utf-8", "replace"), re.S):
            get = lambda tag: (re.search(f"<{tag}>(.*?)</{tag}>", m.group(1), re.S) or [None, ""])[1].strip()
            if get("latitude") and get("url"): rows.append([round(float(get("longitude")), 4), round(float(get("latitude")), 4), get("description"), "img", get("url"), "홍콩 운수서", "HK"])
    def newzealand():
        for c in fetch("https://trafficnz.info/service/traffic/rest/4/cameras/all", timeout=60, headers={**BROWSER, "Accept": "application/json"}).json()["response"]["camera"]:
            if c.get("latitude") and c.get("imageUrl") and str(c.get("offline")).lower() != "true":
                rows.append([round(float(c["longitude"]), 4), round(float(c["latitude"]), 4), c.get("description") or c.get("name") or "", "img", "https://trafficnz.info" + c["imageUrl"], "뉴질랜드 교통청", "NZ"])
    def iceland():
        for c in fetch("https://gagnaveita.vegagerdin.is/api/vefmyndavelar2014_1", timeout=60).json():
            if c.get("Breidd") and c.get("Slod"): rows.append([round(c["Lengd"], 4), round(c["Breidd"], 4), c.get("Skyring") or c.get("Myndavel") or "", "img", c["Slod"], "아이슬란드 도로청", "IS"])
    def canada_bc():
        body = fetch("https://www.drivebc.ca/api/webcams/", timeout=60).json()
        for c in body if isinstance(body, list) else body.get("webcams") or body.get("results") or []:
            at = (c.get("location") or {}).get("coordinates")
            if at and (c.get("links") or {}).get("imageDisplay") and c.get("should_appear", True):
                rows.append([round(at[0], 4), round(at[1], 4), c.get("caption") or c.get("name") or "", "img", "https://www.drivebc.ca" + c["links"]["imageDisplay"].split("?")[0], "캐나다 BC주", "CA"])
    def spain():
        text = fetch("https://nap.dgt.es/datex2/v3/dgt/DevicePublication/camaras_datex2_v36.xml", timeout=120).content.decode("utf-8", "replace")
        for m in re.finditer(r"<(?:\w+:)?device\b.*?</(?:\w+:)?device>", text, re.S):
            get = lambda tag: (re.search(rf"<(?:\w+:)?{tag}>([^<]+)<", m.group(0)) or [None, ""])[1].strip()
            if get("latitude") and get("deviceUrl"):
                rows.append([round(float(get("longitude")), 4), round(float(get("latitude")), 4), " ".join(x for x in (get("roadName"), get("roadDestination")) if x) or "DGT", "img", get("deviceUrl"), "스페인 교통총국", "ES"])
    for name, fn in (("미국", usa), ("런던", london), ("핀란드", finland), ("홍콩", hongkong), ("뉴질랜드", newzealand), ("아이슬란드", iceland), ("캐나다 BC", canada_bc), ("스페인", spain)): source(name, fn)
    if not rows: raise RuntimeError("카메라 목록을 하나도 받지 못함: " + ", ".join(errors))
    return table(["lon", "lat", "name", "kind", "url", "src", "iso"], rows, errors=errors)


RES_KINDS = [("Q211748", "유전"), ("Q12353044", "정유 시설"), ("Q15709854", "LNG 터미널")]
def build_resources():
    """전략 자원: 유전·정유 시설·LNG 터미널과, 여러 언어판 위키에 실릴 만큼 알려진 광산 (Wikidata)."""
    rows, seen = [], set()
    def take(found, kind):
        for b in found:
            at, name = _point(b.get("coord")), b.get("ko") or b.get("en")
            if at and name and b["x"] not in seen:
                seen.add(b["x"]); rows.append([at[0], at[1], name, kind, b.get("iso") or ""])
    base = "?x wdt:P625 ?coord . OPTIONAL { ?x wdt:P17 ?c . ?c wdt:P297 ?iso } OPTIONAL { ?x rdfs:label ?ko FILTER(lang(?ko) = 'ko') } OPTIONAL { ?x rdfs:label ?en FILTER(lang(?en) = 'en') }"
    for qid, kind in RES_KINDS:
        take(sparql("SELECT ?x ?ko ?en ?coord ?iso WHERE { ?x wdt:P31 wd:%s . %s }" % (qid, base)), kind)
        time.sleep(1.5)
    take(sparql("SELECT ?x ?ko ?en ?coord ?iso WHERE { ?x wdt:P31 wd:Q820477 ; wikibase:sitelinks ?n . FILTER(?n >= 3) %s }" % base), "광산")
    return table(["lon", "lat", "name", "kind", "iso"], rows)


def build_embassies():
    """대사관 (OpenStreetMap). 이름은 한글이 있으면 한글."""
    query, body = '[out:json][timeout:170];nwr["diplomatic"="embassy"];out center tags;', None
    for host in ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter", "https://overpass.private.coffee/api/interpreter"):
        try:
            res = requests.post(host, data={"data": query}, headers=POLITE, timeout=200)
            if res.status_code == 200:
                body = res.json(); break
        except Exception: continue
    if not body: raise RuntimeError("OpenStreetMap 조회 서버가 응답하지 않음")
    rows = []
    for e in body.get("elements") or []:
        tags, at = e.get("tags") or {}, e.get("center") or e
        name = tags.get("name:ko") or tags.get("name") or tags.get("name:en")
        if name and at.get("lat") is not None: rows.append([round(at["lon"], 4), round(at["lat"], 4), name, (tags.get("country") or "").upper(), (tags.get("target") or "").upper()])
    return table(["lon", "lat", "name", "from", "in"], rows)


SETS = {"resources": (build_resources, 180), "embassies": (build_embassies, 90), "countries": (build_countries, 90), "countries_poly": (build_countries_poly, 365), "places": (build_places, 365), "airports": (build_airports, 60), "plants": (build_plants, 365),
        "ports": (build_ports, 180), "gov": (build_gov, 30), "people": (build_people, 2), "cams": (build_cams, 3)}
BUILDING = set()


def set_path(name): return os.path.join(SET_DIR, name + ".json")
def make_set(name):
    data = SETS[name][0]()
    os.makedirs(SET_DIR, exist_ok=True)
    with open(set_path(name) + ".tmp", "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(set_path(name) + ".tmp", set_path(name))
def _remake(name):
    try: make_set(name); ERRORS.pop("set " + name, None)
    except Exception as e: ERRORS["set " + name] = f"{time.strftime('%H:%M')} {type(e).__name__}: {str(e)[:100]}"
    finally: BUILDING.discard(name)
def ensure_set(name):
    """파일이 없으면 지금 만들고, 오래됐으면 일단 있는 것을 쓰면서 뒤에서 다시 만든다."""
    path, made = set_path(name), SETS.get(name)
    if not os.path.exists(path):
        if not made: raise HTTPException(status_code=404, detail="없는 자료")
        try: make_set(name)
        except Exception as e: raise HTTPException(status_code=502, detail=f"{name} 자료를 만들지 못했습니다 ({type(e).__name__})")
    elif made and time.time() - os.path.getmtime(path) > made[1] * 86400 and name not in BUILDING:
        BUILDING.add(name)
        os.utime(path, None)  # 실패해도 곧바로 다시 시도하지 않게 시각을 지금으로
        threading.Thread(target=_remake, args=(name,), daemon=True).start()
    return path
def read_set(name):
    path = ensure_set(name)
    def read():
        with open(path, "r", encoding="utf-8") as f: return json.load(f)
    return cached(f"set:{name}:{os.path.getmtime(path)}", 86400, read)


# ================================================================ 항공
AC_COLS = ["lon", "lat", "track", "alt", "gs", "cs", "hex", "type", "reg", "mil", "squawk", "ground", "sanc", "age"]  # age: 그 위치가 몇 초 전의 것인지
SANC_SEEN = {}  # 제재 목록에 있는 등록번호로 지금 날고 있는 항공기: 식별번호 -> (본 시각, 줄, 목록의 내용)
def _ac_rows(planes):
    rows, listed = [], sanctions().get("reg") or {}
    for a in planes:
        if a.get("lat") is None or a.get("lon") is None: continue
        alt, reg = a.get("alt_baro"), a.get("r") or ""
        hit = listed.get(reg.replace("-", "").upper()) if reg else None
        row = [round(a["lon"], 4), round(a["lat"], 4), round(a.get("track") or a.get("true_heading") or 0), 0 if alt == "ground" else int(alt or 0), round(a.get("gs") or 0), (a.get("flight") or "").strip(),
               a.get("hex") or "", a.get("t") or "", reg, 1 if (a.get("dbFlags") or 0) & 1 else 0, a.get("squawk") or "", 1 if alt == "ground" else 0, hit[1] if hit else "", int(a.get("seen_pos") or 0)]
        if hit: SANC_SEEN[row[6]] = (time.time(), row, hit)
        rows.append(row)
    return rows


def _circle(lat, lon, r, flip=False):
    """한 점 둘레의 항공기 (반경 최대 250해리). 두 곳(adsb.lol, adsb.fi)에 번갈아 묻고, 안 되면 다른 쪽에 묻는다."""
    lat, lon = round(lat * 2) / 2, round(lon * 2) / 2  # 가까운 요청끼리 같은 캐시를 쓰게 0.5도 격자에 맞춘다
    def make():
        errors, places = [], [("adsb.lol", f"https://api.adsb.lol/v2/point/{lat}/{lon}/{r}"), ("adsb.fi", f"https://opendata.adsb.fi/api/v2/lat/{lat}/lon/{lon}/dist/{r}")]
        for name, url in (places[::-1] if flip else places):
            try:
                body = fetch(url, timeout=15).json()
                return name, _ac_rows(body.get("ac") or body.get("aircraft") or [])
            except Exception as e: errors.append(f"{name} {type(e).__name__}")
        raise RuntimeError(", ".join(errors))
    return cached(f"flights:{lat}:{lon}:{r}", 8, make)


def _opensky_token():
    cid, secret = conf("opensky_client_id"), conf("opensky_client_secret")
    if not (cid and secret): return None
    def make():
        res = requests.post("https://auth.opensky-network.org/auth/realms/opensky-network/protocol/openid-connect/token",
                            data={"grant_type": "client_credentials", "client_id": cid, "client_secret": secret}, timeout=20)
        res.raise_for_status()
        return res.json()["access_token"]
    return cached("opensky_token:" + cid[:6], 1500, make)


MIL_RANGES = [(0xadf7c8, 0xafffff), (0x43c000, 0x43cfff), (0x3e8000, 0x3ebfff), (0x3f4000, 0x3fbfff), (0x3a8000, 0x3affff), (0x3b0000, 0x3bffff), (0x33ff00, 0x33ffff), (0x350000, 0x37ffff), (0xc20000, 0xc3ffff),
              (0x7cf800, 0x7cfaff), (0x480000, 0x480fff), (0x478100, 0x4781ff), (0x4b7000, 0x4b7fff), (0x738a00, 0x738aff), (0x4b8200, 0x4b82ff), (0x44f000, 0x44ffff), (0x48d800, 0x48d87f), (0x497c00, 0x497cff),
              (0x45f400, 0x45f4ff), (0x468000, 0x4683ff)]  # 미국·영국·독일·프랑스·이탈리아·스페인·캐나다·호주·네덜란드·노르웨이·스위스·이스라엘·튀르키예·벨기에·폴란드·포르투갈·덴마크·그리스
def is_mil(hexid):
    try: n = int(hexid, 16)
    except (TypeError, ValueError): return False
    return any(lo <= n <= hi for lo, hi in MIL_RANGES)
OPENSKY = {"left": None}  # 남은 하루 크레딧 (응답 머리말에서 읽는다)
def _token():
    try: return _opensky_token()
    except Exception: return None
def _opensky(box=None):
    """OpenSky의 지금 위치들. box(서, 남, 동, 북)를 주면 그 범위만 받아 크레딧을 아낀다."""
    token = _token()
    res = fetch("https://opensky-network.org/api/states/all", timeout=45, params={"lamin": box[1], "lomin": box[0], "lamax": box[3], "lomax": box[2]} if box else None,
                headers={**BROWSER, "Authorization": f"Bearer {token}"} if token else None)
    left = str(res.headers.get("X-Rate-Limit-Remaining") or "")
    if left.isdigit(): OPENSKY["left"] = int(left)
    body = res.json()
    at = body.get("time") or int(time.time())
    rows = [[round(s[5], 3), round(s[6], 3), round(s[10] or 0), int((s[7] or 0) * 3.281), round((s[9] or 0) * 1.944), (s[1] or "").strip(), s[0], "", "", 1 if is_mil(s[0]) else 0, s[14] or "", 1 if s[8] else 0, "", max(0, int(at - (s[3] or at)))]
            for s in body.get("states") or [] if s[5] is not None and s[6] is not None]
    return rows, body.get("time") or int(time.time())
def _pace(fast, token):
    """OpenSky를 얼마나 자주 부를지: 열쇠가 없으면 15분, 있으면 남은 크레딧에 맞춰 fast초부터 차츰 느리게."""
    if not token: return 900
    left = OPENSKY["left"]
    return fast if left is None or left > 2000 else fast * 2 if left > 800 else fast * 5 if left > 200 else 300


def live_world(q):
    """전 세계 항공기 한 장 (OpenSky). 열쇠가 없으면 하루 100번 한도라 15분에 한 번, 있으면 30초부터."""
    token = _token()
    ttl = _pace(30, token)
    def make():
        rows, ts = _opensky()
        return table(AC_COLS, rows, source="OpenSky", ts=ts, every=ttl, world=1)
    return {**cached("world", ttl, make), "limit": 30 if token else 12}


def live_flights(q):
    """화면 범위의 항공기. 반경 250해리 원 몇 개로 덮이는 범위는 원으로(10~20초), 그보다 넓으면 OpenSky로 답한다.
    OpenSky 열쇠가 있으면 넓은 화면도 그 범위만 10초 안팎으로 받고, 없으면 원 12개를 넘는 화면은 전 세계 한 장(15분)이 된다."""
    box, token = bbox(q), _token()
    if not box: box = [num(q.get("lon"), 127.0) - 4, num(q.get("lat"), 37.5) - 3, num(q.get("lon"), 127.0) + 4, num(q.get("lat"), 37.5) + 3]
    mid_lat, mid_lon = (box[1] + box[3]) / 2, (box[0] + box[2]) / 2
    wide, tall = (box[2] - box[0]) * 60 * max(0.2, math.cos(math.radians(mid_lat))), (box[3] - box[1]) * 60  # 가로·세로 (해리)
    nx, ny = max(1, math.ceil(wide / 470)), max(1, math.ceil(tall / 470))  # 반경 250해리 원을 가로 nx개, 세로 ny개
    limit = 30 if token else 12
    if box[0] > box[2] or nx * ny > limit: return live_world(q)
    if nx * ny > 6 and token:
        big, ttl = [math.floor(box[0]), math.floor(box[1]), math.ceil(box[2]), math.ceil(box[3])], _pace(10, token)
        def make():
            rows, ts = _opensky(big)
            return table(AC_COLS, rows, source="OpenSky", ts=ts, every=ttl)
        try: return {**cached("skybox:" + ",".join(map(str, big)), ttl, make), "limit": limit}
        except Exception: pass  # 안 되면 아래의 원으로
        if nx * ny > 12: return live_world(q)
    if nx * ny == 1: spots = [(mid_lat, mid_lon, int(min(250, max(40, math.hypot(wide, tall) / 2))))]
    else: spots = [(box[1] + (box[3] - box[1]) * (j + 0.5) / ny, box[0] + (box[2] - box[0]) * (i + 0.5) / nx, 250) for j in range(ny) for i in range(nx)]
    def one(arg):
        try: return _circle(arg[1][0], arg[1][1], arg[1][2], flip=arg[0] % 2 == 1)
        except Exception as e: return "", str(e)[:60]
    with ThreadPoolExecutor(max_workers=4) as pool: got = list(pool.map(one, enumerate(spots)))
    planes, source = {}, ""
    for name, rows in got:
        if isinstance(rows, str): continue
        source = source or name
        for row in rows: planes[row[6]] = row
    if not planes and all(isinstance(rows, str) for _, rows in got): raise RuntimeError(got[0][1])
    return table(AC_COLS, list(planes.values()), source=source, ts=int(time.time()), every=10 if len(spots) <= 2 else 15 if len(spots) <= 6 else 20, limit=limit)


def live_mil(q):
    """위치를 내보내는 군용기 (전 세계). 두 수신망(adsb.lol, adsb.fi)의 군용 목록을 합치고, OpenSky 전 세계 한 장에서 군용 번호 대역인 것을 보탠다.
    군용기 대부분은 위치를 내보내지 않으므로 전 세계를 합쳐도 수백 대다."""
    def make():
        planes, notes = {}, []
        for name, url in (("adsb.lol", "https://api.adsb.lol/v2/mil"), ("adsb.fi", "https://opendata.adsb.fi/api/v2/mil")):
            try:
                body = fetch(url, timeout=20).json()
                rows = _ac_rows(body.get("ac") or body.get("aircraft") or [])
                for r in rows:
                    r[9] = 1; planes.setdefault(r[6], r)
                notes.append(f"{name} {len(rows)}")
            except Exception: pass
        try:
            world, more = cached("world_for_mil", 60, lambda: live_world(q)), 0
            for r in world["rows"]:
                if r[9] and r[6] not in planes:
                    planes[r[6]] = r; more += 1
            notes.append(f"OpenSky +{more}")
        except Exception: pass
        if not planes: raise RuntimeError("군용기 목록을 받지 못함")
        return table(AC_COLS, list(planes.values()), source=" · ".join(notes), ts=int(time.time()))
    return cached("mil", 20, make)


def live_flight(q):
    """항공기 한 대의 기종·등록·운항 구간(adsbdb)과 이번 비행에서 지나온 길(OpenSky). 등록 소유자 이름은 내보내지 않는다."""
    hexid, cs = re.sub(r"[^0-9a-fA-F]", "", q.get("hex", ""))[:6].lower(), re.sub(r"[^A-Za-z0-9]", "", q.get("cs", ""))[:8]
    def make():
        out = {}
        for kind, value in (("aircraft", hexid), ("callsign", cs)):
            if not value: continue
            try: res = requests.get(f"https://api.adsbdb.com/v0/{kind}/{value}", headers=BROWSER, timeout=15)
            except Exception: continue
            body = (res.json().get("response") or {}) if res.status_code == 200 else {}
            if kind == "aircraft" and isinstance(body, dict) and body.get("aircraft"):
                a = body["aircraft"]; out["plane"] = {k: a.get(k) for k in ("type", "icao_type", "manufacturer", "registration", "registered_owner_country_name", "url_photo_thumbnail", "url_photo")}
            if kind == "callsign" and isinstance(body, dict) and body.get("flightroute"):
                r = body["flightroute"]; port = lambda a: {k: (a or {}).get(k) for k in ("iata_code", "name", "municipality", "country_name", "latitude", "longitude")}
                out["route"] = {"airline": (r.get("airline") or {}).get("name"), "from": port(r.get("origin")), "to": port(r.get("destination"))}
        return out
    def path():
        token = _token()
        res = requests.get("https://opensky-network.org/api/tracks/all", params={"icao24": hexid, "time": 0}, headers={**BROWSER, "Authorization": f"Bearer {token}"} if token else BROWSER, timeout=15)
        return [[round(p[2], 4), round(p[1], 4)] for p in (res.json().get("path") or []) if p[1] is not None and p[2] is not None][-600:] if res.status_code == 200 else []
    def photos():  # airport-data.com의 공개 API: 사진 축소판과 찍은 사람, 원본 쪽 주소
        res = requests.get("https://airport-data.com/api/ac_thumb.json", params={"m": hexid.upper(), "n": 6}, headers=BROWSER, timeout=15)
        return [{"img": d.get("image"), "link": d.get("link"), "by": d.get("photographer")} for d in (res.json().get("data") or []) if d.get("image")] if res.status_code == 200 else []
    def detail():  # hexdb.io의 공개 API: 제작사·기종·등록·운항사 부호 (소유자 이름은 싣지 않는다)
        res = requests.get(f"https://hexdb.io/api/v1/aircraft/{hexid}", headers=BROWSER, timeout=15)
        d = res.json() if res.status_code == 200 else {}
        return {"maker": d.get("Manufacturer"), "type": d.get("Type"), "code": d.get("ICAOTypeCode"), "reg": d.get("Registration"), "operator": d.get("OperatorFlagCode")}
    def past(): return {"flights": [{k: v for k, v in leg.items() if k != "path"} for leg in past_legs(hexid)]}
    out = dict(cached(f"flight:{hexid}:{cs}", 3600, make))
    if hexid:
        for field, ttl, fn in (("track", 60, path), ("photos", 86400, photos), ("detail", 86400, detail), ("past", 600, past)):
            try: out[field] = cached(f"{field}:{hexid}", ttl, fn)
            except Exception: pass
    return out


def _trace_day(hexid, back):
    """adsb.lol이 공개하는 기체별 하루치 항적 (ODbL 공개 자료). back 0은 지금까지의 최근 하루, 1 이상은 그만큼 전날(UTC)."""
    day = datetime.now(timezone.utc) - timedelta(days=back)
    url = f"https://globe.adsb.lol/data/traces/{hexid[-2:]}/trace_full_{hexid}.json" if back == 0 else f"https://globe.adsb.lol/globe_history/{day:%Y/%m/%d}/traces/{hexid[-2:]}/trace_full_{hexid}.json"
    try: res = requests.get(url, headers={**BROWSER, "Referer": "https://globe.adsb.lol/"}, timeout=25)
    except Exception: return []
    if res.status_code != 200: return []
    body = res.json()
    base = body.get("timestamp") or 0
    return [(base + p[0], p[1], p[2], p[3], p[6] if len(p) > 6 and isinstance(p[6], int) else 0, ((p[8] or {}).get("flight") or "").strip() if len(p) > 8 and isinstance(p[8], dict) else "") for p in body.get("trace") or [] if p[1] is not None]


def _near_airport(lon, lat):
    """그 자리에서 가장 가까운 공항의 ICAO 부호 (약 25km 안). 없으면 빈 글."""
    def make():
        grid = {}
        for a in read_set("airports")["rows"]: grid.setdefault((round(a[0] * 2), round(a[1] * 2)), []).append(a)
        return grid
    grid, best = cached("airport_grid", 86400, make), None
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for a in grid.get((round(lon * 2) + dx, round(lat * 2) + dy), ()):
                d = math.hypot((a[0] - lon) * math.cos(math.radians(lat)), a[1] - lat)
                if d < 0.23 and (best is None or d < best[0]): best = (d, a[4])
    return best[1] if best else ""


def past_legs(hexid):
    """지난 엿새 동안의 비행을 하나씩 나눈 목록 (새것부터). 각 항목: 출발·도착 공항 부호, 시작·끝 시각, 편명, 지나간 길."""
    def make():
        with ThreadPoolExecutor(max_workers=3) as pool: days = list(pool.map(lambda back: _trace_day(hexid, back), range(6)))
        points, seen = [], set()
        for p in sorted((p for day in days for p in day), key=lambda p: p[0]):
            if int(p[0]) not in seen:
                seen.add(int(p[0])); points.append(p)
        legs, cur = [], []
        for p in points:
            if cur and (p[4] & 2 or p[0] - cur[-1][0] > 1800):  # 항적 파일의 '새 구간' 표시이거나 30분 넘게 끊겼으면 다른 비행
                legs.append(cur); cur = []
            cur.append(p)
        if cur: legs.append(cur)
        low = lambda p: p[3] == "ground" or (isinstance(p[3], (int, float)) and p[3] < 6000)  # 공항 가까이(낮은 고도)인가
        name = lambda leg: next((p[5] for p in leg if p[5]), "")
        joined = []  # 수신소가 없는 구간에서 끊긴 조각들은 한 비행으로 잇는다: 앞 조각이 높은 데서 끝나고 뒤 조각이 높은 데서 시작하며 편명이 같을 때
        for leg in legs:
            prev = joined[-1] if joined else None
            if prev and not low(prev[-1]) and not low(leg[0]) and leg[0][0] - prev[-1][0] < 14 * 3600 and (not name(prev) or not name(leg) or name(prev) == name(leg)): prev.extend(leg)
            else: joined.append(list(leg))
        out, now = [], time.time()
        for leg in joined:
            air = [p for p in leg if p[3] != "ground"]
            if len(air) < 8 or leg[-1][0] - leg[0][0] < 300: continue
            step = max(1, len(leg) // 400)
            out.append({"from": _near_airport(leg[0][2], leg[0][1]) if low(leg[0]) else "", "to": _near_airport(leg[-1][2], leg[-1][1]) if low(leg[-1]) else "", "start": int(leg[0][0]), "end": int(leg[-1][0]),
                        "cs": next((p[5] for p in leg if p[5]), ""), "now": now - leg[-1][0] < 600 and leg[-1][3] != "ground", "path": [[round(p[2], 4), round(p[1], 4)] for p in leg[::step]] + [[round(leg[-1][2], 4), round(leg[-1][1], 4)]]})
        return sorted(out, key=lambda f: -f["start"])[:30]
    return cached(f"legs:{hexid}", 600, make)


def live_track(q):
    """지난 비행 하나의 길: 목록(past_legs)에서 그 시각이 들어 있는 비행을 찾아 준다."""
    hexid, at = re.sub(r"[^0-9a-fA-F]", "", q.get("hex", ""))[:6].lower(), int(num(q.get("time"), 0))
    if not hexid: raise HTTPException(status_code=400, detail="식별번호가 없습니다")
    leg = next((f for f in past_legs(hexid) if f["start"] <= at <= f["end"]), None)
    return {"track": leg["path"] if leg else []}


# ================================================================ 선박
class WebSocket:
    """표준 라이브러리만으로 쓰는 웹소켓 클라이언트 (받기 위주). 압축(permessage-deflate)을 받아들인다."""

    def __init__(self, url, timeout=60):
        u = urlparse(url)
        raw = socket.create_connection((u.hostname, u.port or 443), timeout=timeout)
        self.sock = ssl.create_default_context().wrap_socket(raw, server_hostname=u.hostname)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall((f"GET {(u.path or '/') + ('?' + u.query if u.query else '')} HTTP/1.1\r\nHost: {u.hostname}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\n"
                           "Sec-WebSocket-Version: 13\r\nSec-WebSocket-Extensions: permessage-deflate; client_no_context_takeover\r\n\r\n").encode())
        self.buf, self.parts, self.packed, self.at = b"", [], False, time.time()  # at: 상대에게서 마지막으로 무언가 받은 때
        while b"\r\n\r\n" not in self.buf: self._more()
        head, _, self.buf = self.buf.partition(b"\r\n\r\n")
        lines = head.decode("latin-1").split("\r\n")
        if " 101" not in lines[0]: raise ConnectionError(lines[0])
        ext = next((line.split(":", 1)[1].lower() for line in lines[1:] if line.lower().startswith("sec-websocket-extensions:")), "")
        self.deflate, self.fresh, self.inflater = "permessage-deflate" in ext, "server_no_context_takeover" in ext, zlib.decompressobj(-15)

    def _more(self):
        chunk = self.sock.recv(65536)
        if not chunk: raise ConnectionError("연결이 끊김")
        self.buf += chunk
        self.at = time.time()

    def _take(self, n):
        while len(self.buf) < n: self._more()
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def send(self, data, opcode=1):
        if isinstance(data, str): data = data.encode()
        first = 0x80 | opcode
        if self.deflate and opcode == 1:
            packer = zlib.compressobj(wbits=-15)
            data, first = (packer.compress(data) + packer.flush(zlib.Z_SYNC_FLUSH))[:-4], first | 0x40
        n, mask = len(data), os.urandom(4)
        size = bytes([0x80 | n]) if n < 126 else bytes([0x80 | 126]) + struct.pack(">H", n) if n < 65536 else bytes([0x80 | 127]) + struct.pack(">Q", n)
        self.sock.sendall(bytes([first]) + size + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def recv(self):
        """다음 글 한 통. 상대가 닫으면 None. 소켓에 짧은 제한 시간을 걸어 두었으면 조용할 때 TimeoutError가 나는데, 받던 조각은 되돌려 놓으므로 다시 부르면 이어서 받는다."""
        while True:
            used = []
            def take(n):
                used.append(self._take(n))
                return used[-1]
            try:
                b0, b1 = take(2)
                op, n = b0 & 0x0F, b1 & 0x7F
                if n == 126: n = struct.unpack(">H", take(2))[0]
                elif n == 127: n = struct.unpack(">Q", take(8))[0]
                mask = take(4) if b1 & 0x80 else None
                data = take(n)
            except TimeoutError:
                self.buf = b"".join(used) + self.buf
                raise
            if mask: data = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
            if op == 8: return None
            if op == 9: self.send(data, 10); continue
            if op == 10: continue
            if op in (1, 2): self.parts, self.packed = [data], bool(b0 & 0x40)
            else: self.parts.append(data)
            if b0 & 0x80:
                data, packed = b"".join(self.parts), self.packed
                if packed:
                    if self.fresh: self.inflater = zlib.decompressobj(-15)
                    data = self.inflater.decompress(data + b"\x00\x00\xff\xff")
                return data.decode("utf-8", "replace")

    def close(self):
        try: self.sock.close()
        except Exception: pass


AIS = {"ships": {}, "thread": None, "seen": 0.0, "state": "열쇠 없음", "count": 0, "bad": ""}  # AISStream에서 받은 배: MMSI -> 마지막 상태
SHIP_COLS = ["lon", "lat", "cog", "sog", "name", "type", "mmsi", "dest", "ts", "kind", "sanc"]
def ship_kind(code):  # AIS 선종 번호 -> 묶음 이름
    code = int(code or 0)
    return "어선" if code == 30 else "예인·작업선" if code in (31, 32, 33, 52, 53) else "여객선" if 60 <= code <= 69 else "화물선" if 70 <= code <= 79 else "유조선" if 80 <= code <= 89 else "기타"


AIS_TYPES = ["PositionReport", "StandardClassBPositionReport", "ExtendedClassBPositionReport", "LongRangeAisBroadcastMessage", "ShipStaticData", "StaticDataReport"]
def _ais_take(text):
    m = json.loads(text)
    if m.get("error"): raise PermissionError(str(m["error"])[:80])
    meta, body = m.get("MetaData") or {}, m.get("Message") or {}
    mmsi = meta.get("MMSI")
    if not mmsi: return
    ship = AIS["ships"].setdefault(mmsi, {"name": (meta.get("ShipName") or "").strip()})
    kind = m.get("MessageType")
    p = body.get(kind) or {}
    if kind == "ShipStaticData":
        size = p.get("Dimension") or {}
        ship.update(type=p.get("Type") or 0, dest=(p.get("Destination") or "").strip(), name=(p.get("Name") or ship.get("name") or "").strip(), imo=p.get("ImoNumber") or 0, call=(p.get("CallSign") or "").strip(),
                    length=(size.get("A") or 0) + (size.get("B") or 0), beam=(size.get("C") or 0) + (size.get("D") or 0), draught=p.get("MaximumStaticDraught") or 0)
    elif kind == "StaticDataReport":  # 소형선(B급)의 이름과 선종
        a, b = p.get("ReportA") or {}, p.get("ReportB") or {}
        if (a.get("Name") or "").strip(): ship["name"] = a["Name"].strip()
        if b.get("ShipType"): ship["type"] = b["ShipType"]
        if (b.get("CallSign") or "").strip(): ship["call"] = b["CallSign"].strip()
    else:
        if meta.get("latitude") is None or not (-90 <= meta["latitude"] <= 90) or not (-180 <= meta["longitude"] <= 180): return
        now, cog = time.time(), p.get("Cog") or 0
        ship.update(lat=round(meta["latitude"], 4), lon=round(meta["longitude"], 4), cog=round(cog) if cog < 360 else 0, sog=round(min(p.get("Sog") or 0, 99), 1), t=now)
        if meta.get("ShipName"): ship["name"] = meta["ShipName"].strip()
        if kind == "ExtendedClassBPositionReport":
            if p.get("Type"): ship["type"] = p["Type"]
            if (p.get("Name") or "").strip(): ship["name"] = p["Name"].strip()
        trail = ship.get("trail")  # 지나온 길: 2분에 한 점씩, 많아야 45점 (정수 셋씩: 경도·위도×1만, 시각)
        if ship["sog"] >= 1 and (trail is None or now - trail[-1] >= 120):
            if trail is None: trail = ship["trail"] = array("i")
            trail.extend((int(ship["lon"] * 10000), int(ship["lat"] * 10000), int(now)))
            if len(trail) > 135: del trail[:3]
    AIS["count"] += 1


def _ais_run(key):
    """보는 사람이 있는 동안만 AISStream에 붙어 있는다 (마지막 요청 뒤 30분까지: 다시 열었을 때 바다가 비어 보이지 않게)."""
    wait, dropped = 5, 0
    while time.time() - AIS["seen"] < 1800 and conf("aisstream_key") == key:
        ws, before = None, AIS["count"]
        try:
            ws = WebSocket("wss://stream.aisstream.io/v0/stream")
            ws.send(json.dumps({"APIKey": key, "BoundingBoxes": [[[-90, -180], [90, 180]]], "FilterMessageTypes": AIS_TYPES}))
            AIS["state"], pruned = "받는 중", time.time()
            while time.time() - AIS["seen"] < 1800:
                text = ws.recv()
                if text is None: break
                _ais_take(text)
                wait = 5
                if time.time() - pruned > 300:
                    pruned = time.time()
                    for mmsi in [k for k, s in list(AIS["ships"].items()) if pruned - s.get("t", pruned) > 43200]: AIS["ships"].pop(mmsi, None)  # 12시간 넘게 소식이 없으면 잊는다
        except PermissionError as e:
            AIS["state"], AIS["bad"] = f"열쇠를 받아 주지 않음: {e}", key
            break
        except Exception as e:
            dropped = 0 if AIS["count"] > before else dropped + 1  # 아무것도 못 받고 끊긴 횟수
            AIS["state"] = "붙자마자 끊깁니다 — 열쇠가 맞는지 확인해 주세요" if dropped >= 3 else f"다시 붙는 중 ({type(e).__name__})"
            time.sleep(300 if dropped >= 3 else wait); wait = min(wait * 2, 300)
        finally:
            if ws: ws.close()
    if AIS["state"] == "받는 중": AIS["state"] = "쉬는 중 (보는 사람이 없음)"
    AIS["thread"] = None


def _finland_ships():
    head = {**BROWSER, "Digitraffic-User": "AISiLa-terminal"}
    names = cached("ships_fi_names", 6 * 3600, lambda: {v["mmsi"]: (v.get("name") or "", v.get("shipType") or 0, v.get("destination") or "") for v in fetch("https://meri.digitraffic.fi/api/ais/v1/vessels", timeout=60, headers=head).json()})
    rows, now = [], time.time()
    for f in fetch("https://meri.digitraffic.fi/api/ais/v1/locations", timeout=40, headers=head).json()["features"]:
        p, at, known = f["properties"], f["geometry"]["coordinates"], names.get(f.get("mmsi") or f["properties"].get("mmsi")) or ("", 0, "")
        seen = (p.get("timestampExternal") or 0) / 1000
        if now - seen < 3600: rows.append([round(at[0], 4), round(at[1], 4), round(p.get("cog") or 0), round(p.get("sog") or 0, 1), known[0], known[1], f.get("mmsi") or p.get("mmsi"), known[2], int(seen), ship_kind(known[1]), ""])
    return rows


VF_KIND = {2: "예인·작업선", 3: "여객선", 4: "화물선", 5: "어선", 6: "유조선", 7: "관공선·군함"}  # 우리가 AIS 선종을 아는 배 836척과 맞대어 확인한 값. 0과 1은 레저·미상 등 기타
VF_GATE = {"at": 0.0}
def web_ships(box, zoom):
    # 게시용에서는 웹 지도 내부 자료를 수집하지 않습니다.
    return []
    # """VesselFinder의 공개 지도가 쓰는 주소에서 화면 범위의 배를 받는다 (사용자 지시로 넣은 비공식 통로: 개인·비상업 용도, 로그인이나 봇 검사는 넘지 않는다).
    # 그쪽 지도처럼 화면 범위와 배율을 주면, 배율이 낮을 때는 그쪽에서 추려서 준다. 속도는 오지 않는다.
    # 자료 짜임새(2026-10 확인): 머리 12바이트 뒤로 기록이 이어진다 — 표시 2바이트, 식별번호(MMSI) 4, 위도 4, 경도 4(60만분의 1도), 위치의 나이(분) 1, 이름 길이 1, 이름.
    # 표시 2바이트: 0x2000이 서 있으면 멈춘 배, 아니면 (표시 >> 7) & 63 에 5.625를 곱한 것이 뱃머리 방향. (표시 >> 4) & 7 이 선종(VF_KIND). 방향과 멈춤 표시도 같은 배들의 AIS 침로·속도와 맞는 것을 확인했다.
    # 막히거나 짜임새가 바뀌면 빈 목록을 내고 AIS로 받은 배만 보여 준다. 끄려면 settings.json에 "ships_web": "off"."""
    # box = [math.floor(box[0] * 4) / 4, math.floor(box[1] * 4) / 4, math.ceil(box[2] * 4) / 4, math.ceil(box[3] * 4) / 4]  # 0.25도 격자에 맞춰 가까운 요청끼리 캐시를 같이 쓴다
    # key = f"webships:{zoom}:{','.join(map(str, box))}"
    # def make():
    #     b = [int(v * 600000) for v in box]
    #     res = requests.get(f"https://www.vesselfinder.com/api/pub/mp2?bbox={b[0]},{b[1]},{b[2]},{b[3]}&zoom={zoom}&mmsi=0&show_names=1", headers={**BROWSER, "Referer": "https://www.vesselfinder.com/"}, timeout=20)
    #     if res.status_code != 200 or res.content[:1] == b"<": raise RuntimeError(f"VesselFinder {res.status_code}")
    #     data, rows, i, now = res.content, [], 12, int(time.time())
    #     while i + 16 <= len(data):
    #         flags, mmsi, lat, lon, age, n = struct.unpack(">HIiiBB", data[i:i + 16])
    #         name = data[i + 16:i + 16 + n].decode("utf-8", "replace").strip()
    #         i += 16 + n
    #         if not (-54000000 <= lat <= 54000000 and -108000000 <= lon <= 108000000): raise RuntimeError("VesselFinder 자료 짜임새가 바뀜")
    #         rows.append([round(lon / 600000, 4), round(lat / 600000, 4), 0 if flags & 0x2000 else round(((flags >> 7) & 63) * 5.625), "", name, 0, mmsi, "", now - age * 60, VF_KIND.get((flags >> 4) & 7, "기타"), ""])
    #     return rows
    # hit = MEM.get(key)
    # if not (hit and time.time() - hit[0] < 60):
    #     if time.time() - VF_GATE["at"] < 2: return hit[1] if hit else []  # 지도를 연달아 옮길 때 그쪽을 두드리지 않게, 2초에 한 번만 새로 받는다
    #     VF_GATE["at"] = time.time()
    # return cached(key, 60, make)


def live_ships(q):
    """배의 위치. 열쇠 없이는 핀란드 근해(Digitraffic)뿐이고, aisstream_key가 있으면 전 세계 흐름을 받아 둔다."""
    key, box, now, rows = conf("aisstream_key"), bbox(q), time.time(), {}
    AIS["seen"] = now
    if key and key != AIS["bad"] and not AIS["thread"]:
        AIS["thread"] = threading.Thread(target=_ais_run, args=(key,), daemon=True)
        AIS["thread"].start()
    try:
        for r in cached("ships_fi", 60, _finland_ships): rows[r[6]] = r
    except Exception: pass
    for mmsi, s in list(AIS["ships"].items()):
        if "lat" in s and now - s["t"] < 5400: rows[mmsi] = [s["lon"], s["lat"], s.get("cog", 0), s.get("sog", 0), s.get("name", ""), s.get("type", 0), mmsi, s.get("dest", ""), int(s["t"]), ship_kind(s.get("type")), next((h[1] for h in [ship_listed(mmsi, s.get("imo"))] if h and heavy(h[1])), "")]
    web = 0
    # if box and box[0] <= box[2] and conf("ships_web").lower() != "off":  # 화면 범위가 있을 때만: 수신소가 없는 바다(한국 근해 등)를 상업 추적 사이트의 자료로 채운다
    #     try:
    #         for r in web_ships(box, int(min(14, max(3, round(num(q.get("z"), 6)) + 1)))):
    #             if r[6] not in rows:
    #                 hit = ship_listed(r[6], None)
    #                 rows[r[6]] = r[:10] + [hit[1] if hit and heavy(hit[1]) else ""]
    #                 web += 1
    #     except Exception: pass
    found = [r for r in rows.values() if not box or inside(r[0], r[1], box)]
    if len(found) > 40000:
        found.sort(key=lambda r: -r[8]); found = found[:40000]
    return table(SHIP_COLS, found, total=len(rows), shown=len(found), stream=AIS["state"] if key else "열쇠 없음 (핀란드 근해만)", web=web, every=15 if len(found) <= 2000 else 30 if len(found) <= 8000 else 60)


RISK_KO = {"sanction": "제재", "mare.shadow": "그림자 선단", "mare.detained": "억류 이력", "reg.warn": "규제 경고", "poi": "관심 대상"}
def build_sanctions():
    """제재·감시 대상 선박과 항공기 (OpenSanctions, 비상업 이용). 선박은 MMSI와 IMO 번호로, 항공기는 등록번호로 찾는다."""
    risk = lambda text: " · ".join(RISK_KO.get(r, r) for r in (text or "").split(";") if r)
    mmsi, imo, reg = {}, {}, {}
    for r in csv.DictReader(io.StringIO(fetch("https://data.opensanctions.org/datasets/latest/maritime/maritime.csv", timeout=180).content.decode("utf-8", "replace"))):
        if r.get("type") != "VESSEL" or not r.get("risk"): continue
        entry = [r.get("caption") or "", risk(r["risk"]), r.get("url") or "", (r.get("flag") or "").upper()]
        if r.get("mmsi"): mmsi[r["mmsi"].strip()] = entry
        if r.get("imo"): imo[re.sub(r"\D", "", r["imo"])] = entry
    try:  # 항공기: 제재 목록 전체(큰 파일)를 흘려 읽으며 비행기만 고른다
        with requests.get("https://data.opensanctions.org/datasets/latest/sanctions/targets.simple.csv", headers=BROWSER, timeout=300, stream=True) as res:
            res.raise_for_status()
            for r in csv.DictReader(line.decode("utf-8", "replace") for line in res.iter_lines()):
                if r.get("schema") != "Airplane": continue
                for token in re.split(r"[;,\s]+", " ".join((r.get("name") or "", r.get("aliases") or "", r.get("identifiers") or ""))):
                    token = token.strip().upper()
                    if re.match(r"^[A-Z0-9]{1,3}-?[A-Z0-9]{2,6}$", token) and re.search(r"[A-Z]", token) and re.search(r"\d|-", token):
                        reg[token.replace("-", "")] = [r.get("name") or token, "제재", "https://www.opensanctions.org/entities/" + (r.get("id") or "")]
    except Exception as e: print(f"[atlas] 제재 항공기 목록을 받지 못함: {type(e).__name__}")
    return {"mmsi": mmsi, "imo": imo, "reg": reg}
SETS["sanctions"] = (build_sanctions, 7)
def sanctions():
    try: return read_set("sanctions")
    except Exception: return {}
def heavy(risk): return any(word in (risk or "") for word in ("제재", "그림자", "관심"))
def ship_listed(mmsi, imo):
    data = sanctions()
    return (data.get("mmsi") or {}).get(str(mmsi)) or ((data.get("imo") or {}).get(str(imo)) if imo else None)


def live_ship(q):
    """배 한 척의 정적 정보와 지나온 길 (AISStream으로 받아 둔 것), 제재·감시 목록에 있는지."""
    mmsi = int(num(q.get("mmsi"), 0))
    s = AIS["ships"].get(mmsi)
    if not s: return {"mmsi": mmsi}
    trail, hit = s.get("trail") or [], ship_listed(mmsi, s.get("imo"))
    return {"mmsi": mmsi, "name": s.get("name"), "imo": s.get("imo"), "call": s.get("call"), "length": s.get("length"), "beam": s.get("beam"), "draught": s.get("draught"), "dest": s.get("dest"),
            "trail": [[trail[i] / 10000, trail[i + 1] / 10000] for i in range(0, len(trail), 3)], "listed": {"name": hit[0], "risk": hit[1], "link": hit[2]} if hit else None}


def live_sanctioned(q):
    """제재·감시 목록에 있는 배와 항공기 가운데 지금 위치를 내보내고 있는 것. 배는 선박 흐름(열쇠)이 있어야 잡힌다."""
    now, rows, data = time.time(), [], sanctions()
    for mmsi, s in list(AIS["ships"].items()):
        if "lat" not in s or now - s["t"] > 7200: continue
        hit = ship_listed(mmsi, s.get("imo"))
        if hit and heavy(hit[1]): rows.append([s["lon"], s["lat"], s.get("name") or hit[0], hit[1], "선박", int(s["t"]), hit[2], s.get("dest", ""), str(mmsi)])
    for hexid, (seen, row, hit) in list(SANC_SEEN.items()):
        if now - seen > 1800: SANC_SEEN.pop(hexid, None)
        else: rows.append([row[0], row[1], row[5] or row[8], hit[1], "항공기", int(seen), hit[2], row[8], hexid])
    return table(["lon", "lat", "name", "risk", "what", "ts", "link", "note", "id"], rows, known={"ships": len(data.get("mmsi") or {}) + len(data.get("imo") or {}), "planes": len(data.get("reg") or {})}, stream=AIS["state"])


def live_dark(q):
    """움직이던 배 가운데 1~12시간째 소식이 없는 것의 마지막 자리. 수신소 범위를 벗어난 배도 섞인다 (위성 탐지 자료가 아니다)."""
    now, box, rows = time.time(), bbox(q), []
    for mmsi, s in list(AIS["ships"].items()):
        if "lat" not in s or s.get("sog", 0) < 3 or not 3600 <= now - s["t"] <= 43200: continue
        if not box or inside(s["lon"], s["lat"], box): rows.append([s["lon"], s["lat"], s.get("name", ""), ship_kind(s.get("type")), mmsi, int(s["t"]), s.get("sog", 0), s.get("cog", 0), s.get("dest", "")])
    rows.sort(key=lambda r: -r[5])
    return table(["lon", "lat", "name", "kind", "mmsi", "ts", "sog", "cog", "dest"], rows[:3000], stream=AIS["state"])


def live_hot_ports(q):
    """항구 둘레(약 7해리)에 있는 배의 수. 선박 흐름(열쇠)으로 받아 둔 것을 센다."""
    now, grid = time.time(), {}
    for s in list(AIS["ships"].values()):
        if "lat" in s and now - s["t"] < 2700: grid.setdefault((round(s["lon"] * 4), round(s["lat"] * 4)), []).append(s)
    rows = []
    for p in read_set("ports")["rows"]:
        gx, gy, near, still = round(p[0] * 4), round(p[1] * 4), 0, 0
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for s in grid.get((gx + dx, gy + dy), ()):
                    if abs(s["lat"] - p[1]) < 0.12 and abs(s["lon"] - p[0]) < 0.12 / max(0.2, math.cos(math.radians(p[1]))): near += 1; still += s.get("sog", 0) < 0.5
        if near >= 5: rows.append([p[0], p[1], p[2], p[3], near, still])
    rows.sort(key=lambda r: -r[4])
    return table(["lon", "lat", "name", "country", "ships", "stopped"], rows[:250], stream=AIS["state"])


def live_hot_airports(q):
    """공항 둘레 25해리 안에서 1만 피트 아래로 떠 있는 항공기 수와 땅에 있는 수 (전 세계 한 장으로 센다)."""
    world = live_world(q)
    def make():
        grid = {}
        for r in world["rows"]:
            if r[11] or r[3] < 10000: grid.setdefault((round(r[0]), round(r[1])), []).append(r)
        rows = []
        for a in read_set("airports")["rows"]:
            gx, gy, air, ground, wide = round(a[0]), round(a[1]), 0, 0, 0.42 / max(0.2, math.cos(math.radians(a[1])))
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for r in grid.get((gx + dx, gy + dy), ()):
                        if abs(r[1] - a[1]) < 0.42 and abs(r[0] - a[0]) < wide:
                            if r[11]: ground += abs(r[1] - a[1]) < 0.06
                            else: air += 1
            if air + ground >= 4: rows.append([a[0], a[1], a[2], a[3] or a[4], air, ground, air + ground])
        rows.sort(key=lambda r: -r[6])
        return table(["lon", "lat", "name", "iata", "air", "ground", "n"], rows[:200], ts=world.get("ts"), every=max(60, world.get("every") or 60))
    return cached(f"hot_airports:{world.get('ts')}", 600, make)


# ================================================================ 위성
SAT_GROUPS = {"stations", "visual", "gps-ops", "galileo", "beidou", "glo-ops", "weather", "resource", "military", "starlink", "oneweb", "geo", "science"}
def live_sats(q):
    """위성 궤도 요소 (CelesTrak). 묶음마다 3시간에 한 번만 받고 파일로도 남겨, 서버를 다시 켜거나 CelesTrak이 막혀도 받아 둔 것으로 그린다 (궤도 요소는 며칠은 쓸 만하다)."""
    group = q.get("group", "stations")
    if group not in SAT_GROUPS: raise HTTPException(status_code=400, detail="없는 위성 묶음")
    path = os.path.join(SET_DIR, f"tle_{group}.json")
    def saved():
        with open(path, "r", encoding="utf-8") as f: return json.load(f)
    def make():
        age = time.time() - os.path.getmtime(path) if os.path.exists(path) else None
        if age is not None and age < 3 * 3600: return saved()
        try:
            lines = [line.rstrip() for line in fetch(f"https://celestrak.org/NORAD/elements/gp.php?GROUP={group}&FORMAT=tle", timeout=30).text.splitlines() if line.strip()]
            data = {"group": group, "ts": int(time.time()), "tle": [[lines[i].strip(), lines[i + 1], lines[i + 2]] for i in range(0, len(lines) - 2, 3) if lines[i + 1].startswith("1 ") and lines[i + 2].startswith("2 ")]}
            if not data["tle"]: raise RuntimeError("빈 응답")
            os.makedirs(SET_DIR, exist_ok=True)
            with open(path + ".tmp", "w", encoding="utf-8") as f: json.dump(data, f)
            os.replace(path + ".tmp", path)
            return data
        except Exception as e:
            ERRORS["sats"] = f"{time.strftime('%H:%M')} {group}: {type(e).__name__} (받아 둔 것으로 그림)" if age is not None else f"{time.strftime('%H:%M')} {group}: {type(e).__name__}"
            if age is None: raise
            return {**saved(), "old": True}
    return cached(f"sats:{group}", 3600, make)


def live_launches(q):
    def make():
        rows = []
        for r in fetch("https://ll.thespacedevs.com/2.2.0/launch/upcoming/?limit=25", timeout=40).json().get("results") or []:
            pad = r.get("pad") or {}
            if num(pad.get("latitude")) is None: continue
            rows.append([round(float(pad["longitude"]), 3), round(float(pad["latitude"]), 3), r.get("name") or "", (r.get("status") or {}).get("name") or "", stamp((r.get("net") or "")[:19], "%Y-%m-%dT%H:%M:%S"),
                         (pad.get("location") or {}).get("name") or pad.get("name") or "", (r.get("launch_service_provider") or {}).get("name") or "", ((r.get("mission") or {}).get("description") or "")[:300]])
        return table(["lon", "lat", "name", "status", "ts", "place", "who", "text"], rows)
    return cached("launches", 3600, make)


# ================================================================ 재난·환경
def live_quakes(q):
    def make():
        rows = [[round(f["geometry"]["coordinates"][0], 3), round(f["geometry"]["coordinates"][1], 3), f["properties"].get("mag") or 0, f["properties"].get("place") or "", int((f["properties"].get("time") or 0) / 1000),
                 f["properties"].get("url") or "", round(f["geometry"]["coordinates"][2] or 0), f["properties"].get("tsunami") or 0]
                for f in fetch("https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/2.5_day.geojson").json()["features"]]
        return table(["lon", "lat", "mag", "name", "ts", "link", "depth", "tsunami"], rows)
    return cached("quakes", 300, make)


EONET_KO = {"wildfires": "산불", "volcanoes": "화산", "severeStorms": "폭풍", "seaLakeIce": "빙산·해빙", "floods": "홍수", "drought": "가뭄", "dustHaze": "먼지·연무", "landslides": "산사태", "earthquakes": "지진",
            "manmade": "인재", "snow": "폭설", "tempExtremes": "이상 기온", "waterColor": "수색 변화"}
def live_eonet(q):
    def make():
        rows = []
        for e in fetch("https://eonet.gsfc.nasa.gov/api/v3/events?status=open&days=30", timeout=40).json().get("events") or []:
            at = next((g for g in reversed(e.get("geometry") or []) if g.get("type") == "Point"), None)
            cat = ((e.get("categories") or [{}])[0]).get("id") or ""
            if at: rows.append([round(at["coordinates"][0], 3), round(at["coordinates"][1], 3), e.get("title") or "", EONET_KO.get(cat, cat), stamp((at.get("date") or "")[:19], "%Y-%m-%dT%H:%M:%S"), e.get("link") or ""])
        return table(["lon", "lat", "name", "kind", "ts", "link"], rows)
    return cached("eonet", 1800, make)


GDACS_KO = {"EQ": "지진", "TC": "열대 저기압", "FL": "홍수", "VO": "화산", "DR": "가뭄", "WF": "산불"}
def live_gdacs(q):
    def make():
        ns = {"geo": "http://www.w3.org/2003/01/geo/wgs84_pos#", "gdacs": "http://www.gdacs.org"}
        rows = []
        for item in ET.fromstring(fetch("https://www.gdacs.org/xml/rss.xml", timeout=60).content).iter("item"):
            lat, lon = num(item.findtext("geo:Point/geo:lat", None, ns)), num(item.findtext("geo:Point/geo:long", None, ns))
            if lat is None or lon is None: continue
            kind = item.findtext("gdacs:eventtype", "", ns)
            rows.append([round(lon, 3), round(lat, 3), item.findtext("title") or "", GDACS_KO.get(kind, kind), rfc_time(item.findtext("pubDate") or ""), item.findtext("link") or "",
                         item.findtext("gdacs:alertlevel", "", ns), item.findtext("gdacs:country", "", ns)])
        return table(["lon", "lat", "name", "kind", "ts", "link", "level", "country"], rows)
    return cached("gdacs", 900, make)


def live_fires(q):
    """지난 24시간의 불 탐지 (NASA FIRMS, 위성 VIIRS). 0.1도 칸으로 모아 칸마다 가장 센 값과 탐지 수를 낸다."""
    def make():
        cells = {}
        for r in csv.DictReader(io.StringIO(fetch("https://firms.modaps.eosdis.nasa.gov/data/active_fire/noaa-20-viirs-c2/csv/J1_VIIRS_C2_Global_24h.csv", timeout=90).text)):
            if r.get("confidence") == "l": continue
            key, frp = (round(float(r["longitude"]), 1), round(float(r["latitude"]), 1)), num(r.get("frp"), 0)
            hit = cells.get(key)
            if hit: hit[0], hit[1] = max(hit[0], frp), hit[1] + 1
            else: cells[key] = [frp, 1]
        return table(["lon", "lat", "frp", "n"], [[k[0], k[1], round(v[0], 1), v[1]] for k, v in cells.items()])
    return cached("fires", 3600, make)


def live_radar(q):
    """비 레이더 타일 주소 (RainViewer). 타일은 브라우저가 직접 받는다."""
    def make():
        body = fetch("https://api.rainviewer.com/public/weather-maps.json").json()
        last = (body.get("radar") or {}).get("past")[-1]
        return {"tiles": f"{body['host']}{last['path']}/256/{{z}}/{{x}}/{{y}}/2/1_1.png", "ts": last["time"]}
    return cached("radar", 300, make)


def live_gpsjam(q):
    # 게시용에서는 웹 지도 내부 자료를 수집하지 않습니다.
    return {"day": None, "cols": ["h3", "good", "bad"], "rows": []}
    # """GPS 교란이 의심되는 칸 (gpsjam.org의 하루치). 칸은 H3 번호이고 브라우저에서 모양으로 바꾼다."""
    # def make():
    #     day = fetch("https://gpsjam.org/data/manifest.csv").text.strip().splitlines()[-1].split(",")[0]
    #     rows = []
    #     for r in csv.DictReader(io.StringIO(fetch(f"https://gpsjam.org/data/{day}-h3_4.csv", timeout=90).text)):
    #         good, bad = int(r["count_good_aircraft"]), int(r["count_bad_aircraft"])
    #         if good + bad >= 3 and bad / (good + bad) >= 0.02: rows.append([r["hex"], good, bad])
    #     return {"day": day, "cols": ["h3", "good", "bad"], "rows": rows}
    # return cached("gpsjam", 6 * 3600, make)


def live_outages(q):
    """나라별 인터넷 장애 (IODA, 지난 24시간)."""
    def make():
        now, land = int(time.time()), {r[0]: r for r in read_set("countries")["rows"]}
        rows = []
        for d in fetch(f"https://api.ioda.inetintel.cc.gatech.edu/v2/outages/summary?entityType=country&from={now - 86400}&until={now}&limit=40", timeout=40).json().get("data") or []:
            c = land.get((d.get("entity") or {}).get("code"))
            if c: rows.append([c[4], c[5], c[2], c[0], d.get("event_cnt") or 0, round((d.get("scores") or {}).get("overall") or 0)])
        return table(["lon", "lat", "name", "iso", "events", "score"], rows)
    return cached("outages", 900, make)


# ================================================================ 분쟁·사건
GD = {"events": {}, "files": set(), "thread": None, "seen": 0.0, "last": ""}  # GDELT 15분 파일에서 추린 사건들
GD_KIND = {"14": "시위", "17": "강압", "18": "폭력", "19": "교전", "20": "대량 폭력"}
def _slug(url):
    part = next((p for p in reversed(urlparse(url).path.split("/")) if re.search(r"[A-Za-z]{4}", p)), "")
    words = re.sub(r"\.(html?|php|aspx?)$", "", part)
    words = re.sub(r"[-_+]+", " ", re.sub(r"\b\d{5,}\b", " ", words)).strip()
    return (words[:1].upper() + words[1:110]) if len(words) > 12 else urlparse(url).netloc


def _gd_file(name):
    res = fetch(f"http://data.gdeltproject.org/gdeltv2/{name}.export.CSV.zip", timeout=40)
    with zipfile.ZipFile(io.BytesIO(res.content)) as z: text = z.read(z.namelist()[0]).decode("utf-8", "replace")
    for line in text.splitlines():
        c = line.split("\t")
        if len(c) < 61 or c[28] not in GD_KIND or c[51] not in ("3", "4") or not c[56] or not c[57]: continue
        GD["events"][c[60] + c[52]] = [round(float(c[57]), 3), round(float(c[56]), 3), _slug(c[60]), GD_KIND[c[28]], stamp(c[59], "%Y%m%d%H%M%S"), c[60], c[52], c[6].title(), c[16].title(), int(c[31] or 0)]


def _gd_run():
    while time.time() - GD["seen"] < 900:
        try:
            newest = re.search(r"(\d{14})\.export", fetch("http://data.gdeltproject.org/gdeltv2/lastupdate.txt", timeout=20).text).group(1)
            at = datetime.strptime(newest, "%Y%m%d%H%M%S")
            for back in range(16):  # 처음에는 지난 4시간치를 채우고, 그 뒤로는 새 파일만
                name = (at - timedelta(minutes=15 * back)).strftime("%Y%m%d%H%M%S")
                if name in GD["files"]: continue
                try: _gd_file(name); GD["files"].add(name)
                except Exception: pass
            GD["last"], limit = newest, time.time() - 86400
            for key in [k for k, e in list(GD["events"].items()) if e[4] < limit]: GD["events"].pop(key, None)
            ERRORS.pop("conflict", None)
        except Exception as e: ERRORS["conflict"] = f"{time.strftime('%H:%M')} {type(e).__name__}: {str(e)[:100]}"
        time.sleep(300)
    GD["thread"] = None


def live_conflict(q):
    """세계 언론에 잡힌 충돌·시위 (GDELT). 보는 동안 15분마다 새 파일을 더해 최대 24시간치를 쥐고 있는다."""
    GD["seen"] = time.time()
    if not GD["thread"]:
        GD["thread"] = threading.Thread(target=_gd_run, daemon=True)
        GD["thread"].start()
    rows = sorted(GD["events"].values(), key=lambda e: -e[4])[:6000]
    return table(["lon", "lat", "name", "kind", "ts", "link", "place", "who", "whom", "mentions"], rows, loading=not GD["files"], newest=GD["last"])


def live_ucdp(q):
    """분쟁 사건 (UCDP 후보 사건). 무료 토큰(ucdp_token)이 있어야 한다."""
    token = conf("ucdp_token")
    if not token: return table(["lon", "lat", "name", "kind", "ts", "link", "deaths", "country"], [], need="ucdp_token")
    def make():
        body = fetch("https://ucdpapi.pcr.uu.se/api/gedevents/25.0.9?pagesize=1000", timeout=60, headers={**BROWSER, "x-ucdp-access-token": token}).json()
        rows = [[e["longitude"], e["latitude"], e.get("dyad_name") or e.get("conflict_name") or "", "분쟁", stamp((e.get("date_start") or "")[:10], "%Y-%m-%d"), (e.get("source_article") or "")[:200], e.get("best") or 0, e.get("country") or ""]
                for e in body.get("Result") or [] if e.get("latitude") is not None]
        return table(["lon", "lat", "name", "kind", "ts", "link", "deaths", "country"], rows)
    return cached("ucdp", 6 * 3600, make)


def live_frontline(q):
    # 게시용에서는 웹 지도 내부 자료를 수집하지 않습니다.
    return {"type": "FeatureCollection", "features": [], "ts": None}
    # """우크라이나 전선 (DeepStateMap이 공개하는 최신 지도). 면만 남기고 좌표를 줄인다."""
    # def make():
    #     def trim(c): return [round(c[0], 3), round(c[1], 3)] if isinstance(c[0], (int, float)) else [trim(x) for x in c]
    #     body = fetch("https://deepstatemap.live/api/history/last", timeout=60).json()
    #     feats = []
    #     for f in body["map"]["features"]:
    #         if f["geometry"]["type"] not in ("Polygon", "MultiPolygon"): continue
    #         name = (f["properties"].get("name") or "").split("///")
    #         label = name[1].strip() if len(name) > 1 else name[0].strip()
    #         feats.append({"type": "Feature", "properties": {"name": label, "kind": "occupied" if "Occupied" in label or "CADR" in label or "Crimea" in label else "liberated" if "Liberated" in label else "other"},
    #                       "geometry": {"type": f["geometry"]["type"], "coordinates": trim(f["geometry"]["coordinates"])}})
    #     return {"type": "FeatureCollection", "features": feats, "ts": body.get("id")}
    # return cached("frontline", 3600, make)


def live_advisories(q):
    """미국 국무부 여행경보 (나라별 1~4단계). 나라 색칠과 나라 상세에 쓴다."""
    def make():
        rows = read_set("countries")["rows"]
        land, by_iso = {r[3].lower(): r for r in rows}, {r[0]: r for r in rows}
        alias = {"burma (myanmar)": "MM", "the bahamas": "BS", "the gambia": "GM", "turkey": "TR", "türkiye": "TR", "cote d ivoire": "CI", "côte d'ivoire": "CI", "mainland china, hong kong & macau": "CN", "china": "CN",
                 "the kyrgyz republic": "KG", "kyrgyz republic": "KG", "south korea": "KR", "north korea": "KP", "russia": "RU", "democratic republic of the congo": "CD", "republic of the congo": "CG", "united states": "US",
                 "czechia": "CZ", "eswatini": "SZ", "timor-leste": "TL", "the netherlands": "NL", "macau": "MO", "hong kong": "HK", "taiwan": "TW", "vietnam": "VN", "laos": "LA", "syria": "SY", "iran": "IR", "tanzania": "TZ",
                 "bolivia": "BO", "venezuela": "VE", "moldova": "MD", "brunei": "BN", "cabo verde": "CV", "sao tome and principe": "ST", "israel, the west bank and gaza": "IL", "micronesia": "FM"}
        out = {}
        for item in ET.fromstring(fetch("https://travel.state.gov/_res/rss/TAsTWs.xml", timeout=60).content).iter("item"):
            m = re.match(r"\s*(.+?)\s+-\s+Level (\d)", item.findtext("title") or "")
            if not m: continue
            name = m.group(1).replace(" Travel Advisory", "").strip().lower()
            c = land.get(name) or by_iso.get(alias.get(name, "")) or (next((r for key, r in land.items() if key in name or name in key), None) if len(name) >= 6 else None)
            if c: out[c[0]] = {"level": int(m.group(2)), "link": item.findtext("link") or "", "date": item.findtext("pubDate") or "", "name": c[2]}
        return out
    return cached("advisories", 6 * 3600, make)


# ================================================================ 뉴스가 가리키는 곳
KO_ALIAS = {"한국": "KR", "대한민국": "KR", "북한": "KP", "중국": "CN", "대만": "TW", "타이완": "TW", "미국": "US", "영국": "GB", "호주": "AU", "러시아": "RU", "독일": "DE", "프랑스": "FR", "일본": "JP", "인도": "IN", "이란": "IR",
            "터키": "TR", "튀르키예": "TR", "사우디": "SA", "사우디아라비아": "SA", "아랍에미리트": "AE", "UAE": "AE", "남아공": "ZA", "체코": "CZ", "베트남": "VN", "태국": "TH", "필리핀": "PH", "이스라엘": "IL", "우크라이나": "UA",
            "이탈리아": "IT", "스페인": "ES", "캐나다": "CA", "멕시코": "MX", "브라질": "BR", "인도네시아": "ID", "이집트": "EG", "이라크": "IQ", "시리아": "SY", "레바논": "LB", "예멘": "YE", "파키스탄": "PK", "아프가니스탄": "AF",
            "미얀마": "MM", "폴란드": "PL", "네덜란드": "NL", "스위스": "CH", "스웨덴": "SE", "베네수엘라": "VE", "아르헨티나": "AR", "쿠바": "CU", "카타르": "QA", "싱가포르": "SG", "말레이시아": "MY", "그리스": "GR", "헝가리": "HU"}
KO_POINTS = {"가자": (34.45, 31.5, "가자지구"), "가자지구": (34.45, 31.5, "가자지구"), "백악관": (-77.037, 38.898, "워싱턴"), "크렘린": (37.617, 55.752, "모스크바"), "월가": (-74.009, 40.706, "뉴욕"), "홍콩": (114.17, 22.32, "홍콩"),
             "호르무즈": (56.5, 26.6, "호르무즈 해협"), "대만해협": (119.5, 24.5, "대만 해협"), "남중국해": (114.0, 12.0, "남중국해"), "홍해": (38.5, 20.0, "홍해"), "수에즈": (32.55, 30.0, "수에즈 운하"), "유럽연합": (4.35, 50.85, "브뤼셀"),
             "EU": (4.35, 50.85, "브뤼셀"), "나토": (4.42, 50.88, "브뤼셀"), "유엔": (-73.968, 40.749, "뉴욕"), "연준": (-77.046, 38.893, "워싱턴"), "국회": (126.914, 37.532, "서울"), "용산": (126.978, 37.534, "서울")}
KO_UNSURE = {"수단", "오만", "말리", "가나", "차드", "토고", "통가", "기니", "조지아", "요르단", "니제르", "피지", "팔라우", "모나코"}  # 다른 뜻으로도 흔히 쓰이는 이름: 뒤에 나라임을 알 수 있는 말이 있을 때만
EN_ALIAS = {"United States": "US", "U.S.": "US", "US": "US", "America": "US", "American": "US", "UK": "GB", "Britain": "GB", "British": "GB", "Russia": "RU", "Russian": "RU", "China": "CN", "Chinese": "CN", "Japanese": "JP",
            "South Korea": "KR", "South Korean": "KR", "North Korea": "KP", "North Korean": "KP", "Israeli": "IL", "Iranian": "IR", "Ukrainian": "UA", "German": "DE", "French": "FR", "Indian": "IN", "Taiwan": "TW", "Taiwanese": "TW",
            "Saudi": "SA", "Turkish": "TR", "Syria": "SY", "Syrian": "SY", "Iraqi": "IQ", "Lebanese": "LB", "Pakistani": "PK", "Afghan": "AF", "Venezuelan": "VE", "Mexican": "MX", "Canadian": "CA", "Brazilian": "BR", "Italian": "IT",
            "Spanish": "ES", "Polish": "PL", "Egyptian": "EG", "Yemeni": "YE", "Houthi": "YE", "Vietnamese": "VN", "Philippine": "PH", "Australian": "AU", "Dutch": "NL", "Swiss": "CH", "Iran": "IR", "Vietnam": "VN", "Czech": "CZ"}
EN_POINTS = {"Gaza": (34.45, 31.5, "가자지구"), "White House": (-77.037, 38.898, "워싱턴"), "Kremlin": (37.617, 55.752, "모스크바"), "Wall Street": (-74.009, 40.706, "뉴욕"), "Pentagon": (-77.056, 38.871, "워싱턴"),
             "Hong Kong": (114.17, 22.32, "홍콩"), "Strait of Hormuz": (56.5, 26.6, "호르무즈 해협"), "Hormuz": (56.5, 26.6, "호르무즈 해협"), "Taiwan Strait": (119.5, 24.5, "대만 해협"), "South China Sea": (114.0, 12.0, "남중국해"),
             "Red Sea": (38.5, 20.0, "홍해"), "Suez": (32.55, 30.0, "수에즈 운하"), "EU": (4.35, 50.85, "브뤼셀"), "NATO": (4.42, 50.88, "브뤼셀"), "Latin America": (-60.0, -15.0, "중남미"), "South America": (-60.0, -15.0, "중남미"), "North America": (-100.0, 45.0, "북미"), "Fed": (-77.046, 38.893, "워싱턴"), "Crimea": (34.1, 45.3, "크림반도"), "West Bank": (35.25, 31.95, "서안지구")}
EN_SKIP = {"Nice", "Reading", "Mobile", "Victoria", "Georgia", "Jordan", "Chad", "Guinea", "Niger", "Mali", "Togo", "Tonga", "Male", "Split", "Bar", "Man", "Phoenix", "Columbus", "Buffalo", "Santiago", "San Jose", "Kingston",
           "Valencia", "Cordoba", "Hamilton", "Birmingham", "Manchester", "Salvador", "Santa Cruz", "Barcelona", "Tripoli", "Turkey", "Lincoln", "Madison", "Jackson", "Austin", "Charlotte", "Florence", "Davao", "Fez", "Bursa", "Xi'an"}


def gazetteer():
    """제목에서 지명을 찾는 사전과 정규식. 한글은 낱말 첫머리에서만, 영문은 대소문자까지 맞을 때만 잡는다."""
    def make():
        land = {r[0]: r for r in read_set("countries")["rows"]}
        ko, en = {}, {}
        for r in land.values():
            ko[r[2]], en[r[3]] = (r[4], r[5], r[2]), (r[4], r[5], r[2])
        for name, iso in KO_ALIAS.items():
            if iso in land: ko[name] = (land[iso][4], land[iso][5], land[iso][2])
        for name, iso in EN_ALIAS.items():
            if iso in land: en[name] = (land[iso][4], land[iso][5], land[iso][2])
        for p in read_set("places")["rows"]:
            if p[6] or p[5] >= 1500000:
                if p[3] and len(p[3]) >= 2 and p[3] not in ko: ko[p[3]] = (p[0], p[1], p[3])
                if p[2] and p[2] not in en and p[2] not in EN_SKIP and re.match(r"^[A-Z][A-Za-z .'-]+$", p[2]): en[p[2]] = (p[0], p[1], p[3] or p[2])
        ko.update(KO_POINTS); en.update(EN_POINTS)
        for name in list(ko):
            if len(name) < 2: del ko[name]
        for name in EN_SKIP: en.pop(name, None)
        pick = lambda names: "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True))
        return {"ko": ko, "en": en, "re_ko": re.compile(r"(?<![가-힣A-Za-z0-9])(" + pick(ko) + r")"), "re_en": re.compile(r"(?<![A-Za-z])(" + pick(en) + r")(?![A-Za-z])")}
    return cached("gazetteer", 86400, make)


RE_KO_SURE = re.compile(r"^\s?(정부|군|대통령|총리|내전|반군|분쟁|난민|쿠데타|사태|수도|외무|국방|에서|과도|왕국|공화국)")
RE_INDIA_NOT = re.compile(r"^(네시아|적|주의|차이나|양\b|\s?(량|대수|물량|실적|지연|일정|시작|개시|예정|받|하[는고기]|되|된|완료|가격|분))")
def locate(title, lang, geo):
    """제목이 가리키는 곳들: [(경도, 위도, 이름), ...] 많아야 두 곳."""
    found = []
    for m in (geo["re_ko"] if lang == "ko" else geo["re_en"]).finditer(title):
        name, rest = m.group(1), title[m.end():]
        if lang == "ko" and ((name in KO_UNSURE and not RE_KO_SURE.match(rest)) or (name == "인도" and RE_INDIA_NOT.match(rest))): continue
        at = (geo["ko"] if lang == "ko" else geo["en"])[name]
        if at not in found: found.append(at)
        if len(found) == 2: break
    return found


def news_items():
    try:
        import market  # 뉴스는 시장 탭이 모아 둔 것을 그대로 쓴다
        return market.NEWS.get() or []
    except Exception: return []


def live_news(q):
    def make():
        geo, rows = gazetteer(), []
        for i in news_items():
            for at in locate(i.get("title") or "", i.get("lang") or "en", geo):
                rows.append([at[0], at[1], i["title"], i.get("cat") or "", int(i.get("ts") or 0), i.get("link") or "", at[2], i.get("src") or "", i.get("lang") or ""])
        return table(["lon", "lat", "name", "kind", "ts", "link", "place", "src", "lang"], rows)
    return cached("news", 60, make)


# ================================================================ 화제 · 나라 · 인물
TREND_GEOS = ["KR", "US", "JP", "GB", "DE", "FR", "IT", "ES", "RU", "IN", "BR", "CA", "AU", "MX", "ID", "TR", "SA", "AE", "IL", "UA", "PL", "NL", "SE", "CH", "TW", "HK", "SG", "TH", "VN", "PH", "MY", "EG", "ZA", "NG", "AR", "CL", "CO", "PK", "IR", "IQ"]
TRENDS = {"thread": None}
def trends(geo):
    """그 나라의 지금 인기 검색어 (Google Trends)."""
    def make():
        out = []
        for m in re.finditer(r"<item>(.*?)</item>", fetch(f"https://trends.google.com/trending/rss?geo={geo}", timeout=20).text, re.S):
            get = lambda tag: html.unescape(html.unescape(re.sub(r"<!\[CDATA\[|\]\]>", "", (re.search(f"<{tag}>(.*?)</{tag}>", m.group(1), re.S) or [None, ""])[1]))).strip()
            out.append({"term": get("title"), "traffic": get("ht:approx_traffic"), "news": get("ht:news_item_title"), "link": get("ht:news_item_url"), "src": get("ht:news_item_source")})
        return out[:20]
    return cached(f"trends:{geo}", 1800, make)


def _trends_fill():
    for geo in TREND_GEOS:
        try: trends(geo)
        except Exception: pass
        time.sleep(1.5)
    TRENDS["thread"] = None


def live_trends(q):
    """나라별 인기 검색어 1위를 지도에 올린다. 처음에는 뒤에서 나라를 하나씩 받아 채운다."""
    if not TRENDS["thread"] and any(f"trends:{g}" not in MEM or time.time() - MEM[f"trends:{g}"][0] > 1800 for g in TREND_GEOS):
        TRENDS["thread"] = threading.Thread(target=_trends_fill, daemon=True)
        TRENDS["thread"].start()
    land, rows = {r[0]: r for r in read_set("countries")["rows"]}, []
    for geo in TREND_GEOS:
        hit, c = MEM.get(f"trends:{geo}"), land.get(geo)
        if hit and hit[1] and c: rows.append([c[4], c[5], hit[1][0]["term"], c[2], geo, " · ".join(t["term"] for t in hit[1][1:5]), hit[1][0].get("traffic") or ""])
    return table(["lon", "lat", "name", "country", "iso", "more", "traffic"], rows, loading=bool(TRENDS["thread"]))


def wiki_top(geo):
    def make():
        day = datetime.now(timezone.utc) - timedelta(days=2)
        body = fetch(f"https://wikimedia.org/api/rest_v1/metrics/pageviews/top-per-country/{geo}/all-access/{day:%Y/%m/%d}", headers=POLITE).json()
        skip = re.compile(r"^(Main_Page|Special:|위키백과:|특수:|Wikipedia:|Portal:|파일:|File:|メインページ|Hauptseite)")
        return [{"title": a["article"].replace("_", " "), "project": a.get("project", ""), "views": a.get("views_ceil") or 0} for a in body["items"][0]["articles"] if not skip.match(a["article"])][:15]
    return cached(f"wiki:{geo}", 6 * 3600, make)


def live_social(q):
    """누리소통망의 지금 화제 (Bluesky, Mastodon). 나라 구분이 없는 전체 목록."""
    def make():
        out = {"bluesky": [], "mastodon": []}
        try: out["bluesky"] = [{"term": t.get("topic") or "", "link": "https://bsky.app" + (t.get("link") or "")} for t in fetch("https://public.api.bsky.app/xrpc/app.bsky.unspecced.getTrendingTopics", timeout=15).json().get("topics") or []]
        except Exception: pass
        try: out["mastodon"] = [{"term": "#" + t["name"], "link": t.get("url") or "", "uses": sum(int(h.get("uses") or 0) for h in (t.get("history") or [])[:2])} for t in fetch("https://mastodon.social/api/v1/trends/tags?limit=15", timeout=15).json()]
        except Exception: pass
        return out
    return cached("social", 900, make)


WB_IND = [("NY.GDP.MKTP.CD", "GDP", "usd"), ("NY.GDP.MKTP.KD.ZG", "성장률", "%"), ("NY.GDP.PCAP.CD", "1인당 GDP", "usd"), ("FP.CPI.TOTL.ZG", "물가상승률", "%"), ("SL.UEM.TOTL.ZS", "실업률", "%"),
          ("MS.MIL.XPND.GD.ZS", "군사비 (GDP 대비)", "%"), ("GC.DOD.TOTL.GD.ZS", "정부부채 (GDP 대비)", "%"), ("NE.EXP.GNFS.ZS", "수출 (GDP 대비)", "%")]
def wb_country(iso):
    """나라 하나의 주요 통계 (World Bank, 지표마다 가장 최근 값)."""
    def make():
        body = fetch(f"https://api.worldbank.org/v2/country/{iso}/indicator/{';'.join(i[0] for i in WB_IND)}?source=2&format=json&mrnev=1&per_page=50", timeout=30).json()
        got = {r["indicator"]["id"]: r for r in (body[1] if isinstance(body, list) and len(body) > 1 and body[1] else []) if r.get("value") is not None}
        return [{"name": name, "value": got[code]["value"], "unit": unit, "year": got[code]["date"]} for code, name, unit in WB_IND if code in got]
    return cached(f"wb:{iso}", 86400, make)


def live_wb(q):
    """지표 하나의 나라별 최근 값 (나라 색칠용). ind는 WB_IND에 있는 것만."""
    ind = q.get("ind", "")
    if ind not in {i[0] for i in WB_IND}: raise HTTPException(status_code=400, detail="없는 지표")
    def make():
        body = fetch(f"https://api.worldbank.org/v2/country/all/indicator/{ind}?format=json&mrnev=1&per_page=400", timeout=40).json()
        return {r["country"]["id"]: {"v": round(r["value"], 2), "y": r["date"]} for r in (body[1] or []) if r.get("value") is not None and len(r["country"]["id"]) == 2}
    return cached(f"wball:{ind}", 86400, make)


def live_country(q):
    """나라 하나의 묶음 정보: 주요 인물, 여행경보, 인기 검색어, 많이 본 위키 문서, 그 나라를 가리키는 뉴스."""
    iso = re.sub(r"[^A-Za-z]", "", q.get("iso", "")).upper()[:2]
    land = next((r for r in read_set("countries")["rows"] if r[0] == iso), None)
    if not land: raise HTTPException(status_code=404, detail="없는 나라")
    out = {"iso": iso, "name": land[2], "en": land[3], "capital": land[8], "pop": land[6], "at": [land[4], land[5]], "people": [], "trends": [], "wiki": [], "news": [], "stats": []}
    try: out["people"] = [{"name": r[2], "role": r[3], "en": r[6], "img": r[7]} for r in read_set("people")["rows"] if r[5] == iso]
    except Exception: pass
    for field, fn in (("trends", lambda: trends(iso)), ("wiki", lambda: wiki_top(iso)), ("advisory", lambda: live_advisories({}).get(iso)), ("stats", lambda: wb_country(iso))):
        try: out[field] = fn()
        except Exception: pass
    try: out["news"] = [{"title": r[2], "link": r[5], "src": r[7], "ts": r[4]} for r in sorted((r for r in live_news({})["rows"] if r[6] in (land[2], land[8])), key=lambda r: -r[4])[:25]]
    except Exception: pass
    return out


def google_news(query, locale):
    """구글 뉴스 검색 피드: 최근 3일의 기사 제목들."""
    text = fetch(f"https://news.google.com/rss/search?q={quote(query + ' when:3d')}&{locale}", timeout=20).text
    out = []
    for m in re.finditer(r"<item>(.*?)</item>", text, re.S):
        get = lambda tag: html.unescape((re.search(f"<{tag}[^>]*>(.*?)</{tag}>", m.group(1), re.S) or [None, ""])[1]).strip()
        src = get("source")
        out.append({"title": re.sub(r"\s+-\s+" + re.escape(src) + r"$", "", get("title")) if src else get("title"), "link": get("link"), "src": src, "ts": rfc_time(get("pubDate"))})
    return sorted(out, key=lambda a: -a["ts"])[:25]


def live_person(q):
    """인물 이름이 들어간 최근 기사: 시장 탭이 모아 둔 뉴스에서 찾고, 구글 뉴스 검색(한글 이름은 국내, 영문 이름은 해외)으로 보탠다."""
    ko, en = q.get("name", "").strip()[:60], q.get("en", "").strip()[:60]
    if not (ko or en): raise HTTPException(status_code=400, detail="이름이 없습니다")
    def make():
        out = {"mine": sorted(({"title": i["title"], "link": i.get("link"), "src": i.get("src"), "ts": int(i.get("ts") or 0)} for i in news_items() if (ko and ko in i.get("title", "")) or (en and en in i.get("title", ""))), key=lambda a: -a["ts"])[:20], "home": [], "world": []}
        for field, name, locale in (("home", ko, "hl=ko&gl=KR&ceid=KR:ko"), ("world", en, "hl=en-US&gl=US&ceid=US:en")):
            if not name: continue
            try: out[field] = google_news(f'"{name}"', locale)
            except Exception: pass
        return out
    return cached(f"person:{ko}:{en}", 1200, make)


# ================================================================ 카메라 · 그 밖
def its(path, key, use="map", **params):
    """국가교통정보센터 오픈API. 주소에 열쇠가 들어가므로, 실패했을 때 원래 오류 글(주소가 들어 있다)은 버리고 종류만 남긴다 (오류 글은 상태 화면에 나간다).
    부르기 전에 이달 몫을 센다(its_quota — 한도 가까이면 QuotaStop). use: 'map'(지도) · 'cctv'(내 PC의 연구 수집)"""
    its_quota.take(use, path)
    try:
        res = requests.get("https://openapi.its.go.kr:9443/" + path, headers=BROWSER, timeout=30, params={"apiKey": key, **params, "getType": "json"})
        if res.status_code != 200 and its_quota.is_refusal(res):
            its_quota.refused(path)
            raise its_quota.QuotaStop(its_quota.REFUSED_TEXT)
        res.raise_for_status()
        return res
    except its_quota.QuotaStop: raise
    except requests.HTTPError as e: raise RuntimeError(f"국가교통정보센터 HTTP {e.response.status_code if e.response is not None else '?'}") from None
    except Exception as e: raise RuntimeError(f"국가교통정보센터 연결 실패 ({type(e).__name__})") from None


def its_events(key):
    """한국 도로의 돌발 상황 전부 (국가교통정보센터 '돌발상황정보', 전국을 한 번에, 1분 붙잡음). 한 건의 칸: type(고속도로·국도…), eventType(교통사고·공사·작업·기상·재난·기타돌발),
    eventDetailType, startDate·endDate(YYYYMMDDHHMMSS, 한국 시각), coordX·coordY, roadName, roadNo, roadDrcType(방향), lanesBlockType, lanesBlocked, message"""
    def make():
        res = its("eventInfo", key, type="all", eventType="all", minX=124, maxX=132, minY=33, maxY=39)
        try:
            body = res.json()
            box = body.get("body") or (body.get("response") or {}).get("body") or body.get("response") or {}
            items = box.get("items") or box.get("data") or []
            if isinstance(items, dict): items = items.get("item") or []
            return items if isinstance(items, list) else [items]
        except ValueError:  # JSON이 아니라 XML로 올 때
            return [{c.tag: (c.text or "") for c in item} for item in ET.fromstring(res.content).iter("item")]
    return cached("its_events", 60, make)


INCIDENT_COLS = ["lon", "lat", "name", "kind", "road", "dir", "lanes", "detail", "ts", "until"]
RE_EVENT_TAG = re.compile(r"^<([^<>]{1,10})>::")  # 지자체가 올리는 글은 '<공사>::도로::어디부터::어디까지::차로::내용' 꼴이다
RE_ACCIDENT_WORD = re.compile(r"사고|추돌|충돌|전복|전도|화재|고장|낙하물|견인")
RE_ROAD_REQUEST = re.compile(r"국민참여단|포트홀|보도블록|맨홀|보수|요청|바랍니다|해\s*주세요|제보|민원")  # 도로를 고쳐 달라는 시민 신고
RE_LANES_HEAD = re.compile(r"^\(([^()]*(?:차로|갓길)[^()]*)\)")  # 도로공사의 글은 '(2,3차로) 승용차 관련 사고 처리중'처럼 차로로 시작한다
# 도로공사가 '기타'로 올리는 안내를 가른다: 차단(임시폐쇄·장기차단·통행 제한), 공사(작업), 휴게소 안내(화장실·주유소 이용불가)
RE_ETC_CLOSED = re.compile(r"폐쇄|차단|통제|통행\s*제한|진입\s*금지|우회")
RE_ETC_WORK = re.compile(r"공사|작업|보수|정비")
RE_ETC_SERVICE = re.compile(r"화장실|주유소|충전소|휴게소|영업|이용\s*불가|점검")


def event_text(text, road):
    """돌발 글을 읽기 좋게: (꼬리표, 글에 적힌 도로, 차로, 글). 지자체 꼴('<공사>::도로::어디부터::어디까지::차로::내용')이 아니면 꼬리표와 도로는 빈 글"""
    m = RE_EVENT_TAG.match(text)
    if not m:
        head = RE_LANES_HEAD.match(text)
        return "", "", head.group(1).strip() if head else "", text
    parts = [p.strip() for p in text[m.end():].split("::")]
    if len(parts) < 4: return m.group(1), "", "", " ".join(p for p in parts if p)
    name, start, end, lanes, notes = parts[0], parts[1], parts[2], parts[3], [p for p in parts[4:] if p]
    span = start if start == end or not end else f"{start} → {end}" if start else end
    if span == name: span = ""
    if name and span and name != road and road not in ("", "기타"): span = f"{name} {span}"  # 글에 적힌 도로가 다르면 그것도 보여 준다
    return m.group(1), name, lanes, " · ".join(x for x in (span, *notes) if x)


def incident_rows(items, accidents, now=None):
    """돌발 상황을 지도에 올릴 줄로. accidents: 참이면 교통사고만, 거짓이면 그 밖(공사·작업·기상·재난 등). 끝난 것과 묵은 것은 뺀다 (사고는 이틀, 그 밖은 끝나는 때가 지났으면).
    사고로 분류돼 오지만 실은 도로를 고쳐 달라는 시민 신고(포트홀 등)는 어느 쪽에도 넣지 않고, 정체 알림(소통 정보)도 넣지 않는다"""
    now, rows = now or time.time(), []
    def stamp(text):
        try: return datetime.strptime(str(text)[:14], "%Y%m%d%H%M%S").replace(tzinfo=timezone(timedelta(hours=9))).timestamp()
        except ValueError: return 0
    for e in items:
        try: lon, lat = float(e.get("coordX")), float(e.get("coordY"))
        except (TypeError, ValueError): continue
        kind = str(e.get("eventType") or "").strip() or "기타"
        if (kind == "교통사고") != accidents or not (124 <= lon <= 132 and 33 <= lat <= 39): continue
        start, end = stamp(e.get("startDate")), stamp(e.get("endDate"))
        if accidents and (not start or now - start > 2 * 86400 or (end and end < now)): continue
        if not accidents and ((end and end < now) or (not end and now - start > 365 * 86400)): continue  # 끝났거나, 끝나는 때 없이 1년 넘게 남아 있는 것
        road = " ".join(str(e.get("roadName") or "").split()) or (f"국도{e.get('roadNo')}호선" if str(e.get("type")) == "국도" and e.get("roadNo") else str(e.get("type") or ""))
        detail = str(e.get("eventDetailType") or "").strip()
        tag, named, said, text = event_text(" ".join(str(e.get("message") or "").split()), road)
        if accidents and not detail and (RE_ROAD_REQUEST.search(text) or (tag and not RE_ACCIDENT_WORD.search(text))): continue  # 사고가 아니라 도로 보수 신고
        if not accidents and detail == "차량증가/정체": continue  # 소통 정보는 다루지 않는다
        if named and road in ("", "기타"): road = named
        if tag and kind == "기타": kind = tag  # 지자체의 '행사'·'통제'
        if kind == "기타": kind = "차단" if RE_ETC_CLOSED.search(text) else "공사" if RE_ETC_WORK.search(text) else "휴게소 안내" if RE_ETC_SERVICE.search(text) else "기타"
        lanes = said or " ".join(x for x in (str(e.get("lanesBlockType") or "").strip(), str(e.get("lanesBlocked") or "").strip()) if x)
        direction = str(e.get("roadDrcType") or "").strip()
        if direction in ("기점", "종점", "시점"): direction += " 방향"
        rows.append([round(lon, 5), round(lat, 5), " · ".join(x for x in (road, direction, text) if x)[:140], kind, road, direction, lanes, detail, int(start), int(end)])
    rows.sort(key=lambda r: -r[8])
    return rows


def live_incidents_kr(q):
    """한국 도로의 교통사고 (지금 처리 중인 것). 열쇠(its_kr_key)가 있어야 한다. 사고 지점을 누르면 화면이 가까운 CCTV(cams_kr)를 찾아 틀어 준다"""
    key = conf("its_kr_key")
    if not key: return table(INCIDENT_COLS, [], need="its_kr_key")
    return table(INCIDENT_COLS, incident_rows(its_events(key), True))


def live_roadworks_kr(q):
    """한국 도로의 공사·작업·기상·재난 등 사고 말고의 돌발 상황"""
    key = conf("its_kr_key")
    if not key: return table(INCIDENT_COLS, [], need="its_kr_key")
    return table(INCIDENT_COLS, incident_rows(its_events(key), False))


# 2026-10-17 사용자: "VMS정보도 각위치별로 지도에", "재난상황정보나 위험물질 운송차량정보는 주기적으로 호출걸어서 … 지도에 위치 핑박아서 띄우고 동시에 사건탭에도",
# "가변형 속도제한표지정보도 가변형제한구간인곳들에서 같이 지도에" — 받기·고르기는 its_feeds.py (길 찾기와 같이 쓴다). 화면이 켜져 있는 동안 레이어의 every마다 부른다
def _its_layer(cols, rows_of):
    if not conf("its_kr_key"): return table(cols, [], need="its_kr_key")
    try: return table(cols, rows_of())
    except its_feeds.FeedError as err: raise RuntimeError(str(err)) from None


def live_disaster_kr(q): return _its_layer(its_feeds.INCIDENT_COLS, its_feeds.disaster_rows)
def live_hazmat_kr(q): return _its_layer(its_feeds.INCIDENT_COLS, its_feeds.hazmat_rows)


@router.get("/its/usage")
def get_its_usage():
    """국가교통정보센터 이달 쓴 양 (API별 — 대한민국 탭의 레이어 목록 아래에 보인다)"""
    return {**its_quota.status(), **its_feeds.status()}


# ================================================================ 한국 기상특보 (기상청 API허브) · 서울 돌발 정보 (서울 열린데이터광장 TOPIS) — 2026-10-11
# 열쇠(kma_key, seoul_key)는 사용자가 settings.json에 넣는다. 둘 다 주소에 열쇠가 들어가므로 오류 글에서 주소를 뺀다 (오류 글은 상태 화면에 나간다).
# 응답 꼴은 열쇠 없이 볼 수 없어 공개 문서대로 짰다 — 열쇠를 넣은 뒤 /status와 화면으로 확인하고 맞출 것
KMA_API = "https://apihub.kma.go.kr/api/typ01/url/"
WRN_KO = {"W": "강풍", "R": "호우", "C": "한파", "D": "건조", "O": "폭풍해일", "N": "지진해일", "V": "풍랑", "T": "태풍", "S": "대설", "Y": "황사", "H": "폭염", "F": "안개"}
LVL_KO = {"1": "주의보", "2": "경보", "주의": "주의보", "예비": "예비특보"}
CMD_KO = {"1": "발표", "2": "해제", "3": "연장", "4": "변경", "5": "변경해제", "6": "정정", "7": "예비특보"}
# 특보구역 이름 → 대략의 중심 (기상청이 구역 경계를 같이 주지 않아 이름의 낱말로 맞춘다. 앞에 있는 것부터 본다 — 긴 이름을 먼저)
WRN_AREAS = [
    (("경기북부", "경기도북부"), 127.05, 37.85), (("경기남부", "경기도남부"), 127.2, 37.2), (("강원북부산지", "강원산지", "강원도산지"), 128.4, 38.0), (("강원영서북부", "영서북부"), 127.9, 37.95), (("강원영서남부", "영서남부"), 128.0, 37.4), (("강원영서", "영서"), 127.95, 37.7),
    (("강원영동북부", "영동북부"), 128.6, 38.2), (("강원영동남부", "영동남부"), 129.0, 37.5), (("강원영동", "영동"), 128.8, 37.8), (("충북북부",), 128.0, 37.1), (("충북남부",), 127.6, 36.4), (("충북",), 127.7, 36.7), (("충남북부",), 126.9, 36.9), (("충남남부",), 126.8, 36.3), (("충남",), 126.85, 36.6),
    (("전북동부",), 127.6, 35.7), (("전북서부",), 126.8, 35.8), (("전북",), 127.1, 35.8), (("전남동부",), 127.5, 34.9), (("전남서부",), 126.5, 34.9), (("전남북부",), 126.9, 35.2), (("전남남부",), 126.7, 34.7), (("전남",), 126.9, 34.9),
    (("경북북동산지", "경북산지"), 129.0, 36.8), (("경북북부",), 128.7, 36.7), (("경북남부",), 128.9, 35.9), (("경북동해안", "경북해안"), 129.3, 36.3), (("경북",), 128.8, 36.4), (("경남서부",), 127.9, 35.3), (("경남동부",), 128.7, 35.4), (("경남남해안", "경남해안"), 128.4, 34.9), (("경남",), 128.3, 35.3),
    (("제주북부",), 126.53, 33.5), (("제주남부",), 126.56, 33.25), (("제주동부",), 126.8, 33.45), (("제주서부",), 126.3, 33.35), (("제주산지",), 126.53, 33.37), (("추자도",), 126.3, 33.95), (("제주",), 126.55, 33.4),
    (("서울",), 126.98, 37.57), (("인천",), 126.7, 37.46), (("대전",), 127.38, 36.35), (("세종",), 127.28, 36.48), (("광주",), 126.85, 35.16), (("대구",), 128.6, 35.87), (("울산",), 129.3, 35.54), (("부산",), 129.07, 35.18),
    (("울릉도", "독도", "울릉"), 130.9, 37.5), (("서해5도", "백령", "연평"), 124.7, 37.9), (("흑산도", "홍도"), 125.4, 34.7), (("거문도", "초도"), 127.3, 34.0),
    (("서해중부",), 125.5, 37.0), (("서해남부",), 125.8, 35.0), (("서해북부",), 124.8, 38.0), (("남해서부",), 126.5, 34.0), (("남해동부",), 128.5, 34.4), (("동해중부",), 129.8, 37.8), (("동해남부",), 130.0, 36.0), (("동해북부",), 129.5, 38.5), (("제주도남쪽", "제주남쪽", "제주도앞바다", "제주앞바다"), 126.5, 32.8),
]


def kma(path, key, **params):
    """응답 글을 돌려준다 (UTF-8, 안 되면 CP949). 실패하면 상태 코드와 응답 머리를 (열쇠는 지우고) 오류 글에 남긴다"""
    return kma_hub.hub_text("/api/typ01/url/" + path, params, "warn")  # 하루 한도를 세는 길로 부른다 (kma.py). key는 거기서 다시 읽는다


KMA_PATHS = [("wrn_now_data_new.php", {"fe": "f", "tm": "", "disp": "0", "help": "0"}), ("wrn_now_data.php", {"fe": "f", "tm": "", "disp": "0", "help": "1"})]  # 앞의 것부터 시도. 2026-10-12 실제 응답으로 확인: 쉼표로 나뉜 REG_UP,REG_UP_KO,REG_ID,REG_KO,TM_FC,TM_EF,WRN(호우),LVL(주의),CMD(발표),ED_TM
FIELD_NAMES = {"area": ("REG_KO", "REG_NM", "AREA_NM", "STN_KO", "STN_NM", "NAME", "REG_UP_KO", "AREA"), "kind": ("WRN", "WRN_ID", "WRN_KO", "WRN_NM", "KIND"), "level": ("LVL", "WRN_LVL", "LEVEL"),
               "cmd": ("CMD", "CMD_KO"), "fc": ("TM_FC", "TM", "TM_IN"), "ef": ("TM_EF", "TM_ST", "TM_EF_ST")}
WRN_FROM_KO = {v: v for v in WRN_KO.values()}


def pick(rec, field):
    for name in FIELD_NAMES[field]:
        if name in rec and str(rec[name]).strip() not in ("", "-"): return str(rec[name]).strip()
    return ""


def kma_records(text):
    """기상청 응답을 레코드 목록으로: JSON이면 그 안의 첫 dict 목록, 글이면 '#' 머리줄의 열 이름(없으면 문서의 열 순서)으로 쉼표 줄을 나눈다"""
    s = text.strip()
    if s[:1] in "[{":
        try:
            body = json.loads(s)
            def dig(x):
                if isinstance(x, list) and x and all(isinstance(i, dict) for i in x): return x
                if isinstance(x, dict):
                    for v in x.values():
                        found = dig(v)
                        if found: return found
                return None
            return dig(body) or []
        except ValueError: pass
    header, out = None, []
    for line in s.splitlines():
        row = line.strip()
        if not row: continue
        if row.startswith("#"):
            tokens = [t.strip() for t in row.lstrip("#").split(",") if t.strip()]
            if len(tokens) >= 4 and sum(1 for t in tokens if re.fullmatch(r"[A-Z][A-Z0-9_]{1,15}", t)) >= 3: header = tokens  # 열 이름 줄
            continue
        parts = [p.strip() for p in row.split(",")]
        if parts and parts[-1] == "": parts.pop()
        if header and len(parts) >= min(len(header), 5): out.append(dict(zip(header, parts)))
        elif len(parts) >= 9: out.append(dict(zip(["REG_UP", "REG_UP_KO", "REG_ID", "REG_KO", "TM_FC", "TM_EF", "WRN", "LVL", "CMD", "ED_TM"], parts)))
    return out


def wrn_place(name):
    norm = re.sub(r"특별자치도|특별자치시|특별시|광역시|앞바다|먼바다|[\s·()]", "", str(name or ""))
    for keys, lon, lat in WRN_AREAS:
        if any(k in norm for k in keys): return lon, lat
    return None


def stamp_kst(text, pattern="%Y%m%d%H%M"):
    try: return int(datetime.strptime(str(text).strip()[:len(pattern) + 2], pattern).replace(tzinfo=timezone(timedelta(hours=9))).timestamp())
    except (TypeError, ValueError): return 0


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
        rows, unplaced, taken, skipped = [], 0, {}, 0
        for rec in kma_records(text):
            cmd = pick(rec, "cmd")
            if cmd in ("2", "해제"): continue
            raw_kind = pick(rec, "kind")
            kind = WRN_KO.get(raw_kind) or WRN_FROM_KO.get(raw_kind) or raw_kind or "특보"
            area = pick(rec, "area")
            at = wrn_place(area) or wrn_place(rec.get("REG_UP_KO"))
            if not at: unplaced += 1; continue
            k = taken.get(at, 0); taken[at] = k + 1
            raw_level = pick(rec, "level")
            level = LVL_KO.get(raw_level, raw_level)
            rows.append([round(at[0] + 0.04 * k, 3), round(at[1] + 0.02 * (k % 2), 3), f"{area} {kind}{level}", kind, level, area, stamp_kst(pick(rec, "fc")), stamp_kst(pick(rec, "ef")), CMD_KO.get(cmd, cmd)])
        note = "" if rows else "읽은 특보가 없습니다 (발효 중인 특보가 없거나 응답 꼴이 다릅니다 — ?raw=1 로 확인): " + " ".join(text.split())[:160]
        return table(KMA_COLS, rows, unplaced=unplaced, path=path, note=note)
    return cached("kma_warn", 300, make)


SEOUL_API = "http://openapi.seoul.go.kr:8088/"
# 돌발 유형 코드 → 이름. 견본 응답(2026-10-12)에서 확인: A04 공사(구조개선공사·누수공사), A10 행사·통제([행사/통제] 축제 전면통제), A11 행사·안내(버스 임시우회). 나머지는 글의 낱말로 알아본다
ACC_KO = {"A04": "공사", "A10": "행사·통제", "A11": "행사·통제"}
ACC_WORDS = [("교통사고", re.compile(r"사고|추돌|충돌|전복|전도")), ("공사", re.compile(r"공사|작업|보수|정비|포장")), ("집회·시위", re.compile(r"집회|시위|행진")), ("행사·통제", re.compile(r"행사|축제|마라톤|통제|우회|퍼레이드")),
             ("고장차량", re.compile(r"고장|견인")), ("낙하물", re.compile(r"낙하물|적재물")), ("기상", re.compile(r"강우|폭우|적설|결빙|강풍|침수")), ("화재", re.compile(r"화재"))]


def acc_kind(code, text):
    if code in ACC_KO: return ACC_KO[code]
    for name, pattern in ACC_WORDS:
        if pattern.search(text): return name
    return code or "돌발"


def seoul_raw(key, service, start=1, end=1000, fmt="json"):
    """서울 열린데이터광장 공개 API의 응답 글 (열쇠는 지운다). 열쇠가 주소 경로에 들어가므로 오류 글에서 주소를 뺀다"""
    try: res = requests.get(f"{SEOUL_API}{key}/{fmt}/{service}/{start}/{end}/", headers=BROWSER, timeout=30)
    except Exception as e: raise RuntimeError(f"서울 열린데이터 연결 실패 ({type(e).__name__})") from None
    text = res.content.decode("utf-8", "replace").replace(key, "…")
    if res.status_code != 200: raise RuntimeError(f"서울 열린데이터 HTTP {res.status_code}: {' '.join(text.split())[:120]}")
    return text


def seoul(key, service, start=1, end=1000, fmt="json"):
    """서울 열린데이터광장 공개 API를 {list_total_count, RESULT, row: [...]} 꼴로. JSON이 아니면 XML로 읽는다 (돌발 정보 AccInfo는 XML로만 준다). 열쇠·신청이 잘못되면 RESULT만 온다"""
    text = seoul_raw(key, service, start, end, fmt)
    s = text.strip()
    body = None
    if s[:1] == "{":
        try: body = json.loads(s)
        except ValueError: body = None
    if body is None and s[:1] == "<":
        try:
            root = ET.fromstring(s.encode("utf-8"))
            node = root if root.tag == service else root.find(service)
            if node is None and root.find("RESULT") is not None: node = root
            if node is not None:
                res = node.find("RESULT")
                body = {service: {"list_total_count": node.findtext("list_total_count"), "RESULT": {"CODE": res.findtext("CODE") if res is not None else "", "MESSAGE": res.findtext("MESSAGE") if res is not None else ""},
                                  "row": [{c.tag: (c.text or "").strip() for c in r} for r in node.iter("row")]}}
                if root.tag != service and root.find(service) is None: body = {"RESULT": body[service]["RESULT"]}
        except ET.ParseError: body = None
    if body is None: raise RuntimeError("서울 열린데이터 응답을 읽지 못함: " + " ".join(s.split())[:140])
    if not isinstance(body, dict) or service not in body:
        r = (body.get("RESULT") if isinstance(body, dict) else None) or {}
        raise RuntimeError(f"서울 열린데이터 {r.get('CODE', '')} {str(r.get('MESSAGE', ''))[:70]}".strip() or "서울 열린데이터 응답에 자료가 없음")
    return body[service]


def tm_to_wgs84(x, y, lon0=127.0, lat0=38.0, k0=1.0, fe=200000.0, fn=500000.0):
    """GRS80 횡축 메르카토르(중부원점) 좌표 → 경위도. 서울 자료는 가산 북거(fn)가 50만(EPSG:5181)인 것과 60만(EPSG:5186)인 것이 섞여 있어 부르는 쪽에서 맞춘다"""
    a, f = 6378137.0, 1 / 298.257222101
    e2 = f * (2 - f); ep2 = e2 / (1 - e2)
    def arc(phi): return a * ((1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256) * phi - (3 * e2 / 8 + 3 * e2 ** 2 / 32 + 45 * e2 ** 3 / 1024) * math.sin(2 * phi) + (15 * e2 ** 2 / 256 + 45 * e2 ** 3 / 1024) * math.sin(4 * phi) - (35 * e2 ** 3 / 3072) * math.sin(6 * phi))
    m = arc(math.radians(lat0)) + (y - fn) / k0
    mu = m / (a * (1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256))
    e1 = (1 - math.sqrt(1 - e2)) / (1 + math.sqrt(1 - e2))
    phi1 = mu + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * math.sin(2 * mu) + (21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32) * math.sin(4 * mu) + (151 * e1 ** 3 / 96) * math.sin(6 * mu) + (1097 * e1 ** 4 / 512) * math.sin(8 * mu)
    n1 = a / math.sqrt(1 - e2 * math.sin(phi1) ** 2); t1 = math.tan(phi1) ** 2; c1 = ep2 * math.cos(phi1) ** 2
    r1 = a * (1 - e2) / (1 - e2 * math.sin(phi1) ** 2) ** 1.5
    d = (x - fe) / (n1 * k0)
    lat = phi1 - (n1 * math.tan(phi1) / r1) * (d ** 2 / 2 - (5 + 3 * t1 + 10 * c1 - 4 * c1 ** 2 - 9 * ep2) * d ** 4 / 24 + (61 + 90 * t1 + 298 * c1 + 45 * t1 ** 2 - 252 * ep2 - 3 * c1 ** 2) * d ** 6 / 720)
    lon = math.radians(lon0) + (d - (1 + 2 * t1 + c1) * d ** 3 / 6 + (5 - 2 * c1 + 28 * t1 - 3 * c1 ** 2 + 8 * ep2 + 24 * t1 ** 2) * d ** 5 / 120) / math.cos(phi1)
    return math.degrees(lon), math.degrees(lat)


def seoul_point(x, y):
    """서울 돌발 정보의 TM 좌표를 경위도로. 북거 50만으로 풀어 서울 안(위도 37.3~37.8)이 아니면 60만으로 다시 푼다. 둘 다 아니면 None"""
    try: x, y = float(x), float(y)
    except (TypeError, ValueError): return None
    if x > 1000 and y > 1000:
        for fn in (500000.0, 600000.0):
            lon, lat = tm_to_wgs84(x, y, fn=fn)
            if 126.6 <= lon <= 127.3 and 37.3 <= lat <= 37.8: return round(lon, 5), round(lat, 5)
        return None
    return (round(x, 5), round(y, 5)) if 126.6 <= x <= 127.3 and 37.3 <= y <= 37.8 else None  # 이미 경위도로 오는 경우


def seoul_acc_key():
    """서울 돌발 정보 열쇠: 따로 받은 seoul_acc_key가 있으면 그것, 없으면 seoul_key (2026-10-18 사용자: '서울시 실시간 돌발 정보' 신청 — 열쇠가 다르다)"""
    return conf("seoul_acc_key") or conf("seoul_key")


def seoul_acc_box():
    """AccInfo 원본 {list_total_count, RESULT, row} (2분 붙잡음 — 지도 레이어와 길 찾기의 통제·사고 반영이 같이 쓴다). 열쇠가 없으면 None"""
    key = seoul_acc_key()
    if not key: return None
    return cached("seoul_acc_raw", 120, lambda: seoul(key, "AccInfo", 1, 1000, "xml"))


def live_seoul_acc(q):
    """서울 시내 돌발 정보 (서울 열린데이터광장 TOPIS 'AccInfo': 사고·공사·행사·집회 등, 2분 붙잡음). 열쇠(seoul_acc_key 또는 seoul_key)가 있어야 한다. 사고 지점을 누르면 가까운 CCTV를 튼다"""
    key = seoul_acc_key()
    if not key: return table(INCIDENT_COLS, [], need="seoul_key")
    if q.get("raw"): return {"cols": [], "rows": [], "raw": seoul_raw(key, "AccInfo", 1, 5, "xml")[:4000]}
    def make():
        box = seoul_acc_box()
        rows, lost, now = [], 0, time.time()
        for r in box.get("row") or []:
            at = seoul_point(r.get("grs80tm_x") or r.get("GRS80TM_X"), r.get("grs80tm_y") or r.get("GRS80TM_Y"))
            if not at: lost += 1; continue
            g = lambda *names: next((str(r[n]).strip() for n in names if r.get(n) not in (None, "")), "")
            code, dcode = g("acc_type", "ACC_TYPE"), g("acc_dtype", "ACC_DTYPE")
            text = " ".join(g("acc_info", "ACC_INFO").split())
            kind = acc_kind(code, text)
            hhmmss = lambda t: (t + "0000")[:6] if len(t) <= 4 else t[:6]  # 시각이 HHMM으로도, HHMMSS로도 온다
            start, end = stamp_kst(g("occr_date", "OCCR_DATE") + hhmmss(g("occr_time", "OCCR_TIME")), "%Y%m%d%H%M%S"), stamp_kst(g("exp_clr_date", "EXP_CLR_DATE") + hhmmss(g("exp_clr_time", "EXP_CLR_TIME")), "%Y%m%d%H%M%S")
            if end and end < now - 600: continue  # 끝난 것
            rows.append([at[0], at[1], " · ".join(x for x in (kind, text) if x)[:140], kind, g("acc_road_code", "ACC_ROAD_CODE", "link_id", "LINK_ID"), "", "", dcode, start, end])
        rows.sort(key=lambda x: -x[8])
        result = box.get("RESULT") or {}
        return table(INCIDENT_COLS, rows, lost=lost, total=box.get("list_total_count"), note="" if rows else f"읽은 돌발 정보가 없습니다: {result.get('CODE', '')} {result.get('MESSAGE', '')}".strip())
    return cached("seoul_acc", 120, make)


def live_cams_kr(q):
    """한국 고속도로·국도 CCTV (국가교통정보센터). 열쇠(its_kr_key)가 있어야 하고, 보고 있는 범위만 받는다. 영상 주소는 잠깐만 살아 있다."""
    key, box = conf("its_kr_key"), bbox(q)
    if not key: return table(["lon", "lat", "name", "kind", "url", "src", "iso"], [], need="its_kr_key")
    if not box: return table(["lon", "lat", "name", "kind", "url", "src", "iso"], [])
    box = [round(max(124.0, box[0]), 1), round(max(33.0, box[1]), 1), round(min(132.0, box[2]), 1), round(min(39.0, box[3]), 1)]
    if box[0] >= box[2] or box[1] >= box[3]: return table(["lon", "lat", "name", "kind", "url", "src", "iso"], [])
    def make():
        rows = []
        for road, label in (("ex", "고속도로"), ("its", "국도")):
            body = its("cctvInfo", key, use=q.get("_by") or "map", type=road, cctvType="4", minX=box[0], maxX=box[2], minY=box[1], maxY=box[3]).json()
            data = (body.get("response") or {}).get("data") or []
            for c in data if isinstance(data, list) else [data]:
                if c.get("coordx") and c.get("cctvurl"): rows.append([round(float(c["coordx"]), 4), round(float(c["coordy"]), 4), c.get("cctvname") or "", "hls", c["cctvurl"], f"국가교통정보센터 {label}", "KR"])
        return table(["lon", "lat", "name", "kind", "url", "src", "iso"], rows)
    return cached("cams_kr:" + ",".join(map(str, box)), 240, make)


def live_cams_windy(q):
    """보고 있는 곳 둘레의 웹캠 (Windy). 무료 열쇠(windy_webcams_key)가 있어야 한다. 그림 주소는 15분만 살아 있다."""
    key, cols = conf("windy_webcams_key"), ["lon", "lat", "name", "kind", "url", "src", "iso", "page"]
    if not key: return table(cols, [], need="windy_webcams_key")
    lat, lon, r = round(num(q.get("lat"), 37.5), 1), round(num(q.get("lon"), 127.0), 1), int(min(250, max(10, num(q.get("r"), 100))))
    def make():
        body = fetch("https://api.windy.com/webcams/api/v3/webcams", timeout=30, headers={**BROWSER, "x-windy-api-key": key}, params={"nearby": f"{lat},{lon},{r}", "include": "images,location,urls", "limit": 50}).json()
        rows = []
        for w in body.get("webcams") or []:
            at, img = w.get("location") or {}, ((w.get("images") or {}).get("current") or {})
            if at.get("latitude") is not None: rows.append([round(at["longitude"], 4), round(at["latitude"], 4), w.get("title") or "", "img", img.get("preview") or img.get("thumbnail") or "", "Windy 웹캠", at.get("country_code") or "", (w.get("urls") or {}).get("detail") or ""])
        return table(cols, rows)
    return cached(f"cams_windy:{lat}:{lon}:{r}", 600, make)


def live_weather(q):
    lat, lon = round(num(q.get("lat"), 37.5), 2), round(num(q.get("lon"), 127.0), 2)
    return cached(f"weather:{lat}:{lon}", 900, lambda: fetch("https://api.open-meteo.com/v1/forecast", params={"latitude": lat, "longitude": lon, "current": "temperature_2m,wind_speed_10m,wind_direction_10m,weather_code,precipitation,cloud_cover"}).json().get("current") or {})


def live_search(q):
    """지명 찾기 (photon, OpenStreetMap 자료)."""
    text = q.get("q", "").strip()[:60]
    if len(text) < 2: return {"rows": []}
    def make():
        rows = []
        for f in fetch("https://photon.komoot.io/api/", params={"q": text, "limit": 7}, timeout=15).json().get("features") or []:
            p = f["properties"]
            rows.append({"name": p.get("name") or "", "note": ", ".join(x for x in (p.get("city"), p.get("state"), p.get("country")) if x and x != p.get("name")), "lon": f["geometry"]["coordinates"][0], "lat": f["geometry"]["coordinates"][1], "kind": p.get("osm_value") or ""})
        return {"rows": rows}
    return cached("search:" + text.lower(), 3600, make)


LIVE = {"flights": live_flights, "world": live_world, "mil": live_mil, "flight": live_flight, "track": live_track, "ships": live_ships, "sats": live_sats, "launches": live_launches, "quakes": live_quakes, "eonet": live_eonet, "gdacs": live_gdacs,
        "fires": live_fires, "radar": live_radar, "outages": live_outages, "conflict": live_conflict, "ucdp": live_ucdp,
        "advisories": live_advisories, "ship": live_ship, "sanctioned": live_sanctioned, "dark": live_dark, "hot_ports": live_hot_ports, "hot_airports": live_hot_airports, "wb": live_wb, "news": live_news, "trends": live_trends, "social": live_social, "country": live_country, "person": live_person, "cams_kr": live_cams_kr, "cams_windy": live_cams_windy,
        "weather": live_weather, "search": live_search, "incidents_kr": live_incidents_kr, "roadworks_kr": live_roadworks_kr, "kma_warn": live_kma_warn, "seoul_acc": live_seoul_acc,
        "disaster_kr": live_disaster_kr, "hazmat_kr": live_hazmat_kr}


# 기상청 API허브 (kma.py): 설정 읽기·붙잡기를 같이 쓰고, 레이어 자료(live/kma_…)와 자료실 주소(/atlas/kma/…)를 여기에 붙인다
kma_hub.attach(conf=conf, cached=cached)
LIVE.update(kma_hub.LIVE)
router.include_router(kma_hub.router)
router.include_router(jp_quake.router)  # /jp/quake — 일본 지진 실시간 창 (jp_quake.py, 2026-10-22)
LIVE.update(jp_quake.LAYERS)  # live/jp_jma — 일본 탭 '지진' 레이어 (지진 창과 같은 값, 2026-10-26)
router.include_router(jp_tsunami.router)  # /jp/quake/tsunami — 지진 창의 쓰나미 칸 (2026-10-27)
LIVE.update(jp_tsunami.LAYERS)  # live/jp_tsunami · jp_dart — 일본 탭 '지진·쓰나미' 레이어 (2026-10-27)
router.include_router(quake_alerts.router)  # /quake/alerts · /quake/kr_impact (2026-10-27)
LIVE.update(quake_alerts.LAYERS)  # live/kr_quake_jma · jp_jma(한국 영향 칸을 붙인 판으로 덮어씀) — jp_quake.LAYERS 뒤에 둘 것 (2026-10-27)
LIVE.update(kr_tide.LAYERS)  # live/kr_tide — 대한민국 탭 '한국 해안 조위' (2026-10-27)
LIVE.update(ioc_tide.LAYERS)  # live/ioc_tide — 일본·대한민국 탭 '동아시아 해안 조위 (IOC)' (2026-10-27)


# ================================================================ 내보내기
@router.get("/live/{name}")
def get_live(name: str, request: Request):
    if name not in LIVE: raise HTTPException(status_code=404, detail="없는 자료")
    q = {k: v for k, v in request.query_params.items() if k != "_by"}
    if name == "cams_kr" and request.headers.get("x-api-token"): q["_by"] = "cctv"  # 스크립트(내 PC의 CCTV 연구 수집)가 부른 것 — 국가교통정보센터 이달 한도에서 먼저 멈춘다
    try: return LIVE[name](q)
    except HTTPException: raise
    except Exception as e:
        if isinstance(e, its_quota.QuotaStop) or str(e).startswith("QuotaStop: "):  # 한도로 멈춘 까닭은 그대로 보여 준다 (열쇠·주소가 없는 글)
            text = str(e)[len("QuotaStop: "):] if str(e).startswith("QuotaStop: ") else str(e)
            ERRORS[name] = f"{time.strftime('%H:%M')} {text[:140]}"
            raise HTTPException(status_code=503, detail=f"{name}: {text}")
        ERRORS[name] = f"{time.strftime('%H:%M')} {type(e).__name__}: {str(e)[:100]}"
        raise HTTPException(status_code=502, detail=f"{name}: 받지 못했습니다 ({type(e).__name__})")


SET_LOCK = threading.Lock()
RE_KEY_VALUE = re.compile(r"^[!-~]{0,512}$")  # 보이는 아스키만 (띄어쓰기·줄바꿈 없음)


@router.post("/keys")
def put_key(body: dict = Body(default={})):
    """관제 화면의 '열쇠 넣기' (2026-10-27 사용자 "그거 열쇠넣는줄 만들어줘봐"): KEYS 에 있는 이름만 data/settings.json 에 쓴다.
    사이트 전체 로그인 뒤에만 닿는다(auth.py · 쿠키 SameSite=Lax 라 다른 사이트에서 몰래 보낸 요청엔 로그인이 실리지 않는다). 넣은 값은 되돌려 주지 않는다. 빈 값 = 지우기"""
    name, value = str(body.get("name") or ""), str(body.get("value") or "").strip()
    if name not in KEYS: raise HTTPException(status_code=400, detail="모르는 열쇠 이름입니다")
    if not RE_KEY_VALUE.match(value): raise HTTPException(status_code=400, detail="열쇠 모양이 이상합니다 (띄어쓰기·한글 없이, 512자 안)")
    with SET_LOCK:
        try:
            secret_vault.set_secret(name, value)
        except secret_vault.VaultError as e:
            raise HTTPException(status_code=503, detail=str(e))
        MEM.pop("settings", None)
    return {"ok": True, "name": name, "set": bool(value)}


@router.get("/set/{name}")
def get_set(name: str):
    if name.lower() in {"cables", "landing"}: raise HTTPException(status_code=404, detail="게시용에서 제외된 자료")
    if not re.match(r"^[\w-]{1,40}$", name): raise HTTPException(status_code=404)
    with open(ensure_set(name), "rb") as f: return Response(f.read(), media_type="application/json", headers={"Cache-Control": "max-age=600"})


@router.get("/layers")
def get_layers():
    with open(os.path.join(ASSET_DIR, "atlas_layers.json"), "r", encoding="utf-8") as f: body = json.load(f)
    return {**body, "keys": {name: bool(conf(name)) for name in KEYS}, "key_for": KEYS}


@router.get("/status")
def get_status():
    """출처별 상태: 열쇠가 들어갔는지, 받다가 난 오류, 받아 둔 정적 자료의 나이. 값 자체는 내보내지 않는다."""
    now = time.time()
    sets = {name: (f"{(now - os.path.getmtime(set_path(name))) / 86400:.1f}일 전" if os.path.exists(set_path(name)) else "없음") for name in SETS}
    return {"keys": {name: {"set": bool(conf(name)), "for": what} for name, what in KEYS.items()}, "errors": ERRORS, "sets": sets,
            "ships": {"stream": AIS["state"], "known": len(AIS["ships"]), "messages": AIS["count"]}, "conflict": {"events": len(GD["events"]), "files": len(GD["files"]), "newest": GD["last"]}, "cached": len(MEM), "opensky_left": OPENSKY["left"],
            "its": its_quota.status(),
            "kma": {k: v for k, v in kma_hub.usage().items() if k in ("day", "calls", "bytes", "lab_calls", "refused", "stopped", "last_error")}}


CAM_HOSTS = {"at": 0.0, "hosts": set()}
@router.get("/cam")
def get_cam(u: str):
    """카메라 그림을 대신 받아 준다 (http 주소라 브라우저가 못 여는 경우). 카메라 목록에 있는 곳의 주소만 받는다."""
    if time.time() - CAM_HOSTS["at"] > 3600:
        CAM_HOSTS.update(at=time.time(), hosts={urlparse(r[4]).hostname for r in read_set("cams")["rows"]})
    target = urlparse(u)
    if target.scheme not in ("http", "https") or target.hostname not in CAM_HOSTS["hosts"]: raise HTTPException(status_code=403, detail="목록에 없는 카메라")
    try: res = requests.get(u, headers=BROWSER, timeout=15, stream=True)
    except Exception: raise HTTPException(status_code=502, detail="카메라가 응답하지 않습니다")
    body = res.raw.read(6_000_000, decode_content=True)
    if res.status_code != 200 or not res.headers.get("content-type", "").startswith("image/"): raise HTTPException(status_code=502, detail="그림이 아닙니다")
    return Response(body, media_type=res.headers["content-type"], headers={"Cache-Control": "no-store"})


# 대한민국 지도 탭의 바탕 지도: 브이월드(국토교통부 공간정보 오픈플랫폼)의 지도 타일. 주소에 열쇠가 들어가므로 브라우저가 직접 받지 않고 서버가 대신 받아 준다 (사이트는 로그인 뒤에만 열린다).
# 타일은 메모리에 잠깐만 들고 있는다(디스크에 쌓지 않는다). 브라우저에는 하루 동안 다시 묻지 않게 한다
VWORLD_LAYERS = {"Base": ("png", 19), "white": ("png", 18), "midnight": ("png", 18), "Hybrid": ("png", 19), "Satellite": ("jpeg", 19)}  # 층 이름 -> (그림 종류, 가장 가까운 단계). 가장 먼 단계는 6
TILE_HTTP = requests.Session()
TILE_MEM, TILE_MAX = {}, 1500  # 주소 -> (그림, 종류). 오래된 것부터 버린다


@router.get("/tile/vworld/{layer}/{z}/{y}/{x}")
def tile_vworld(layer: str, z: int, y: int, x: int, request: Request):
    spec, key = VWORLD_LAYERS.get(layer), conf("vworld_key")
    if not spec or not (6 <= z <= spec[1]) or not (0 <= x < 2 ** z and 0 <= y < 2 ** z): raise HTTPException(status_code=404, detail="없는 타일")
    if not key: raise HTTPException(status_code=404, detail="vworld_key가 없습니다")
    name = f"{layer}/{z}/{y}/{x}"
    hit = TILE_MEM.pop(name, None)
    if not hit:
        try:  # 브이월드는 열쇠를 쓸 사이트 주소를 등록받는다: 화면이 온 주소(Referer)를 그대로 넘긴다
            res = TILE_HTTP.get(f"https://api.vworld.kr/req/wmts/1.0.0/{key}/{name}.{spec[0]}", headers={"User-Agent": BROWSER["User-Agent"], "Referer": request.headers.get("referer") or ""}, timeout=15)
        except Exception as e:
            ERRORS["vworld"] = f"{time.strftime('%H:%M')} 브이월드 연결 실패 ({type(e).__name__})"
            raise HTTPException(status_code=502, detail="브이월드 연결 실패")
        kind = res.headers.get("Content-Type", "")
        if res.status_code != 200 or not kind.startswith("image/"):  # 열쇠가 틀리면 200에 오류 글(XML)이 온다
            why = re.search(r"<ExceptionText>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</ExceptionText>", res.text, re.S) if "xml" in kind else None
            ERRORS["vworld"] = f"{time.strftime('%H:%M')} 브이월드 HTTP {res.status_code}: {(why.group(1) if why else '').replace(key, '…')[:80]}"
            raise HTTPException(status_code=404, detail="타일 없음")
        hit = (res.content, kind)
        ERRORS.pop("vworld", None)
    TILE_MEM[name] = hit  # 방금 쓴 것을 맨 뒤로
    while len(TILE_MEM) > TILE_MAX: TILE_MEM.pop(next(iter(TILE_MEM)))
    return Response(hit[0], media_type=hit[1], headers={"Cache-Control": "public, max-age=86400"})


# ---------------------------------------------------------------- OpenFreeMap 지도 조각 중계 · 디스크 보관 (2026-10-18)
# 사용자: "맵렌더링 속도좀 개선시켜봐" → 원인은 해외(OpenFreeMap, Cloudflare)에서 조각을 받는 시간: 서울 z14 한 조각 최대 744KB · 처음 0.7~1.5초 · 캐시에 있어도 0.15~0.23초.
# 네비 화면(atlas.js transformRequest)이 조각·글꼴을 이 주소로 받는다 → NAS가 한 번 받은 것은 atlas_data/ofm_cache/에 두고 곧바로 준다 (판 번호가 주소에 있어 바뀌지 않는 파일).
# 지우지 않는다 — 크기는 /atlas/ofm_status로 본다. 처음 가는 곳은 화면이 길 앞쪽을 미리 받아 둔다 (atlas.js nvPrefetch)
OFM_LOCK, OFM_WAIT, OFM_USE = threading.Lock(), {}, {"hit": 0, "miss": 0, "fail": 0, "bytes_in": 0}


@router.get("/file/{name}")
def get_file(name: str):
    """관제 화면의 스크립트·스타일 파일. 요청마다 읽으므로 저장하면 바로 반영된다."""
    path = os.path.join(ASSET_DIR, name)
    if not RE_FILE.match(name) or not os.path.exists(path): raise HTTPException(status_code=404)
    with open(path, "rb") as f: body = f.read()
    return Response(body, media_type="text/css; charset=utf-8" if name.endswith(".css") else "application/javascript; charset=utf-8", headers={"Cache-Control": "no-cache"})
