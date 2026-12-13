"""지역별 패널 목록."""
from regional.auctions import us_auctions
from regional.china.indicators import cn_cards
from regional.china.rates import cn_curve, cn_rate_rows
from regional.china.symbols import CN_IDX, CN_PERF, CN_SECTORS
from regional.crypto.derivatives import crypto_deriv
from regional.crypto.etf import crypto_etf
from regional.crypto.gauge import crypto_gauge
from regional.crypto.network import crypto_premium
from regional.crypto.performance import crypto_perf
from regional.crypto.sectors import crypto_sectors
from regional.crypto.summary import crypto_cards
from regional.europe.indicators import eu_cards
from regional.europe.rates import eu_curve, eu_rate_rows
from regional.europe.symbols import EU_IDX, EU_PERF, EU_SECTORS
from regional.intraday.market import live_market
from regional.intraday.performance import live_perf, live_sectors
from regional.japan.indicators import jp_cards
from regional.japan.rates import jp_curve, jp_rate_rows
from regional.japan.symbols import JP_IDX, JP_PERF, JP_SECTORS
from regional.korea.flows import kr_flow
from regional.korea.indicators import kr_cards
from regional.korea.market import kr_market
from regional.korea.performance import kr_perf
from regional.korea.rates import kr_curve, kr_rate_rows
from regional.korea.sectors import kr_sectors
from regional.korea.symbols import KR_IDX, KR_PERF
from regional.performance import sector_panel
from regional.week import week_panel

REGIONS = {
    "us": {"name": "미국", "note": "", "symbols": [],
           "panels": [("auctions", "미 국채 경매", 2, us_auctions), ("week", "이번 주 일정", 2, lambda ctx: week_panel("us"))]},
    "kr": {"name": "한국", "note": "지수·환율·종목·수급·업종은 네이버 실시간(장중 3초마다 갱신), 금리·지표는 한국은행 ECOS(금리는 하루 한 번). 변동성 지수(VKOSPI)와 금리 전망 확률은 무료 자료가 없어 뺐습니다",
           "symbols": [s for s, *_ in KR_IDX] + [s for s, _ in KR_PERF],
           "panels": [("market", "시장", 2, kr_market), ("week", "이번 주 일정", 2, lambda ctx: week_panel("kr")), ("flow", "수급 · 시장 폭", 2, kr_flow), ("curve", "국고채 금리 곡선", 2, kr_curve),
                      ("cards", "경제지표", 6, kr_cards), ("rates", "금리", 2, kr_rate_rows), ("perf", "자산 성적", 2, kr_perf), ("sectors", "업종 등락", 2, kr_sectors)]},
    "jp": {"name": "일본", "note": "지수·종목·업종 ETF는 Yahoo 일봉, 엔/달러는 Yahoo 시세, 국채 금리와 일본은행 자산은 재무성과 FRED 자료입니다.",
           "symbols": [s for s, *_ in JP_IDX] + [s for s, _ in JP_PERF] + [s for s, _ in JP_SECTORS],
           "panels": [("market", "시장", 2, lambda ctx: live_market("jp", ctx)), ("week", "이번 주 일정", 2, lambda ctx: week_panel("jp")), ("curve", "국채 금리 곡선", 2, jp_curve), ("rates", "금리", 2, jp_rate_rows),
                      ("cards", "경제지표", 6, jp_cards), ("perf", "자산 성적", 3, lambda ctx: live_perf("jp", ctx)), ("sectors", "업종 성적", 3, lambda ctx: live_sectors("jp", ctx, JP_SECTORS, "TOPIX-17 업종 ETF · 막대는 1일"))]},
    "cn": {"name": "중국", "note": "지수·종목·업종 ETF는 Yahoo 일봉, 위안/달러는 Yahoo 역외 위안화 시세입니다. 게시본에서 이스트머니 웹 수집은 꺼져 있습니다.",
           "symbols": [s for s, *_ in CN_IDX] + [s for s, _ in CN_PERF] + [s for s, _ in CN_SECTORS],
           "panels": [("market", "시장", 2, lambda ctx: live_market("cn", ctx)), ("week", "이번 주 일정", 2, lambda ctx: week_panel("cn")), ("perf", "자산 성적", 3, lambda ctx: live_perf("cn", ctx)), ("sectors", "업종 성적", 3, lambda ctx: sector_panel(ctx["px"], CN_SECTORS, "상하이 상장 업종 ETF · 막대는 1일"))]},
    "eu": {"name": "유럽", "note": "지수·종목·업종 ETF는 Yahoo 일봉, 달러/유로는 Yahoo 시세, 금리·정책금리는 유럽중앙은행, 실업률·성장률은 Eurostat 자료입니다.",
           "symbols": [s for s, *_ in EU_IDX] + [s for s, _ in EU_PERF] + [s for s, _ in EU_SECTORS],
           "panels": [("market", "시장", 2, lambda ctx: live_market("eu", ctx)), ("week", "이번 주 일정", 2, lambda ctx: week_panel("eu")), ("curve", "국채 금리 곡선", 2, eu_curve), ("rates", "금리", 2, eu_rate_rows),
                      ("cards", "경제지표", 6, eu_cards), ("perf", "자산 성적", 3, lambda ctx: live_perf("eu", ctx)), ("sectors", "업종 성적", 3, lambda ctx: sector_panel(ctx["px"], EU_SECTORS, "STOXX 유럽 600 업종 ETF · 막대는 1일"))]},
    "crypto": {"name": "크립토", "note": "코인게코 · 디파이라마 · 바이낸스 선물 · 데리비트 · 업비트 · 코인베이스",
               "symbols": ["KRW=X"],
               # 칸 순서 (한 줄에 세 칸): 2026-10-12 사용자 요청으로 왼쪽 단(공포·탐욕 위, 선물·옵션 아래)과 오른쪽 단(부문별 등락 위, ETF 자금 흐름 아래)을 통째로 좌우 바꿨다
               "panels": [("cards", "시장 요약", 6, crypto_cards), ("sectors", "부문별 등락", 2, crypto_sectors), ("perf", "코인 성적", 2, crypto_perf), ("gauge", "공포 · 탐욕 지수", 2, crypto_gauge),
                          ("premium", "프리미엄 · 네트워크", 2, crypto_premium), ("deriv", "선물 · 옵션", 2, crypto_deriv)]},
}
