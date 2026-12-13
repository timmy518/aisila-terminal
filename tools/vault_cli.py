"""AISiLa Terminal AES-256-GCM 암호화 키 관리·이관 도구 (2026-12-07).

절대 비밀값을 화면에 출력하지 않는다(키 이름·개수·지문만 출력).

쓰는 법 (저장소 맨 위 폴더에서):
  python -I tools/vault_cli.py init                새 마스터키 생성 (이미 있으면 중단)
  python -I tools/vault_cli.py migrate             기존 평문(settings.json·.env·auth.json) → secrets.enc.json 일괄 암호화(원본 평문은 그대로 둠)
  python -I tools/vault_cli.py verify              전체 항목 복호화·AAD 무결성 검사
  python -I tools/vault_cli.py list                암호화 보관 중인 키 이름 목록
  python -I tools/vault_cli.py set <키이름>        키 추가·수정 (화면에 안 보이는 입력, --stdin 허용)
  python -I tools/vault_cli.py del <키이름>        키 삭제
  python -I tools/vault_cli.py rotate              새 마스터키로 전 항목 재암호화
  python -I tools/vault_cli.py scrub               모든 평문 키가 볼트에 동일하게 저장됐음을 해시 검증한 뒤 평문 파일에서 키 값만 비움
  python -I tools/vault_cli.py status              볼트 상태 요약
"""
import argparse
import getpass
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.path.join(ROOT, "backend")
if BACKEND not in sys.path:
    sys.path.insert(0, BACKEND)

import secret_vault  # noqa: E402


def _sha256(val):
    return hashlib.sha256(val.encode("utf-8")).hexdigest()


def _data_dir():
    return secret_vault.data_dir()


def _settings_file():
    return os.path.join(_data_dir(), "settings.json")


def _auth_file():
    return os.path.join(_data_dir(), "auth.json")


def _env_file():
    custom = (os.getenv("AISILA_ENV_FILE") or "").strip()
    return custom or os.path.join(ROOT, ".env")


def _parse_env(path):
    out = {}
    if not os.path.isfile(path):
        return out
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            k, v = s.split("=", 1)
            k = k.strip()
            v = v.strip().strip("\"'")
            if k:
                out[k] = v
    return out


def _collect_plaintext_sources():
    """기존 평문 3곳(settings.json·.env·auth.json)에서 암호화 대상 {키이름: 값}만 메모리로 수집한다."""
    collected = {}
    sources = {"settings": [], "env": [], "auth": []}

    sfile = _settings_file()
    if os.path.isfile(sfile):
        with open(sfile, "r", encoding="utf-8") as f:
            sdata = json.load(f)
        if isinstance(sdata, dict):
            for k in sorted(secret_vault.SETTINGS_SECRET_KEYS):
                v = str(sdata.get(k) or "").strip()
                if v:
                    collected[k] = v
                    sources["settings"].append(k)

    efile = _env_file()
    edata = _parse_env(efile)
    for k in sorted(secret_vault.ENV_SECRET_KEYS):
        v = str(edata.get(k) or "").strip()
        if v:
            collected[k] = v
            sources["env"].append(k)

    afile = _auth_file()
    if os.path.isfile(afile):
        with open(afile, "r", encoding="utf-8") as f:
            adata = json.load(f)
        if isinstance(adata, dict):
            for old_k, vault_k in (("secret", "auth.secret"), ("api_token", "auth.api_token")):
                v = str(adata.get(old_k) or "").strip()
                if v:
                    collected[vault_k] = v
                    sources["auth"].append(vault_k)
            mail = adata.get("mail")
            if isinstance(mail, dict):
                mp = str(mail.get("pass") or "").strip()
                if mp:
                    collected["auth.mail_pass"] = mp
                    sources["auth"].append("auth.mail_pass")

    return collected, sources


def _atomic_write_text(path, text):
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    tmp = f"{path}.tmp.{os.getpid()}"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass


def cmd_init(args):
    kid = secret_vault.init_master_key(overwrite=args.force)
    print(f"마스터키 생성 완료 (key_id={kid})")


