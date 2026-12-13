# """기사 꼬리말 판정."""
# import re

# RE_PROSE = re.compile(r"[다요음임함됨]\.(?=\s|$|[\"'”’)])")

# # 본문 틀이 기사 아래의 기자 소개·공유 단추·추천 기사·댓글 칸까지 감싸고 있는 사이트가 많다. 본문 문장이 세 줄 넘게 나온 뒤에 이런 줄을 만나면 거기서 끊는다
# TAIL_CUT = re.compile(r"^(.{0,14}다른\s?기사(\s?더?\s?보기)?(\s?\+)?|기자의 전체기사|SNS 기사보내기|이 기사를 공유합니다|내 댓글 모음|오늘의 추천기사|현재 분류 최신 기사|댓글 운영규정|로그인 후 댓글작성이 가능합니다\."
#                       r"|좋아요|추천해요|응원수|정기후원|후원하기|주요뉴스|함께 보면 좋은 기사|기사는 어떠셨나요\?|많이 본 기사|기사 추천|기사 관련 정보)$")


# def _trim_tail(lines):
#     """기사 아래에 붙은 것(기자 소개, 공유 단추, 추천 기사, 댓글 칸)을 끊는다. 끊으면 본문 문장의 절반 넘게 사라지는 자리에서는 끊지 않는다 (기사 중간에 낀 상자일 수 있다)"""
#     prose = [bool(RE_PROSE.search(line)) for line in lines]
#     seen = 0
#     for i, line in enumerate(lines):
#         if seen >= 3 and TAIL_CUT.match(line) and sum(prose[i:]) * 2 <= sum(prose): return lines[:i]
#         seen += prose[i]
#     return lines
