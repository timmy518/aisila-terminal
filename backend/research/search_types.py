"""종목 검색 범위와 허용 형식."""
import re

US_EXCHANGES = {"NMS", "NYQ", "NGM", "NCM", "ASE", "PCX", "BTS", "NAS", "NYS"}

RE_ANY_SYMBOL = re.compile(r"^[A-Z0-9^=.\-]{1,24}$")
SEARCH_TYPES = ("EQUITY", "ETF", "INDEX", "FUTURE", "CURRENCY", "CRYPTOCURRENCY", "MUTUALFUND")
