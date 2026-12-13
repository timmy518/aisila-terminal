"""API 키·인증 비밀값 전용 AES-256-GCM 암호화 저장소 (2026-12-07).

설계 원칙:
- 암호화 키 파일(기본 backend/data/secrets.enc.json)과 AES-256 마스터키 파일(별도 경로, 컨테이너에는 :ro 읽기 전용 마운트)을 분리한다.
- 메모리에는 암호화된 JSON 구조와 마스터키 바이트만 파일 stat(mtime_ns·size) 기준으로 들고 있으며,
  실제 평문 키는 get_secret(name) 호출 순간에만 메모리 안에서 복호화해 반환한다(디스크·로그·전역 상수에 평문 미보관).
- 항목마다 12바이트 CSPRNG Nonce를 새로 생성하고, 키 이름을 AAD(aisila-vault:v1:<name>)로 바인딩해 변조 및 키 바꿔치기를 차단한다.
- 오류 메시지와 상태 응답에는 비밀값·암호문·마스터키 내용을 절대 포함하지 않는다.
"""
import base64
import hashlib
import json
import os
import threading
from datetime import datetime, timedelta, timezone

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

VERSION = 1
ALGORITHM = "AES-256-GCM"
NONCE_BYTES = 12
KEY_BYTES = 32
KST = timezone(timedelta(hours=9))
BASE = os.path.dirname(os.path.abspath(__file__))
CONTAINER_MASTER_PATH = "/run/secrets/aisila_master.key"

# settings.json 에서 분리해 암호화 보관하는 민감 항목 (API 키·토큰·메일·연락처·DDNS)
SETTINGS_SECRET_KEYS = frozenset({
    "gemini_api_key",
    "claude_api_key",
    "translate_gas_url",
    "aisstream_key",
    "opensky_client_id",
    "opensky_client_secret",
    "its_kr_key",
    "ex_key",
    "data_go_kr_key",
    "data_go_kr_cam_key",
    "t_data_key",
    "utic_key",
    "windy_webcams_key",
    "ucdp_token",
    "finnhub_key",
    "toss_client_id",
    "toss_client_secret",
    "ecos_key",
    "kma_key",
    "seoul_key",
    "seoul_acc_key",
    "vworld_key",
    "kakao_rest_key",
    "tmap_app_key",
    "naver_client_id",
    "naver_client_secret",
    "gg_data_key",
    "ioc_slsmf_key",
    "tipranks_api_key",
    "marketdata_token",  # 파생 탭 옵션 자료 (12-08, market.OPT_KEYS)
    "alpaca_key_id",
    "alpaca_secret",
    "tradytics_key",
    "fish_key",
    "mail_user",
    "mail_pass",
    "mail_to",
    "sec_contact",
    "nas_ddns",
})

# .env 에서 분리해 암호화 보관하는 API 키
ENV_SECRET_KEYS = frozenset({
    "POLYGON_API_KEY",
    "DART_API_KEY",
})

# auth.json 에서 분리해 암호화 보관하는 인증 비밀값 (user.hash/salt 는 단방향 해시라 auth.json 유지)
AUTH_SECRET_KEYS = frozenset({
    "auth.api_token",
    "auth.secret",
    "auth.mail_pass",
})

ALL_SECRET_KEYS = SETTINGS_SECRET_KEYS | ENV_SECRET_KEYS | AUTH_SECRET_KEYS

_LOCK = threading.RLock()
_KEY_CACHE = {"path": "", "stamp": None, "key": None, "key_id": ""}
_VAULT_CACHE = {"path": "", "stamp": None, "doc": None}
_LAST_ERROR = ""


class VaultError(RuntimeError):
    """암호화 저장소 접근·복호화 실패 (비밀값이나 파일 원문을 담지 않는다)."""


def is_secret_key(name):
    return str(name or "") in ALL_SECRET_KEYS


def _now_iso():
    return datetime.now(KST).isoformat(timespec="seconds")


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


def _aad(name):
    return ("aisila-vault:v" + str(VERSION) + ":" + str(name)).encode("utf-8")


def _key_fingerprint(key_bytes):
    return hashlib.sha256(key_bytes).hexdigest()[:16]


