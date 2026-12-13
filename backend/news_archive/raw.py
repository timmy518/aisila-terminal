# """보관 기사 원문 임시 저장."""
# import gzip
# import os
# import re
# import time

# from news_archive.clock import KST
# from news_archive.names import RAW_DIR


# def stage_raw(root, item, raw):
#     stage = os.path.join(root, RAW_DIR, "임시", time.strftime("%Y-%m-%d", time.gmtime(int(item["ts"]) + KST)))
#     os.makedirs(stage, exist_ok=True)
#     with gzip.open(os.path.join(stage, re.sub(r"[^0-9A-Za-z가-힣]+", "_", str(item["src"])) + "__" + str(item["id"]) + ".html.gz"), "wb") as f: f.write(raw)
