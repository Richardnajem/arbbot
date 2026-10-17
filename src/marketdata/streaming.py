"""Simple background streaming manager for WebSocket feeds.

This is intentionally lightweight so it can run alongside the PySide6 UI:
- Runs an asyncio loop in a daemon thread
- Maintains in-memory quote caches
"""

from __future__ import annotations

import asyncio
import logging
import threading
from typing import Dict, Iterable, Optional

from .binance_ws import BinanceBookTickerClient

_logger = logging.getLogger(__name__)


class CryptoStreamManager:
    """Manages background WS clients and exposes latest quotes."""

    def __init__(self, trading_pairs: Iterable[str]):
        self._pairs = sorted(set([p for p in trading_pairs if p and "/" in p]))
        self._thread: Optional[threading.Thread] = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._binance: Optional[BinanceBookTickerClient] = None
        self._started = threading.Event()

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return

        def _runner():
            self._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._loop)
            self._binance = BinanceBookTickerClient(self._pairs)
            self._started.set()
            try:
                self._loop.run_until_complete(self._binance.run_forever())
            finally:
                try:
                    pending = asyncio.all_tasks(loop=self._loop)
                    for t in pending:
                        t.cancel()
                    self._loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
                except Exception:
                    pass
                self._loop.close()

        self._thread = threading.Thread(target=_runner, name="CryptoStreamManager", daemon=True)
        self._thread.start()
        self._started.wait(timeout=5)

    def stop(self) -> None:
        if self._binance:
            try:
                self._binance.stop()
            except Exception:
                pass
        if self._loop:
            try:
                self._loop.call_soon_threadsafe(self._loop.stop)
            except Exception:
                pass

    def get_binance_quotes(self) -> Dict[str, Dict[str, float | int]]:
        """Return latest Binance quotes snapshot (sync wrapper)."""
        if not self._loop or not self._binance:
            return {}
        fut = asyncio.run_coroutine_threadsafe(self._binance.get_snapshot(), self._loop)
        try:
            return fut.result(timeout=2)
        except Exception:
            return {}

