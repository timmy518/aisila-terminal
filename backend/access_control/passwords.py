"""계정 입력과 비밀번호 검증."""
import hashlib
import hmac

from access_control.policy import ITER, RE_ID

def same(a, b): return hmac.compare_digest(str(a).encode("utf-8"), str(b).encode("utf-8"))  # 글자 그대로 견주면 한글이 섞인 값에서 오류가 난다


def digest(password, salt): return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), ITER).hex()


def check_new(uid, pw):
    if not RE_ID.match(uid or ""): return "아이디는 영문·숫자와 _ . - @ 로 3~32자"
    if len(pw or "") < 8 or len(pw) > 128: return "비밀번호는 8자 이상"
    return ""
