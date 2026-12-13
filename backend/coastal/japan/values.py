"""일본 쓰나미 발표 형식."""
import re
from datetime import datetime

def items(x): return x if isinstance(x, list) else [x] if isinstance(x, dict) else []


def txt(v):
    """값이 글이면 그대로, {'value': …, 'description': …} 같은 꾸러미면 쓸 만한 것을 골라 글로"""
    if v is None: return ""
    if isinstance(v, dict):
        for k in ("value", "#text", "text", "description", "Name", "name"):
            if v.get(k) not in (None, ""): return str(v[k])
        return ""
    return str(v)


def epoch(s):
    try: return int(datetime.fromisoformat(str(s)).timestamp())
    except (TypeError, ValueError): return None


def kind_of(name): return (re.search(r"_(VTSE\d\d)_", name or "") or [None, ""])[1]
