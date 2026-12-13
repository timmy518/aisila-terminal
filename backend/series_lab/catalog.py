"""랩 자료 목록 읽기."""
import json
import os

from app_paths import BASE

def catalog():
    with open(os.path.join(BASE, "lab_catalog.json"), "r", encoding="utf-8") as f: return json.load(f)
