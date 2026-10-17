"""Alpaca execution adapter (paper trading by default)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict

from src.integrations.alpaca_client import AlpacaClient


@dataclass(frozen=True)
class AlpacaOrderRequest:
    symbol: str
    notional_usd: float
    side: str  # buy/sell


class AlpacaExecutor:
    def __init__(self):
        self.client = AlpacaClient()

    def is_ready(self) -> bool:
        return self.client.is_configured()

    def place_order(self, req: AlpacaOrderRequest) -> Dict[str, Any]:
        if not self.is_ready():
            raise RuntimeError("Alpaca not configured. Add keys in Settings.")
        return self.client.submit_notional_order(req.symbol, req.notional_usd, req.side)

    def emergency_exit(self) -> Dict[str, Any]:
        if not self.is_ready():
            return {"success": False, "message": "Alpaca not configured."}
        closed = self.client.close_all_positions()
        return {"success": True, "closed_positions": closed}

