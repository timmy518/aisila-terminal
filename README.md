# AISiLa Terminal

시장 시세, 뉴스, 종목 리서치, 관제 지도를 제공하는 FastAPI 기반 터미널입니다. 서버와 웹 화면은 backend/에 있습니다.

## Docker 설정

첫 설치에는 docker-compose.example.yaml과 .env.example을 각각 docker-compose.yaml과 .env로 복사합니다. Compose 예제의 호스트 경로를 터미널 마스터키 파일의 실제 경로로 지정합니다. 기존 설치에서는 해당 설치의 Compose 설정과 마스터키를 사용합니다.

API 키는 tools/vault_cli.py로 관리합니다. 신규 설치에서 마스터키를 만들 때는 다음 명령을 사용합니다.

    python -I tools/vault_cli.py init

키 이름을 지정하면 값을 숨김 입력할 수 있습니다.

    python -I tools/vault_cli.py set 키이름

운영 데이터와 암호화 볼트는 backend/data/에 저장됩니다. 호스트 설정을 마친 뒤 다음 명령으로 실행합니다.

    docker compose up -d --build

## 게시본에서 달라지는 기능

설치자가 직접 발급한 키를 사용합니다. HTML 및 웹사이트 내부 화면용 요청은 사용하지 않습니다. 구조화된 API, RSS·Atom 피드, 기관·운용사가 배포하는 데이터 파일, 사용자가 여는 외부 링크와 위젯은 유지합니다. 남겨 둔 API에도 각 제공자의 이용 조건이 적용됩니다. 실제 시세나 뉴스 원문을 다른 사람에게 제공할 권한이 포함되어 있지 않습니다.

아래 번호는 차단한 조회 경로 기준입니다. 여러 화면에서 같은 조회를 쓰면 한 번만 세었습니다. 관제 지도는 104개 레이어 중 98개가 남습니다.

| 번호 | 중지한 경로 | 화면과 대체 자료 |
|---|---|---|
| 1 | 위키백과 S&P 500 구성표 | SPY 보유 파일로 비중·업종 표시. 세부 업종 생략 |
| 2 | 연준 회의 일정 웹 조회 | [연준 발표](https://www.federalreserve.gov/newsevents/pressreleases/monetary20261112a.htm)의 2028년 1월까지 잠정 금리결정일 내장. 일정 변경 시 갱신 필요 |
| 3 | Google Finance 웹 일괄 조회 | 체결 테이프·시세 중계·지역 매크로에서 Google 경로 제외. Yahoo·토스·Finnhub 등 남은 출처 사용 |
| 4 | TipRanks 웹 애널리스트 의견 | Nasdaq·Yahoo 및 사용자 키가 필요한 TipRanks 공식 MCP 유지 |
| 5 | QuoteMedia 8-K 본문 추출 | 공시 링크 유지. Nasdaq 경유 시 항목 번호 보충 생략 |
| 6 | Farside 웹 표 | 비트코인 현물 ETF 자금 흐름 패널 제외 |
| 7 | CNN 웹 그래프 | 주식 공포·탐욕 지수 중지. 암호화폐 지수 유지 |
| 8 | Eastmoney 웹 지표 | 중국 경제지표·금리·국채곡선과 일본 일부 경제지표 제외 |
| 9 | 삼성자산운용 웹 구성 종목 | 코스피 200·코스닥 150 지도는 시가총액 상위 종목으로 근사 |
| 10 | 현금흐름의 Google 달러 환율 웹 조회 | 네이버·Yahoo 조회 유지 |
| 11 | 현금흐름의 Yahoo 미국 종목 페이지 | Yahoo 차트·Polygon 등 유지 |
| 12 | 현금흐름의 네이버 국내 종목 페이지 | 네이버 시세 API·Yahoo 차트 유지 |
| 13 | 국내 언론사 본문·사진 자동 보관 | RSS 제목과 원문 링크 유지. 백업용 볼륨 불필요 |
| 14 | 텔레그램 웹 미리보기 | 채널 75곳 제외. 소셜 계정 563곳 중 488곳 유지 |
| 15 | TeleGeography 해저 케이블 | 해당 레이어 제외 |
| 16 | TeleGeography 육양지 | 해당 레이어 제외 |
| 17 | GPSJAM GPS 교란 | 해당 레이어 제외 |
| 18 | DeepStateMap 우크라이나 전선 | 해당 레이어 제외 |
| 19 | VesselFinder 선박 위치 보완 | AISStream·Digitraffic 및 별도 선박 지도 보기 유지 |
| 20 | 일본 강진 모니터 | 그림 중계, 관측값 추출, 감지 알림과 자동 확대, 실시간 진도·긴급지진속보 레이어 제외. 일본 기상청의 지진 발표·쓰나미 정보 유지 |

별도로 고정 접근값이 포함된 964 뉴스 피드 1개도 제외했습니다. 강진 모니터에서 제외된 코드에 대한 고지는 [외부 저작물 고지](THIRD_PARTY_NOTICES.md)를 참고하세요.

기상청 API 목록과 일본 쓰나미 예보구역의 출처 및 가공 내역은 [외부 저작물 고지](THIRD_PARTY_NOTICES.md)에 있습니다.

## 라이선스

AISiLa Terminal의 자체 작성 코드는 [Apache License 2.0](LICENSE)으로 배포합니다(SPDX Apache-2.0). 외부 코드·지도·데이터와 API 서비스에는 각각의 라이선스와 이용 조건이 적용됩니다. [외부 저작물 고지](THIRD_PARTY_NOTICES.md)에서 출처와 조건을 확인하세요.
