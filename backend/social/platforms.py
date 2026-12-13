"""소셜 자료 제공처."""

# 2026-10-27 사용자: "뉴스칸에 아예 소셜 오픈소스 정보계정위주로해서 별도 하위탭 신설한뒤에 그부분에 대해서만 볼수있게해" ·
#   "그렇게 하고 텔레그램도 넣어" · "금융쪽도 저 소스들에서 추가하도록해 트럼프의 트루스소셜이나 각종 애널리스트 금융관계자 기업관계자 빅테크관계자등등 할수있으면 전부".
# 받는 곳: Bluesky 계정(목록 주소는 https://bsky.app/profile/<계정>/rss 꼴 그대로 두되, 10-28부터 글은 공식 공개 API getAuthorFeed 로 받는다 — BSKY_API 참고) 미리보기(https://t.me/s/<채널> — 공식 RSS가 없어 화면을 읽는 비공식 방법,
#   · 트루스소셜 공개 API(Mastodon 계열 /api/v1/accounts/<번호>/statuses, 로그인 없이 됨) · Mastodon·Substack·기업 공식 소식 RSS.
# 확인되지 않은 글·진영 선전이 섞이므로 뉴스 목록·시장 탭·속보·낱말 감시와 섞지 않고 /news/social(뉴스 탭 '소셜·OSINT')로만 내보낸다.
# Reddit은 robots.txt가 모든 수집을 막고, X·Threads는 무료로 받을 길이 없어 넣지 않았다. 테러 단체로 지정된 조직의 공식 채널은 넣지 않는다.
# 후보·결과는 docs/feeds_build/(social_candidates*.py · results_social*.json · bsky_discover.py · bsky_found.json). 활동이 멈춘 계정(마지막 글이 7일 넘게 전)은 뺐다.
# (이름, 주소, 언어, 묶음, 수집 주기 초). 묶음: osint(오픈소스 정보·분석) · alert(공식 경보·군·정부) · monitor(감시) · figures(주요 인물·당국) · finance(금융·경제)
#   · corp(기업·빅테크·기술 분석) · media(언론) · partisan(진영 채널 — 선전 주의)
BSKY, TG, TRUTH = "https://bsky.app/profile/", "https://t.me/s/", "https://truthsocial.com/api/v1/accounts/"
