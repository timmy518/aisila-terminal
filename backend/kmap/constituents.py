"""국내 지수 편입 목록 조회."""
import re
import time
from datetime import datetime

from kmap.clock import KST
from kmap.transport import HTTP
from kmap.values import INDEXES

# 출처: 삼성자산운용 KODEX 누리집의 상품 화면이 띄우는 구성 종목(PDF) 자료 — 국내 ETF 는 구성 종목을 날마다 공시한다.
#   KODEX 200 은 코스피 200, KODEX 코스닥150 은 코스닥 150 을 따르고 지수 종목을 모두 담는다(받아 본 주식 수가 지수 종목 수와 같다).
#   원화예금·선물 같은 줄은 빼고 6자리 종목코드만 쓴다. 누리집 robots.txt 는 전체 허용(user-agent: * / allow: /)이고 로그인·열쇠가 없다.
#   기준일(gijunYMD)로 오늘(서울)을 보내면 그날까지의 가장 새 판을 준다(휴일엔 앞 영업일 판). 기준일을 빼면 400.
# 주기: 지수 정기 변경은 해마다 6월·12월(선물 만기일 다음 거래일)이지만 상장폐지·합병·분할 같은 특별 변경은 아무 날에나 생기고,
#   운용사가 다음 거래일 구성 종목을 올리는 때(장 마감 뒤 ~ 이른 아침)가 정해져 있지 않다 → 지도를 보는 동안 6시간마다 다시 받는다
#   (지수마다 1번 요청 — 많아야 하루 4번). 실패하면 1시간 뒤 다시(운용사 누리집에 자주 묻지 않게).
# 받은 명단은 data/kr_index_members.json 에 남긴다. 다시 받기에 실패하면 받아 둔 명단을 그대로 쓰고(지수 명단은 주로 6개월마다 바뀌어
#   지난 명단도 근사보다 맞다 — 기준일은 응답 basis 로 화면에 알린다), 받아 둔 명단도 없으면 시가총액 근사(pick).
CONS_SRC = {"k200": ("2ETF01", "KODEX 200"), "q150": ("2ETF54", "KODEX 코스닥150")}  # 운용사 상품 번호(상품 화면 주소의 id) · ETF 이름
# 게시용에서 웹 자동 수집 중지
# CONS_URL = "https://www.samsungfund.com/api/v1/kodex/product-pdf/{}.do"
# 게시용에서 웹 자동 수집 중지
# CONS_PAGE = "https://www.samsungfund.com/etf/product/view.do?id="  # Referer — 상품 화면이 부를 때와 같게
CONS_TTL, CONS_RETRY, CONS_SLACK = 6 * 3600, 3600, 0.1  # 다시 받는 간격 · 실패하면 다시 · 주식 수가 지수 종목 수에서 ±10% 넘게 벗어나면 잘못 받은 것으로 본다(분할 신설 종목 등으로 잠시 몇 개 늘 수 있다)
RE_CODE = re.compile(r"[0-9][0-9A-Z]{5}")  # 국내 종목코드 6자리 — 영문이 섞인 새 코드(0126Z0 꼴)도


def fetch_cons(idx):
    # 게시용에서 웹 자동 수집 중지
    # """운용사 ETF 구성 종목에서 주식만 → {"ts", "date": 기준일 'YYYY-MM-DD', "src": ETF 이름, "codes": {종목코드: 이름}} — 한 번 요청.
    # 주식 수가 지수 종목 수에서 CONS_SLACK 넘게 벗어나면 다른 자료를 받은 것으로 보고 오류(받아 둔 명단·근사로 돌아간다)"""
    # fid, src = CONS_SRC[idx]
    # n = INDEXES[idx][1]
    # res = HTTP.get(CONS_URL.format(fid), params={"gijunYMD": datetime.now(KST).strftime("%Y.%m.%d")},
    #                headers={"Referer": CONS_PAGE + fid, "Accept": "application/json"}, timeout=10)
    # res.raise_for_status()
    # pdf = res.json().get("pdf") or {}
    # codes = {}
    # for row in pdf.get("list") or []:
    #     code = str(row.get("itmNo") or "").strip()
    #     if RE_CODE.fullmatch(code): codes[code] = str(row.get("secNm") or "").strip() or code
    # if not n * (1 - CONS_SLACK) <= len(codes) <= n * (1 + CONS_SLACK):
    #     raise ValueError(src + " 구성 종목의 주식 " + str(len(codes)) + "개 — 지수 종목 수 " + str(n) + "과 너무 달라 쓰지 않음")
    # day = re.sub(r"\D", "", str(pdf.get("gijunYMD") or ""))
    # return {"ts": time.time(), "date": day[:4] + "-" + day[4:6] + "-" + day[6:8] if len(day) == 8 else "", "src": src, "codes": codes}
    return None
