"""개별 키의 입력과 삭제."""
import getpass
import sys

import secret_vault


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
