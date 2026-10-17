"""CEX-DEX arbitrage provider - detects price differences between centralized and decentralized exchanges."""

import logging
from datetime import datetime
from typing import List

import ccxt

from src.models.opportunity import Opportunity
from src.providers.base import BaseProvider

_logger = logging.getLogger(__name__)

# DEX price APIs (free/public)
UNISWAP_GRAPH = "https://api.thegraph.com/subgraphs/name/uniswap/uniswap-v3"


class CexDexProvider(BaseProvider):
    """Detects arbitrage opportunities between CEX and DEX."""

    def __init__(self, cex_exchanges: List[str] | None = None):
        self.cex_exchanges_list = cex_exchanges or ["binance", "coinbase"]
        self.cex_exchanges = {}

    def _init_cex_exchanges(self):
        """Initialize CEX exchanges."""
        for name in self.cex_exchanges_list:
            if name in self.cex_exchanges:
                continue
            try:
                exchange_class = getattr(ccxt, name)
                self.cex_exchanges[name] = exchange_class({"enableRateLimit": True, "timeout": 10000})
            except Exception as e:
                _logger.debug(f"Could not initialize CEX {name}: {e}")

    def _get_cex_price(self, symbol: str, exchange_name: str) -> float | None:
        """Get price from CEX."""
        self._init_cex_exchanges()
        exchange = self.cex_exchanges.get(exchange_name)
        if not exchange:
            return None

        try:
            ticker = exchange.fetch_ticker(symbol)
            return ticker.get("last", ticker.get("bid", 0))
        except Exception as e:
            _logger.debug(f"Could not get CEX price from {exchange_name}: {e}")
            return None

    def _get_dex_price(self, token_id: str) -> float | None:
        """Get price from DEX via CoinGecko (free API)."""
        try:
            from src.integrations.clients import coingecko_simple_price

            data = coingecko_simple_price([token_id], vs="usd")
            return (data.get(token_id) or {}).get("usd")
        except Exception as e:
            _logger.debug(f"Could not get DEX price: {e}")
            return None

    def fetch_opportunities(self) -> List[Opportunity]:
        """Fetch CEX-DEX arbitrage opportunities."""
        try:
            self._init_cex_exchanges()
            if not self.cex_exchanges:
                return []

            # Map common tokens to CoinGecko IDs
            token_map = {
                "BTC/USDT": "bitcoin",
                "ETH/USDT": "ethereum",
                "SOL/USDT": "solana",
                "USDC/USDT": "usd-coin",
            }

            opportunities = []
            ts = datetime.now().isoformat()

            for symbol, token_id in token_map.items():
                # Get CEX prices
                cex_prices = {}
                for exchange_name in self.cex_exchanges.keys():
                    price = self._get_cex_price(symbol, exchange_name)
                    if price:
                        cex_prices[exchange_name] = price

                # Get DEX price (via CoinGecko)
                dex_price = self._get_dex_price(token_id)

                if not cex_prices or not dex_price:
                    continue

                # Find arbitrage opportunities
                for cex_name, cex_price in cex_prices.items():
                    spread = abs(cex_price - dex_price) / cex_price * 100

                    if spread >= 0.5:  # Minimum 0.5% spread
                        # Determine direction
                        if cex_price < dex_price:
                            # Buy on CEX, sell on DEX
                            buy_venue = cex_name
                            sell_venue = "Uniswap/DEX"
                            buy_price = cex_price
                            sell_price = dex_price
                        else:
                            # Buy on DEX, sell on CEX
                            buy_venue = "Uniswap/DEX"
                            sell_venue = cex_name
                            buy_price = dex_price
                            sell_price = cex_price

                        opportunities.append(
                            Opportunity.from_cex_dex_dict({
                                "token": symbol,
                                "cex": cex_name,
                                "dex": "Uniswap/DEX",
                                "cex_price": cex_price,
                                "dex_price": dex_price,
                                "profit_percent": spread,
                                "spread_percent": spread,
                                "timestamp": ts,
                                "status": "requires_web3 - bridge and gas fees apply",
                                "liquidity_usd": min(cex_price * 1000, dex_price * 1000),  # Estimate
                            })
                        )

            return opportunities
        except Exception as e:
            _logger.warning(f"CEX-DEX fetch failed: {e}")
            return []
