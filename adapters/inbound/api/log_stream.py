"""Streaming de logs via SSE: captura el logger raíz y retransmite a clientes conectados."""
import asyncio
import logging
from typing import List

_subscribers: List[asyncio.Queue] = []
_event_loop: asyncio.AbstractEventLoop | None = None


def _broadcast(message: str) -> None:
    for q in list(_subscribers):
        try:
            q.put_nowait(message)
        except Exception:
            pass


class _SseBroadcastHandler(logging.Handler):
    def emit(self, record: logging.LogRecord) -> None:
        if _event_loop is None or not _event_loop.is_running():
            return
        msg = self.format(record)
        try:
            _event_loop.call_soon_threadsafe(_broadcast, msg)
        except RuntimeError:
            pass


_handler = _SseBroadcastHandler()
_handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s — %(message)s"))
_handler.setLevel(logging.INFO)


def install(loop: asyncio.AbstractEventLoop) -> None:
    global _event_loop
    _event_loop = loop
    root = logging.getLogger()
    if _handler not in root.handlers:
        root.addHandler(_handler)


async def subscribe() -> asyncio.Queue:
    q: asyncio.Queue = asyncio.Queue(maxsize=300)
    _subscribers.append(q)
    return q


def unsubscribe(q: asyncio.Queue) -> None:
    try:
        _subscribers.remove(q)
    except ValueError:
        pass
