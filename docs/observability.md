# Observability

## Health/Readiness
- `GET /health`: liveness
- `GET /ready`: readiness (DB connectivity)

## Metrics
- `GET /metrics` (Prometheus):
  - `ab_platform_http_requests_total`
  - `ab_platform_http_errors_total`
  - `ab_platform_http_request_duration_seconds`
  - `ab_platform_decide_requests_total`
  - `ab_platform_events_accepted_total`

## Structured logs
Fields:
- `ts`, `level`, `logger`, `message`
- `request_id`, `method`, `path`, `status_code`, `duration_ms` (for HTTP logs)

## Growth/load behavior
- Batch ingest endpoint for events (`/api/v1/events/batch`).
- Batch size guardrail (`events_batch_max_size`) with explicit `422` for oversized payloads.
- Dedup by unique `event_id`.
- Pending attribution reconciliation with 7-day TTL.
- List pagination (`limit/offset`) for core list endpoints: flags/users/experiments.
- Hot-path indexes via ORM + schema conventions for decisions/events.
- Validation evidence:
  - `tests/test_criteria_closure.py::test_b96_large_batch_ingest_with_dedup` checks one large batch with `300 accepted + 50 duplicates`.
  - `tests/test_policy_and_hardening.py::test_events_batch_limit_guardrail` checks oversized batch rejection.
  - `tests/test_policy_and_hardening.py::test_list_pagination_for_core_lists` checks pagination behavior.
  - The same run is included in `docs/testing_report.md`.
