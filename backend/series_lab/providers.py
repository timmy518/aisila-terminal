"""랩 자료 제공처와 보관 시간."""
from series_lab.dbnomics import src_dbn
from series_lab.financials import src_fin
from series_lab.fred import src_fred
from series_lab.world_bank import src_wb
from series_lab.yahoo import src_yahoo

# 소스 이름 -> (불러오는 함수, 다시 받기까지의 시간(초)). 여기에 한 줄을 더하면 소스가 늘어난다
SOURCES = {"yahoo": (src_yahoo, 1800), "fred": (src_fred, 6 * 3600), "dbn": (src_dbn, 12 * 3600), "wb": (src_wb, 24 * 3600), "fin": (src_fin, 6 * 3600)}
