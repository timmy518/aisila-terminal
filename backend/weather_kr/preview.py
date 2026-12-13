"""기상청 자료실 응답 미리보기."""
import json

from weather_kr.hooks import conf
from weather_kr.table_preview import guess_table
from weather_kr.text import text_of
from weather_kr.usage import usage


def preview(body, base, cut, skipped, is_image):
    out = {"bytes": len(body), "cut": cut, "type": base, "skipped": skipped, "usage": usage()}
    if is_image: return {**out, "kind": "image"}
    if b"\0" in body[:2000] or base in ("application/octet-stream", "application/x-gzip", "application/zip"): return {**out, "kind": "file", "note": "글이 아닌 자료(이진 파일)입니다. '파일 받기'로 받으세요."}
    text = text_of(body).replace(conf("kma_key") or "\0", "…")
    if text.lstrip()[:1] in "{[" and len(text) < 2_500_000:
        try: return {**out, "kind": "json", "data": json.loads(text)}
        except ValueError: pass
    return {**out, "kind": "text", "text": text[:400_000], "table": None if text.lstrip()[:1] == "<" else guess_table(text)}
