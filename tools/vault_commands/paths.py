"""키 관리 명령의 설정 파일 경로."""
import os

import secret_vault

ROOT = os.path.dirname(secret_vault.BASE)


def _data_dir():
    return secret_vault.data_dir()


def _settings_file():
    return os.path.join(_data_dir(), "settings.json")


def _auth_file():
    return os.path.join(_data_dir(), "auth.json")


def _env_file():
    custom = (os.getenv("AISILA_ENV_FILE") or "").strip()
    return custom or os.path.join(ROOT, ".env")
