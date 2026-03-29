# C4 Context (L1)

```mermaid
flowchart LR
  Product[Product App] -->|Decide/Event APIs| AB[AB Platform API]
  Analyst[Analyst / Experimenter] -->|Admin APIs| AB
  Approver[Approver/Admin] -->|Review APIs| AB
  Viewer[Viewer] -->|Reports APIs| AB
  AB -->|SQL| PG[(PostgreSQL)]
  Prom[Prometheus] -->|Scrape /metrics| AB
```
