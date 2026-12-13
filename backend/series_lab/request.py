"""랩 조회 형식."""
import re

BROWSER = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"}
RE_KEY = re.compile(r"^([a-z]{2,8}):([A-Za-z0-9^=.\-_/@&,% ]{1,120})$")
