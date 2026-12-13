"""시장 관련 기사 판정."""
import re

from news.topics import RE_CRYPTO, RE_GENERAL

RE_SOFT_KEEP = re.compile(r"매출|영업이익|수출|공급망|인수|합병|상장|투자|집회|시위")  # 연예·스포츠 얘기가 섞여도 남길 산업·사회 소식
# 증시·분쟁·정치·크립토·산업 소식인가. 구역 이름표나 제목 낱말만으로 판단할 때, 이런 소식이면 연예·스포츠·홍보 낱말이 섞여 있어도 그쪽으로 넘기지 않는다
hard_news = lambda title: bool(RE_CRYPTO.search(title) or RE_SOFT_KEEP.search(title) or any(pattern.search(title) for _, pattern in RE_GENERAL))
