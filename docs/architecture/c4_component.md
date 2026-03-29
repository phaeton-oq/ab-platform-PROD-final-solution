# C4 Component (L3) - Critical Path

```mermaid
flowchart LR
  D[Decide Route] --> DS[DecideService]
  DS --> TS[TargetingService]
  DS --> BS[BucketingService]
  DS --> UPS[UserProtectionService]
  DS --> DR[DecisionsRepo]

  E[Events Batch Route] --> EIS[EventIngestService]
  EIS --> ER[EventsRepo]
  EIS --> AR[AttributionService]
  EIS --> ME[MetricsEngine]

  R[Reports Route] --> RS[ReportsService]
  RS --> ER
  RS --> MR[MetricCatalogRepo]

  G[Scheduler] --> GS[GuardrailsService]
  GS --> ER
  GS --> GR[GuardrailsRepo]
```

Critical flow:
1. `decide` persists deterministic decision with `decision_id`.
2. `events/batch` validates/dedups/attributes by `decision_id`.
3. `reports` reads attributed data by period and variant.
4. scheduler evaluates guardrails and applies pause/rollback.
