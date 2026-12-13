"""번역 숫자의 유니코드 정규화."""
import unicodedata

def digits(s):
    """아랍·페르시아·데바나가리·타이·크메르 숫자 글자를 0-9 로. 크메르·타이 글의 보이지 않는 낱말 구분(U+200B)은 빈칸으로"""
    s = unicodedata.normalize("NFC", s.replace("​", " "))  # 'milhões' 가 o + 물결 부호로 따로 온 글도 표의 낱말과 같게
    return "".join(str(unicodedata.decimal(c)) if c.isdigit() and not c.isascii() and unicodedata.decimal(c, None) is not None else c for c in s)
