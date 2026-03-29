# C4 Container (L2)

```mermaid
flowchart LR
  subgraph ABPlatform[AB Platform]
    API[FastAPI App]
    SVC[Domain Services]
    JOB[In-process Scheduler]
  end

  API --> SVC
  JOB --> SVC
  SVC --> PG[(PostgreSQL)]
```

Responsibilities:
- API: HTTP contracts, validation, RBAC boundaries.
- Services: business rules (`flags/experiments/decide/events/reports/guardrails`).
- Scheduler: periodic guardrail checks and pending-attribution reconciliation.
