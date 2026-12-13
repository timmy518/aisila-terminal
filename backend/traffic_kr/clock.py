"""교통정보 집계 시각."""
import time

def kst(fmt, t=None): return time.strftime(fmt, time.gmtime((time.time() if t is None else t) + 9 * 3600))


def _hour_key(t=None): return kst("%m%d%H", t)


def _seed_hour(s):
    """its_month_seed 의 at('YYYY-MM-DD HH:MM') → 시 단위 열쇠 'MMDDHH'. 없으면 ''(이달 처음부터 더한다)"""
    at = str(s.get("at") or "")
    return at[5:7] + at[8:10] + at[11:13] if len(at) >= 13 else ""
