from __future__ import annotations

from fastapi import Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

HTTP_REQUESTS_TOTAL = Counter(
    "ab_platform_http_requests_total",
    "Total HTTP requests",
    ["method", "path", "status"],
)
HTTP_ERRORS_TOTAL = Counter(
    "ab_platform_http_errors_total",
    "Total HTTP 5xx responses",
    ["path"],
)
HTTP_DURATION_SECONDS = Histogram(
    "ab_platform_http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "path"],
)
DECIDE_REQUESTS_TOTAL = Counter(
    "ab_platform_decide_requests_total",
    "Product metric: total decide requests",
)
EVENTS_ACCEPTED_TOTAL = Counter(
    "ab_platform_events_accepted_total",
    "Product metric: accepted events",
)


def render_metrics() -> Response:
    payload = generate_latest()
    return Response(content=payload, media_type=CONTENT_TYPE_LATEST)
