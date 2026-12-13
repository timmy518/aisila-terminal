"""보관함 경로 선택."""
import os

from app_paths import BASE

CONTAINER_MASTER_PATH = "/run/secrets/aisila_master.key"


def data_dir():
    return os.getenv("TERMINAL_DATA_DIR") or os.path.join(BASE, "data")


def vault_path():
    custom = (os.getenv("AISILA_VAULT_FILE") or "").strip()
    if custom:
        return custom
    return os.path.join(data_dir(), "secrets.enc.json")


def master_key_path():
    custom = (os.getenv("AISILA_MASTER_KEY_FILE") or "").strip()
    if custom:
        return custom
    if os.path.isfile(CONTAINER_MASTER_PATH):
        return CONTAINER_MASTER_PATH
    # PC·호스트 기본 경로: 저장소 상위 폴더 옆 aisila-secrets/master.key
    repo_root = os.path.dirname(BASE)
    parent = os.path.dirname(repo_root)
    return os.path.join(parent, "aisila-secrets", "master.key")
