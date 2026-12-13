"""Google 뉴스 검색어와 지역."""
from urllib.parse import quote

GN = "https://news.google.com/rss"
GN_TAIL = "hl=en-US&gl=US&ceid=US:en"
GN_Q_WORLD = quote('ceasefire OR sanctions OR airstrike OR missile OR tariffs OR "trade war" when:1d')
GN_Q_MARKET = quote('inflation OR "interest rates" OR "central bank" OR "stock market" OR "federal reserve" when:1d')
GN_KO = "hl=ko&gl=KR&ceid=KR:ko"
GN_Q_KO_FLASH = quote("속보 when:1d")
GN_Q_KO_MARKET = quote("증시 OR 코스피 OR 환율 OR 금리 when:1d")
GN_Q_KO_CRYPTO = quote("비트코인 OR 이더리움 OR 가상자산 OR 암호화폐 when:1d")
GN_Q_CRYPTO = quote("bitcoin OR ethereum OR crypto OR stablecoin when:1d")

# ── 세계 매체 (2026-10-26 사용자: 탐지 정확도를 높이려 국내외 매체 추가 — "일본 중국 아랍 등등 전세계 매체를 가리지 않아도 돼").
# 한국 관련 분쟁·항공·해운·보험·공관 소식과 관계있는 국제·아시아 구역 피드 위주. PC에서 한 곳씩 받아 보고 넣었다(10-26).
# 넣지 못한 곳: 마이니치·요미우리·교도 영문·Japan Today·알아라비야·Arab News·RIA·China Daily·Stars and Stripes·Breaking Defense(403·404),
#   NHK·人民网(갱신 멈춤), 新华网(날짜 없음), RT 아랍어(시각이 미래로 찍힘), Times of Israel(robots 금지).
#   이미 있던 피드와 같거나 그 안에 드는 것(SCMP·Taipei Times·CNA·The Hindu·DW 세계·France 24 아시아·Euronews)도 뺐다.
# 10-27 사용자 "전세계 국가를 안가리고 … 전방위적으로": 국제방송 언어별 서비스·통신사·나라별 주요 매체·국제기구·국방·해운·에너지, 구글 뉴스 나라별 판의 세계 주제를 더했다.
#   후보마다 PC에서 한 번씩 받아 보고(robots 허용 · 200 · 날짜 있는 기사 2개 이상 · 가장 새 기사 72시간 안) 통과한 것만 — 후보·결과는 docs/feeds_build/(candidates.py · results.json).
#   2차(같은 날, 사용자 "아직 수집을 안한 뉴스사나 언론사 그런것들도 더찾아서 추가"): 같은 기준, 주소가 틀리면 사이트 첫 화면의 RSS 주소로 — candidates2.py · results2.json.
#   3차(같은 날, 사용자 "진행하면서 3차후보군도 추려둬"): 국제방송 언어별 더 · 나라별 2선 · 분쟁 현지 · 싱크탱크 · 분쟁 공역·해상 보안 — candidates3.py · results3.json.
#   4차(같은 날, 사용자 "4차리스트도 만들어둬"): 미군·미 대사관·각국 여행 경보·핵실험 감시 · 한반도 둘레 지역지 · 분쟁 감시·싱크탱크 · 망명 매체 · 작은 나라 · 구글 뉴스 나라판 국내 주제 — candidates4.py · results4.json.
#   5차(같은 날, 사용자 "더이상 유의미하게 추가할게 없을때까지 n차를 끊임없이"): 각국 공영방송 · 국제방송·통신사 다른 언어판 · 작은 나라(카리브·태평양·아프리카 소국·유럽 소국) — candidates5.py · results5.json.
#   6차(같은 날, 사용자 "6차 후보군은없나?"): 분쟁·긴장 지역 현지 매체(대만 최전방 섬·남중국해·러·우 전선 지역·레바논 남부·시리아·이라크·예멘·이란 군·사헬·소말리아·콩고 동부 등) · 1차에 주소가 틀려 떨어진 주요 매체를 첫 화면으로 다시 — candidates6.py · results6.json.
#   7차(같은 날, 사용자 "분야를 안가리고 스펙트럼을 넓혀서 7차도"): 분야별 세계 매체 — 경제·기술·과학·환경·보건·에너지·농식품·물류·법·인권·인도주의·종교·교육·문화·스포츠·게임(연예·스포츠는 soft) — candidates7.py · results7.json.
#   8차(같은 날, 사용자 "8차로 추가할건있나?"): 한반도 관련 구글 뉴스 검색 언어 13개 더 · 한국 철수·여행 경보 검색(독·불·스페인어) · 국방부·외무부·제재 당국 · 중앙은행·경제 당국 · 구글 뉴스 7개 나라판 분야별 주제(1시간마다) — candidates8.py · results8.json.
#   9차(같은 날, 사용자 "9차 추가하고"): 2~8차에서 떨어진 영향력 큰 매체를 다른 RSS 주소로 다시(NHK는 새 주소 news.web.nhk) — candidates9.py · results9.json.
# 이 묶음의 국내 매체가 아닌 일반(general) 기사는 시장 탭에 올리지 않고 '뉴스' 탭에만 둔다(분쟁·증시·정치로 분류된 것만 시장 탭) — WIDE_FEEDS
GN_JA, GN_ZH_TW, GN_ZH_CN = "hl=ja&gl=JP&ceid=JP:ja", "hl=zh-TW&gl=TW&ceid=TW:zh-Hant", "hl=zh-CN&gl=CN&ceid=CN:zh-Hans"
GN_AR, GN_RU = "hl=ar&gl=AE&ceid=AE:ar", "hl=ru&gl=RU&ceid=RU:ru"
gn_search = lambda q, edition: GN + "/search?q=" + quote(q) + "&" + edition  # (컨테이너는 파이썬 3.11 — f-string 안에 따옴표·역슬래시를 넣지 않으려고 따로 둠)
