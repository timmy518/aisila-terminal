"""로그인 관련 파일 경로."""
import os

from secret_vault import data_dir

DATA_DIR = data_dir()
AUTH_FILE, CODE_FILE, SETTINGS_FILE = os.path.join(DATA_DIR, "auth.json"), os.path.join(DATA_DIR, "auth_setup_code.txt"), os.path.join(DATA_DIR, "settings.json")
