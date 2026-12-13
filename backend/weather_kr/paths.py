"""기상청 설정과 자료 경로."""
import os

from app_paths import BASE
from secret_vault import data_dir

DATA_DIR = data_dir()
SETTINGS_FILE, USAGE_FILE = os.path.join(DATA_DIR, "settings.json"), os.path.join(DATA_DIR, "kma_usage.json")
STN_FILE, CATALOG_FILE = os.path.join(BASE, "atlas_data", "kma_stations.json"), os.path.join(BASE, "kma_catalog.json")
