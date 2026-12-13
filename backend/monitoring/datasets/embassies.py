"""공관 자료 조회."""
import requests

from monitoring.http import POLITE
from monitoring.records import table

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