def cmd_migrate(args):
    mpath = secret_vault.master_key_path()
    if not os.path.isfile(mpath):
        if args.no_init:
            raise SystemExit("오류: 마스터키 파일이 없습니다 (먼저 init 실행)")
        kid = secret_vault.init_master_key(overwrite=False)
        print(f"새 마스터키 자동 생성 완료 (key_id={kid})")

    collected, sources = _collect_plaintext_sources()
    if not collected:
        print("이관할 평문 비밀값이 없습니다.")
        return

    # 메모리에서 원본 해시만 기억해 두고 암호화 후 왕복 검증
    expected = {k: _sha256(v) for k, v in collected.items()}
    total = secret_vault.set_many(collected)
    secret_vault.clear_cache()

    for k, exp_hash in expected.items():
        got = secret_vault.get_secret(k, strict=True)
        if _sha256(got) != exp_hash:
            raise SystemExit(f"치명적 오류: 왕복 복호화 검증 실패 ({k})")

    st = secret_vault.status()
    print(f"이관·왕복 검증 완료: 이번 이관 {len(collected)}개 · 볼트 총 {total}개 (key_id={st['key_id']})")
    print(f"  - settings.json 출신 ({len(sources['settings'])}개): {', '.join(sources['settings']) or '없음'}")
    print(f"  - .env 출신 ({len(sources['env'])}개): {', '.join(sources['env']) or '없음'}")
    print(f"  - auth.json 출신 ({len(sources['auth'])}개): {', '.join(sources['auth']) or '없음'}")
    print("기존 평문 파일은 아직 수정하지 않았습니다 (도커 리빌드·확인 뒤 scrub 으로 비우세요).")


def cmd_verify(_args):
    names = secret_vault.list_names()
    vals = secret_vault.all_secret_values()
    st = secret_vault.status()
    if not st["ok"]:
        raise SystemExit("검증 실패: " + st["error"])
    if len(vals) != len(names):
        raise SystemExit("검증 실패: 항목 수 불일치")
    print(f"무결성 검증 통과: {len(vals)}개 항목 모두 AES-256-GCM·AAD 복호화 정상 (key_id={st['key_id']})")
    if names:
        print("보관 키 이름:", ", ".join(names))


def cmd_list(_args):
    names = secret_vault.list_names()
    st = secret_vault.status()
    print(f"볼트 상태: ok={st['ok']} · alg={st['alg']} · key_id={st['key_id']} · 항목={len(names)}개")
    for n in names:
        print("  -", n)


def cmd_set(args):
    name = str(args.name or "").strip()
    if not name:
        raise SystemExit("키 이름이 비어 있습니다")
    if args.stdin:
        val = sys.stdin.read().strip()
    else:
        val = getpass.getpass(f"{name} 값 입력 (화면에 표시되지 않음): ").strip()
    secret_vault.set_secret(name, val)
    state = "저장됨" if val else "비워져 삭제됨"
    print(f"{name}: {state}")


def cmd_del(args):
    name = str(args.name or "").strip()
    if not name:
        raise SystemExit("키 이름이 비어 있습니다")
    secret_vault.delete_secret(name)
    print(f"{name}: 삭제됨")


def cmd_rotate(_args):
    old_kid, new_kid, n = secret_vault.rotate_master_key()
    print(f"마스터키 교체 완료: {old_kid} → {new_kid} ({n}개 항목 재암호화·검증 완료)")


