# """기사 보관 목록 입출력."""
# import csv
# import os

# from news_archive.names import INDEX, INDEX_COLS

# def index_rows(folder):
#     try:
#         with open(os.path.join(folder, INDEX), "r", encoding="utf-8-sig", newline="") as f: return list(csv.DictReader(f))
#     except (OSError, csv.Error): return []


# def index_add(folder, row):
#     path = os.path.join(folder, INDEX)
#     fresh = not os.path.exists(path)
#     with open(path, "a", encoding="utf-8-sig", newline="") as f:  # 엑셀에서 바로 열리게 BOM을 붙인다
#         writer = csv.writer(f)
#         if fresh: writer.writerow(INDEX_COLS)
#         writer.writerow(row)
