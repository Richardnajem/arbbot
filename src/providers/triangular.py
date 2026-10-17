"""Triangular arbitrage provider - detects 3-leg arbitrage opportunities."""

import logging
from datetime import datetime
from typing import List

import ccxt

from src.models.opportunity import Opportunity
from src.providers.base import BaseProvider
from src.utils.config import Config

_logger = logging.getLogger(__name__)


class TriangularArbProvider(BaseProvider):
    """Detects triangular arbitrage opportunities (e.g., BTC/USDT -> ETH/BTC -> ETH/USDT)."""

    def __init__(self, exchange_name: str = "binance", min_profit_percent: float = 0.1):
        self.exchange_name = exchange_name
        self.min_profit_percent = min_profit_percent
        self.exchange = None

    def _init_exchange(self):
        """Initialize CCXT exchange."""
        if self.exchange:
            return
        try:
            exchange_class = getattr(ccxt, self.exchange_name)
            self.exchange = exchange_class({"enableRateLimit": True, "timeout": 10000})
            _logger.info(f"Initialized {self.exchange_name} for triangular arbitrage")
        except Exception as e:
            _logger.error(f"Failed to initialize {self.exchange_name}: {e}")

    def _find_triangular_paths(self, base_currency: str = "USDT") -> List[dict]:
        """Find potential triangular arbitrage paths."""
        self._init_exchange()
        if not self.exchange:
            return []

        try:
            markets = self.exchange.load_markets()
            opportunities = []

            # Find all pairs involving base currency (e.g., USDT)
            base_pairs = {k: v for k, v in markets.items() if base_currency in k and "/" in k}

            # For each base pair (e.g., BTC/USDT), find intermediate pairs
            for base_pair, base_market in base_pairs.items():
                base_asset = base_pair.split("/")[0] if base_pair.startswith(base_currency) else base_pair.split("/")[1]
                if base_asset == base_currency:
                    continue

                # Find pairs with base_asset (e.g., ETH/BTC)
                for inter_pair, inter_market in markets.items():
                    if "/" not in inter_pair or base_currency in inter_pair:
                        continue
                    parts = inter_pair.split("/")
                    if base_asset not in parts:
                        continue

                    # Find closing pair back to base_currency
                    other_asset = parts[0] if parts[1] == base_asset else parts[1]
                    closing_pair = f"{other_asset}/{base_currency}"
                    if closing_pair not in markets:
                        closing_pair = f"{base_currency}/{other_asset}"
                        if closing_pair not in markets:
                            continue

                    # Path: base_pair -> inter_pair -> closing_pair
                    path = f"{base_pair} -> {inter_pair} -> {closing_pair}"
                    opportunities.append({
                        "path": path,
                        "pairs": [base_pair, inter_pair, closing_pair],
                        "base_asset": base_asset,
                        "inter_asset": other_asset,
                    })

            return opportunities[:20]  # Limit to top 20 paths
        except Exception as e:
            _logger.warning(f"Error finding triangular paths: {e}")
            return []

    def _calculate_triangular_profit(self, path_data: dict, amount: float = 1000) -> dict | None:
        """Calculate profit for a triangular path."""
        try:
            pairs = path_data["pairs"]
            if len(pairs) != 3:
                return None

            # Get current prices
            prices = {}
            for pair in pairs:
                ticker = self.exchange.fetch_ticker(pair)
                prices[pair] = {
                    "bid": ticker.get("bid", 0),
                    "ask": ticker.get("ask", 0),
                }

            # Simulate the triangular trade
            # Step 1: Buy first pair
            pair1 = pairs[0]
            if "/" in pair1:
                base, quote = pair1.split("/")
                if quote == "USDT":
                    amount1 = amount / prices[pair1]["ask"]
                else:
                    return None
            else:
                return None

            # Step 2: Trade through intermediate pair
            pair2 = pairs[1]
            if path_data["base_asset"] in pair2:
                # Sell base_asset for inter_asset
                if pair2.startswith(path_data["base_asset"]):
                    amount2 = amount1 * prices[pair2]["bid"]
                else:
                    amount2 = amount1 / prices[pair2]["ask"]
            else:
                return None

            # Step 3: Trade back to USDT
            pair3 = pairs[2]
            if "USDT" in pair3:
                if pair3.startswith(path_data["inter_asset"]):
                    final_amount = amount2 * prices[pair3]["bid"]
                else:
                    final_amount = amount2 / prices[pair3]["ask"]
            else:
                return None

            # Calculate profit
            profit = final_amount - amount
            profit_percent = (profit / amount) * 100

            if profit_percent < self.min_profit_percent:
                return None

            return {
                "path": path_data["path"],
                "start_amount": amount,
                "end_amount": final_amount,
                "profit": profit,
                "profit_percent": profit_percent,
                "exchange": self.exchange_name,
            }
        except Exception as e:
            _logger.debug(f"Error calculating triangular profit: {e}")
            return None

    def fetch_opportunities(self) -> List[Opportunity]:
        """Fetch triangular arbitrage opportunities."""
        try:
            self._init_exchange()
            if not self.exchange:
                return []

            paths = self._find_triangular_paths()
            opportunities = []
            ts = datetime.now().isoformat()

            for path_data in paths[:10]:  # Check top 10 paths
                result = self._calculate_triangular_profit(path_data)
                if result:
                    opportunities.append(
                        Opportunity.from_triangular_dict({
                            **result,
                            "timestamp": ts,
                            "liquidity_usd": result.get("start_amount", 0),
                        })
                    )

            return opportunities
        except Exception as e:
            _logger.warning(f"Triangular fetch failed: {e}")
            return []
