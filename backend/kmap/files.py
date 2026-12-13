"""국내 지도 캐시 위치."""
import os

from secret_vault import data_dir

DATA_DIR = data_dir()
SECT_FILE = os.path.join(DATA_DIR, "kr_sectors.json")

CONS_FILE = os.path.join(DATA_DIR, "kr_index_members.json")
