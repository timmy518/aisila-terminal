"""교통정보 한도 초과 응답 판독."""

def is_refusal(res):
    """그쪽 답이 '월간 호출 한도 초과'인가 (resultCode 4001 — 2026-10-16에 HTTP 401로 왔다)"""
    try:
        head = (res.json() or {}).get("header") or {}
        if str(head.get("resultCode")) == "4001": return True
    except Exception: pass
    try: return "4001" in res.text[:3000] and "한도" in res.text[:3000]
    except Exception: return False
