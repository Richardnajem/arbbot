"""Unified opportunity model for crypto, stocks, and sports."""

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, Optional


class OpportunityCategory(str, Enum):
    CRYPTO = "crypto"
    STOCKS = "stocks"
    SPORTS = "sports"
    TRIANGULAR = "triangular"
    FUNDING_RATE = "funding_rate"
    FLASH_LOAN = "flash_loan"
    CEX_DEX = "cex_dex"
    GENERIC = "generic"


@dataclass
class Opportunity:
    """Standardized arbitrage opportunity."""

    category: OpportunityCategory
    asset: str  # e.g. BTC/USDT, AAPL, "Team A vs Team B"
    buy_venue: str
    sell_venue: str
    buy_price: float
    sell_price: float
    net_profit_percent: float
    spread_percent: float
    timestamp: str
    # Optional extras
    confidence: Optional[float] = None
    status: Optional[str] = None  # e.g. "indicative (delayed)", "live", "demo"
    liquidity_usd: Optional[float] = None
    raw: Optional[Dict[str, Any]] = None

    def to_row(self) -> Dict[str, str | float]:
        """For table display."""
        # Format prices based on category
        if self.category == OpportunityCategory.TRIANGULAR:
            buy_str = f"${self.buy_price:,.2f}"
            sell_str = f"${self.sell_price:,.2f}"
        elif self.category == OpportunityCategory.FUNDING_RATE:
            buy_str = f"{self.buy_price:.6f}"
            sell_str = f"{self.sell_price:.6f}"
        elif self.category == OpportunityCategory.FLASH_LOAN:
            buy_str = f"{self.buy_price:,.2f}"
            sell_str = f"{self.sell_price:,.2f}"
        elif self.category == OpportunityCategory.CEX_DEX:
            buy_str = f"${self.buy_price:,.2f}"
            sell_str = f"${self.sell_price:,.2f}"
        elif self.category == OpportunityCategory.GENERIC:
            buy_str = f"{self.buy_price:,.2f}" if self.buy_price >= 1 else f"{self.buy_price:.4f}"
            sell_str = f"{self.sell_price:,.2f}" if self.sell_price >= 1 else f"{self.sell_price:.4f}"
        else:
            buy_str = f"{self.buy_price:,.4f}" if self.buy_price >= 1 else f"{self.buy_price:.6f}"
            sell_str = f"{self.sell_price:,.4f}" if self.sell_price >= 1 else f"{self.sell_price:.6f}"

        return {
            "category": self.category.value,
            "asset": self.asset,
            "buy_venue": self.buy_venue,
            "sell_venue": self.sell_venue,
            "buy_price": buy_str,
            "sell_price": sell_str,
            "net_profit_percent": f"{self.net_profit_percent:.2f}%",
            "spread_percent": f"{self.spread_percent:.2f}%",
            "timestamp": self.timestamp,
            "status": self.status or "",
            "confidence": f"{self.confidence:.0%}" if self.confidence is not None else "",
        }

    @classmethod
    def from_crypto_dict(cls, d: Dict[str, Any]) -> "Opportunity":
        return cls(
            category=OpportunityCategory.CRYPTO,
            asset=d.get("pair", ""),
            buy_venue=d.get("buy_exchange", ""),
            sell_venue=d.get("sell_exchange", ""),
            buy_price=float(d.get("buy_price", 0)),
            sell_price=float(d.get("sell_price", 0)),
            net_profit_percent=float(d.get("net_profit_percent", 0)),
            spread_percent=float(d.get("spread_percent", 0)),
            timestamp=d.get("timestamp", ""),
            status="live",
            liquidity_usd=min(
                float(d.get("buy_liquidity", 0) or 0),
                float(d.get("sell_liquidity", 0) or 0),
            )
            or None,
            raw=d,
        )

    @classmethod
    def from_stocks_dict(cls, d: Dict[str, Any]) -> "Opportunity":
        return cls(
            category=OpportunityCategory.STOCKS,
            asset=d.get("symbol", ""),
            buy_venue=d.get("buy_venue", ""),
            sell_venue=d.get("sell_venue", ""),
            buy_price=float(d.get("buy_price", 0)),
            sell_price=float(d.get("sell_price", 0)),
            net_profit_percent=float(d.get("net_profit_percent", 0)),
            spread_percent=float(d.get("spread_percent", 0)),
            timestamp=d.get("timestamp", ""),
            status=d.get("status", "indicative (delayed)"),
            raw=d,
        )

    @classmethod
    def from_sports_dict(cls, d: Dict[str, Any]) -> "Opportunity":
        return cls(
            category=OpportunityCategory.SPORTS,
            asset=d.get("event", ""),
            buy_venue=d.get("buy_book", ""),
            sell_venue=d.get("sell_book", ""),
            buy_price=float(d.get("buy_odds", 0)),
            sell_price=float(d.get("sell_odds", 0)),
            net_profit_percent=float(d.get("profit_percent", 0)),
            spread_percent=float(d.get("profit_percent", 0)),
            timestamp=d.get("timestamp", ""),
            status=d.get("status", "demo"),
            raw=d,
        )

    @classmethod
    def from_triangular_dict(cls, d: Dict[str, Any]) -> "Opportunity":
        return cls(
            category=OpportunityCategory.TRIANGULAR,
            asset=d.get("path", ""),  # e.g., "BTC/USDT -> ETH/BTC -> ETH/USDT"
            buy_venue=d.get("exchange", ""),
            sell_venue=d.get("exchange", ""),
            buy_price=float(d.get("start_amount", 0)),
            sell_price=float(d.get("end_amount", 0)),
            net_profit_percent=float(d.get("profit_percent", 0)),
            spread_percent=float(d.get("profit_percent", 0)),
            timestamp=d.get("timestamp", ""),
            status="live",
            liquidity_usd=d.get("liquidity_usd"),
            raw=d,
        )

    @classmethod
    def from_funding_rate_dict(cls, d: Dict[str, Any]) -> "Opportunity":
        return cls(
            category=OpportunityCategory.FUNDING_RATE,
            asset=d.get("symbol", ""),
            buy_venue=d.get("long_exchange", ""),
            sell_venue=d.get("short_exchange", ""),
            buy_price=float(d.get("funding_rate_long", 0)),
            sell_price=float(d.get("funding_rate_short", 0)),
            net_profit_percent=float(d.get("net_funding_percent", 0)),
            spread_percent=float(d.get("spread_percent", 0)),
            timestamp=d.get("timestamp", ""),
            status="live",
            raw=d,
        )

    @classmethod
    def from_flash_loan_dict(cls, d: Dict[str, Any]) -> "Opportunity":
        return cls(
            category=OpportunityCategory.FLASH_LOAN,
            asset=d.get("token", ""),
            buy_venue=d.get("protocol", ""),
            sell_venue=d.get("target_protocol", ""),
            buy_price=float(d.get("loan_amount", 0)),
            sell_price=float(d.get("repay_amount", 0)),
            net_profit_percent=float(d.get("profit_percent", 0)),
            spread_percent=float(d.get("profit_percent", 0)),
            timestamp=d.get("timestamp", ""),
            status=d.get("status", "requires_smart_contract"),
            raw=d,
        )

    @classmethod
    def from_cex_dex_dict(cls, d: Dict[str, Any]) -> "Opportunity":
        return cls(
            category=OpportunityCategory.CEX_DEX,
            asset=d.get("token", ""),
            buy_venue=d.get("cex", ""),
            sell_venue=d.get("dex", ""),
            buy_price=float(d.get("cex_price", 0)),
            sell_price=float(d.get("dex_price", 0)),
            net_profit_percent=float(d.get("profit_percent", 0)),
            spread_percent=float(d.get("spread_percent", 0)),
            timestamp=d.get("timestamp", ""),
            status=d.get("status", "requires_web3"),
            liquidity_usd=d.get("liquidity_usd"),
            raw=d,
        )

    @classmethod
    def from_generic_dict(cls, d: Dict[str, Any], category: OpportunityCategory = OpportunityCategory.GENERIC) -> "Opportunity":
        """Generic factory for strategies that map to standard fields."""
        return cls(
            category=category,
            asset=d.get("asset", d.get("symbol", d.get("token", d.get("event", "")))),
            buy_venue=d.get("buy_venue", d.get("buy_exchange", d.get("buy_book", ""))),
            sell_venue=d.get("sell_venue", d.get("sell_exchange", d.get("sell_book", ""))),
            buy_price=float(d.get("buy_price", d.get("buy_odds", 0))),
            sell_price=float(d.get("sell_price", d.get("sell_odds", 0))),
            net_profit_percent=float(d.get("net_profit_percent", d.get("profit_percent", d.get("spread_percent", 0)))),
            spread_percent=float(d.get("spread_percent", d.get("profit_percent", 0))),
            timestamp=d.get("timestamp", ""),
            status=d.get("status", "demo"),
            liquidity_usd=d.get("liquidity_usd"),
            raw=d,
        )
