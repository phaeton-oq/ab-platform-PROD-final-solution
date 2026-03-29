from __future__ import annotations

from app.db.session import ping_db


def is_ready() -> bool:
    return ping_db()
