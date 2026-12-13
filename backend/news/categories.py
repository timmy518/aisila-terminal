"""시장·전체 뉴스 노출 판정."""
import re

from news.korean import KO_RELEVANT, _ko_default
from news.notices import _is_junk
from news.sections import _is_soft
from news.topics import _classify

RE_PHOTO = re.compile(r"[\[(<]\s*(?:[A-Za-z]{0,3}포토[^\])>]{0,4}|사진|화보)\s*[\])>]")  # [포토], [사진], [MD포토] 같은 사진 설명 기사
# 도로 돌발 속보: '[속보] 경부고속도로 승용차 관련 사고 처리중'처럼 국가교통정보센터의 돌발 정보를 그대로 옮긴 한 줄짜리 기사 (하루 수십 건).
# 다른 분류에 섞이지 않게 '교통사고' 분류로 따로 모은다. 사건 기사로 쓴 사고 소식(…추돌…사망)은 여기 넣지 않는다
RE_TRAFFIC = re.compile(r"(?:사고|화재|고장|낙하물)\s*처리\s*중")
RE_TRAFFIC_WHERE = re.compile(r"속보|고속도로|국도|도로|터널|분기점|나들목|쉼터|휴게소|대교|(?<![A-Za-z])(?:IC|JC|JCT)(?![A-Za-z])")  # 도로 얘기일 때만 (회사 기사의 '사고 처리 중'은 아니다)


def item_cat(title, link, sections, lang, default):
    """(분류, 시장 탭에 내보낼지). 어느 화면에도 내보내지 않을 기사면 (None, False)"""
    if _is_junk(title, link, lang): return None, False
    if lang == "ko" and RE_TRAFFIC.search(title) and RE_TRAFFIC_WHERE.search(title): return "traffic", False
    if _is_soft(title, link, sections): return (None, False) if RE_PHOTO.search(title) else ("soft", False)  # 경기·행사 사진 설명은 한 번에 수십 건씩 올라와 목록을 덮는다
    if lang == "en": return _classify(title, default), True
    if lang != "ko":  # 영어 밖의 외국어(10-26): 분쟁·증시·정치로 걸리거나 피드 분류가 정해진 것(war 등)만 시장 탭에, 나머지는 '뉴스' 탭에만
        cat = _classify(title, default)
        return cat, cat != "general"
    cat = _classify(title, _ko_default(link, sections, default))
    if cat != "general": return cat, True
    cat = next((c for c, pattern in KO_RELEVANT if pattern.search(title)), None)
    return (cat, True) if cat else ("general", False)
