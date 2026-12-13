# """보관 기사 파일 이름."""
# from news_archive.clock import day_of

# FULLWIDTH = str.maketrans({'"': "＂", "?": "？", ":": "：", "/": "／", "\\": "＼", "*": "＊", "<": "＜", ">": "＞", "|": "｜", "\r": " ", "\n": " ", "\t": " "})


# def file_name(item):
#     """yyyy-mm-dd [언론사명] 제목 (날짜는 폴더와 같은 꼴). 파일 이름에 못 쓰는 글자는 비슷한 전각 글자로 바꾸고, 너무 길면 자른다 (NAS의 이름 한도는 255바이트)"""
#     name = f"{day_of(item['ts'])} [{str(item['src']).translate(FULLWIDTH).strip()}] {' '.join(str(item['title']).translate(FULLWIDTH).split())}".rstrip(". ")
#     while len(name.encode("utf-8")) > 200: name = name[:-1]
#     return name.rstrip(". ")
