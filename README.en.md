# AISiLa Terminal

[한국어](README.md) · [Release notes](CHANGELOG.md) · [변경 이력](CHANGELOG.ko.md)

AISiLa Terminal is a personal dashboard for markets, news, company research, options, statistics, cash flow and maps. FastAPI serves the dashboard and its API.

## Set up

1. Copy `.env.example` to `.env` and `docker-compose.example.yaml` to `docker-compose.yaml` on a new installation. Use the host path for your own master key. Keep existing keys and settings when upgrading.
2. On the host, activate a Python 3.11 virtual environment. From the repository root, run `python -m pip install cryptography==46.0.5` for the key management tool. Run `python -I tools/vault_cli.py init` only for a new vault. Set `AISILA_MASTER_KEY_FILE` to select a path. If neither a custom path nor a mounted key is present, the tool uses `../aisila-secrets/master.key` outside the repository. Use `python -I tools/vault_cli.py set KEY_NAME` to enter each provider key without echoing it. Keep the master key outside the repository and mount it read-only.
3. Run `docker compose up -d --build` after configuring the mounts. Complete account setup on a trusted network. Keep `backend/data` private.

Data providers may require your own account, subscription or API key. See the [Korean edition guide](README.md) for available sources and installation details.

## Public sources workspace / 공개자료 (OSINT)

After signing in, open **분석 → 공개자료**. Try **결합 사례 → 관보와 경기 지표 → 자료실에서 시작**. Select a Canada Gazette part, submit a query and add an issue to the desk. Next choose a Statistics Canada series. Check its reference period, units and release date before comparing. An announcement date may differ from the reference date. **이용 안내** lists reader readiness, official provider documentation and retention rules.

**처음 사용할 때** 출처 찾기에서 기관이나 용도를 검색하거나 결합 사례에서 비교할 묶음을 고르세요. ‘제공처 이동’과 ‘주제별 대안’은 외부 링크입니다. ‘직접 조회’는 서버가 제공처에 요청합니다. 등록한 키와 사용 허가, 쿼터는 제공처별로 따로 확인하세요. ‘문서·표’의 표 검산, 파일 지문, 문서 비교, 사진 가리기, 시각·비율 비교와 법인 식별자 검증은 브라우저 안에서 처리합니다.

