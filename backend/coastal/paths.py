"""국내 조위 관측 파일 위치."""
import os

from app_paths import BASE

HERE = BASE

SETTINGS_FILE = os.path.join(os.getenv("TERMINAL_DATA_DIR") or os.path.join(HERE, "data"), "settings.json")
BASE_FILE = os.path.join(HERE, "atlas_data", "kr_tide", "baseline.json")
