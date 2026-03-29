from __future__ import annotations

from app.utils.hashing import stable_bucket


class BucketingService:
    @staticmethod
    def _seed(subject_id: str, experiment_id: str, salt: str) -> str:
        return f"{subject_id}:{experiment_id}:{salt}"

    @staticmethod
    def in_experiment_traffic(subject_id: str, experiment_id: str, traffic_pct: int) -> bool:
        if traffic_pct <= 0:
            return False
        bucket = stable_bucket(BucketingService._seed(subject_id, experiment_id, "traffic"), 100)
        return bucket < traffic_pct

    @staticmethod
    def pick_variant(
        subject_id: str, experiment_id: str, variants: list[dict], traffic_pct: int
    ) -> dict | None:
        if not variants:
            return None

        if traffic_pct <= 0:
            return None

        variant_bucket = stable_bucket(
            BucketingService._seed(subject_id, experiment_id, "variant"),
            max(traffic_pct, 1),
        )

        cursor = 0
        for variant in variants:
            weight = int(variant.get("weight_pct", 0))
            if weight <= 0:
                continue
            cursor += weight
            if variant_bucket < cursor:
                return variant

        return None
