# Limitations

1. Header RBAC is demo-oriented, not production-grade authentication.
2. Metric formula engine supports core kinds only (`event_count`, `rate`, `latency_avg`).
3. Rollback is implemented as stop degradating experiment path (status + outcome), not full product rollback orchestration.
4. Scheduler is in-process and intended for MVP demo reliability.
5. Alembic initial migration uses metadata bootstrap style for speed.
6. Pagination is offset-based (`limit/offset`) for MVP simplicity; cursor-based model is not implemented.
7. Notifications are `dry_run` by default for deterministic demo; external network dispatch is intentionally not required.
8. Learnings similarity uses a deterministic heuristic score (flag/metrics/tags/outcome), not ML embeddings.
9. Autopilot gates are rule-based and do not implement statistical significance or multi-armed bandit optimization.
