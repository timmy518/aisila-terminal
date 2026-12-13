"""거절된 연결 키 비교."""
import hashlib

def _key_tag(key):
    """인증이 거절된 키는 재시도 여부를 비교할 때만 사용한다."""
    return hashlib.sha256(key.encode("utf-8")).digest()
