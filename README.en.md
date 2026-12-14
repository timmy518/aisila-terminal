# AISiLa Terminal

[한국어](README.md) · [Release notes](CHANGELOG.md) · [변경 이력](CHANGELOG.ko.md)

AISiLa Terminal is a personal dashboard for markets, news, company research, options, statistics, cash flow and maps. FastAPI serves the dashboard and its API.

## Set up

1. Copy `.env.example` to `.env` and `docker-compose.example.yaml` to `docker-compose.yaml` on a new installation. Use the host path for your own master key. Keep existing keys and settings when upgrading.
2. On the host, activate a Python 3.11 virtual environment. From the repository root, run `python -m pip install cryptography==46.0.5` for the key management tool. Run `python -I tools/vault_cli.py init` only for a new vault. Set `AISILA_MASTER_KEY_FILE` to select a path. If neither a custom path nor a mounted key is present, the tool uses `../aisila-secrets/master.key` outside the repository. Use `python -I tools/vault_cli.py set KEY_NAME` to enter each provider key without echoing it. Keep the master key outside the repository and mount it read-only.
3. Run `docker compose up -d --build` after configuring the mounts. Complete account setup on a trusted network. Keep `backend/data` private.

Data providers may require your own account, subscription or API key. See the [Korean edition guide](README.md) for available sources and installation details.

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
