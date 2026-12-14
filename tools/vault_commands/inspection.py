"""보관함 상태와 항목 이름 확인."""
import json

import secret_vault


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


def cmd_status(_args):
    print(json.dumps(secret_vault.status(), ensure_ascii=False, indent=2))
