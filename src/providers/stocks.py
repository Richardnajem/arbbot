"""Stocks arbitrage provider - free-first with optional key-based sources."""

import logging
from datetime import datetime
from typing import Any, Dict, List

import requests

from ..models.opportunity import Opportunity
from .base import BaseProvider

_logger = logging.getLogger(__name__)

# Free sources: Yahoo Finance (no key), Alpha Vantage free tier, etc.
# Using a simple free endpoint for demo - Finnhub has a free tier with limited rate
# For no-key: use Yahoo Finance quote API (public, no key for basic quotes)
YAHOO_QUOTE_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
# Stooq (free, no key): csv endpoints for US stocks
STOOQ_CSV = "https://stooq.com/q/l/?s={symbol}&f=sd2t2ohlcv&h&e=csv"


class StocksArbProvider(BaseProvider):
    """Fetches stock price discrepancies across free sources. Labels as indicative/delayed."""

    def __init__(self, symbols: List[str] | None = None, api_key: str | None = None):
        self.symbols = symbols or ["AAPL", "MSFT", "GOOGL", "AMZN", "META"]
        self.api_key = api_key

    def _fetch_yahoo_price(self, symbol: str) -> float | None:
        """Fetch last price from Yahoo (free, no key)."""
        try:
            url = YAHOO_QUOTE_URL.format(symbol=symbol)
            from ..utils.http import safe_request
            r = safe_request("GET", url, timeout=10)
            if not r or not r.ok:
                return None
            data = r.json()
            result = data.get("chart", {}).get("result", [])
            if not result:
                return None
            meta = result[0].get("meta", {})
            return meta.get("regularMarketPrice") or meta.get("previousClose")
        except Exception as e:
            _logger.debug("Yahoo fetch failed for %s: %s", symbol, e)
            return None

    def _fetch_stooq_price(self, symbol: str) -> float | None:
        """Fetch from Stooq (free, no key). Delayed data."""
        try:
            from ..utils.http import safe_request
            url = STOOQ_CSV.format(symbol=symbol)
            r = safe_request("GET", url, timeout=10)
            if not r or not r.ok:
                return None
            lines = r.text.strip().split("\n")
            if len(lines) < 2:
                return None
            parts = lines[1].split(",")
            if len(parts) >= 6:
                return float(parts[5])  # close
            return None
        except Exception as e:
            _logger.debug("Stooq fetch failed for %s: %s", symbol, e)
            return None

    def fetch_opportunities(self) -> List[Opportunity]:
        opps: List[Opportunity] = []
        ts = datetime.now().isoformat()
        for symbol in self.symbols:
            yahoo = self._fetch_yahoo_price(symbol)
            stooq = self._fetch_stooq_price(symbol)
            # Optional keyed sources (if keys exist)
            try:
                from src.integrations.clients import finnhub_quote, twelve_data_price, fmp_quote
            except Exception:
                finnhub_quote = twelve_data_price = fmp_quote = None

            keyed_prices: Dict[str, float] = {}
            if finnhub_quote:
                q = finnhub_quote(symbol) or {}
                if isinstance(q.get("c"), (int, float)) and q.get("c"):
                    keyed_prices["Finnhub"] = float(q["c"])
            if twelve_data_price:
                q = twelve_data_price(symbol) or {}
                try:
                    if q.get("price"):
                        keyed_prices["TwelveData"] = float(q["price"])
                except Exception:
                    pass
            if fmp_quote:
                q = fmp_quote(symbol) or []
                try:
                    if isinstance(q, list) and q and q[0].get("price"):
                        keyed_prices["FMP"] = float(q[0]["price"])
                except Exception:
                    pass

            sources: Dict[str, float] = {}
            if yahoo is not None:
                sources["Yahoo"] = float(yahoo)
            if stooq is not None:
                sources["Stooq"] = float(stooq)
            sources.update(keyed_prices)

            if len(sources) >= 2:
                low_name = min(sources, key=lambda k: sources[k])
                high_name = max(sources, key=lambda k: sources[k])
                low = sources[low_name]
                high = sources[high_name]
                if low > 0:
                    spread = abs(high - low) / low * 100
                    if spread >= 0.1:
                        opps.append(
                            Opportunity.from_stocks_dict(
                                {
                                    "symbol": symbol,
                                    "buy_venue": low_name,
                                    "sell_venue": high_name,
                                    "buy_price": low,
                                    "sell_price": high,
                                    "net_profit_percent": spread,
                                    "spread_percent": spread,
                                    "timestamp": ts,
                                    "status": "indicative (multi-source)",
                                }
                            )
                        )
        return opps
