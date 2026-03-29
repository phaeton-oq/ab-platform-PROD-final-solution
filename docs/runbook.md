# Runbook (core B1..B10 + optional C7/C9/C10)

## 1. Prerequisites
- Docker Desktop with Compose plugin.
- Python 3.11+ (for local dev/testing).

## 2. Create `.env` (required)

`docker-compose.yml` uses `env_file: .env`, so this file must exist before `docker compose up`.

PowerShell:
```powershell
Copy-Item .env.example .env
```

Git Bash:
```bash
cp .env.example .env
```

## 3. Environment Variables

| Name | Default | Where Used |
|---|---|---|
| `APP_ENV` | `dev` | App runtime mode (`src/app/core/config.py`) |
| `DATABASE_URL` | `postgresql+psycopg://ab_user:ab_pass@localhost:5432/ab_platform` | DB connection (`src/app/db/session.py`) |
| `AUTO_CREATE_SCHEMA` | `true` | Auto create schema on startup (`src/app/db/session.py`) |
| `ENABLE_SCHEDULER` | `true` | Background scheduler toggle (`src/app/main.py`) |
| `GUARDRAIL_INTERVAL_SECONDS` | `30` | Guardrail cycle interval (`src/app/workers/scheduler.py`) |
| `PENDING_ATTRIBUTION_INTERVAL_SECONDS` | `30` | Pending attribution cycle interval (`src/app/workers/scheduler.py`) |
| `USER_COOLDOWN_DAYS` | `7` | User protection window (`src/app/services/user_protection_service.py`) |
| `MAX_ACTIVE_EXPERIMENTS_PER_SUBJECT` | `1` | User protection threshold (`src/app/services/user_protection_service.py`) |
| `EVENTS_BATCH_MAX_SIZE` | `500` | Max events in one batch (`src/app/services/event_ingest_service.py`) |

## 4. Start / Stop (Docker)

Start:
```bash
docker compose up --build -d
```
Docker build context is reduced via `.dockerignore` (venv/cache/log artifacts are excluded).

Stop:
```bash
docker compose down
```

Logs:
```bash
docker compose logs -f api
docker compose logs -f db
```

## 5. Post-start checks (expected output)

Health:
```bash
curl http://localhost:8000/health
```
Expected:
```json
{"status":"ok"}
```

Readiness:
```bash
curl http://localhost:8000/ready
```
Expected:
- when DB is ready: `{"status":"ready"}`
- when DB is not ready: HTTP `503` with `{"status":"not_ready"}`

Metrics:
```bash
curl http://localhost:8000/metrics
```
Expected: payload contains `ab_platform_` metrics (for example `ab_platform_http_requests_total`).

Swagger:
- `http://localhost:8000/docs`

## 6. Quality commands
```bash
make test
make lint
make format
make cov
```

## 7. Troubleshooting
- `docker compose up` fails with missing env file:
  - Ensure `.env` exists in repo root.
  - Recreate it from `.env.example` (`Copy-Item .env.example .env`).
- Report is empty:
  - Check that experiment is `running`.
  - Ensure events are sent with valid `decision_id`.
  - Verify report window (`from/to`) includes event timestamps.
- Guardrail does not trigger:
  - Ensure rule is active and threshold is realistically low for test data.
  - Run manual jobs endpoint `POST /api/v1/admin/jobs/run` (recommended for demo reproducibility).
  - If needed, wait at least one scheduler cycle (`GUARDRAIL_INTERVAL_SECONDS`).
  - Check trigger audit endpoint `GET /api/v1/guardrails/triggers`.

## 8. Manual scheduler shortcut for demo (recommended)
If you do not want to wait for the scheduler cycle during demo, run:

```bash
curl -X POST http://localhost:8000/api/v1/admin/jobs/run \
  -H "X-User-Id: admin" \
  -H "X-Role: admin"
```

Expected response shape:

```json
{
  "pending": {"reconciled": 0, "expired": 0},
  "guardrails_fired": 0,
  "autopilot_decisions": 0
}
```
