"""TipRanks 공식 API."""
import json
import threading

import requests

import secret_vault

# ---- TipRanks 공식 MCP (mcp.tipranks.com): 애널리스트별 의견 목록
# data/settings.json의 tipranks_api_key가 있어야 켜진다. 무료 등급은 한 달 50회라서 자동으로 부르지 않는다:
# 화면에서 버튼을 눌렀을 때만 종목당 1회 부르고, 받은 결과는 하루 동안 메모리에만 둔다 (약관이 허용하는 것은 운영에 필요한 일시 보관까지).
# 약관: 자기 앱에서 쓰는 것은 되지만 남에게 다시 배포하면 안 되고, 화면에 'Data by TipRanks'를 밝혀야 한다
TIPRANKS_URL = "https://mcp.tipranks.com/mcp/"
TIPRANKS = {"cache": {}, "usage": None, "usage_ts": 0.0, "error": None, "lock": threading.Lock()}
TIPRANKS_TTL = 24 * 3600


def tipranks_tool(name, args, key):
    """MCP 도구 한 번 호출. get_my_usage와 연결 절차 말고는 전부 월 한도에서 1회씩 빠진다"""
    res = requests.post(TIPRANKS_URL, timeout=30, headers={"Content-Type": "application/json", "Accept": "application/json, text/event-stream", "Authorization": f"Bearer {key}"},
                        json={"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": args}})
    if res.status_code == 429: raise RuntimeError("TipRanks 호출 한도를 다 썼습니다")
    if res.status_code in (401, 403): raise RuntimeError("TipRanks 열쇠가 받아들여지지 않았습니다")
    res.raise_for_status()
    text = res.content.decode("utf-8", "replace")
    if "event-stream" in res.headers.get("content-type", ""):  # 응답이 이벤트 줄(data: {...})로 온다. 요청 번호가 맞는 것을 고른다
        lines = [line[5:].strip() for line in text.splitlines() if line.startswith("data:")]
        text = next((line for line in lines if '"id":1' in line.replace(" ", "")), lines[-1] if lines else "")
    msg = json.loads(text)
    if msg.get("error"): raise RuntimeError(str(msg["error"].get("message") or msg["error"])[:200])
    result = msg.get("result") or {}
    data = result.get("structuredContent")
    if data is None:
        body = "".join(c.get("text", "") for c in result.get("content") or [] if c.get("type") == "text")
        try: data = json.loads(body)
        except ValueError: data = body
    if result.get("isError"): raise RuntimeError(str(data)[:200])
    return data["result"] if isinstance(data, dict) and list(data) == ["result"] else data  # 목록은 {"result": [...]}로 싸여 온다


def tipranks_key(): return secret_vault.get_secret("tipranks_api_key")
