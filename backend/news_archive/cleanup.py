# """기사 문단 정리."""
# import re

# JUNK_LINE = re.compile(r"^(기자|이미지 확대|글자크기|글자 크기|공유하기|공유|프린트|인쇄|스크랩|닫기|확대|축소|가|가\+|가-|URL 복사|URL복사|기사저장|댓글|구독|구독하기|제보하기|\[?사진\]?|관련기사|광고|AD|\|"
#                        r"|기자명|작게|크게|트윗하기|Facebook|Kakao|link|top버튼|ADVERTISEMENT|기사의 본문 내용은 이 글자크기로 변경됩니다\.)$")

# JUNK_PART = re.compile(r"무단\s*전재|재배포\s*금지|저작권자|Copyright|All rights reserved|ⓒ|©|카카오톡.*제보|제보는|네이버.*구독|기사제보", re.I)


# def _clean(lines):
#     out, seen = [], set()
#     for line in lines:
#         line = " ".join(str(line).split())
#         if len(line) < 2 or line in seen or JUNK_LINE.match(line) or (len(line) < 90 and JUNK_PART.search(line)): continue
#         seen.add(line); out.append(line)
#     return out
