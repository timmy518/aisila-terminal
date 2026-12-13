# AISiLa Terminal

[한국어](README.md) · [Release notes](CHANGELOG.md) · [변경 이력](CHANGELOG.ko.md)

AISiLa Terminal is a personal dashboard for markets, news, company research, options, statistics, cash flow and maps. FastAPI serves the dashboard and its API.

## Set up

1. Copy `.env.example` to `.env` and `docker-compose.example.yaml` to `docker-compose.yaml` on a new installation. Use the host path for your own master key. Keep existing keys and settings when upgrading.
2. Run `python -I tools/vault_cli.py init` only for a new vault. Use `python -I tools/vault_cli.py set KEY_NAME` to enter each provider key without echoing it. Keep the master key outside the repository and mount it read-only.
3. Run `docker compose up -d --build` after configuring the mounts. Complete account setup on a trusted network. Keep `backend/data` private.

Data providers may require your own account, subscription or API key. See the [Korean edition guide](README.md) for available sources and installation details.

## Test offline

Use Python 3.11 in an isolated virtual environment. Install the server requirements and the compatible test client, then run the tests from the repository root.

```sh
python -m pip install -r backend/requirements.txt "numpy<2" httpx==0.27.2
python -B tests/run.py
```

The test suite uses a temporary vault, prevents external connections and checks the registered API, authentication, imports and data transformations.

## License

The original code in AISiLa Terminal is licensed under the [Apache License, Version 2.0](LICENSE) (SPDX Apache-2.0). Third-party code, maps, data and external services remain subject to their own licenses and terms.
