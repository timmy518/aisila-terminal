"""API 키·인증 비밀값 전용 AES-256-GCM 암호화 저장소 (2026-12-07).

설계 원칙:
- 암호화 키 파일(기본 backend/data/secrets.enc.json)과 AES-256 마스터키 파일(별도 경로, 컨테이너에는 :ro 읽기 전용 마운트)을 분리한다.
- 메모리에는 암호화된 JSON 구조와 마스터키 바이트만 파일 stat(mtime_ns·size) 기준으로 들고 있으며,
  실제 평문 키는 get_secret(name) 호출 순간에만 메모리 안에서 복호화해 반환한다(디스크·로그·전역 상수에 평문 미보관).
- 항목마다 12바이트 CSPRNG Nonce를 새로 생성하고, 키 이름을 AAD(aisila-vault:v1:<name>)로 바인딩해 변조 및 키 바꿔치기를 차단한다.
- 오류 메시지와 상태 응답에는 비밀값·암호문·마스터키 내용을 절대 포함하지 않는다.
"""
from vault_store.cache import clear_cache
from vault_store.format import ALGORITHM, KEY_BYTES, NONCE_BYTES, VERSION, VaultError
from vault_store.initialize import init_master_key
from vault_store.inspect_values import all_secret_values, list_names
from vault_store.names import (
    ALL_SECRET_KEYS,
    AUTH_SECRET_KEYS,
    ENV_SECRET_KEYS,
    SETTINGS_SECRET_KEYS,
    is_secret_key,
)
from vault_store.paths import BASE, CONTAINER_MASTER_PATH, data_dir, master_key_path, vault_path
from vault_store.read import get_secret, has_secret
from vault_store.rotate import rotate_master_key
from vault_store.summary import status
from vault_store.write import delete_secret, set_many, set_secret

__all__ = [
    "ALGORITHM",
    "ALL_SECRET_KEYS",
    "AUTH_SECRET_KEYS",
    "BASE",
    "CONTAINER_MASTER_PATH",
    "ENV_SECRET_KEYS",
    "KEY_BYTES",
    "NONCE_BYTES",
    "SETTINGS_SECRET_KEYS",
    "VERSION",
    "VaultError",
    "all_secret_values",
    "clear_cache",
    "data_dir",
    "delete_secret",
    "get_secret",
    "has_secret",
    "init_master_key",
    "is_secret_key",
    "list_names",
    "master_key_path",
    "rotate_master_key",
    "set_many",
    "set_secret",
    "status",
    "vault_path",
]
