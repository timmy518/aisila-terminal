"""로그인 정책과 입력 형식."""
import re

COOKIE, DAYS, ITER = "aisila_sid", 365, 310_000  # 로그인은 마지막으로 쓴 날부터 DAYS일 (2026-10-21 사용자 "로그인 유지되게" — 30일 → 365일, 쓰는 동안 하루 한 번 늘림)
OPEN = ("/login", "/auth/")  # 로그인 없이 닿는 주소의 앞머리
RE_ID = re.compile(r"^[A-Za-z0-9_.@-]{3,32}$")
RE_MAIL, RE_HOST = re.compile(r"^[^@\s]{1,64}@[A-Za-z0-9.-]{1,250}\.[A-Za-z]{2,}$"), re.compile(r"^[A-Za-z0-9.-]{1,255}$")
SMTP_OF = {"gmail.com": ("smtp.gmail.com", 587), "naver.com": ("smtp.naver.com", 587), "daum.net": ("smtp.daum.net", 465), "hanmail.net": ("smtp.daum.net", 465), "kakao.com": ("smtp.kakao.com", 465)}  # 보내는 주소의 뒷부분 -> 메일 서버와 포트
