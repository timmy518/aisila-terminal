"""도로 사고·공사·안내 분류 기준."""
import re

RE_ACCIDENT_WORD = re.compile(r"사고|추돌|충돌|전복|전도|화재|고장|낙하물|견인")
RE_ROAD_REQUEST = re.compile(r"국민참여단|포트홀|보도블록|맨홀|보수|요청|바랍니다|해\s*주세요|제보|민원")  # 도로를 고쳐 달라는 시민 신고
# 도로공사가 '기타'로 올리는 안내를 가른다: 차단(임시폐쇄·장기차단·통행 제한), 공사(작업), 휴게소 안내(화장실·주유소 이용불가)
RE_ETC_CLOSED = re.compile(r"폐쇄|차단|통제|통행\s*제한|진입\s*금지|우회")
RE_ETC_WORK = re.compile(r"공사|작업|보수|정비")
RE_ETC_SERVICE = re.compile(r"화장실|주유소|충전소|휴게소|영업|이용\s*불가|점검")
