# AISiLa Terminal

**AISiLa Terminal** is a personal, self-hosted dashboard for comparing market prices, news, filings, economic indicators and geographic observations. It also includes a monthly cash-flow simulator. One FastAPI server serves the web interface and the API.

[한국어](README.md) | **English**　·　**Public edition**　·　`main`　·　[Release notes](CHANGELOG.md)　·　[Apache 2.0](LICENSE)

New installation? [Create your account](#quick-start), then [plot three rows in Lab](#paste-three-rows-into-lab). This exercise works without a provider key.

<p align="center">
  <img src="docs/images/en/market.svg" width="100%" alt="Market layout with alerts and news on the left, a sector heatmap and calendar in the middle, and trades and prices on the right.">
</p>

This illustration uses fictional prices and headlines. Check the timestamps in **01–02**, the sector and calendar in **03–04**, then the trade and quote times in **05–06**. The application uses Korean controls. The tables below pair them with their English descriptions.

> **Before you start**　This server has one administrator account. The example mapping `8000:8000` can expose the login page to other devices. Restrict access before creating the account. Keep setup codes, `backend/data`, the working Compose file, `.env` and the master key out of Git and public reports. For an existing installation, start with [Updates and recovery](#updates-and-recovery).

## Contents

1. [What you can do](#what-you-can-do)
2. [Environment and editions](#environment-and-editions)
3. [Quick start](#quick-start)
4. [Documentation map](#documentation-map)
5. [Screens at a glance](#screens-at-a-glance)
6. [First tasks](#first-tasks)
7. [Sources and keys](#sources-and-keys)
8. [Files and backups](#files-and-backups)
9. [Updates and recovery](#updates-and-recovery)
10. [Troubleshooting](#troubleshooting)
11. [Repository layout](#repository-layout)
12. [Offline tests](#offline-tests)
13. [Updating guides and figures](#updating-guides-and-figures)
14. [Changes and contributions](#changes-and-contributions)
15. [Contributors](#contributors)
16. [License](#license)

## What you can do

- **Follow a story to a company.** Market pairs securities news with a price tape. Broaden your search in News, expand related headlines, and check filings and intraday volume in Research. Multiple outlets can carry the same original report.
- **Read both maps.** Heatmap uses tile size and colour for securities. Atlas places observations and events at geographic locations. Check the legend and source on the screen you are using.
- **Align reporting periods.** Select a region in Macro, then use dated values, formulas, interval comparisons and correlation matrices in Lab. A monthly observation and its publication date can belong to different months.
- **Check expiry dates and payment schedules.** Inspect an option chain by expiry. In Cash flow, change a deposit, bond, dividend or expense assumption and compare monthly projections.

## Environment and editions

| Component | How this version works |
|---|---|
| Server | The [Dockerfile](backend/Dockerfile) runs Python 3.11, FastAPI and Uvicorn. The example runs one `backend` container. |
| Storage | The [Compose template](docker-compose.example.yaml) mounts `./backend` at `/app`. Source files and persistent data live on the host. |
| Browser | Enable JavaScript and browser storage. Lab and Atlas load additional assets the first time you open them. |
| Network | The server contacts providers. Some maps, chart widgets and links make requests directly from the browser. Try the [sample rows](#paste-three-rows-into-lab) or [offline tests](#offline-tests) without an external data subscription. |
| Processes | Each process starts its own background workers. Keep the default single worker to avoid duplicate collection. |
| Public edition | Use your own accounts and data entitlements. See [source differences](#changes-in-the-public-edition) for substitutions and omissions. The separate navigation server and Android app are unnecessary. |
| `main` | Includes Social & OSINT in News. The separate Public sources workspace is documented on `feature/osint-workspace`. |

<a name="set-up"></a>

## Quick start

### 1. Prepare a working directory

Install Git, Docker Engine with Compose and Python 3.11 on the host. Run key management commands **on the host from the repository root**. These steps assume a new installation. Never copy a fresh checkout over a running installation.

Copy the HTTPS clone URL from **Code → HTTPS** in this repository. Run the first line on its own, paste the URL and press Enter before running the remaining lines.

Linux or macOS

```sh
read -r REPO_URL
git clone --branch main --single-branch "$REPO_URL" aisila-terminal
cd aisila-terminal
```

Windows PowerShell

```powershell
$RepoUrl = Read-Host 'HTTPS clone URL'
git clone --branch main --single-branch $RepoUrl aisila-terminal
Set-Location aisila-terminal
```

### 2. Prepare configuration files and a new master key

Copy the [environment template](.env.example) and [Compose template](docker-compose.example.yaml). Optionally copy the [general settings template](backend/data/settings.example.json) to `settings.json` in the same directory to override defaults. Preserve existing files.

<details open>
<summary>Linux or macOS host</summary>

```sh
python3.11 -m venv ../aisila-venv
. ../aisila-venv/bin/activate
python -m pip install cryptography==46.0.5
test -e .env || cp .env.example .env
test -e docker-compose.yaml || cp docker-compose.example.yaml docker-compose.yaml
export AISILA_MASTER_KEY_FILE="$(cd .. && pwd)/aisila-secrets/master.key"
python -I tools/vault_cli.py init
```

</details>

<details>
<summary>Windows PowerShell host</summary>

```powershell
py -3.11 -m venv ../aisila-venv
..\aisila-venv\Scripts\python.exe -m pip install cryptography==46.0.5
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
if (-not (Test-Path docker-compose.yaml)) { Copy-Item docker-compose.example.yaml docker-compose.yaml }
$env:AISILA_MASTER_KEY_FILE = Join-Path (Resolve-Path ..).Path 'aisila-secrets/master.key'
..\aisila-venv\Scripts\python.exe -I tools/vault_cli.py init
```

Use `..\aisila-venv\Scripts\python.exe` for subsequent `python` commands as well.

</details>

Run `init` **once for a new installation**. If the key already exists, stop and identify its owner. A new key cannot open an existing vault. In a new shell, repeat only the path assignment. Sourcing the container's `.env` in the host shell could point the CLI at the container path.

### 3. Configure Docker

Replace the corresponding keys under `services.backend` in your copy of `docker-compose.yaml`. This fragment omits other settings. Keep the existing `build`, `env_file` and `environment` entries.

```yaml
    container_name: aisila-terminal
    ports:
      - "127.0.0.1:8000:8000"
    volumes:
      - ./backend:/app
      - "../aisila-secrets/master.key:/run/secrets/aisila_master.key:ro"
```

- The left side of the key mount must resolve to an existing file on the Docker host. The right side is the read-only container path. If you created the key elsewhere, transfer it securely and adjust the host path.
- Leave `AISILA_MASTER_KEY_FILE` set to `/run/secrets/aisila_master.key` inside the container. The server needs write access to `backend/data` for settings and the encrypted vault.
- This example binds the port to the Docker host's loopback address. For a NAS, `127.0.0.1` on your PC points back to your PC. Plan a restricted private interface or an access-controlled HTTPS reverse proxy. Review [Docker port publishing](https://docs.docker.com/engine/network/port-publishing/) before enabling remote access.

### 4. Start the service and sign in

```sh
docker compose config --quiet
docker compose up -d --build
docker compose ps
```

1. Check that [Compose validation](https://docs.docker.com/reference/cli/docker/compose/config/) succeeds and `backend` is running. Recent Compose versions may warn about the obsolete `version` field. Check for additional errors.
2. For this example, open `http://127.0.0.1:8000/` on the Docker host. A browser without a session is redirected to `/login`.
3. For the first account, read `backend/data/auth_setup_code.txt` privately on the host. Enter the code, choose a 3–32 character ID using ASCII letters, digits or `_ . @ -`, and enter an 8–128 character password twice. Select **계정 만들기**. The server removes the setup file after registration.
4. Open **설정 → 계정 관리** (Settings → Account) or `/account` and check recovery email settings. Sessions can persist. Sign out on a shared device.
5. Check the Market layout and Analysis → Lab. If individual panels have no data, review the [source requirements](#sources-and-keys).

## Documentation map

| Task | Start here |
|---|---|
| Install or move the service | [Quick start](#quick-start) · [Files and backups](#files-and-backups) |
| Configure credentials | [Key names](backend/vault_store/names.py) · [Vault CLI](tools/vault_cli.py) · [Migration](#migrating-older-keys) |
| Change one screen | [Code map](#find-the-code) · [UI assembly manifest](backend/ui/manifest.json) |
| Check coverage and attribution | [Public edition differences](#changes-in-the-public-edition) · [Third-party notices](THIRD_PARTY_NOTICES.md) |
| Reproduce a change | [Release notes](CHANGELOG.md) · [한국어](CHANGELOG.ko.md) · [Test runner](tests/run.py) · [Version](backend/version.py) |

## Screens at a glance

After signing in, append a fragment to the base URL. For example, `http://127.0.0.1:8000/#research` opens Research. Analysis remembers the last subtab in this browser.

| Control | Address | What to check |
|---|---|---|
| 시장 · Market | `/#market` | Read headlines, sector moves, events and quotes together. Compare publication and trade times. |
| 뉴스 · News | `/#news` | Filter by time, topic and language. Choose **소셜·OSINT** for account posts. |
| 지도 · Heatmap | `/#map` | Choose a market and period. Read weight separately from colour. Check the local dates of upcoming earnings. |
| 관제 · Atlas | `/#atlas` | Enable the layers you need. Inspect their source and time. An empty overlay can also mean missing or delayed data. |
| 분석 → 리서치 · Research | `/#research` | Search by name or symbol. Inspect prices, volume, stories and filings for the same company. |
| 분석 → 매크로 · Macro | `/#macro` | Choose a region, then check units, reference dates and rate maturities. |
| 분석 → 랩 · Lab | `/#lab` | Load or paste a series, align dates, and use formulas, interval comparisons or alternate views. |
| 분석 → 전쟁 · War | `/#war` | Placeholder only. This page runs no separate analysis or collection. |
| 파생 · Options | `/#deriv` | Select a symbol and expiry. Read strikes, calls and puts alongside the source and timestamp. Some series use the previous close. |
| 차트 · Charts | `/#charts` | Choose the instruments and chart engine. Check delay labels and symbols in external widgets. |
| 무기한 선물 · Perpetuals | `/#perp` | Select an instrument and venue for depth, trades and liquidations. Leaving the page stops its live connection. |
| 현금흐름 · Cash flow | `/#cashflow` or `/cashflow` | Enter deposits, bonds, shares, income and expenses. The second URL opens just the calculator. |
| 계정 · Account | `/login` and `/account` | Register, sign in, change a password or configure recovery mail. |

<details>
<summary>Default shortcuts, windows and themes</summary>

| Keys | Action |
|---|---|
| `←` and `→` | Move between top-level tabs. Use the second row to switch Analysis subtabs. |
| `/` | Focus search in News, Research, Options, Perpetuals or Charts. Other pages switch to News search. |
| `,` | Open Settings. Under 단축키, press a replacement key, Backspace to clear, or Esc to cancel. |
| `P` or Ctrl/⌘ + click a tab | Open the current or selected tab in another window. The browser may require permission for pop-ups. |
| `F` and `T` | Toggle full screen and switch the AMBER/ICE theme, respectively. |
| `O` and `W` | Switch original/translated news and open watch settings, respectively. |

Typing in an input field takes priority over shortcuts. **종목명** toggles the displayed names of some US securities. Menus stay in Korean.

</details>

## First tasks

### Follow a story to its filing

1. In **설정 → 뉴스** (Settings → News), turn on **자료 기준 시각 표시**. Compare the panel's retrieval time with the article's publication time.
2. In News, look up a topic and expand grouped headlines. Check the original text when a translation is unclear. Look for a primary release or filing behind a social post.
3. In **분석 → 리서치**, search by ticker and confirm the company. Compare cumulative volume with the historical average at the same time of day. Use **새 창** to keep the article beside the chart.
4. In **설정 → 낱말 감시**, separate watch terms with commas or newlines and enable monitoring. The browser checks for matching stories once a minute while the terminal remains open. Closing the window ends these on-screen alerts.

### Paste three rows into Lab

Open **분석 → 랩 → 자료 추가 → 자료 붙여 넣기**. Paste the following rows, give the series a name and select **자료로 추가**. No external provider key is required for this exercise.

```text
2026-01-31,100
2026-02-28,104
2026-03-31,102
```

Select **전체** (all dates) and check the three values in order, 100, 104 and 102. For repeated dates within one paste, the [parser](backend/ui/lab/paste.js) keeps the last row. Give another pasted series a different name. Avoid sensitive tables on shared devices.

### Compare two cash-flow scenarios

At `/cashflow`, enter a fictional deposit and one recurring expense and press **시뮬레이션 실행**. Change just the expense and compare the monthly rows and totals. Check the amount units and payment months. The browser posts the assumptions to `/api/simulate`. The server can request FX rates and security prices. Tax and insurance figures are model estimates.

## Sources and keys

The administrator account and provider accounts are separate. Register credentials only for the services you use. The following are examples from the [case-sensitive list](backend/vault_store/names.py).

| Use | Example vault entries | Check |
|---|---|---|
| Filings and macro data | `DART_API_KEY`, `ecos_key` | Company, region, reporting period and coverage |
| Markets and options | `POLYGON_API_KEY`, `finnhub_key`, `marketdata_token`, `alpaca_key_id` and `alpaca_secret` | Instrument coverage and delay depend on the subscription. Settings also has an options credentials section. |
| Broker connection | `toss_client_id`, `toss_client_secret` | Keep the issued pair together. |
| Atlas, weather and traffic | `aisstream_key`, `kma_key`, `its_kr_key`, `data_go_kr_key` | Registration and quotas vary by layer. |
| Translation | `gemini_api_key`, `claude_api_key` | Review which text will leave the server and the applicable charges. |
| Account recovery | Mail settings at `/account` | Configure sender, credentials and destination, then test delivery. |

For example, if you have a Korea Meteorological Administration key, run the following from the same host environment. Enter the value at the hidden prompt. `status` and `list` report vault state and names. `verify` checks decryption and integrity.

```sh
python -I tools/vault_cli.py status
python -I tools/vault_cli.py set kma_key
python -I tools/vault_cli.py list
python -I tools/vault_cli.py verify
```

Keep values out of command arguments, examples, screenshots and issues. Test the actual service after changing its key. A successful vault check cannot establish provider entitlement.

<a name="migrate-existing-keys"></a>

### Migrating older keys

Use this section only for installations with older plaintext values. Confirm the original master key, stop concurrent writers and back up the source files separately.

1. Run `python -I tools/vault_cli.py migrate --no-init` to import recognized entries from `settings.json`, `.env` and `auth.json`. The originals remain intact at this step.
2. Run `python -I tools/vault_cli.py verify` and confirm sign-in and the provider features you actually use.
3. To remove plaintext entries, stop writers again and run `python -I tools/vault_cli.py scrub`. It stops on a mismatch, ambiguous duplicate or concurrent change. Files are replaced individually. Check all three after an interruption. Older backups may still hold plaintext values.

### Changes in the public edition

The public build uses structured APIs, RSS and Atom, provider data files, and links or widgets the reader opens. HTML extraction and requests intended for a site's own UI are disabled on the paths below. The public Atlas catalogue has **98 of the 104 layers** in the operator edition. A path used by several panels appears once in this list.

<details>
<summary>20 disabled paths and their alternatives</summary>

| # | Disabled path | What the public edition shows |
|---|---|---|
| 1 | Wikipedia S&P 500 constituents | SPY holdings supply weights and sectors. Detailed sub-industries are omitted. |
| 2 | Federal Reserve web calendar | [Bundled provisional meeting dates](backend/macro/meetings.py) through January 2028. Review the list if the schedule changes. |
| 3 | Google Finance batch web quotes | The tape, relay and regional views use remaining sources such as Yahoo, Toss or Finnhub. |
| 4 | TipRanks web ratings | Nasdaq, Yahoo and the official TipRanks MCP with your own credentials. |
| 5 | QuoteMedia 8-K extraction | Filing links remain. The Nasdaq path skips extra item numbers. |
| 6 | Farside tables | The spot Bitcoin ETF flow panel is omitted. |
| 7 | CNN graph | Equity fear and greed is disabled. The crypto indicator remains. |
| 8 | Eastmoney web indicators | Chinese macro series, rates and sovereign curves and some Japanese series are omitted. |
| 9 | Samsung Asset Management web holdings | KOSPI 200 and KOSDAQ 150 maps use a market-cap approximation. |
| 10 | Google web FX in cash flow | Naver and Yahoo sources remain. |
| 11 | Yahoo US stock web pages in cash flow | Yahoo charts and other sources including Polygon remain. |
| 12 | Naver domestic stock web pages in cash flow | Naver quote API and Yahoo charts remain. |
| 13 | Domestic news body and photo archiving | RSS titles and links remain. No news archive volume is needed. |
| 14 | Telegram web previews | 75 channels are excluded, leaving 488 of 563 social listings in the source snapshot. |
| 15 | TeleGeography cables | This overlay is omitted. |
| 16 | TeleGeography landing sites | This overlay is omitted. |
| 17 | GPSJAM interference | This overlay is omitted. |
| 18 | DeepStateMap front line | This overlay is omitted. |
| 19 | VesselFinder supplementary positions | AISStream, Digitraffic and separate ship maps remain. |
| 20 | Japanese strong-motion monitor | Image relay, extraction, automatic zoom, alerts and two monitor layers are disabled. Japan Meteorological Agency earthquake and tsunami reports remain. |

</details>

One 964 news feed with a fixed access value is also excluded. See the [third-party notices](THIRD_PARTY_NOTICES.md) for the monitor code, the Korea Meteorological Administration catalogue and the processing of Japanese tsunami forecast zones.

## Files and backups

<p align="center">
  <img src="docs/images/en/storage.svg" width="100%" alt="Browser preferences and Lab work, account and vault files on the server, and the separately mounted master key">
</p>

| Location | Contents | Backup and removal |
|---|---|---|
| Browser storage | Theme, shortcuts, watch terms, Lab workspace and saved entries | Specific to a device, browser and site origin. A server restore will not recover them. |
| `backend/data/auth.json` and `settings.json` | Account and general settings | Back these up with the vault. Never attach setup codes or session values to a report. |
| `backend/data/secrets.enc.json` | Authentication and provider values encrypted with AES-256-GCM | If you suspect a mismatch or corruption, preserve the original and verify a copy. |
| `../aisila-secrets/master.key` | The master key in this guide | Restrict access and keep a separate backup. Losing it makes the existing ciphertext unreadable. |
| `.env` and `docker-compose.yaml` | Mounts, ports and runtime configuration | These local files sit outside version control. Adjust paths when moving hosts. |

See [path selection](backend/vault_store/paths.py). Include any overrides such as `TERMINAL_DATA_DIR` or `AISILA_VAULT_FILE` in your backup plan. The host CLI and container must refer to the **same underlying files**.

## Updates and recovery

After backing up, check for local changes and confirm the active branch is `main`. In a clean checkout, `git pull --ff-only origin main` fetches changes from that branch. If the histories have diverged, review local work before continuing.

1. **Record the starting point.** Check `git status --short`, `git branch --show-current`, `git rev-parse HEAD` and `docker compose ps`. Record active mounts and any local changes.
2. **Prepare a restore point.** Schedule a pause in writes. Stop the server with `docker compose stop backend` and back up the host files listed above. Verify that the separate master key backup is available.
3. **Apply only the relevant changes.** Use the table below. Give any parallel installation its own directory and data.
4. **Check the result.** Inspect `docker compose ps` and visit `/login`. Check Market, Lab and Cash flow. If registration unexpectedly replaces sign-in, check the mount before creating an account.
5. **If recovery is needed**, stop the service. Restore the previous code and the matching data, settings and master key. Check permissions, run `verify` and rebuild as needed. Avoid running older code against a newer data directory without a compatibility check.

| Change | Action |
|---|---|
| README or illustrations | Reopen the document. Leave the container running. |
| Existing UI fragments under `backend/ui` | Reload the browser. Use a hard refresh if it still shows cached files. |
| Mounted Python source | For a running service use `docker compose restart backend`. After a planned stop use `docker compose up -d backend`. |
| Compose, environment or key mount | Inspect paths and run `docker compose up -d --force-recreate backend` to [apply configuration changes](https://docs.docker.com/reference/cli/docker/compose/restart/). |
| Dockerfile or dependencies | Rebuild with `docker compose up -d --build backend`. |

## Troubleshooting

| Symptom | First check |
|---|---|
| Cannot reach the page | Inspect the published port with `docker compose ps`. A loopback binding accepts connections on the host itself. |
| Repeated login or API 401 | Sign in again on the same browser and origin. Check account changes, cookies and HTTPS forwarding at the proxy. Diagnose storage or WebDAV authentication independently. |
| No setup code | This is expected once an account exists. On a new installation, check write access to `backend/data` and the master key mount. |
| Login 503 or vault failure | Confirm the host path is a file and the key matches the encrypted vault. Keep the original key. Never repeat `init` to fix this condition. |
| Only one panel is empty | Check `docker compose logs --tail 80 backend` for registration failures, provider errors and exhausted quotas. Redact logs before sharing. |
| Two values disagree | Compare venue, currency, regular versus extended hours, delayed data labels, observation date and release date. Missing does not mean zero. |
| Old layout or missing fragment | Check the mounted branch, [manifest](backend/ui/manifest.json), `@include` order and browser cache. |

## Repository layout

```text
backend/
  main.py            ASGI entry point
  terminal_app/      App creation and feature registration
  access_control/    Login and account management
  vault_store/       Encrypted credentials
  ui/                HTML, CSS, JavaScript and assembly manifest
  atlas_assets/      Static Atlas data
  data/              Runtime data and settings template
tools/               Key management and privacy checks
tests/               Server and browser behaviour tests
docs/images/         Illustrations for both languages
```

### Find the code

Follow [main.py](backend/main.py) to the [application factory](backend/terminal_app/factory.py) and [router setup](backend/app_routes.py). Several features register independently. Startup fails if the authentication module cannot load. The [worker lifecycle](backend/worker_lifecycle.py) ties background jobs to server startup and shutdown.

<details>
<summary>Markets, research, series and cash flow</summary>

| Task | Server | Browser |
|---|---|---|
| Prices and live updates | [Quotes](backend/markets/) · [Streams](backend/streaming/) · [Relay](backend/relay/) · [Broker](backend/broker/) | [Tables](backend/ui/terminal/quotes/) · [Heatmap](backend/ui/terminal/heatmap/) |
| Companies and expiries | [Research](backend/research/) · [Options](backend/options/) | [Symbols](backend/ui/terminal/research/) · [Option chain](backend/ui/terminal/options/) |
| Regional indicators | [Regions](backend/regional/) · [Macro](backend/macro/) | [Macro](backend/ui/terminal/macro/) · [Charts](backend/ui/terminal/charts/) |
| Time series and formulas | [Series data](backend/series_lab/) | [Lab](backend/ui/lab/) · [Formulas](backend/ui/lab_formula/) · [Charting](backend/ui/lab_chart/) |
| Monthly estimates | [Requests](backend/cashflow/routes.py) · [Simulator](backend/cashflow/simulator.py) | [Calculator](backend/ui/cashflow/) |

</details>

<details>
<summary>News, translation, maps, accounts</summary>

| Task | Starting points |
|---|---|
| Articles and social | [News](backend/news/) · [Social](backend/social/) · [News UI](backend/ui/terminal/news/) |
| Translation | [Text](backend/translation/) · [Numbers](backend/translation_numbers/) |
| Atlas | [Monitoring](backend/monitoring/) · [Traffic](backend/traffic_kr/) · [Atlas UI](backend/ui/atlas/) |
| Weather and coasts | [Weather](backend/weather_kr/) · [Seismic](backend/seismic/) · [Coasts](backend/coastal/) |
| Sign-in | [Registration](backend/auth.py) · [First account](backend/access_control/setup.py) · [Access checks](backend/access_control/guard.py) |
| Key management | [Vault](backend/vault_store/) · [Commands](tools/vault_commands/) · [Privacy checker](tools/privacy_check.py) |

</details>

### Edit a browser view

The first file of each [manifest entry](backend/ui/manifest.json) is the shell. The other files occupy its `/* @include … */` positions in sequence. Keep both lists in sync when moving fragments. Check name collisions and declaration order because the assembled scripts share scope.

From the repository root, export the 12 assembled assets into a new directory. The [exporter](backend/ui/export.py) rejects existing destinations. Opening the resulting files alone does not start any APIs.

```sh
cd backend
python -B -m ui.export ../../aisila-ui-preview
cd ..
```

<a name="test-offline"></a>

## Offline tests

Use a Python 3.11 virtual environment. Installing the [dependencies](backend/requirements.txt) requires initial package access. Install Node.js to run the JavaScript calculation tests. Without Node.js, those checks are skipped.

```sh
python -m pip install -r backend/requirements.txt "numpy<2" httpx==0.27.2
python -B tests/run.py
```

The [test runner](tests/run.py) creates temporary settings and keys and blocks external connections. It checks API routes, authentication, calculations, UI assembly and circular imports, including imports inside functions. No production credentials or running container are required. Test provider availability and account entitlements separately.

## Updating guides and figures

- Update the [Korean](README.md) and [English](README.en.md) guides together. Check the contents and internal links after renaming a heading.
- [Korean](docs/images/ko/) and [English](docs/images/en/) illustrations are static SVGs with fictional data. Keep private inputs, subscription URLs and keys out of the images. Check both languages for overlaps, external requests and scripts.
- Verify menu names against [navigation](backend/ui/terminal/layout/navigation.js), mounts against [Compose](docker-compose.example.yaml) and key names against the [vault registry](backend/vault_store/names.py).

## Changes and contributions

The [English](CHANGELOG.md) and [Korean](CHANGELOG.ko.md) histories list the most recent release first. Reports should include the version, screen fragment, steps, expected result and observed result. Use fictional input and remove sensitive log entries.

Check existing reports in the repository’s **Issues** tab before reporting a problem. Name the intended branch and include test results when proposing a change. Keep each submission focused on the relevant code and guidance.

## Contributors

The repository owner leads product decisions, operations and acceptance. See `Co-Authored-By` in individual commits for collaborators. OpenAI Codex helped write and test this guide.

## License

Original AISiLa Terminal code is licensed under [Apache License 2.0](LICENSE). Third-party code, maps, quotes, articles, photographs, widgets and API data have separate terms. A provider credential alone does not grant redistribution rights. Read the [third-party notices](THIRD_PARTY_NOTICES.md).
