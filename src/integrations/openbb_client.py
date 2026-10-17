"""OpenBB SDK wrapper (best-effort).

OpenBB's public API surface has changed across major versions. This module:
- Tries multiple import/entrypoint styles
- Fails gracefully (returns empty) if not available or API differs
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

_logger = logging.getLogger(__name__)


def _get_obb():
    # OpenBB Platform commonly exposes `from openbb import obb`
    try:
        from openbb import obb  # type: ignore

        return obb
    except Exception:
        pass
    # Some distributions expose `openbb_terminal` (legacy) — not supported here.
    return None


def equity_historical_closes(symbol: str) -> List[float]:
    """Return a list of closes (best-effort) for a stock symbol."""
    obb = _get_obb()
    if not obb:
        return []
    try:
        # Try common OpenBB call patterns; each may vary by version
        for fn in [
            lambda: obb.equity.price.historical(symbol=symbol),
            lambda: obb.equity.price.historical(symbol),
            lambda: obb.equity.price.historical(symbol=symbol, provider="yfinance"),
        ]:
            try:
                res = fn()
                # Many OpenBB objects provide `.to_df()`; fallback to direct dict/list
                df = res.to_df() if hasattr(res, "to_df") else None
                if df is not None and "close" in df.columns:
                    closes = [float(x) for x in df["close"].tolist() if x is not None]
                    if closes:
                        return closes
            except Exception:
                continue
    except Exception as e:
        _logger.debug("OpenBB equity historical failed for %s: %s", symbol, e)
    return []


def crypto_historical_closes(symbol: str) -> List[float]:
    """Return closes for a crypto symbol (best-effort). `symbol` like BTC-USD or BTC/USDT."""
    obb = _get_obb()
    if not obb:
        return []
    try:
        # Normalize a little; OpenBB may want BTC-USD
        s = symbol.replace("/", "-")
        for fn in [
            lambda: obb.crypto.price.historical(symbol=s),
            lambda: obb.crypto.price.historical(symbol=s, provider="binance"),
        ]:
            try:
                res = fn()
                df = res.to_df() if hasattr(res, "to_df") else None
                if df is not None and "close" in df.columns:
                    closes = [float(x) for x in df["close"].tolist() if x is not None]
                    if closes:
                        return closes
            except Exception:
                continue
    except Exception as e:
        _logger.debug("OpenBB crypto historical failed for %s: %s", symbol, e)
    return []

