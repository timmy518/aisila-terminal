# """보관 기사 이름 충돌 처리."""
# import os

# from news_archive.filenames import file_name


# def destination(folder, item):
#     name = file_name(item)
#     path = os.path.join(folder, name + ".html")
#     if os.path.exists(path): name += " (" + str(item["id"])[:6] + ")"; path = os.path.join(folder, name + ".html")  # 같은 날 같은 언론사의 같은 제목
#     return name, path
