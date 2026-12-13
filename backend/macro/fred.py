"""FRED 경제 통계 조회."""
import io
import re
import zipfile
from concurrent.futures import ThreadPoolExecutor

import requests

from markets.http import PLAIN_UA

class FredDown(RuntimeError): pass  # FRED가 점검 안내 등 웹페이지를 돌려줌 — '자료 부족'과 구분해 화면에 알린다


def fred_series(ids, start=None):
    """FRED 시리즈 여러 개를 키 없이 CSV로 받는다. start(YYYY-MM-DD)를 주면 그 뒤만 받는다. 반환: {시리즈: [(날짜, 값), ...]}"""
    def fetch(chunk):
        url = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=" + ",".join(chunk)
        if start: url += "&cosd=" + ",".join([start] * len(chunk))  # 시작일은 시리즈마다 따로 줘야 먹는다
        res = requests.get(url, headers=PLAIN_UA, timeout=25)
        res.raise_for_status()
        if res.content[:2] != b"PK" and (res.text.lstrip()[:1] == "<" or "html" in (res.headers.get("content-type") or "")):  # 자료 대신 웹페이지 (10-22: 200으로 'Site Maintenance' 안내를 돌려줬다)
            raise FredDown("FRED 점검 중" if re.search(r"maintenance", res.text, re.I) else "FRED가 자료 대신 웹페이지를 돌려줌")
        if res.content[:2] != b"PK": return [res.text]
        book = zipfile.ZipFile(io.BytesIO(res.content))  # 주기(월·분기·일)가 섞이면 주기별 CSV를 묶은 zip으로 온다
        return [book.read(name).decode("utf-8") for name in book.namelist() if name.endswith(".csv")]

    out = {sid: [] for sid in ids}
    chunks = [ids[i:i + 10] for i in range(0, len(ids), 10)]  # 한 번에 12개까지만 담아준다
    with ThreadPoolExecutor(max_workers=len(chunks)) as pool:
        texts = [text for part in pool.map(fetch, chunks) for text in part]
    for text in texts:
        lines = text.splitlines()
        columns = lines[0].split(",")[1:]
        for line in lines[1:]:
            cells = line.split(",")
            for sid, cell in zip(columns, cells[1:]):
                try: out[sid].append((cells[0], float(cell)))
                except (ValueError, KeyError): continue  # 값이 없는 칸은 비어 있거나 "."
    return out
