"""기상청 자료실 목록."""
import json
import os

from fastapi import HTTPException

from weather_kr.paths import CATALOG_FILE

CAT = {"at": 0.0, "mtime": 0.0, "items": {}, "list": []}


# kma_catalog.json의 API 목록 및 요청·응답 명세 출처는 기상청 API허브입니다.
# https://apihub.kma.go.kr/
def catalog():
    try: mtime = os.path.getmtime(CATALOG_FILE)
    except OSError: raise HTTPException(status_code=404, detail="kma_catalog.json이 없습니다")
    if mtime != CAT["mtime"]:
        with open(CATALOG_FILE, "r", encoding="utf-8") as fh: body = json.load(fh)
        CAT.update(mtime=mtime, items={i["id"]: i for i in body["items"]}, list=[[i["id"], i["cat"], i["sub"], i["group"], i["name"], i["kind"], i["path"].rsplit("/", 1)[-1]] for i in body["items"]])
    return CAT
