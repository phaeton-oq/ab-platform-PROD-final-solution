from __future__ import annotations

from collections import defaultdict

from app.core.errors import NotFoundError
from app.repositories.events_repo import EventsRepo
from app.repositories.experiments_repo import ExperimentsRepo
from app.repositories.metric_catalog_repo import MetricCatalogRepo


class ReportsService:
    @staticmethod
    def _compute_formula(
        formula: dict,
        counts: dict[str, float],
        latency_sums: dict[str, float],
        latency_counts: dict[str, float],
        variant_key: str,
    ) -> float:
        kind = str(formula.get("kind", "event_count"))

        if kind == "event_count":
            event_key = formula.get("event_key", "")
            return float(counts.get(f"{variant_key}:{event_key}", 0.0))

        if kind == "rate":
            num_event = formula.get("numerator_event", "")
            den_event = formula.get("denominator_event", "")
            numerator = float(counts.get(f"{variant_key}:{num_event}", 0.0))
            denominator = float(counts.get(f"{variant_key}:{den_event}", 0.0))
            if denominator <= 0:
                return 0.0
            return numerator / denominator

        if kind == "latency_avg":
            total = float(latency_sums.get(variant_key, 0.0))
            count = float(latency_counts.get(variant_key, 0.0))
            return total / count if count > 0 else 0.0

        return 0.0

    @staticmethod
    def build_experiment_report(
        db, *, experiment_id: str, from_dt, to_dt, granularity: str
    ) -> dict:
        experiment = ExperimentsRepo.get(db, experiment_id)
        if experiment is None:
            raise NotFoundError("experiment not found")

        events = EventsRepo.list_for_experiment_window(
            db,
            experiment_id=experiment_id,
            from_dt=from_dt,
            to_dt=to_dt,
        )

        counts: dict[str, float] = defaultdict(float)
        latency_sums: dict[str, float] = defaultdict(float)
        latency_counts: dict[str, float] = defaultdict(float)

        for event in events:
            if not event.variant_key:
                continue
            counts[f"{event.variant_key}:{event.event_key}"] += 1.0
            latency = event.props_json.get("latency_ms")
            if isinstance(latency, (int, float)):
                latency_sums[event.variant_key] += float(latency)
                latency_counts[event.variant_key] += 1.0

        variants = [item["key"] for item in experiment.variants_json]

        metric_keys = experiment.metric_keys_json or ["event_count:exposure"]
        metrics = {key: MetricCatalogRepo.get_by_key(db, key) for key in metric_keys}

        result_variants = []
        for variant_key in variants:
            values = {}
            for metric_key in metric_keys:
                metric = metrics.get(metric_key)
                if metric is None:
                    formula = {"kind": "event_count", "event_key": metric_key}
                else:
                    formula = metric.formula_json
                values[metric_key] = ReportsService._compute_formula(
                    formula,
                    counts,
                    latency_sums,
                    latency_counts,
                    variant_key,
                )
            result_variants.append({"variant_key": variant_key, "metrics": values})

        return {
            "experiment_id": experiment.id,
            "from": from_dt,
            "to": to_dt,
            "granularity": granularity,
            "variants": result_variants,
            "outcome": experiment.outcome,
            "outcome_comment": experiment.outcome_comment,
        }
