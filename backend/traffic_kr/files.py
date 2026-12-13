"""교통정보 설정 및 사용량 경로."""
import os

from secret_vault import data_dir

DATA_DIR = data_dir()
SETTINGS_FILE, USAGE_FILE = os.path.join(DATA_DIR, "settings.json"), os.path.join(DATA_DIR, "its_usage.json")
