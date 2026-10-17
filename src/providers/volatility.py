"""Volatility arbitrage (indicative).

This is *not* direct execution logic. It surfaces volatility dislocations:
- Crypto: realized volatility ranking from recent candles (free via ccxt)
- Stocks: realized volatility ranking from Yahoo chart endpoint (free/no key)
"""

from __future__ import annotations

import logging
from datetime import datetime
from math import sqrt
from typing import List

import numpy as np

import ccxt

from src.models.opportunity import Opportunity, OpportunityCategory
from src.providers.base import BaseProvider
from src.providers.stocks import YAHOO_QUOTE_URL
from src.utils.settings_store import get_arbitrage_settings
from src.utils.http import safe_request
from src.integrations.openbb_client import equity_historical_closes

_logger = logging.getLogger(__name__)


def _realized_vol_from_closes(closes: List[float]) -> float:
    closes = [float(x) for x in closes if x]
    if len(closes) < 10:
        return 0.0
    r = np.diff(np.log(np.array(closes)))
    if r.size < 5:
        return 0.0
    return float(np.std(r) * sqrt(365))  # annualized, rough


class CryptoVolatilityArbProvider(BaseProvider):
    """Ranks crypto pairs by realized volatility."""

    def __init__(self, exchange: str = "binance", pairs: List[str] | None = None, timeframe: str = "5m"):
        self.exchange_name = exchange
        self.pairs = pairs or ["BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT", "XRP/USDT", "ADA/USDT"]
        self.timeframe = timeframe
        self.exchange = None

    def _init(self):
        if self.exchange:
            return
        try:
            cls = getattr(ccxt, self.exchange_name)
            self.exchange = cls({"enableRateLimit": True, "timeout": 10000})
        except Exception as e:
            _logger.debug("CryptoVolatility init failed: %s", e)
            self.exchange = None

    def fetch_opportunities(self) -> List[Opportunity]:
        self._init()
        if not self.exchange:
            return []
        arb = get_arbitrage_settings()
        depth_check = bool(arb.get("crypto_depth_check", False))
        max_position_usd = float(arb.get("crypto_max_position_usd", 250))
        min_depth_usd = float(arb.get("crypto_min_depth_usd", 100))
        orderbook_limit = int(arb.get("crypto_orderbook_limit", 20))
        ts = datetime.now().isoformat()
        rows = []
        for pair in self.pairs:
            try:
                if depth_check:
                    # Slippage check: require enough notional on both sides near top-of-book.
                    book = self.exchange.fetch_order_book(pair, limit=orderbook_limit)
                    asks = book.get("asks") or []
                    bids = book.get("bids") or []
                    ask_notional = sum(float(p) * float(q) for p, q in asks[:orderbook_limit] if p and q)
                    bid_notional = sum(float(p) * float(q) for p, q in bids[:orderbook_limit] if p and q)
                    filled = min(ask_notional, bid_notional, max_position_usd)
                    if filled < min_depth_usd:
                        continue
                ohlcv = self.exchange.fetch_ohlcv(pair, timeframe=self.timeframe, limit=200)
                closes = [c[4] for c in ohlcv if len(c) >= 5]
                vol = _realized_vol_from_closes(closes)
                if vol <= 0:
                    continue
                rows.append((pair, vol))
            except Exception:
                continue

        rows.sort(key=lambda x: x[1], reverse=True)
        opps: List[Opportunity] = []
        for pair, vol in rows[:15]:
            # Represent vol as "profit %" so it sorts well; status clarifies meaning.
            opps.append(
                Opportunity.from_generic_dict(
                    {
                        "asset": pair,
                        "buy_venue": self.exchange_name,
                        "sell_venue": "options/perps (manual)",
                        "buy_price": vol,
                        "sell_price": vol,
                        "net_profit_percent": vol * 100,
                        "spread_percent": vol * 100,
                        "timestamp": ts,
                        "status": f"indicative volatility arb – realized vol ≈ {vol:.2%} (annualized)"
                        + (" (depth-checked)" if depth_check else ""),
                    },
                    OpportunityCategory.CRYPTO,
                )
            )
        return opps


class StocksVolatilityArbProvider(BaseProvider):
    """Ranks stocks by realized volatility using Yahoo chart data."""

    def __init__(self, symbols: List[str] | None = None):
        self.symbols = symbols or ["AAPL", "MSFT", "NVDA", "TSLA", "AMZN", "META", "GOOGL"]

    def _fetch_yahoo_closes(self, symbol: str) -> List[float]:
        url = YAHOO_QUOTE_URL.format(symbol=symbol)
        r = safe_request("GET", url, timeout=10)
        if not r or not r.ok:
            return []
        try:
            data = r.json() or {}
            result = (data.get("chart", {}) or {}).get("result") or []
            if not result:
                return []
            closes = (((result[0].get("indicators") or {}).get("quote") or [{}])[0].get("close")) or []
            return [float(x) for x in closes if isinstance(x, (int, float))]
        except Exception:
            return []

    def fetch_opportunities(self) -> List[Opportunity]:
        ts = datetime.now().isoformat()
        rows = []
        for sym in self.symbols:
            closes = equity_historical_closes(sym) or self._fetch_yahoo_closes(sym)
            vol = _realized_vol_from_closes(closes)
            if vol > 0:
                rows.append((sym, vol))

        rows.sort(key=lambda x: x[1], reverse=True)
        opps: List[Opportunity] = []
        for sym, vol in rows[:15]:
            opps.append(
                Opportunity.from_generic_dict(
                    {
                        "asset": sym,
                        "buy_venue": "stock",
                        "sell_venue": "options (manual)",
                        "buy_price": vol,
                        "sell_price": vol,
                        "net_profit_percent": vol * 100,
                        "spread_percent": vol * 100,
                        "timestamp": ts,
                        "status": f"indicative volatility arb – realized vol ≈ {vol:.2%} (annualized)",
                    },
                    OpportunityCategory.STOCKS,
                )
            )
        return opps

