# AISiLa Terminal

**AISiLa Terminal**은 시세와 뉴스, 기업 공시, 경제지표, 관제 지도를 한 브라우저에서 대조하고 월별 현금흐름을 계산하는 개인용 웹 터미널입니다. NAS나 자신의 컴퓨터에서 FastAPI 서버 한 개를 실행합니다.

**한국어** | [English](README.en.md)　·　**공개판**　·　`feature/osint-workspace`　·　[변경 기록](CHANGELOG.ko.md)　·　[Apache 2.0](LICENSE)

**분석 → 공개자료**에서 관보·통계·보도를 비교하는 기능을 시험할 수 있습니다. 공개 브랜치에는 예제 설정과 조회 코드가 들어 있습니다. 제공처별 계정과 키는 직접 준비합니다. [사례부터 시작하기](#공개자료-사용법)

<p align="center">
  <img src="docs/images/ko/market.svg" width="100%" alt="시장 화면 예시. 왼쪽은 증시 속보와 실시간 뉴스, 가운데는 섹터 히트맵과 경제일정, 오른쪽은 체결 테이프와 주요 시장입니다.">
</p>

기존 **시장** 화면에 가상 기사와 시세를 넣어 캡처했습니다. 왼쪽에서 속보와 기사 시각을 확인하고, 가운데에서 업종별 등락과 발표 일정을 살펴보세요. 오른쪽 체결 테이프와 주요 시장 시세는 기준 시각이 다를 수 있습니다.

> **처음 실행하기 전에**　이 서버는 관리자 한 명이 쓰는 구조입니다. 예제의 `8000:8000`은 다른 기기에서도 접근할 수 있습니다. 첫 계정은 접근을 제한한 환경에서 만드세요. `backend/data`, 실제 Compose 파일, `.env`, 마스터키와 설정 코드는 공개하거나 Git에 넣지 마세요. 이미 쓰던 설치라면 [업데이트와 복원](#업데이트와-복원)부터 읽으세요.

## 목차

1. [무엇을 할 수 있나](#무엇을-할-수-있나)
2. [실행 환경과 판 구분](#실행-환경과-판-구분)
3. [빠른 시작](#빠른-시작)
4. [문서 안내](#문서-안내)
5. [화면 한눈에](#화면-한눈에)
6. [처음 해 볼 작업](#처음-해-볼-작업)
7. [공개자료 사용법](#공개자료-사용법)
8. [출처와 키 관리](#출처와-키-관리)
9. [파일과 백업](#파일과-백업)
10. [업데이트와 복원](#업데이트와-복원)
11. [문제 해결](#문제-해결)
12. [저장소 구조](#저장소-구조)
13. [오프라인 시험](#오프라인-시험)
14. [문서와 그림 고치기](#문서와-그림-고치기)
15. [변경 기록과 기여 안내](#변경-기록과-기여-안내)
16. [기여자 (Contributors)](#기여자-contributors)
17. [라이선스](#라이선스)

## 무엇을 할 수 있나

- **기사에서 종목으로 이동하기.** 시장에서는 증시 관련 기사와 주요 시세를 함께 봅니다. 뉴스에서는 범위를 넓혀 검색하고, 리서치에서 종목별 공시와 장중 거래량을 다시 확인합니다. 같은 기사를 여러 매체가 전재하면 제목 묶기를 펼쳐 최초 출처를 찾으세요.
- **지도 두 종류 구분하기.** 「지도」는 종목의 비중과 수익률을 보여 줍니다. 「관제」는 사건이나 관측 지점을 지도 위에 표시합니다. 두 화면은 색과 크기의 의미가 다릅니다.
- **같은 기간으로 맞추기.** 분석의 매크로에서 지역과 발표치를 확인하고 랩에서 날짜별 자료, 공식, 구간 대조와 상관행렬을 사용합니다. 월간 지표가 발표된 날과 그 수치가 가리키는 달은 다를 수 있습니다.
- **만기와 현금 흐름 살피기.** 파생에서 종목과 만기를 고르고, 현금흐름에서 예금·채권·배당과 지출 가정을 바꿔 월별 결과를 비교합니다. 모의 계산 결과에는 입력값과 적용한 가정이 반영됩니다.
- **발표를 원자료와 대조하기.** [공개자료](#공개자료-사용법)에서 출처를 골라 직접 조회하거나 제공처로 이동합니다. 선택한 근거는 자료실에서 비교하고, 지정 통계는 보관소에서 이전 값과 대조합니다.

## 실행 환경과 판 구분

| 구분 | 이 문서의 기준 |
|---|---|
| 서버 | [Dockerfile](backend/Dockerfile)의 Python 3.11, FastAPI, Uvicorn. 기본 컨테이너는 `backend` 한 개입니다. |
| 파일 | [Compose 견본](docker-compose.example.yaml)이 `./backend`를 `/app`에 연결합니다. 코드와 영구 저장 파일이 호스트에 남습니다. |
| 화면 | 자바스크립트와 브라우저 저장소를 쓰는 웹 화면입니다. 랩과 관제는 처음 열 때 추가 파일을 불러옵니다. |
| 네트워크 | 서버가 자료 제공처에 요청하고 브라우저도 일부 지도·차트·위젯을 직접 엽니다. 외부 연결 없이 [샘플 입력](#랩에-세-줄-붙여-넣기)과 [오프라인 시험](#오프라인-시험)을 확인할 수 있습니다. |
| 운영 단위 | 수집 작업이 프로세스마다 시작됩니다. 기본 단일 워커를 유지하면 같은 요청의 중복 실행을 피할 수 있습니다. |
| 공개판 | 설치자가 직접 등록한 계정과 이용 권한으로 조회합니다. 공개판에서 제외하거나 대체한 경로는 [출처 차이 표](#게시본에서-달라지는-기능)에 정리했습니다. 내비 서버나 Android 앱은 설치할 필요가 없습니다. |
| `feature/osint-workspace` | 이 판은 분석에 공개자료가 추가됩니다. `main`과 나란히 시험할 때는 프로젝트 폴더, 데이터, 키, 포트와 컨테이너 이름을 분리하세요. |

## 빠른 시작

### 1. 준비물과 작업 폴더

Git, Docker Engine과 Compose 명령, 호스트용 Python 3.11을 준비하세요. 키 관리 명령은 **호스트의 저장소 루트**에서 실행합니다. 아래 예시는 새 설치 전용입니다. 운영 폴더 위에 덮어쓰지 마세요.

이 저장소의 **Code → HTTPS**에서 복제 주소를 복사합니다. 첫 줄만 실행하고 복제 주소를 붙여 넣어 Enter를 누른 뒤 다음 줄을 실행하세요.

Linux · macOS

```sh
read -r REPO_URL
git clone --branch feature/osint-workspace --single-branch "$REPO_URL" aisila-terminal-osint
cd aisila-terminal-osint
```

Windows PowerShell

```powershell
$RepoUrl = Read-Host 'HTTPS clone URL'
git clone --branch feature/osint-workspace --single-branch $RepoUrl aisila-terminal-osint
Set-Location aisila-terminal-osint
```

> **병행 시험**　기본 마스터키 위치는 저장소의 **상위 폴더**를 기준으로 합니다. 두 프로젝트가 같은 부모 폴더를 쓰면 경로가 겹칩니다. 이 안내에서는 별도 `aisila-test-secrets` 폴더와 `18080` 포트를 씁니다. 시험용 `backend/data`에 운영 자료를 복사하지 마세요.

### 2. 설정 파일 준비와 마스터키 생성

[환경 견본](.env.example)과 [설치 견본](docker-compose.example.yaml)을 복사합니다. [일반 설정 견본](backend/data/settings.example.json)은 기본값을 바꾸고 싶을 때만 같은 폴더의 `settings.json`으로 복사하세요. 이미 있는 파일은 유지합니다.

<details open>
<summary>Linux · macOS 호스트</summary>

```sh
python3.11 -m venv ../aisila-test-venv
. ../aisila-test-venv/bin/activate
python -m pip install cryptography==46.0.5
test -e .env || cp .env.example .env
test -e docker-compose.yaml || cp docker-compose.example.yaml docker-compose.yaml
export AISILA_MASTER_KEY_FILE="$(cd .. && pwd)/aisila-test-secrets/master.key"
python -I tools/vault_cli.py init
```

</details>

<details>
<summary>Windows PowerShell 호스트</summary>

```powershell
py -3.11 -m venv ../aisila-test-venv
..\aisila-test-venv\Scripts\python.exe -m pip install cryptography==46.0.5
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
if (-not (Test-Path docker-compose.yaml)) { Copy-Item docker-compose.example.yaml docker-compose.yaml }
$env:AISILA_MASTER_KEY_FILE = Join-Path (Resolve-Path ..).Path 'aisila-test-secrets/master.key'
..\aisila-test-venv\Scripts\python.exe -I tools/vault_cli.py init
```

아래 `python` 명령도 같은 가상 환경의 `..\aisila-test-venv\Scripts\python.exe`로 실행하세요.

</details>

`init`은 **새 설치에서 한 번만** 실행합니다. 기존 키가 있다는 메시지가 나오면 그 키가 어느 설치의 것인지 확인하고 중단하세요. 새 키로 기존 보관함을 열 수 없습니다. 새 셸에서는 위의 경로 지정 줄만 다시 실행합니다. 호스트에서 `.env`를 셸 설정으로 불러오면 컨테이너 내부 경로를 가리킬 수 있습니다.

<a name="docker-설정"></a>

### 3. Docker 설정

복사한 `docker-compose.yaml`에서 `services.backend` 아래의 같은 항목을 수정하세요. 아래는 변경할 부분만 발췌한 예시입니다. 기존 `build`, `env_file`, `environment` 등은 유지합니다.

```yaml
    container_name: aisila-terminal-osint
    ports:
      - "127.0.0.1:18080:8000"
    volumes:
      - ./backend:/app
      - "../aisila-test-secrets/master.key:/run/secrets/aisila_master.key:ro"
```

- 왼쪽은 Docker 호스트의 실제 파일, 오른쪽은 컨테이너에서 읽는 경로입니다. `:ro`는 읽기 전용입니다. 파일이 실제로 있는지 확인하세요. 키를 다른 장비에서 만들었다면 Docker 호스트에 안전하게 옮기고 왼쪽 경로를 맞춥니다.
- 컨테이너 안의 `AISILA_MASTER_KEY_FILE`은 `/run/secrets/aisila_master.key`로 유지하세요. 일반 설정과 보관함을 쓸 수 있도록 `backend/data`에는 서버의 쓰기 권한이 필요합니다.
- 위 포트는 Docker 호스트 자체에서 접속하는 예시입니다. NAS에 설치했다면 PC의 `127.0.0.1`은 그 PC를 뜻합니다. 신뢰하는 사설망에 한정한 바인딩이나 접근을 제한한 HTTPS 프록시로 접속 경로를 마련하세요. [포트 공개 범위](https://docs.docker.com/engine/network/port-publishing/)를 먼저 확인하세요.

### 4. 시작하고 로그인하기

```sh
docker compose config --quiet
docker compose up -d --build
docker compose ps
```

1. [구성 검사](https://docs.docker.com/reference/cli/docker/compose/config/)가 통과하고 `backend`가 실행 중인지 확인합니다. `version` 속성이 오래됐다는 경고만 나오면 실제 구성 오류가 함께 있는지 구분하세요.
2. 위 설정이라면 Docker 호스트에서 `http://127.0.0.1:18080/`를 엽니다. 로그인 전에는 `/login`으로 이동합니다.
3. 처음 한 번은 호스트의 `backend/data/auth_setup_code.txt`에서 설정 코드를 읽어 계정을 만듭니다. 아이디는 영문·숫자와 `_ . @ -` 조합으로 3~32자, 비밀번호는 8~128자입니다. 가입이 끝나면 서버가 설정 코드 파일을 삭제합니다.
4. 「설정 → 계정 관리」에서 계정 정보와 복구 메일을 점검합니다. `/account`로도 열 수 있습니다. 개인 브라우저에 로그인 상태가 오래 남을 수 있으므로 공유 기기에서는 로그아웃하세요.
5. 「시장」의 화면 틀과 「분석 → 랩」을 확인합니다. 화면이 열린 뒤 일부 칸에만 값이 없다면 [출처별 조건](#출처와-키-관리)을 먼저 확인하세요.

## 문서 안내

| 하려는 일 | 시작할 곳 |
|---|---|
| 처음 설치하거나 저장 경로 확인 | [빠른 시작](#빠른-시작) · [파일과 백업](#파일과-백업) |
| 키 이름과 명령 확인 | [키 이름 목록](backend/vault_store/names.py) · [키 관리 명령](tools/vault_cli.py) · [이관·정리](#기존-키를-이관할-때) |
| 화면 한 곳 고치기 | [기능별 코드 위치](#코드를-찾는-법) · [화면 조립 목록](backend/ui/manifest.json) |
| 자료 출처와 사용 조건 확인 | [공개판의 수집 범위](#게시본에서-달라지는-기능) · [외부 저작물 고지](THIRD_PARTY_NOTICES.md) |
| 공개자료의 입력·주기 확인 | [공개자료 사용법](#공개자료-사용법) · [조회 목록](backend/public_sources/registry.py) · [조회와 보관 시험](tests/test_public_session.py) |
| 변경 이력과 재현 | [한국어](CHANGELOG.ko.md) · [English](CHANGELOG.md) · [시험 실행기](tests/run.py) · [실행 버전](backend/version.py) |

## 화면 한눈에

로그인한 뒤 주소 끝에 아래 `#` 값을 붙이면 같은 화면을 다시 열 수 있습니다. 예를 들어 `http://127.0.0.1:18080/#research`는 리서치를 엽니다. 「분석」은 이 브라우저에서 마지막에 열었던 하위 탭을 기억합니다.

| 메뉴 | 주소 | 먼저 해 볼 일 |
|---|---|---|
| 시장 | `/#market` | 왼쪽 기사와 가운데 경제일정, 오른쪽 체결 시각과 시세 기준을 비교합니다. |
| 뉴스 | `/#news` | 기간·분류·언어로 기사를 좁힙니다. 「소셜·OSINT」에서 계정 글만 따로 봅니다. |
| 지도 | `/#map` | 시장과 기간을 맞추고, 칸의 크기와 등락 색을 나누어 읽습니다. 오른쪽 실적 발표일의 지역 기준도 확인합니다. |
| 관제 | `/#atlas` | 필요한 레이어부터 켜고 관측 시각·갱신 여부·출처를 확인합니다. 빈 레이어는 관측이 없거나 경로가 중단된 경우도 있습니다. |
| 분석 → 리서치 | `/#research` | 종목명이나 코드를 검색하고 거래량·가격·공시를 한 종목 기준으로 봅니다. |
| 분석 → 매크로 | `/#macro` | 지역을 고른 뒤 지표의 단위, 기준일과 만기별 금리를 비교합니다. |
| 분석 → 랩 | `/#lab` | 자료를 찾아 넣거나 표를 붙여 넣고, 날짜를 맞춘 뒤 공식·구간 대조·보기를 사용합니다. |
| 분석 → 전쟁 | `/#war` | 현재 준비 중인 화면입니다. 별도 분석이나 수집을 실행하지 않습니다. |
| 분석 → 공개자료 | `/#osint` | 출처와 용도를 검색하고 여러 출처를 대조합니다. [관보와 경기 지표 예시](#공개자료-사용법)를 따라 해 보세요. |
| 파생 | `/#deriv` | 티커와 만기를 선택하고 옵션 체인의 행사가·콜·풋을 확인합니다. 직전 거래일 마감값이 포함될 수 있어 자료 출처와 시각도 함께 봅니다. |
| 차트 | `/#charts` | 종목과 차트 방식을 고릅니다. 지연 표기와 외부 위젯의 종목 코드를 확인합니다. |
| 무기한 선물 | `/#perp` | 종목과 거래소를 확인하고 호가·체결·청산을 봅니다. 해당 화면을 벗어나면 이 화면의 실시간 연결을 중단합니다. |
| 현금흐름 | `/#cashflow` 또는 `/cashflow` | 예금·채권·주식·소득·지출을 넣고 「시뮬레이션 실행」을 누릅니다. 두 번째 주소는 계산기만 엽니다. |
| 계정 | `/login` · `/account` | 최초 등록과 로그인, 비밀번호 변경, 메일 설정을 관리합니다. |

<details>
<summary>창 배치, 테마와 기본 단축키</summary>

| 기본 키 | 동작 |
|---|---|
| `←` · `→` | 상위 탭 이동. 분석 하위 화면은 두 번째 탭 줄에서 선택합니다. |
| `/` | 뉴스·리서치·파생·무기한 선물·차트에서는 해당 검색란으로, 다른 화면에서는 뉴스 검색란으로 이동합니다. |
| `,` | 설정을 엽니다. 「단축키」에서 새 키를 누르거나 Backspace로 해제하고 Esc로 취소합니다. |
| `P` · Ctrl/⌘ + 탭 클릭 | 지금 보고 있는 화면 또는 선택한 탭을 새 창에서 엽니다. 팝업을 허용해야 할 수 있습니다. |
| `F` · `T` | 전체 화면 전환 · AMBER와 ICE 테마 전환 |
| `O` · `W` | 뉴스 원문과 번역 전환 · 낱말 감시 설정 |

입력란을 편집할 때는 일반 단축키가 작동하지 않습니다. 「종목명」은 일부 미국 종목의 한글·영문 표시를 바꿉니다. 메뉴 전체의 언어는 바뀌지 않습니다.

</details>

## 처음 해 볼 작업

### 기사 한 건과 종목 대조하기

1. 「설정 → 뉴스」에서 **자료 기준 시각 표시**를 켜고 기사에 적힌 발행 시각과 패널의 갱신 시각을 구분합니다.
2. 「뉴스」에서 주제를 검색하고 비슷한 제목 묶음을 펼칩니다. 기사 번역이 모호하면 원문을 엽니다. 「소셜·OSINT」에 나온 주장은 연결된 발표나 공시와 다시 대조합니다.
3. 「분석 → 리서치」에서 종목 코드로 회사를 확인합니다. 거래량 그래프의 누적 거래량과 같은 시각의 과거 평균을 비교합니다. 「새 창」으로 기사를 옆에 놓을 수 있습니다.
4. 계속 살펴볼 낱말은 「설정 → 낱말 감시」에 쉼표나 줄바꿈으로 나누어 입력하고 감시를 켭니다. **터미널 창이 열려 있는 동안** 1분마다 새 기사를 살핍니다. 브라우저를 닫으면 화면 알림도 멈춥니다.

### 랩에 세 줄 붙여 넣기

외부 API 키가 없어도 동작을 확인할 수 있습니다. 「분석 → 랩 → 자료 추가 → 자료 붙여 넣기」에서 아래 세 줄을 붙여 넣고 자료 이름을 정한 뒤 **자료로 추가**를 누릅니다.

```text
2026-01-31,100
2026-02-28,104
2026-03-31,102
```

「전체」 기간에서 첫 값 100, 두 번째 값 104, 마지막 값 102가 표시되는지 확인합니다. 같은 날짜를 한 번 더 넣으면 [붙여 넣기 처리](backend/ui/lab/paste.js)가 마지막 행을 사용합니다. 같은 이름으로 새 자료를 추가할 때는 이름을 바꾸세요. 공용 기기에는 민감한 표를 넣지 마세요.

### 현금흐름 두 경우 비교하기

`/cashflow`에서 임의의 예금과 월 지출만 입력해 한 번 계산합니다. 월 지출 한 칸만 바꾸고 다시 실행해 월별 표와 누계의 차이를 봅니다. 금액 단위와 지급 월을 먼저 확인하세요. 종목을 추가하면 서버가 시세와 환율을 조회할 수 있습니다. 입력한 계산 조건은 서버의 `POST /api/simulate`로 전송됩니다. 세금·보험료 결과는 모형의 추정치입니다.

## 공개자료 사용법

기존 분석 탭 순서를 유지해 **전쟁** 다음에 **공개자료**가 있습니다. 뉴스·리서치·관제·랩에서 바로 이동하려면 공개자료 상단의 **다른 탭에 바로가기 표시**를 켜세요. 뉴스와 소셜 글 옆에 **검증**이 나타납니다. 다시 끄면 기사 제목이 원래 폭으로 돌아옵니다. 이 선택은 브라우저에 저장됩니다.

「뉴스 → 소셜·OSINT」는 수집된 글을 읽는 곳입니다. **「분석 → 공개자료」**는 출처, 조회 조건과 원자료를 대조하는 별도 화면입니다. 두 화면의 자료는 시장 속보에 자동으로 추가되지 않습니다.

### 관보와 경기 지표 비교하기

1. 「결합 사례」에서 **관보와 경기 지표**(`J19`)를 찾아 **자료실에서 시작**을 누릅니다. 캐나다 관보, 캐나다 통계청, 관련 보도 카드가 연결됩니다.
2. 「직접 조회」에서 Canada Gazette의 부문을 고르고 **조회하기**를 누릅니다. 발행분을 확인한 뒤 **+ 자료실**로 담습니다. 원문에서 예고·최종 규정 여부와 시행일을 확인합니다.
3. Statistics Canada의 지정 통계를 골라 기준 월, 단위, 갱신일을 확인합니다. 필요한 관측값을 자료실에 담고, 시계열을 옮기려면 **랩 작업판에 추가**를 누릅니다. 랩에 남는 값은 그 시점의 사본입니다.
4. Google News 카드를 열어 관련 보도가 같은 발표를 인용했는지 확인합니다. 자료실에서 확인한 근거를 **출처표 CSV**나 **출처표 JSON**으로 내려받습니다. 단순한 시간 순서만으로 인과관계를 판단하지 마세요.

<p align="center">
  <img src="docs/images/ko/sources.svg" width="100%" alt="2월 지표가 3월에 발표되고 새 규정은 4월부터 적용되는 가상 사례. 세 출처에서 무엇을 구분하는지 보여 줍니다.">
</p>

### 검색과 비교

[Start.me](https://start.me/p/L1rEYQ/osint4all)의 공개 재구성본 1,411행과 별도 [OSINT4ALL](https://osint4all.com/) 206행을 바탕으로 만든 검토 시점의 목록입니다. 중복 가능성이 있고 최신 원본과의 전수 대조는 완료되지 않았습니다.

| 화면 | 쓸 수 있는 기능과 한계 |
|---|---|
| 출처 찾기 | 카드 555개를 용도·화면·주제 등으로 찾습니다. 331개는 제공처, 184개는 관련 주제의 대안으로 이동하며 보류 40개는 외부 동작이 없습니다. 링크는 새 탭을 엽니다. |
| 비교 · 결합 사례 | 2~5개 출처의 비교 기준을 확인합니다. 80개 사례의 확인표에서 발표 시각, 대상 기간과 식별자를 맞춥니다. 같은 원본의 전재는 한 근거로 셉니다. |
| 이용 안내 · 보호 점검 | 75개 활용 주제와 제공처별 조건을 확인합니다. 나머지 1,062행은 14개 보호 대안으로 묶었습니다. 개인 추적, 유출 원문 조회, 무단 일괄 수집은 지원하지 않습니다. |
| 관련 자료 | 뉴스·종목·관제·랩 등에서 연결된 자료를 살펴봅니다. 아직 열지 않은 관제 레이어나 자료가 없는 항목은 먼저 해당 화면에서 확인합니다. |
| 직접 조회 | 선택한 입력을 서버가 해당 제공처에 전송합니다. 단순히 목록을 여는 것만으로 각 제공처를 조회하지 않습니다. 등록 상태와 실제 응답은 다를 수 있습니다. |
| 자료실 | 현재 창에 근거를 최대 30건 담습니다. 새로고침하면 자료실과 확인표가 지워집니다. 내려받은 파일은 따로 관리합니다. 계약형 조회 결과에는 자료실 추가 기능을 제공하지 않습니다. |
| 문서·표 | 권한 있는 파일로 표 검산, 파일 지문 확인, 문서 대조, 사진 가리기, 시각 차이, 변화량·비율, 법인 식별자 검사를 합니다. 브라우저에서 처리하며 도구를 바꾸면 입력과 결과를 비웁니다. 저장한 사본은 따로 검토하세요. |

<details>
<summary>23개 조회 방식과 필요한 키 이름</summary>

「이용 안내 → 조회 준비 상태와 운영 설정」에서 조건을 확인합니다. [조회 정의](backend/public_sources/registry.py)에 지정된 입력만 받습니다. 기관 링크와 직접 조회는 동작이 다릅니다.

| 제공처 안내 | 서비스 코드 | 조건 또는 키 이름 |
|---|---|---|
| [Canada Gazette](https://gazette.gc.ca/rss/sc-rb-eng.html) | `gazette` | 키 불필요 · 갱신 3개 |
| [Statistics Canada](https://www.statcan.gc.ca/en/developers/wds/user-guide) | `statcan` | 키 불필요 · 갱신 12개 |
| [Socrata · 뉴욕시](https://dev.socrata.com/docs/endpoints.html) | `nyc` | 키 불필요 · 갱신 3개 |
| [Statistics Canada · 직접 지정](https://www.statcan.gc.ca/en/developers/wds/user-guide) | `vector` | 키 불필요 |
| [GDELT · 일별 보도량](https://blog.gdeltproject.org/gdelt-2-0-api-now-supports-raw-result-counts/) | `gdelt` | 키 불필요 |
| [TED · EU 공공조달](https://docs.ted.europa.eu/api/latest/search.html) | `ted` | 키 불필요 |
| [USAspending · 미국 연방 약정액](https://api.usaspending.gov/docs/endpoints) | `spending` | 키 불필요 |
| [arXiv · 판본 대조](https://info.arxiv.org/help/api/tou.html) | `arxiv` | 키 불필요 |
| [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) | `crossref` | 키 불필요 |
| [ProPublica · Nonprofit Explorer](https://projects.propublica.org/nonprofits/api/) | `nonprofit` | 키 불필요 |
| [GLEIF · LEI](https://www.gleif.org/en/lei-data/gleif-api) | `gleif` | 키 불필요 |
| [Google Fact Check Tools](https://developers.google.com/fact-check/tools/api/reference/rest/v1alpha1/claims/search) | `factcheck` | `osint_factcheck_key` |
| [YouTube · 공개 영상](https://developers.google.com/youtube/v3/docs/videos/list) | `youtube` | `osint_youtube_key` |
| [YouTube · 기관 채널](https://developers.google.com/youtube/v3/docs/channels/list) | `channel` | `osint_youtube_key` |
| [Companies House](https://developer.company-information.service.gov.uk/get-started/) | `companies` | `osint_companies_key` |
| [GeoNames](https://www.geonames.org/export/web-services.html) | `places` | `osint_geonames_user` |
| [Data.gov](https://resources.data.gov/catalog-api/) | `datagov` | `osint_datagov_key` |
| [OpenWeather · 현재 기상](https://openweathermap.org/current) | `openweather` | `osint_weather_key` · 계약 확인 |
| [FlightAware · 공항 지연](https://www.flightaware.com/commercial/aeroapi/) | `aeroapi` | `osint_flightaware_key` · 계약 확인 |
| [Flightradar24 · 전일 집계](https://fr24api.flightradar24.com/docs/endpoints/overview) | `fr24` | `osint_fr24_token` · 계약 확인 |
| [OpenAlex](https://developers.openalex.org/api-reference/works) | `openalex` | `osint_openalex_key` · 계약 확인 |
| [OpenCorporates](https://api.opencorporates.com/documentation/API-Reference) | `opencorporates` | `osint_opencorporates_key` · 계약 확인 |
| [Etherscan · Gas Oracle](https://docs.etherscan.io/api-reference/endpoint/gasoracle) | `etherscan` | `osint_etherscan_key` · 계약 확인 |

인증이 필요한 방식은 [키 관리](#출처와-키-관리) 절차로 등록합니다. 계약형은 이용 조건과 비용을 확인한 운영자가 `.env`의 `AISILA_SOURCE_CONTRACTS`에 허용할 **서비스 코드**만 쉼표로 구분해 지정합니다. 공백 없이 적고 기본값은 비워 두세요. 설정을 바꾸면 컨테이너에 다시 적용하고, 매번 해당 조회의 비용과 한도를 확인해야 합니다. 인증·계약형은 예약할 수 없습니다.

</details>

### 보관소와 정기 갱신

- **보관소**는 같은 서버의 로그인 세션들이 함께 사용합니다. 지정 자료를 수동으로 조회해도 결과가 서버에 남습니다. 캐나다 관보 3개 부문, 캐나다 통계 12개 계열, 뉴욕시 공개자료 3개 계열이 대상입니다. 임의 벡터 번호 조회에는 이 보관 규칙이 적용되지 않습니다.
- 관보는 부문별 최대 520개, 통계는 계열별 최대 360개를 보관합니다. 직전 값과 변경 횟수를 확인할 수 있습니다. 뉴스의 24시간 필터를 적용하지 않으므로 주간 발행분도 나중에 확인할 수 있습니다.
- **정기 갱신**은 처음에 꺼져 있습니다. 제공처와 자료를 고르고 6시간·12시간·하루·일주일 중 하나를 저장하면 그 간격이 지난 뒤 첫 조회를 시도합니다. 바로 보려면 수동으로 조회하세요.
- **삭제**하려면 「정기 갱신 → 갱신 중지」 후 「보관소 → 로컬 삭제」에서 대상을 확인합니다. 서버 보관본을 지워도 즐겨찾기, 랩에 추가한 값과 내려받은 파일은 남습니다. 서버 저장소는 파일 잠금이 정상 동작하는 위치를 쓰세요.

## 출처와 키 관리

기본 계정과 외부 제공처 계정은 별개입니다. 자료가 필요한 기능에만 제공처의 키를 등록합니다. 아래는 [허용 이름](backend/vault_store/names.py)의 일부입니다. 키 이름의 대소문자를 구분합니다.

| 용도 | 등록할 이름 예시 | 점검할 사항 |
|---|---|---|
| 기업 공시·거시경제 | `DART_API_KEY` · `ecos_key` | 기업, 지역, 발표 주기와 제공 범위를 확인합니다. |
| 시장·옵션 | `POLYGON_API_KEY` · `finnhub_key` · `marketdata_token` · `alpaca_key_id`와 `alpaca_secret` | 권한마다 실시간 여부와 지원 상품이 달라집니다. 설정 화면에도 옵션 자료 입력란이 있습니다. |
| 증권사 연결 | `toss_client_id` · `toss_client_secret` | 같은 발급 건의 두 값을 함께 관리합니다. |
| 관제·기상·교통 | `aisstream_key` · `kma_key` · `its_kr_key` · `data_go_kr_key` | 레이어별로 필요한 신청과 한도가 다릅니다. |
| 번역 | `gemini_api_key` · `claude_api_key` | 활성화 전 제공처로 보내는 텍스트와 과금 조건을 확인합니다. |
| 계정 복구 | `/account`에서 메일 설정 | 보내는 주소, 인증 정보, 받는 주소를 설정하고 시험 발송으로 확인합니다. |

예를 들어 기상청 키가 있다면 같은 호스트 환경에서 다음 명령을 실행합니다. 값은 숨김 입력 요청이 뜰 때 넣습니다. `status`와 `list`는 각각 보관함 상태와 이름을 확인하며, `verify`는 복호화와 무결성을 검사합니다.

```sh
python -I tools/vault_cli.py status
python -I tools/vault_cli.py set kma_key
python -I tools/vault_cli.py list
python -I tools/vault_cli.py verify
```

명령행, 이슈, 스크린샷이나 설정 견본에 실제 키를 적지 마세요. 특정 서비스의 키를 바꾼 뒤에는 그 서비스 조회까지 확인해야 합니다. 보관함 검사만으로 제공처의 이용 권한을 알 수 없습니다.

### 기존 키를 이관할 때

기존 평문 설정이 남은 설치에서만 진행합니다. 같은 설치의 마스터키가 있는지 확인하고 서비스와 다른 편집을 멈춘 후 원본을 별도로 백업합니다.

1. `python -I tools/vault_cli.py migrate --no-init`으로 `settings.json`, `.env`, `auth.json`의 대상 항목을 암호화 보관함에 옮깁니다. 이 단계에서 원본은 유지됩니다.
2. `python -I tools/vault_cli.py verify`로 검증하고 로그인과 실제로 사용하는 서비스가 동작하는지 확인합니다.
3. 평문 항목을 정리하기로 했다면 다시 쓰기 작업을 멈추고 `python -I tools/vault_cli.py scrub`을 실행합니다. 값 불일치, 중복 정의나 동시 변경이 감지되면 진행을 중단합니다. 파일별로 교체하므로 중간에 멈추면 세 파일을 각각 확인하세요. 이전 백업에도 평문이 남을 수 있습니다.

### 게시본에서 달라지는 기능

설치자가 직접 발급한 키를 사용합니다. HTML 및 웹사이트 내부 화면용 요청은 사용하지 않습니다. 구조화된 API, RSS·Atom 피드, 기관·운용사가 배포하는 데이터 파일, 사용자가 여는 외부 링크와 위젯은 유지합니다. 남겨 둔 API에도 각 제공자의 이용 조건이 적용됩니다. 실제 시세나 뉴스 원문을 다른 사람에게 제공할 권한이 포함되어 있지 않습니다.

아래 번호는 차단한 조회 경로 기준입니다. 여러 화면에서 같은 조회를 쓰면 한 번만 세었습니다. 관제 지도는 104개 레이어 중 98개가 남습니다.

<details>
<summary>중지한 20개 경로와 남은 자료</summary>

| 번호 | 중지한 경로 | 화면과 대체 자료 |
|---|---|---|
| 1 | 위키백과 S&P 500 구성표 | SPY 보유 파일로 비중·업종 표시. 세부 업종 생략 |
| 2 | 연준 회의 일정 웹 조회 | [내장 일정](backend/macro/meetings.py)에 2028년 1월까지 잠정 금리결정일 수록. 일정 변경 시 갱신 필요 |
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

</details>

별도로 고정 접근값이 포함된 964 뉴스 피드 1개도 제외했습니다. 강진 모니터에서 제외된 코드에 대한 고지는 [외부 저작물 고지](THIRD_PARTY_NOTICES.md)를 참고하세요.

기상청 API 목록과 일본 쓰나미 예보구역의 출처 및 가공 내역은 [외부 저작물 고지](THIRD_PARTY_NOTICES.md)에 있습니다.

## 파일과 백업

<p align="center">
  <img src="docs/images/ko/storage.svg" width="100%" alt="브라우저의 테마·랩 자료, 서버의 계정·설정·보관함, 별도 마스터키의 저장 위치">
</p>

| 위치 | 담기는 내용 | 옮기거나 지울 때 |
|---|---|---|
| 브라우저 저장소 | 테마, 단축키, 감시 설정, 랩 작업판과 저장한 항목 | 기기·브라우저·접속 주소에 따라 달라집니다. 서버 백업으로 복구되지 않습니다. |
| `backend/data/auth.json` · `settings.json` | 계정 정보와 일반 설정 | 같은 설치의 보관함과 함께 백업합니다. 설정 코드나 세션 값을 지원 요청에 첨부하지 마세요. |
| `backend/data/secrets.enc.json` | AES-256-GCM으로 암호화한 인증·제공처 값 | 변조나 키 불일치가 의심되면 원본을 유지하고 복사본에서 검증합니다. |
| `../aisila-test-secrets/master.key` | 이 안내에서 사용한 마스터키 위치 | 보관함과 접근 경로를 분리해 안전하게 보관합니다. 분실하면 기존 암호문을 읽을 수 없습니다. |
| `.env` · `docker-compose.yaml` | 컨테이너 경로, 마운트, 포트와 실행 설정 | 일반 Git 복제에 포함되지 않습니다. 새 호스트의 경로를 맞춥니다. |
| `backend/data/public_sources.sqlite3` | 보관한 지정 자료, 정기 갱신 계획 | 서버를 멈춘 상태에서 데이터 폴더 전체를 백업합니다. 브라우저 자료실과 별도입니다. |

기본 위치는 [경로 선택 코드](backend/vault_store/paths.py)에서 확인할 수 있습니다. `TERMINAL_DATA_DIR`이나 `AISILA_VAULT_FILE`을 지정한 설치에서는 해당 경로를 백업에 포함하세요. 호스트용 관리 도구와 컨테이너가 **같은 실제 파일**을 가리켜야 합니다.

## 업데이트와 복원

아래 2단계 백업을 마친 뒤 로컬 변경이 없고 현재 브랜치가 `feature/osint-workspace`인지 확인합니다. `git pull --ff-only origin feature/osint-workspace` 명령으로 같은 브랜치의 새 커밋을 받습니다. 분기나 충돌로 중단되면 로컬 변경을 먼저 검토하세요.

1. **현재 상태 기록.** 저장소 루트에서 `git status --short`, `git branch --show-current`, `git rev-parse HEAD`와 `docker compose ps`를 확인합니다. 기존 변경과 실제 사용 중인 마운트를 기록합니다.
2. **복구 지점 준비.** 쓰기를 멈출 시간을 정하고 `docker compose stop backend`로 서버를 멈춥니다. 위 표에 있는 호스트 파일을 별도로 보관하고 마스터키 백업도 확인합니다. 실사용 중인 데이터 폴더 위에서 새 설치 명령을 실행하지 마세요.
3. **변경 범위에 맞춰 반영.** 아래 표를 따릅니다. 다른 판을 비교하려면 별도 폴더와 독립된 데이터로 실행하세요.
4. **동작 점검.** `docker compose ps`, `/login`, 로그인 뒤 시장·랩·현금흐름을 확인합니다. 기존 계정 대신 첫 등록 화면이 뜨면 새 계정을 만들기 전에 데이터 폴더부터 확인하세요.
5. **복원해야 할 때.** 서비스를 중지하고 이전 코드와 그때 백업한 데이터·설정·마스터키 조합을 복원합니다. 경로와 권한을 확인하고 `verify`를 통과한 뒤 빌드·기동합니다. 이전 버전의 코드를 최신 데이터에 바로 연결하지 마세요.

| 바뀐 파일 | 반영 방법 |
|---|---|
| README와 그림 | 문서를 다시 엽니다. 컨테이너 조작이 필요 없습니다. |
| `backend/ui`의 기존 화면 조각 | 다음 요청에서 조립됩니다. 브라우저를 새로고침하고 캐시가 남으면 강력 새로고침합니다. |
| 마운트된 Python 코드 | 실행 중이면 `docker compose restart backend`, 백업을 위해 멈췄다면 `docker compose up -d backend`로 시작합니다. |
| Compose, 환경변수, 키 파일 마운트 | [구성 변경](https://docs.docker.com/reference/cli/docker/compose/restart/)을 반영하려면 경로 확인 후 `docker compose up -d --force-recreate backend`를 사용합니다. |
| Dockerfile 또는 의존성 | `docker compose up -d --build backend`로 이미지를 다시 만듭니다. |

## 문제 해결

| 증상 | 먼저 확인할 곳 |
|---|---|
| 페이지에 연결되지 않음 | `docker compose ps`에서 호스트 쪽 포트를 확인하세요. `127.0.0.1`만 열었다면 다른 기기에서는 직접 접속할 수 없습니다. |
| 로그인 화면으로 돌아가거나 API가 401을 반환 | 같은 주소와 브라우저에서 다시 로그인합니다. 계정 변경이나 브라우저 쿠키 삭제 여부, 프록시의 HTTPS 전달 설정을 확인합니다. 저장 장치의 WebDAV 인증 실패는 별도로 확인합니다. |
| 첫 설정 코드가 없음 | 기존 계정이 있으면 파일이 없어도 정상입니다. 새 설치라면 `backend/data` 쓰기 권한과 컨테이너의 마스터키 파일을 확인하세요. |
| 로그인 503 또는 보관함 오류 | 호스트 파일이 디렉터리로 만들어졌는지, 키와 암호문이 같은 설치의 것인지 확인합니다. `init`을 다시 실행하지 마세요. |
| 로그인은 되지만 특정 화면만 비어 있음 | `docker compose logs --tail 80 backend`에서 해당 모듈의 등록 실패, 제공처 상태, 쿼터와 키 설정을 확인합니다. 로그는 민감한 부분을 가리고 공유하세요. |
| 지표 값이 서로 다름 | 거래소, 통화, 정규장과 시간외, 지연 표시, 기준일과 발표일을 맞춥니다. 결측값을 0으로 해석하지 마세요. |
| 화면 조각을 못 찾거나 기존 화면이 남음 | 마운트한 소스의 브랜치, [목록](backend/ui/manifest.json), `@include` 위치, 브라우저 캐시를 확인합니다. |
| 직접 조회가 비활성 또는 429 | 「이용 안내」에서 키와 계약 조건을 확인한 뒤 해당 제공처의 제한이 풀릴 때까지 기다립니다. 수동 조회와 정기 갱신이 한도를 함께 씁니다. |
| 보관본이 지워지지 않음 | 해당 자료의 정기 갱신부터 중지합니다. 데이터 폴더의 쓰기 권한과 SQLite 파일 잠금 지원을 확인합니다. |

## 저장소 구조

```text
backend/
  main.py            서버 진입점
  terminal_app/      앱 생성과 기능별 등록
  access_control/    로그인과 계정 관리
  vault_store/       암호화 보관함
  ui/                HTML, CSS, JavaScript 원본과 조립 목록
  atlas_assets/      관제 정적 자료
  public_sources/    공개자료 목록, 조회, 보관, 정기 갱신
  data/              실행 데이터와 설정 견본
tools/               키 관리와 개인정보 검사
tests/               서버와 브라우저 동작 시험
docs/images/         한영 README용 그림
```

### 코드를 찾는 법

[main.py](backend/main.py)에서 [앱 생성](backend/terminal_app/factory.py)과 [라우터 등록](backend/app_routes.py)으로 따라갑니다. 일부 기능은 다른 기능과 독립적으로 등록됩니다. 인증 모듈을 불러올 수 없으면 시작을 중단합니다. [작업 수명 관리](backend/worker_lifecycle.py)는 서버 시작·종료에 맞춰 수집 작업을 관리합니다.

<details>
<summary>시세 · 리서치 · 지표 · 현금흐름</summary>

| 작업 | 서버 | 화면 |
|---|---|---|
| 가격과 장중 갱신 | [시세](backend/markets/) · [스트림](backend/streaming/) · [중계](backend/relay/) · [증권사](backend/broker/) | [시세 표](backend/ui/terminal/quotes/) · [히트맵](backend/ui/terminal/heatmap/) |
| 종목과 만기 | [리서치](backend/research/) · [옵션](backend/options/) | [종목](backend/ui/terminal/research/) · [옵션 체인](backend/ui/terminal/options/) |
| 지역과 경제지표 | [지역](backend/regional/) · [매크로](backend/macro/) | [매크로](backend/ui/terminal/macro/) · [차트](backend/ui/terminal/charts/) |
| 시계열과 공식 | [자료 조회](backend/series_lab/) | [랩](backend/ui/lab/) · [수식](backend/ui/lab_formula/) · [차트](backend/ui/lab_chart/) |
| 월별 계산 | [요청](backend/cashflow/routes.py) · [시뮬레이터](backend/cashflow/simulator.py) | [계산기](backend/ui/cashflow/) |

</details>

<details>
<summary>뉴스 · 번역 · 관제 · 계정 · 공개자료</summary>

| 작업 | 먼저 볼 파일과 폴더 |
|---|---|
| 기사와 소셜 | [뉴스](backend/news/) · [소셜](backend/social/) · [뉴스 화면](backend/ui/terminal/news/) |
| 번역 | [번역 처리](backend/translation/) · [숫자 처리](backend/translation_numbers/) |
| 관제 | [관제](backend/monitoring/) · [교통](backend/traffic_kr/) · [지도 화면](backend/ui/atlas/) |
| 기상과 해안 | [한국 기상](backend/weather_kr/) · [지진](backend/seismic/) · [해안](backend/coastal/) |
| 로그인 | [인증 등록](backend/auth.py) · [첫 계정](backend/access_control/setup.py) · [접근 제어](backend/access_control/guard.py) |
| 키 관리 | [보관함](backend/vault_store/) · [관리 명령](tools/vault_commands/) · [개인정보 검사](tools/privacy_check.py) |
| 공개자료 | [요청](backend/public_sources/routes.py) · [조회 정의](backend/public_sources/registry.py) · [화면](backend/ui/terminal/sources/) · [갱신](backend/public_sources/refresh.py) |

</details>

### 화면을 수정할 때

[화면 조립 목록](backend/ui/manifest.json)의 각 항목에서 첫 파일은 뼈대입니다. 나머지 파일은 뼈대의 `/* @include … */` 자리에 차례로 들어갑니다. 조각을 추가하거나 옮기면 두 곳의 순서를 맞추세요. 같은 스크립트 범위에서 실행되므로 선언 순서와 이름 충돌도 확인합니다.

저장소 루트에서 아래를 실행하면 조립된 12개 파일이 새 폴더에 기록됩니다. [내보내기](backend/ui/export.py)는 기존 폴더를 덮어쓰지 않습니다. 이 파일만으로 서버 API가 실행되지는 않습니다.

```sh
cd backend
python -B -m ui.export ../../aisila-osint-preview
cd ..
```

<a name="오프라인-테스트"></a>

## 오프라인 시험

Python 3.11 가상 환경에 [의존성](backend/requirements.txt)을 설치합니다. 최초 설치에는 패키지 다운로드가 필요합니다. 브라우저 계산 시험도 실행하려면 Node.js를 준비하세요. 설치되지 않으면 해당 시험을 건너뜁니다.

```sh
python -m pip install -r backend/requirements.txt "numpy<2" httpx==0.27.2
python -B tests/run.py
```

[시험 실행기](tests/run.py)는 임시 설정과 임시 키를 만들고 외부 연결을 차단합니다. 서버 계정과 운영 API 키가 필요하지 않습니다. API 경로, 인증, 계산, 화면 조립, 함수 안쪽의 import를 포함한 순환 참조를 점검합니다. 실제 제공처의 가용성과 계약은 별도로 확인해야 합니다.
[공개자료 통합 시험](tests/test_public_session.py)은 인증되지 않은 요청, 조회와 보관, 갱신 시작·중지, 삭제를 임시 데이터로 확인합니다.

## 문서와 그림 고치기

- 한국어 [README.md](README.md)와 영어 [README.en.md](README.en.md)를 함께 수정합니다. 제목을 바꾸면 목차와 본문 링크를 확인합니다.
- [한국어 그림](docs/images/ko/)과 [영어 그림](docs/images/en/)은 가상 자료를 쓴 정적 SVG입니다. 실제 구독 주소, 사용자 입력, 키 또는 개인 자료를 넣지 마세요. 외부 요청이나 스크립트가 없는지 확인하고 두 언어에서 글자가 겹치지 않는지 봅니다.
- 화면 이름은 [탭 목록](backend/ui/terminal/layout/navigation.js), 설치 경로는 [Compose 견본](docker-compose.example.yaml), 등록한 키 이름은 [보관함 목록](backend/vault_store/names.py)과 맞춥니다.

## 변경 기록과 기여 안내

[변경 기록](CHANGELOG.ko.md)과 [영문 기록](CHANGELOG.md)은 최신 버전부터 읽습니다. 제보할 때는 코드 버전, 화면 주소의 `#` 부분, 재현 순서, 예상 결과와 실제 결과를 적어 주세요. 개인 자료나 원본 로그 대신 가상 입력으로 문제를 재현해 주세요.

GitHub의 **Issues**에서 같은 보고를 확인하고, 변경을 제안할 때는 대상 브랜치와 시험 결과를 적습니다. 문서와 코드를 함께 검토할 수 있도록 관련된 변경만 포함하세요.

## 기여자 (Contributors)

저장소 소유자가 기획·운영과 최종 검증을 맡습니다. 공동 작업은 각 커밋의 `Co-Authored-By` 항목에서 확인할 수 있습니다. 이 문서의 작성과 검증에는 OpenAI Codex가 참여했습니다.

## 라이선스

AISiLa Terminal의 자체 작성 코드는 [Apache License 2.0](LICENSE)을 따릅니다. 외부 코드와 지도, 시세, 기사, 사진, 위젯과 API 자료에는 제공처별 조건이 적용됩니다. 서비스 키를 등록해도 원문과 실시간 자료의 재배포 권한이 자동으로 부여되지는 않습니다. [외부 저작물 고지](THIRD_PARTY_NOTICES.md)를 확인하세요.
