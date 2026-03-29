from __future__ import annotations

import uuid

from fastapi import Request


def ensure_request_id(request: Request) -> str:
    incoming = request.headers.get("X-Request-Id")
    request_id = incoming or str(uuid.uuid4())
    request.state.request_id = request_id
    return request_id