def _parse_master_key(raw_bytes):
    """32바이트 원시 바이너리, 64자 hex, 또는 base64(32바이트) 형식을 모두 허용한다."""
    if len(raw_bytes) == KEY_BYTES:
        return raw_bytes
    text = raw_bytes.decode("ascii", errors="strict").strip()
    if text.startswith("base64:"):
        text = text[7:].strip()
    elif text.startswith("hex:"):
        text = text[4:].strip()
        try:
            decoded = bytes.fromhex(text)
        except ValueError as e:
            raise VaultError("마스터키 hex 형식이 올바르지 않습니다") from e
        if len(decoded) != KEY_BYTES:
            raise VaultError("마스터키 길이가 32바이트가 아닙니다")
        return decoded
    if len(text) == KEY_BYTES * 2:
        try:
            return bytes.fromhex(text)
        except ValueError:
            pass
    try:
        decoded = base64.b64decode(text.encode("ascii"), validate=True)
    except Exception as e:
        raise VaultError("마스터키 형식을 해석할 수 없습니다") from e
    if len(decoded) != KEY_BYTES:
        raise VaultError("마스터키 길이가 32바이트가 아닙니다")
    return decoded


def _load_master_key():
    path = master_key_path()
    try:
        st = os.stat(path)
    except FileNotFoundError as e:
        raise VaultError("마스터키 파일이 없습니다") from e
    except OSError as e:
        raise VaultError("마스터키 파일에 접근할 수 없습니다") from e
    stamp = (st.st_mtime_ns, st.st_size)
    if _KEY_CACHE["path"] == path and _KEY_CACHE["stamp"] == stamp and _KEY_CACHE["key"] is not None:
        return _KEY_CACHE["key"], _KEY_CACHE["key_id"]
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except OSError as e:
        raise VaultError("마스터키 파일을 읽지 못했습니다") from e
    key = _parse_master_key(raw)
    kid = _key_fingerprint(key)
    _KEY_CACHE.update(path=path, stamp=stamp, key=key, key_id=kid)
    return key, kid


def _load_vault_doc():
    path = vault_path()
    try:
        st = os.stat(path)
    except FileNotFoundError:
        return None
    except OSError as e:
        raise VaultError("암호화 키 파일에 접근할 수 없습니다") from e
    stamp = (st.st_mtime_ns, st.st_size)
    if _VAULT_CACHE["path"] == path and _VAULT_CACHE["stamp"] == stamp and _VAULT_CACHE["doc"] is not None:
        return _VAULT_CACHE["doc"]
    try:
        with open(path, "r", encoding="utf-8") as f:
            doc = json.load(f)
    except (OSError, ValueError) as e:
        raise VaultError("암호화 키 파일을 읽지 못했습니다") from e
    if not isinstance(doc, dict) or doc.get("v") != VERSION or doc.get("alg") != ALGORITHM or not isinstance(doc.get("keys"), dict):
        raise VaultError("암호화 키 파일 구조가 올바르지 않습니다")
    _VAULT_CACHE.update(path=path, stamp=stamp, doc=doc)
    return doc


def _atomic_write_json(path, doc):
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    tmp = f"{path}.tmp.{os.getpid()}.{threading.get_ident()}"
    data = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


def _encrypt_entry(aesgcm, name, value):
    nonce = os.urandom(NONCE_BYTES)
    ct = aesgcm.encrypt(nonce, value.encode("utf-8"), _aad(name))
    return {
        "n": base64.b64encode(nonce).decode("ascii"),
        "ct": base64.b64encode(ct).decode("ascii"),
        "at": _now_iso(),
    }


def _decrypt_entry(aesgcm, name, entry):
    if not isinstance(entry, dict) or "n" not in entry or "ct" not in entry:
        raise VaultError("암호화 항목 형식이 올바르지 않습니다: " + str(name))
    try:
        nonce = base64.b64decode(str(entry["n"]).encode("ascii"), validate=True)
        ct = base64.b64decode(str(entry["ct"]).encode("ascii"), validate=True)
    except Exception as e:
        raise VaultError("암호화 항목 base64가 손상됐습니다: " + str(name)) from e
    if len(nonce) != NONCE_BYTES:
        raise VaultError("Nonce 길이가 올바르지 않습니다: " + str(name))
    try:
        plain = aesgcm.decrypt(nonce, ct, _aad(name))
    except InvalidTag as e:
        raise VaultError("복호화 인증 태그 검증 실패 (마스터키 불일치 또는 위변조): " + str(name)) from e
    return plain.decode("utf-8")


