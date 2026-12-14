"""이관한 값의 대조와 정리 전 검사."""
import hashlib

import secret_vault


def _sha256(val):
    return hashlib.sha256(val.encode("utf-8")).hexdigest()


def require_vault():
    st = secret_vault.status()
    if not st["ok"] or not st["vault_exists"]:
        raise SystemExit("중단: 볼트가 정상 상태가 아닙니다 — " + (st["error"] or "암호화 파일 없음"))


def require_matches(collected):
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
