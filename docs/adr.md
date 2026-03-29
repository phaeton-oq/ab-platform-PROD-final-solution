# ADR (Key Decisions)

1. Monolith (`FastAPI + Postgres + in-process scheduler`) for reproducible MVP.
2. Header-based RBAC (`X-User-Id`, `X-Role`) for deterministic demo auth.
3. Review fallback policy: no approver group => admins only, threshold=1.
4. User protection: max 1 active experiment influence + 7-day cooldown.
5. Hybrid reporting model: raw events + incremental aggregates.
6. Out-of-order attribution supported with pending queue and 7-day expiry.
7. Guardrails enforced by periodic scheduler; trigger actions audited.
8. Review policy is configurable via approver groups API; fallback policy remains admins-only threshold=1.
9. Growth hardening: event batch max size + limit/offset pagination for core list endpoints.