def _record_error(msg):
    global _LAST_ERROR
    if _LAST_ERROR != msg:
        _LAST_ERROR = msg
        if msg:
            print(f"[secret_vault] {msg}")


def clear_cache():
    """테스트·키 교체 시 메모리 캐시를 비운다."""
    with _LOCK:
        _KEY_CACHE.update(path="", stamp=None, key=None, key_id="")
        _VAULT_CACHE.update(path="", stamp=None, doc=None)


def init_master_key(path=None, overwrite=False):
    """새 AES-256(32바이트) 마스터키 파일을 생성한다. 키 원문은 반환하지 않고 지문(key_id)만 돌려준다."""
    target = path or master_key_path()
    if os.path.exists(target) and not overwrite:
        raise VaultError("마스터키 파일이 이미 있습니다 (덮어쓰지 않음)")
    parent = os.path.dirname(os.path.abspath(target))
    os.makedirs(parent, exist_ok=True)
    raw_key = os.urandom(KEY_BYTES)
    encoded = (base64.b64encode(raw_key).decode("ascii") + "\n").encode("ascii")
    tmp = f"{target}.tmp.{os.getpid()}.{threading.get_ident()}"
    try:
        with open(tmp, "wb") as f:
            f.write(encoded)
            f.flush()
            os.fsync(f.fileno())
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
        os.replace(tmp, target)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
    clear_cache()
    return _key_fingerprint(raw_key)


def get_secret(name, *, strict=False):
    """호출 순간에만 메모리 안에서 해당 키 1개를 AES-256-GCM 복호화해 반환한다.
    strict=True 는 마스터키 누락·위변조 시 VaultError 를 그대로 올린다(auth.py fail-closed 용).
    strict=False 는 오류를 한 번 기록하고 빈 문자열을 반환한다."""
    key_name = str(name or "").strip()
    if not key_name:
        return ""
    try:
        with _LOCK:
            master, kid = _load_master_key()
            doc = _load_vault_doc()
            if doc is None:
                _record_error("")
                return ""
            if doc.get("key_id") and doc.get("key_id") != kid:
                raise VaultError("마스터키 지문(key_id)이 암호화 파일과 일치하지 않습니다")
            entry = doc["keys"].get(key_name)
            if entry is None:
                _record_error("")
                return ""
            val = _decrypt_entry(AESGCM(master), key_name, entry).strip()
            _record_error("")
            return val
    except VaultError as e:
        _record_error(str(e))
        if strict:
            raise
        return ""


def has_secret(name, *, strict=False):
    return bool(get_secret(name, strict=strict))


def set_many(mapping):
    """여러 키를 한 번의 원자적 쓰기로 저장·삭제한다. 빈 값이면 해당 키를 제거한다."""
    if not isinstance(mapping, dict):
        raise ValueError("mapping must be a dict")
    with _LOCK:
        master, kid = _load_master_key()
        doc = _load_vault_doc()
        if doc is None:
            doc = {"v": VERSION, "alg": ALGORITHM, "key_id": kid, "updated_at": _now_iso(), "keys": {}}
        else:
            if doc.get("key_id") and doc.get("key_id") != kid:
                raise VaultError("마스터키 지문(key_id)이 암호화 파일과 일치하지 않습니다")
            doc = {"v": VERSION, "alg": ALGORITHM, "key_id": kid, "updated_at": _now_iso(), "keys": dict(doc["keys"])}
        aesgcm = AESGCM(master)
        for raw_name, raw_val in mapping.items():
            name = str(raw_name or "").strip()
            if not name:
                continue
            val = str(raw_val or "").strip()
            if not val:
                doc["keys"].pop(name, None)
            else:
                doc["keys"][name] = _encrypt_entry(aesgcm, name, val)
        path = vault_path()
        _atomic_write_json(path, doc)
        st = os.stat(path)
        _VAULT_CACHE.update(path=path, stamp=(st.st_mtime_ns, st.st_size), doc=doc)
        _record_error("")
        return len(doc["keys"])


