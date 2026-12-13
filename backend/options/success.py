"""옵션 조회 성공 상태."""
import time

from options.quota import OPT_SRC


def track_success(used, sym, chain):
    OPT_SRC[used].update(ok=time.time(), last=sym + " " + str(len(chain)) + "계약")
    if OPT_SRC[used]["pause"] <= time.time(): OPT_SRC[used]["error"] = ""  # 크레딧 과다로 쉬기로 한 글은 남긴다
