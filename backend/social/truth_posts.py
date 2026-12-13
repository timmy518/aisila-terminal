"""트루스소셜 게시물 해석."""
from social.text import _social_text


def truth_posts(res):
    out = []
    for s in res.json():
        src = s.get("reblog") or s
        text = _social_text(src.get("content")) or ("(사진·영상)" if src.get("media_attachments") else "")
        if s.get("reblog") and text: text = "↻ " + text  # 다른 계정 글을 다시 올린 것
        out.append((text, s.get("url") or src.get("url") or "", s.get("created_at") or ""))
    return out
