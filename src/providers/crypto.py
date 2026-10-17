"""Crypto arbitrage provider using CCXT and existing ArbitrageDetector."""

import logging
from pathlib import Path
from typing import List

from ..arbitrage.detector import ArbitrageDetector
from ..marketdata.streaming import CryptoStreamManager
from ..models.opportunity import Opportunity
from ..utils.config import Config
from ..utils.settings_store import get_arbitrage_settings
from .base import BaseProvider

_logger = logging.getLogger(__name__)


def _resolve_config_path() -> str:
    """Resolve config path from cwd or package location."""
    cwd = Path.cwd()
    for candidate in [cwd / "config" / "config.yaml", cwd.parent / "config" / "config.yaml"]:
        if candidate.exists():
            return str(candidate)
    return str(cwd / "config" / "config.yaml")


class CryptoArbProvider(BaseProvider):
    """Fetches crypto arbitrage opportunities via CCXT. Uses Settings for min spread & pairs when set."""

    _stream_mgr: CryptoStreamManager | None = None

    def __init__(
        self,
        config_path: str | None = None,
        exchanges_config: dict | None = None,
        trading_pairs: list | None = None,
    ):
        self._detector = None
        self._config_path = config_path
        self._exchanges_config = exchanges_config
        self._trading_pairs = trading_pairs

    def _ensure_detector(self) -> ArbitrageDetector:
        if self._detector is not None:
            return self._detector
        try:
            arb = get_arbitrage_settings()
            if self._exchanges_config is not None and self._trading_pairs is not None:
                exc_cfg = self._exchanges_config
                pairs = self._trading_pairs
            else:
                try:
                    cfg = Config(_resolve_config_path())
                    exc_cfg = (cfg.exchanges.get("exchanges", {}) if isinstance(cfg.exchanges, dict) else {}) or {}
                    pairs = arb.get("trading_pairs") or cfg.get("arbitrage.trading_pairs") or ["BTC/USDT", "ETH/USDT", "SOL/USDT"]
                except (FileNotFoundError, Exception) as e:
                    _logger.warning("Config load failed, using defaults: %s", e)
                    exc_cfg = {
                        "binance": {"enabled": True, "ccxt_id": "binance", "fees": {"taker": 0.001}},
                        "kraken": {"enabled": True, "ccxt_id": "kraken", "fees": {"taker": 0.0026}},
                    }
                    pairs = arb.get("trading_pairs") or ["BTC/USDT", "ETH/USDT", "SOL/USDT"]
            min_spread = arb.get("min_spread_percent", 0.2)
            include_fees = arb.get("include_fees", True)
            self._detector = ArbitrageDetector(
                exchanges_config=exc_cfg,
                trading_pairs=pairs,
                min_spread_percent=min_spread,
                include_fees=include_fees,
            )
            return self._detector
        except Exception as e:
            _logger.warning("Could not initialize CryptoArbProvider: %s", e)
            raise

    def fetch_opportunities(self) -> List[Opportunity]:
        try:
            detector = self._ensure_detector()
            arb = get_arbitrage_settings()
            pairs = self._trading_pairs or arb.get("trading_pairs") or detector.trading_pairs

            use_ws = bool(arb.get("crypto_use_websocket", True))
            depth_check = bool(arb.get("crypto_depth_check", False))
            show_all = bool(arb.get("show_all_opportunities", True))
            max_position_usd = float(arb.get("crypto_max_position_usd", 250))
            min_depth_usd = float(arb.get("crypto_min_depth_usd", 100))
            orderbook_limit = int(arb.get("crypto_orderbook_limit", 20))

            # When user wants "see everything", don't filter by min spread here.
            if show_all:
                detector.min_spread_percent = -100.0

            prices_by_pair: dict = {}

            # Start a background WebSocket stream (free) to reduce REST polling latency.
            if use_ws and CryptoArbProvider._stream_mgr is None:
                try:
                    CryptoArbProvider._stream_mgr = CryptoStreamManager(pairs)
                    CryptoArbProvider._stream_mgr.start()
                except Exception as e:
                    _logger.warning("WS stream manager failed to start (falling back to REST): %s", e)
                    CryptoArbProvider._stream_mgr = None

            binance_quotes = {}
            if use_ws and CryptoArbProvider._stream_mgr is not None:
                binance_quotes = CryptoArbProvider._stream_mgr.get_binance_quotes() or {}

            # Build per-pair price maps.
            for pair in pairs:
                pair_prices = {}

                # Binance from WS cache when available (exchange key in config commonly "binance")
                bq = binance_quotes.get(pair)
                if bq and bq.get("bid") and bq.get("ask"):
                    pair_prices["binance"] = {
                        "bid": float(bq["bid"]),
                        "ask": float(bq["ask"]),
                        "timestamp": int(bq.get("timestamp") or 0),
                    }

                # Other exchanges (and Binance fallback) via ccxt REST
                for exc_name, exc in detector.exchanges.items():
                    if exc_name in pair_prices:
                        continue
                    try:
                        ticker = exc.fetch_ticker(pair)
                        if ticker and ticker.get("bid") and ticker.get("ask"):
                            pair_prices[exc_name] = {
                                "bid": float(ticker["bid"]),
                                "ask": float(ticker["ask"]),
                                "last": float(ticker.get("last") or ticker["bid"]),
                                "volume": float(ticker.get("baseVolume") or 0),
                                "timestamp": int(ticker.get("timestamp") or 0),
                            }
                    except Exception:
                        continue

                if len(pair_prices) >= 2:
                    prices_by_pair[pair] = pair_prices

            raw = detector.scan_opportunities_with_prices(
                prices_by_pair,
                depth_check=depth_check,
                max_position_usd=max_position_usd,
                min_depth_usd=min_depth_usd,
                orderbook_limit=orderbook_limit,
            )
            return [Opportunity.from_crypto_dict(d) for d in raw]
        except Exception as e:
            _logger.warning("Crypto fetch failed: %s", e)
            return []
