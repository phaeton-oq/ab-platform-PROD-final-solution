# Repository Map

- `src/app/main.py`: app entrypoint, startup/shutdown, middleware.
- `src/app/api/routes/*`: HTTP endpoints by domain (`approver_groups`, `experiments`, `decide`, `events`, `reports`, etc.).
- `src/app/schemas/*`: API request/response contracts.
- `src/app/services/*`: business logic and invariants.
- `src/app/repositories/*`: DB access layer.
- `src/app/models/*`: SQLAlchemy entities and enums.
- `src/app/workers/*`: background scheduler/jobs.
- `src/app/observability/*`: metrics/tracing helpers.
- `tests/*`: B1..B10 verification tests.
- `docs/*`: runbook, architecture, matrix, limitations.
