"""Test arbitrage providers (crypto, stocks, sports) – run from project root: python -m pytest tests/test_arbitrage_providers.py -v"""

import sys
from pathlib import Path

# Ensure project root is on path
root = Path(__file__).resolve().parent.parent
if str(root) not in sys.path:
    sys.path.insert(0, str(root))


def test_crypto_provider_fetches():
    """Crypto: detector runs and returns a list (may be empty if no arbitrage)."""
    from src.providers.crypto import CryptoArbProvider

    provider = CryptoArbProvider()
    opps = provider.fetch_opportunities()
    assert isinstance(opps, list)
    for o in opps[:3]:
        assert hasattr(o, "asset")
        assert hasattr(o, "net_profit_percent")
        assert hasattr(o, "buy_venue")
        assert hasattr(o, "sell_venue")


def test_stocks_provider_fetches():
    """Stocks: provider runs and returns a list (may be empty)."""
    from src.providers.stocks import StocksArbProvider

    provider = StocksArbProvider(symbols=["AAPL", "MSFT"])
    opps = provider.fetch_opportunities()
    assert isinstance(opps, list)
    for o in opps[:3]:
        assert hasattr(o, "asset")
        assert hasattr(o, "net_profit_percent")


def test_sports_provider_fetches():
    """Sports: provider runs and returns a list (may be empty)."""
    from src.providers.sports_arb import SportsArbProvider

    provider = SportsArbProvider(enabled_sources=["bovada", "es"], min_profit_percent=0.1)
    opps = provider.fetch_opportunities()
    assert isinstance(opps, list)
    for o in opps[:3]:
        assert hasattr(o, "asset")
        assert hasattr(o, "net_profit_percent")


def test_arbitrage_detector_direct():
    """ArbitrageDetector: scan_opportunities returns list of dicts."""
    from src.arbitrage.detector import ArbitrageDetector

    config = {
        "binance": {"enabled": True, "ccxt_id": "binance", "fees": {"taker": 0.001}},
        "kraken": {"enabled": True, "ccxt_id": "kraken", "fees": {"taker": 0.0026}},
    }
    detector = ArbitrageDetector(
        exchanges_config=config,
        trading_pairs=["BTC/USDT"],
        min_spread_percent=0.1,
        include_fees=True,
    )
    opps = detector.scan_opportunities()
    assert isinstance(opps, list)
    for o in opps[:3]:
        assert "pair" in o or "net_profit_percent" in o
        assert "buy_exchange" in o or "buy_venue" in o or "pair" in o
