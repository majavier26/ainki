"""Background jobs that outlive the request that started them."""

import asyncio
from collections.abc import Coroutine
from typing import Any

# asyncio keeps only a weak reference to a task, so one nobody holds can be garbage-collected
# before it finishes. Hold each until it's done.
_running: set[asyncio.Task[Any]] = set()


def spawn[T](job: Coroutine[Any, Any, T]) -> asyncio.Task[T]:
    """Starts job now and lets it finish even after the response has ended. Not FastAPI's
    BackgroundTasks: those start only after the response ends, and a streamed response ends
    only when the reply is done."""
    task = asyncio.create_task(job)
    _running.add(task)
    task.add_done_callback(_running.discard)
    return task
