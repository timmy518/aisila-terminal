"""공개 제재 목록 읽기."""
import csv
import io
import re

import requests

from monitoring.http import BROWSER, fetch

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
