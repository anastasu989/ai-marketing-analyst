# AI Marketing Analyst

Intelligent Telegram-based marketing analytics: ingests Google Ads / GA4 / Tilda
data, computes metrics deterministically, and lets a business owner receive daily
reports and ask plain-language questions (answered by Claude, grounded on verified
numbers).

> This repository is being built strictly per the frozen architecture
> (**Architecture v1.0 Final**) and the staged plan (**TD-09**). Current stage:
> **S3 — multi-tenancy & base entities** (tenant / app_user / data_source /
> link_token, Row Level Security, repository layer + tenant guard, Admin API).

## Requirements

- Python 3.12+
- Docker + Docker Compose (for the local environment)

## Quick start

```bash
cp .env.example .env
make install         # runtime + dev deps (editable)
make check           # lint + types + import boundaries + tests
make up              # start app + postgres + redis + minio
make migrate         # apply DB migrations (alembic upgrade head)
curl localhost:8000/healthz   # -> {"status":"ok"}
curl localhost:8000/readyz    # -> {"status":"ready","checks":{"db":true,"redis":true}}
make down
```

Run a single process locally without Docker:

```bash
make run-api         # or: run-worker / run-scheduler / run-telegram
```

## Layout

```
src/app/
  main_api.py main_worker.py main_scheduler.py main_telegram.py   # 4 process entrypoints
  core/          # cross-cutting: config, observability (trace_id), errors, tenancy,
                 #   db (engine/session/RLS wiring), cache (redis), secrets, queue
  connectors/ landing/ canonical/ analytics/ marts/ tools/ ai/
  reports/ scheduler/ telegram/ api/                              # layer packages (empty until S3)
tests/           # smoke/ + unit/ + integration/ (core)
migrations/      # Alembic (baseline: pgcrypto). Run: make migrate
docker/          # Dockerfile, entrypoint.sh (process dispatch), compose.dev.yaml
scripts/         # cross-platform runners: lint_imports.py, alembic_cli.py
```

One image, four processes: `docker/entrypoint.sh <api|worker|scheduler|telegram>`.

## Architecture boundaries

Layer dependencies are enforced by **import-linter**. Run it cross-platform
(Windows/Linux) via:

```bash
make imports                      # or, directly:
python scripts/lint_imports.py
```

> Note: `python -m importlinter` does not work (the package has no `__main__`),
> and the `lint-imports` console script requires the venv `Scripts`/`bin` dir on
> PATH. The wrapper above avoids both issues. Higher layers may import lower ones,
> never the reverse, and `ai/` may reach data **only** through `tools/`. See
> `pyproject.toml → [tool.importlinter]`.

## Documentation

Design docs live in `docs/` (architecture `01–03`, technical docs `TD-00…TD-10`,
and the frozen `Architecture v1.0 Final`). Architecture changes after v1.0 go
through ADRs in `docs/adr/`.
