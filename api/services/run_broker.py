"""Thread-safe pub/sub for pipeline progress events.

The pipeline runs in a FastAPI background task (threadpool), but SSE
subscribers live on the asyncio event loop. Each subscriber captures its own
loop at subscribe time; `publish` schedules queue writes via
`loop.call_soon_threadsafe` so workers can post without touching the loop.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

logger = logging.getLogger(__name__)


class RunBroker:
    def __init__(self) -> None:
        self._subs: dict[int, list[tuple[asyncio.AbstractEventLoop, asyncio.Queue]]] = {}

    def subscribe(self, run_id: int) -> asyncio.Queue:
        loop = asyncio.get_running_loop()
        q: asyncio.Queue = asyncio.Queue()
        self._subs.setdefault(run_id, []).append((loop, q))
        return q

    def unsubscribe(self, run_id: int, q: asyncio.Queue) -> None:
        if run_id not in self._subs:
            return
        self._subs[run_id] = [(loop, x) for loop, x in self._subs[run_id] if x is not q]
        if not self._subs[run_id]:
            del self._subs[run_id]

    def publish(self, run_id: int, event: dict[str, Any]) -> None:
        for loop, q in self._subs.get(run_id, []):
            try:
                loop.call_soon_threadsafe(q.put_nowait, event)
            except RuntimeError as e:  # loop closed
                logger.debug("Broker publish skipped (loop closed): %s", e)


broker = RunBroker()
