"""마스터키 생성과 교체."""
import secret_vault


def cmd_init(args):
    kid = secret_vault.init_master_key(overwrite=args.force)
    print(f"마스터키 생성 완료 (key_id={kid})")


def cmd_rotate(_args):
    old_kid, new_kid, n = secret_vault.rotate_master_key()
    print(f"마스터키 교체 완료: {old_kid} → {new_kid} ({n}개 항목 재암호화·검증 완료)")
