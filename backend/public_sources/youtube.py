"""Read a single published video or channel. No media download, comments or profiles."""
from datetime import datetime, timezone
import re

from public_sources.errors import SourceError
from public_sources.labels import label
from public_sources.transport import fetch_json

VIDEO = "[a-zA-Z0-9_-]{11}"
CHANNEL = "UC[a-zA-Z0-9_-]{22}"


def _timestamp(text):
    d = datetime.fromisoformat(text.replace("Z","+00:00"))
    if not d.tzinfo:
        raise SourceError("format")
    return d.astimezone(timezone.utc).isoformat(timespec="seconds")


def _get(kind, query, credential, fields):
    if not re.fullmatch(VIDEO if kind == "videos" else CHANNEL, query):
        raise SourceError("input")
    response = fetch_json("youtube", "/youtube/v3/"+kind, params={
        "id":query, "part":"snippet,status", "fields":"items(id,status(privacyStatus),snippet("+fields+"))",
    }, auth={"X-Goog-Api-Key":credential})
    items = response.get("items")
    if not isinstance(items,list):
        raise SourceError("format")
    if not items:
        raise SourceError("missing")
    row = items[0]
    if row.get("id") != query or row.get("status",{}).get("privacyStatus") != "public":
        raise SourceError("missing")
    return row["snippet"]


def video(query, credential):
    info = _get("videos", query, credential, "publishedAt,title,channelId,channelTitle")
    channel = info["channelId"]
    if not re.fullmatch(CHANNEL, channel):
        raise SourceError("format")
    return {"caption":"YouTube · 영상 공개 시각 UTC · 촬영 시각과 다를 수 있습니다.",
            "records":[{"key":query, "title":label(info["title"]), "date":_timestamp(info["publishedAt"]),
                        "url":"https://www.youtube.com/watch?v="+query, "channelId":channel,
                        "fields":{"채널":label(info.get("channelTitle")), "채널 ID":channel, "영상 ID":query}}]}


def channel(query, credential):
    info = _get("channels", query, credential, "publishedAt,title")
    return {"caption":"YouTube · 채널 개설 시각 UTC · 기관 홈페이지의 채널 ID와 대조하세요.",
            "records":[{"key":query, "title":label(info["title"]), "date":_timestamp(info["publishedAt"]),
                        "url":"https://www.youtube.com/channel/"+query,
                        "fields":{"채널 ID":query,"인증":"기관 공식 여부는 수동 확인"}}]}
