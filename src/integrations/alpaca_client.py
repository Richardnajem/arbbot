"""Alpaca client wrapper (paper trading by default).

Uses `alpaca-py` (TradingClient). This is intentionally thin so the rest of the app
doesn't depend on Alpaca internals.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Dict, Optional

from src.utils.settings_store import get_key

_logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class AlpacaConfig:
    api_key: str
    api_secret: str
    base_url: str


def load_alpaca_config() -> AlpacaConfig | None:
    k = get_key("stocks_alpaca_api_key")
    s = get_key("stocks_alpaca_api_secret")
    base = get_key("stocks_alpaca_base_url") or "https://paper-api.alpaca.markets"
    if not k or not s:
        return None
    return AlpacaConfig(api_key=k, api_secret=s, base_url=base)


class AlpacaClient:
    def __init__(self, cfg: AlpacaConfig | None = None):
        self.cfg = cfg or load_alpaca_config()
        self._rest = None

    def is_configured(self) -> bool:
        return bool(self.cfg and self.cfg.api_key and self.cfg.api_secret and self.cfg.base_url)

    def _ensure(self):
        if self._rest is not None:
            return self._rest
        if not self.cfg:
            raise RuntimeError("Alpaca is not configured. Add keys in Settings.")
        try:
            from alpaca.trading.client import TradingClient

            paper = "paper" in (self.cfg.base_url or "").lower()
            # alpaca-py doesn't take base_url for paper in all versions; use paper flag.
            self._rest = TradingClient(self.cfg.api_key, self.cfg.api_secret, paper=paper)
            return self._rest
        except Exception as e:
            raise RuntimeError(f"Failed to initialize Alpaca client: {e}") from e

    def account(self) -> Dict[str, Any]:
        rest = self._ensure()
        a = rest.get_account()
        try:
            return a.model_dump()  # pydantic
        except Exception:
            return dict(a)

    def submit_notional_order(
        self,
        symbol: str,
        notional_usd: float,
        side: str,
        *,
        type: str = "market",
        time_in_force: str = "day",
    ) -> Dict[str, Any]:
        rest = self._ensure()
        from alpaca.trading.requests import MarketOrderRequest
        from alpaca.trading.enums import OrderSide, TimeInForce

        req = MarketOrderRequest(
            symbol=symbol,
            notional=float(notional_usd),
            side=OrderSide.BUY if side.lower() == "buy" else OrderSide.SELL,
            time_in_force=TimeInForce.DAY if time_in_force.lower() == "day" else TimeInForce.GTC,
        )
        o = rest.submit_order(req)
        try:
            return o.model_dump()
        except Exception:
            return dict(o)

    def close_all_positions(self) -> list[Dict[str, Any]]:
        rest = self._ensure()
        out = rest.close_all_positions(cancel_orders=True) or []
        results = []
        for x in out:
            try:
                results.append(x.model_dump())
            except Exception:
                results.append(dict(x))
        return results

