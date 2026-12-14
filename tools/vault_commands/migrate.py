"""암호화 이관 뒤 새로 읽은 항목을 대조한다."""
import os

import secret_vault
from vault_commands.checks import _sha256
from vault_commands.sources import _collect_plaintext_sources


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
