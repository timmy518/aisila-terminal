"""Bluesky 글과 링크."""
from social.platforms import BSKY

def _bsky_handle(url):
    return url[len(BSKY):].split("/")[0]


def _bsky_text(rec):
    """글 본문을 웹 RSS 와 똑같이 만든다 — 같아야 번역 기억(본문으로 맞춤)이 그대로 쓰인다(10-28 계정 20곳 글 490개로 견줌):
    ① 본문 속 링크(facets, UTF-8 바이트 자리) 가운데 '...'로 줄여 표시한 것은 전체 주소로 ② 링크 카드 주소는 본문에 없을 때만 뒤에 붙이고
    ③ 다른 글을 인용한 글에는 RSS 가 붙이던 꼬리 문구를 붙인다"""
    raw, last = (rec.get("text") or "").encode("utf-8"), None
    spans = []
    for f in rec.get("facets") or []:
        uri = next((ft.get("uri") for ft in f.get("features") or [] if str(ft.get("$type", "")).endswith("#link") and ft.get("uri")), "")
        ix = f.get("index") or {}
        s, e = ix.get("byteStart"), ix.get("byteEnd")
        if uri and isinstance(s, int) and isinstance(e, int) and 0 <= s < e <= len(raw) and raw[s:e].rstrip().endswith((b"...", "…".encode("utf-8"))):
            spans.append((s, e, uri))  # 줄여 표시한 링크만 (온전히 보인 'golang.org/x/net' 같은 것은 RSS 도 그대로 뒀다)
    for s, e, uri in sorted(spans, reverse=True):
        if last is not None and e > last: continue  # 겹치는 자리는 건너뛴다
        raw, last = raw[:s] + uri.encode("utf-8") + raw[e:], s
    text, emb = raw.decode("utf-8", "replace"), rec.get("embed") or {}
    card = (emb.get("external") or {}).get("uri") if emb.get("$type") == "app.bsky.embed.external" else ""
    if card and card not in text: text += "\n" + card
    if emb.get("$type") in ("app.bsky.embed.record", "app.bsky.embed.recordWithMedia"): text += "\n\n[contains quote post or other embedded content]"
    return text
