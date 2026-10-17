"""Funding rate arbitrage provider - detects funding rate differences across exchanges."""

import logging
from datetime import datetime
from typing import List

import ccxt

from src.models.opportunity import Opportunity
from src.providers.base import BaseProvider

_logger = logging.getLogger(__name__)


class FundingRateProvider(BaseProvider):
    """Detects funding rate arbitrage opportunities (long on one exchange, short on another)."""

    def __init__(self, exchanges: List[str] | None = None):
        self.exchanges_list = exchanges or ["binance", "okx", "bybit"]
        self.exchanges = {}

    def _init_exchanges(self):
        """Initialize CCXT exchanges."""
        for name in self.exchanges_list:
            if name in self.exchanges:
                continue
            try:
                exchange_class = getattr(ccxt, name)
                self.exchanges[name] = exchange_class({"enableRateLimit": True, "timeout": 10000})
                _logger.info(f"Initialized {name} for funding rate arbitrage")
            except Exception as e:
                _logger.debug(f"Could not initialize {name}: {e}")

    def _get_funding_rates(self, symbol: str = "BTC/USDT:USDT") -> dict:
        """Get funding rates from all exchanges for a symbol."""
        self._init_exchanges()
        rates = {}

        for name, exchange in self.exchanges.items():
            try:
                # Try to fetch funding rate
                if hasattr(exchange, "fetch_funding_rate"):
                    rate_data = exchange.fetch_funding_rate(symbol)
                    rates[name] = {
                        "rate": rate_data.get("fundingRate", 0),
                        "timestamp": rate_data.get("timestamp"),
                    }
                else:
                    # Fallback: use ticker if funding rate not available
                    ticker = exchange.fetch_ticker(symbol)
                    rates[name] = {
                        "rate": ticker.get("info", {}).get("fundingRate", 0),
                        "timestamp": ticker.get("timestamp"),
                    }
            except Exception as e:
                _logger.debug(f"Could not get funding rate from {name} for {symbol}: {e}")

        return rates

    def fetch_opportunities(self) -> List[Opportunity]:
        """Fetch funding rate arbitrage opportunities."""
        try:
            self._init_exchanges()
            if not self.exchanges:
                return []

            # Check common perpetual futures symbols
            symbols = ["BTC/USDT:USDT", "ETH/USDT:USDT", "SOL/USDT:USDT"]
            opportunities = []
            ts = datetime.now().isoformat()

            for symbol in symbols:
                rates = self._get_funding_rates(symbol)
                if len(rates) < 2:
                    continue

                # Find exchanges with highest and lowest funding rates
                sorted_rates = sorted(rates.items(), key=lambda x: x[1]["rate"])
                lowest_exchange, lowest_data = sorted_rates[0]
                highest_exchange, highest_data = sorted_rates[-1]

                lowest_rate = lowest_data["rate"]
                highest_rate = highest_data["rate"]

                # If we can long on low-rate exchange and short on high-rate exchange
                if highest_rate > lowest_rate and abs(highest_rate - lowest_rate) > 0.0001:  # 0.01% minimum spread
                    spread = highest_rate - lowest_rate
                    # Annualized profit (funding paid every 8 hours = 3x per day = 1095x per year)
                    annual_profit_percent = spread * 1095 * 100

                    opportunities.append(
                        Opportunity.from_funding_rate_dict({
                            "symbol": symbol,
                            "long_exchange": lowest_exchange,  # Long here (pay low rate)
                            "short_exchange": highest_exchange,  # Short here (receive high rate)
                            "funding_rate_long": lowest_rate,
                            "funding_rate_short": highest_rate,
                            "net_funding_percent": annual_profit_percent,
                            "spread_percent": spread * 100,
                            "timestamp": ts,
                        })
                    )

            return opportunities
        except Exception as e:
            _logger.warning(f"Funding rate fetch failed: {e}")
            return []
