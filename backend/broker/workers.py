"""토스 작업 등록."""
import os

from broker.stream import stream_loop
from broker.us_loop import us_loop

def register_workers(workers):
    if os.getenv("TOSS_THREADS", "1") != "0":
        workers.add("toss-kr", stream_loop, "kr")
        workers.add("toss-us", stream_loop, "us")
        workers.add("toss-us-rest", us_loop)
