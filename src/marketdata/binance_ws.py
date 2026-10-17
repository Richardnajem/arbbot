"""Binance spot WebSocket helpers (free).

Uses the public `bookTicker` stream to get best bid/ask per symbol.
Docs: https://github.com/binance/binance-spot-api-docs/blob/master/web-socket-streams.md
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from dataclasses import dataclass
from typing import Dict, Iterable, Optional

import websockets

_logger = logging.getLogger(__name__)


def _pair_to_binance_symbol(pair: str) -> str:
    # ccxt pair format: "BTC/USDT" -> "btcusdt"
    return pair.replace("/", "").lower()


@dataclass
class BookTicker:
    bid: float
    ask: float
    ts_ms: int


class BinanceBookTickerClient:
    """Maintains an in-memory cache of best bid/ask for symbols via WS."""

    WS_URL = "wss://stream.binance.com:9443/ws"

    def __init__(self, pairs: Iterable[str]):
        self._pairs = sorted(set([p for p in pairs if p and "/" in p]))
        self._symbols = [_pair_to_binance_symbol(p) for p in self._pairs]
        self._cache: Dict[str, BookTicker] = {}
        self._lock = asyncio.Lock()
        self._stop = asyncio.Event()

    def stop(self) -> None:
        self._stop.set()

    async def get_snapshot(self) -> Dict[str, Dict[str, float | int]]:
        """Return a JSON-serializable snapshot keyed by ccxt pair."""
        async with self._lock:
            out: Dict[str, Dict[str, float | int]] = {}
            for pair in self._pairs:
                sym = _pair_to_binance_symbol(pair)
                bt = self._cache.get(sym)
                if bt:
                    out[pair] = {"bid": bt.bid, "ask": bt.ask, "timestamp": bt.ts_ms}
            return out

    async def run_forever(self) -> None:
        if not self._symbols:
            return

        subscribe_msg = {
            "method": "SUBSCRIBE",
            "params": [f"{s}@bookTicker" for s in self._symbols],
            "id": 1,
        }

        backoff = 1.0
        while not self._stop.is_set():
            try:
                async with websockets.connect(
                    self.WS_URL,
                    ping_interval=20,
                    ping_timeout=20,
                    close_timeout=5,
                    max_queue=512,
                ) as ws:
                    await ws.send(json.dumps(subscribe_msg))
                    backoff = 1.0

                    while not self._stop.is_set():
                        raw = await asyncio.wait_for(ws.recv(), timeout=30)
                        msg = json.loads(raw)
                        # subscription ack has {"result":null,"id":1}
                        if isinstance(msg, dict) and "result" in msg and "id" in msg:
                            continue

                        # bookTicker payload fields: s, b, a
                        sym = msg.get("s")
                        bid = msg.get("b")
                        ask = msg.get("a")
                        if not sym or bid is None or ask is None:
                            continue

                        try:
                            bt = BookTicker(bid=float(bid), ask=float(ask), ts_ms=int(time.time() * 1000))
                        except Exception:
                            continue

                        async with self._lock:
                            self._cache[sym.lower()] = bt

            except asyncio.TimeoutError:
                # No messages, reconnect
                _logger.debug("Binance WS timeout; reconnecting.")
            except Exception as e:
                _logger.warning("Binance WS error (%s). Reconnecting in %.1fs", e, backoff)
                await asyncio.sleep(backoff)
                backoff = min(backoff * 1.8, 30.0)

