"""FOMC 결정일 조회."""
import re

import requests
from bs4 import BeautifulSoup

from markets.cache import Cache
from markets.http import PLAIN_UA

# 연준 2026-11-12 수정 잠정 일정에서 금리 결정 예정일만 기록했다.
# https://www.federalreserve.gov/newsevents/pressreleases/monetary20261112a.htm
# 2027년 10월은 전략 회의. 2028년은 1월까지만 발표됐다. 일정이 바뀌면 수동 갱신한다.
FOMC_FALLBACK = [
    "2026-10-28", "2026-12-09", "2027-01-27", "2027-03-17", "2027-04-28",
    "2027-06-09", "2027-07-28", "2027-09-15", "2027-11-17", "2028-01-26",
]
MONTH_NUM = {m: i + 1 for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])}


def load_fomc_dates():
    # 게시용에서 웹 자동 수집 중지
    # """FOMC 결정일(회의 마지막 날) 목록. 연준 홈페이지 일정표에서 읽는다."""
    # res = requests.get("https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm", headers=PLAIN_UA, timeout=15)
    # res.raise_for_status()
    # dates = set()
    # for panel in BeautifulSoup(res.text, "lxml").select("div.panel.panel-default"):
    #     head = panel.select_one(".panel-heading")
    #     year = re.search(r"20\d\d", head.get_text()) if head else None
    #     if not year: continue
    #     for meeting in panel.select(".fomc-meeting"):
    #         month, day = meeting.select_one(".fomc-meeting__month"), meeting.select_one(".fomc-meeting__date")
    #         if not month or not day: continue
    #         names, days = re.findall(r"[A-Za-z]+", month.get_text()), re.findall(r"\d+", day.get_text())
    #         if names and days and names[-1][:3] in MONTH_NUM:  # "Apr/May 30-1"처럼 달을 넘기면 뒤쪽 달·날짜가 결정일
    #             dates.add(f"{year.group()}-{MONTH_NUM[names[-1][:3]]:02d}-{int(days[-1]):02d}")
    # if len(dates) < 8: raise RuntimeError(f"FOMC 일정 파싱 실패: {len(dates)}건")
    # return sorted(dates)
    return list(FOMC_FALLBACK)


FOMC_DATES = Cache("FOMC일정", load_fomc_dates, 7 * 86400)
