from __future__ import annotations

import threading

from app.core.config import get_settings
from app.workers.guardrails_job import run_guardrails_and_reconcile


class Scheduler:
    def __init__(self) -> None:
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return

        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run_loop, name="ab-platform-scheduler", daemon=True
        )
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=2)

    def _run_loop(self) -> None:
        settings = get_settings()
        intervals = [
            settings.guardrail_interval_seconds,
            settings.pending_attribution_interval_seconds,
        ]
        if settings.autopilot_enabled:
            intervals.append(settings.autopilot_interval_seconds)
        interval = min(intervals)
        interval = max(5, interval)

        while not self._stop_event.is_set():
            run_guardrails_and_reconcile()
            self._stop_event.wait(interval)


scheduler = Scheduler()