def cmd_scrub(_args):
    """모든 기존 평문 키가 볼트에 동일하게 암호화되어 있음을 해시로 검증한 뒤에만 평문 키를 비운다."""
    st = secret_vault.status()
    if not st["ok"] or not st["vault_exists"]:
        raise SystemExit("중단: 볼트가 정상 상태가 아닙니다 — " + (st["error"] or "암호화 파일 없음"))

    collected, sources = _collect_plaintext_sources()
    missing = []
    mismatch = []
    for k, plain in collected.items():
        got = secret_vault.get_secret(k, strict=True)
        if not got:
            missing.append(k)
        elif _sha256(got) != _sha256(plain):
            mismatch.append(k)
    if missing or mismatch:
        msg = []
        if missing:
            msg.append("볼트에 없음: " + ", ".join(missing))
        if mismatch:
            msg.append("볼트 값과 다름: " + ", ".join(mismatch))
        raise SystemExit("중단(평문 미수정): " + " | ".join(msg) + " — 먼저 migrate 를 실행하세요")

    cleaned = []
    sfile = _settings_file()
    if os.path.isfile(sfile):
        with open(sfile, "r", encoding="utf-8") as f:
            sdata = json.load(f)
        if isinstance(sdata, dict):
            removed = [k for k in list(sdata.keys()) if k in secret_vault.SETTINGS_SECRET_KEYS]
            if removed:
                for k in removed:
                    del sdata[k]
                _atomic_write_text(sfile, json.dumps(sdata, ensure_ascii=False, indent=2) + "\n")
                cleaned.append(f"settings.json ({len(removed)}개 키 제거, 일반 설정 유지)")

    efile = _env_file()
    if os.path.isfile(efile):
        with open(efile, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
        new_lines, env_changed = [], 0
        for line in lines:
            s = line.strip()
            if s and not s.startswith("#") and "=" in s:
                k, v = s.split("=", 1)
                k_clean = k.strip()
                if k_clean in secret_vault.ENV_SECRET_KEYS and v.strip():
                    new_lines.append(f"{k_clean}=\n")
                    env_changed += 1
                    continue
            new_lines.append(line)
        if env_changed:
            _atomic_write_text(efile, "".join(new_lines))
            cleaned.append(f".env ({env_changed}개 키 비움)")

    afile = _auth_file()
    if os.path.isfile(afile):
        with open(afile, "r", encoding="utf-8") as f:
            adata = json.load(f)
        if isinstance(adata, dict):
            a_removed = []
            for k in ("secret", "api_token"):
                if k in adata:
                    del adata[k]
                    a_removed.append(k)
            if isinstance(adata.get("mail"), dict) and "pass" in adata["mail"]:
                del adata["mail"]["pass"]
                a_removed.append("mail.pass")
            if a_removed:
                _atomic_write_text(afile, json.dumps(adata, ensure_ascii=False, indent=1) + "\n")
                cleaned.append(f"auth.json ({', '.join(a_removed)} 제거, user 해시 유지)")

    if cleaned:
        print("NAS 평문 키 비우기 완료:")
        for c in cleaned:
            print("  -", c)
    else:
        print("비울 평문 키가 이미 없습니다.")


def cmd_status(_args):
    print(json.dumps(secret_vault.status(), ensure_ascii=False, indent=2))


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="AISiLa Terminal AES-256-GCM 키 관리 도구")
    sub = p.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="새 마스터키 생성")
    p_init.add_argument("--force", action="store_true", help="기존 마스터키 덮어쓰기")
    p_init.set_defaults(func=cmd_init)

    p_mig = sub.add_parser("migrate", help="기존 평문 키를 암호화 볼트로 일괄 이관")
    p_mig.add_argument("--no-init", action="store_true", help="마스터키가 없으면 자동 생성하지 않고 중단")
    p_mig.set_defaults(func=cmd_migrate)

    sub.add_parser("verify", help="볼트 전체 복호화·AAD 무결성 검증").set_defaults(func=cmd_verify)
    sub.add_parser("list", help="보관 중인 키 이름 목록").set_defaults(func=cmd_list)

    p_set = sub.add_parser("set", help="키 추가·수정")
    p_set.add_argument("name", help="키 이름")
    p_set.add_argument("--stdin", action="store_true", help="표준입력에서 값 읽기")
    p_set.set_defaults(func=cmd_set)

    p_del = sub.add_parser("del", help="키 삭제")
    p_del.add_argument("name", help="키 이름")
    p_del.set_defaults(func=cmd_del)

    sub.add_parser("rotate", help="새 마스터키로 전 항목 재암호화").set_defaults(func=cmd_rotate)
    sub.add_parser("scrub", help="검증 후 NAS 평문 파일에서 키 값만 제거").set_defaults(func=cmd_scrub)
    sub.add_parser("status", help="볼트 상태 요약").set_defaults(func=cmd_status)

    args = p.parse_args()
    try:
        args.func(args)
    except secret_vault.VaultError as e:
        raise SystemExit("볼트 오류: " + str(e))


if __name__ == "__main__":
    main()
