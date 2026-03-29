from __future__ import annotations

import hashlib


def stable_bucket(seed: str, modulo: int = 100) -> int:
    digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()
    return int(digest[:16], 16) % modulo
