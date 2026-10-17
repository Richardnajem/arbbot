"""Tests for opportunity model."""
import pytest
from src.models.opportunity import Opportunity, OpportunityCategory


def test_opportunity_from_crypto_dict():
    d = {
        "pair": "BTC/USDT",
        "buy_exchange": "binance",
        "sell_exchange": "kraken",
        "buy_price": 50000,
        "sell_price": 50100,
        "net_profit_percent": 0.2,
        "spread_percent": 0.2,
        "timestamp": "2026-01-01T12:00:00",
    }
    opp = Opportunity.from_crypto_dict(d)
    assert opp.asset == "BTC/USDT"
    assert opp.buy_venue == "binance"
    assert opp.net_profit_percent == 0.2
