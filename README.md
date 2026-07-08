# AI Marketing Analyst

Intelligent Telegram-based marketing analytics: ingests Google Ads / GA4 / Tilda
data, computes metrics deterministically, and lets a business owner receive daily
reports and ask plain-language questions (answered by Claude, grounded on verified
numbers).

> This repository is being built strictly per the frozen architecture
> (**Architecture v1.0 Final**) and the staged plan (**TD-09**). This commit is
> **Stage S1 — repository & build scaffold** (no business logic yet).

## Requirements

- Python 3.12+
- Docker + Docker Compose (for the local environment)

## Quick start

```bash
cp .env.example .env
make install         # runtime + dev deps (editable)
make check           # lint + types + import boundaries + tests
make up              # start app + postgres + redis + minio
curl localhost:8000/healthz   # -> {"status":"ok"}
curl localhost:8000/readyz    # -> {"status":"ready","checks":{}}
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
  core/          # cross-cutting: config, observability (trace_id logging), runtime
  connectors/ landing/ canonical/ analytics/ marts/ tools/ ai/
  reports/ scheduler/ telegram/ api/                              # layer packages (empty in S1)
tests/           # smoke tests (S1)
docker/          # Dockerfile, entrypoint.sh (process dispatch), compose.dev.yaml
```

One image, four processes: `docker/entrypoint.sh <api|worker|scheduler|telegram>`.

## Architecture boundaries

Layer dependencies are enforced by **import-linter** (`make imports`): higher
layers may import lower ones, never the reverse, and `ai/` may reach data **only**
through `tools/`. See `pyproject.toml → [tool.importlinter]`.

## Documentation

Design docs live in `docs/` (architecture `01–03`, technical docs `TD-00…TD-10`,
and the frozen `Architecture v1.0 Final`). Architecture changes after v1.0 go
through ADRs in `docs/adr/`.