def set_secret(name, value):
    return set_many({name: value})


def delete_secret(name):
    return set_many({name: ""})


def list_names():
    """저장된 키 이름 목록만 반환한다(값은 절대 반환하지 않는다)."""
    with _LOCK:
        doc = _load_vault_doc()
        if not doc:
            return []
        return sorted(doc["keys"].keys())


def all_secret_values():
    """커밋 전 개인정보 검사기(tools/privacy_check.py) 전용: 메모리 안에서만 전 항목 복호화 사전을 반환한다."""
    with _LOCK:
        master, kid = _load_master_key()
        doc = _load_vault_doc()
        if doc is None:
            return {}
        if doc.get("key_id") and doc.get("key_id") != kid:
            raise VaultError("마스터키 지문(key_id)이 암호화 파일과 일치하지 않습니다")
        aesgcm = AESGCM(master)
        return {name: _decrypt_entry(aesgcm, name, entry) for name, entry in doc["keys"].items()}


def rotate_master_key():
    """새 마스터키를 만들고 모든 항목을 새 Nonce로 재암호화해 원자적으로 교체한다."""
    with _LOCK:
        old_master, old_kid = _load_master_key()
        doc = _load_vault_doc()
        if doc is None:
            raise VaultError("재암호화할 암호화 키 파일이 없습니다")
        if doc.get("key_id") and doc.get("key_id") != old_kid:
            raise VaultError("현재 마스터키 지문(key_id)이 일치하지 않습니다")
        old_aes = AESGCM(old_master)
        plain_map = {name: _decrypt_entry(old_aes, name, entry) for name, entry in doc["keys"].items()}

        new_master = os.urandom(KEY_BYTES)
        new_kid = _key_fingerprint(new_master)
        new_aes = AESGCM(new_master)
        new_doc = {
            "v": VERSION,
            "alg": ALGORITHM,
            "key_id": new_kid,
            "updated_at": _now_iso(),
            "keys": {name: _encrypt_entry(new_aes, name, val) for name, val in plain_map.items()},
        }
        # 쓰기 전 메모리 왕복 검증
        for name, val in plain_map.items():
            if _decrypt_entry(new_aes, name, new_doc["keys"][name]) != val:
                raise VaultError("재암호화 왕복 검증 실패")

        mpath = master_key_path()
        vpath = vault_path()
        encoded_key = (base64.b64encode(new_master).decode("ascii") + "\n").encode("ascii")
        ktmp = f"{mpath}.tmp.{os.getpid()}.{threading.get_ident()}"
        try:
            with open(ktmp, "wb") as f:
                f.write(encoded_key)
                f.flush()
                os.fsync(f.fileno())
            try:
                os.chmod(ktmp, 0o600)
            except OSError:
                pass
            _atomic_write_json(vpath, new_doc)
            os.replace(ktmp, mpath)
        finally:
            if os.path.exists(ktmp):
                try:
                    os.remove(ktmp)
                except OSError:
                    pass
        clear_cache()
        return old_kid, new_kid, len(plain_map)


def status():
    """외부·상태 API에 안전하게 내보낼 수 있는 요약 정보(비밀값·호스트 경로 미포함)."""
    vpath = vault_path()
    mpath = master_key_path()
    v_exists = os.path.isfile(vpath)
    m_exists = os.path.isfile(mpath)
    try:
        with _LOCK:
            _, kid = _load_master_key()
            doc = _load_vault_doc()
            if doc is not None and doc.get("key_id") and doc.get("key_id") != kid:
                raise VaultError("마스터키 지문(key_id)이 암호화 파일과 일치하지 않습니다")
            count = len(doc["keys"]) if doc else 0
            return {
                "ok": True,
                "alg": ALGORITHM,
                "vault_exists": v_exists,
                "master_exists": m_exists,
                "key_id": kid,
                "count": count,
                "updated_at": (doc or {}).get("updated_at") or "",
                "error": "",
            }
    except VaultError as e:
        return {
            "ok": False,
            "alg": ALGORITHM,
            "vault_exists": v_exists,
            "master_exists": m_exists,
            "key_id": "",
            "count": 0,
            "updated_at": "",
            "error": str(e),
        }