The reference set includes annotations derived from a public reconstruction of [the Start.me directory](https://start.me/p/L1rEYQ/osint4all) and a separate [OSINT4ALL directory](https://osint4all.com/). The two lists can overlap. See the in-app status on each card. The catalogue reflects a review snapshot, with 555 listed entries, 80 examples and 75 editorial topics. Another 1,062 entries are represented by aggregate risk categories and safer alternatives. Suspended listings have no action links. Availability, licensing and permission to copy a provider's data require separate verification.

### Setup and data handling

- [The adapter registry](backend/public_sources/registry.py) defines the permitted readers. Browsing the directory alone makes no requests to those providers. Links open in a new tab. A submitted lookup sends the specific input or preset to its provider. External terms apply. Keep private message content, account information, address lists, and confidential links out of searches and notes.
- Providers with credentials use the existing vault. Use `python -I tools/vault_cli.py set KEY_NAME` from the project root and enter the value at the hidden prompt. The interface shows key names only. Key names and the service codes for optional paid features are listed under **이용 안내 → 조회 준비 상태와 운영 설정**. A configured reader can still fail if a provider is down or declines the request.
- For contract-gated readers, leave `AISILA_SOURCE_CONTRACTS` empty by default. After checking the applicable terms and cost, set this **server process environment variable** to the required service codes separated by commas without spaces. The accepted codes are `openweather`, `aeroapi`, `fr24`, `etherscan`, `opencorporates` and `openalex`. Each use also needs explicit confirmation. None can be scheduled. Maersk comparisons operate on dates the user supplies locally.
- **보관소** is shared among signed-in users of the same server. A manual lookup of a fixed Canada Gazette, Statistics Canada or NYC Open Data preset stores the result in `public_sources.sqlite3` in the private data directory. Storage is capped at 520 issue entries per part or 360 observations per series. The last previous version and change count are retained. Arbitrary vector lookups have no automatic retention.
- **정기 갱신** is opt-in. The first run is due one selected interval after enabling it. Choose 6, 12, 24 or 168 hours for a fixed preset. Stop the plan before removing an archive. The service makes no changes to market or social feeds. Keep SQLite on storage with working file locks, with a single application worker for consistent local quotas.
- **자료실** and review states live in the current page until refresh. Favorite IDs and series explicitly sent to Lab can persist in the browser. Document inputs are cleared on switching tools or leaving that page. Downloaded reports and reviewed images must be managed separately. Check shared devices and copies before disclosure.

Implementation starts in [public_sources](backend/public_sources/) and [the workspace UI](backend/ui/terminal/sources/). The [session test](tests/test_public_session.py) exercises login, retention, timed refresh and removal using only local fixtures.

## Find the code

[main.py](backend/main.py) calls the [application factory](backend/terminal_app/factory.py). The [router setup](backend/app_routes.py) registers each feature separately. Authentication is required for startup. [WorkerGroup](backend/worker_lifecycle.py) starts and stops collectors with the application.

| Task | Start here |
|---|---|
| Sign-in and key storage | [access_control](backend/access_control/) · [vault_store](backend/vault_store/) |
| Key management and migration | [Commands](tools/vault_cli.py) · [Input formats and checks](tools/vault_commands/) |
| Quotes and regional markets | [markets](backend/markets/) · [regional](backend/regional/) · [streaming](backend/streaming/) |
| Company research and options | [research](backend/research/) · [options](backend/options/) |
| Cash flow and time series | [cashflow](backend/cashflow/) · [series_lab](backend/series_lab/) |
| News and translation | [news](backend/news/) · [social](backend/social/) · [translation](backend/translation/) |
| Maps and weather | [monitoring](backend/monitoring/) · [weather_kr](backend/weather_kr/) · [seismic](backend/seismic/) · [coastal](backend/coastal/) |
| Browser views | [UI sources](backend/ui/) · [assembly order](backend/ui/manifest.json) |

### Migrate existing keys

The `migrate` command stores selected settings, environment and sign-in values in the vault, then reads them back for verification. It leaves the original files in place. Once the service works with the migrated keys, you can run the separate `scrub` command to remove the plaintext entries.

Pause edits to the source files during cleanup. The command stops on a mismatch, an ambiguous field or a detected change to the originals. It replaces one file at a time, so check each file if the process stops partway through.

### Edit a browser view

The first path in each [manifest](backend/ui/manifest.json) entry is a template. Its `/* @include … */` markers must match the remaining paths in order. Update both places when adding or moving a fragment. Scripts within an assembled file share a scope, so check names and declaration order.

The server assembles 12 assets at their existing URLs. To inspect the output, run these commands from the repository root. Choose a destination that does not yet exist.

```sh
cd backend
python -B -m ui.export ../../aisila-ui-preview
cd ..
```

## Test offline

Use Python 3.11 in an isolated virtual environment. Install the server requirements and the compatible test client, then run the tests from the repository root.

```sh
python -m pip install -r backend/requirements.txt "numpy<2" httpx==0.27.2
python -B tests/run.py
```

The [test runner](tests/run.py) creates temporary settings and keys and blocks outbound connections. It checks API routes, authentication, numeric results, UI assembly and import cycles, including imports inside functions. You can run it without a running server or provider keys.

Install Node.js to include the JavaScript behavior tests for charts, options, cash flow and lab formulas. The runner skips these tests when Node.js is unavailable.

## License

The original code in AISiLa Terminal is licensed under the [Apache License, Version 2.0](LICENSE) (SPDX Apache-2.0). Third-party code, maps, data and external services remain subject to their own licenses and terms.
