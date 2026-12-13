# """보관한 기사 목록 복원."""
# from news_archive.clock import folder_of
# from news_archive.index import index_rows
# from news_archive.state import STATE


# def restore_seen(root, now, seen):
#     if not seen:  # 다시 켜졌을 때: 어제와 오늘의 목록에 있는 것은 다시 받지 않는다
#         for back in (0, 1):
#             for row in index_rows(folder_of(root, now - back * 86400)): seen[row.get("id")] = now
#         STATE["saved"] = sum(1 for row in index_rows(folder_of(root, now)) if str(row.get("결과", "")).startswith("저장"))
