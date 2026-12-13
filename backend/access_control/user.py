"""계정 저장과 세션 버전."""
import secrets
import time

from access_control.account_file import save
from access_control.passwords import digest
from access_control.policy import ITER

def set_user(s, uid, pw):
    salt = secrets.token_hex(16)
    s["user"] = {"id": uid, "salt": salt, "hash": digest(pw, salt), "iter": ITER, "ver": secrets.token_hex(8), "at": time.strftime("%Y-%m-%d %H:%M:%S")}
    save(s)
