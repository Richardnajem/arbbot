"""Trading orchestrator - coordinates execution across exchanges.

When trial mode is on (default), only simulates; no real orders.
"""

import logging
import time
from typing import Any, Dict, List

from src.utils.settings_store import get_trial_mode
from src.utils.settings_store import get_arbitrage_settings
from src.trading.executors.alpaca_executor import AlpacaExecutor, AlpacaOrderRequest

_logger = logging.getLogger(__name__)


class TradingOrchestrator:
    """Orchestrates arbitrage execution across venues. Respects trial mode (fake money)."""

    def __init__(self, config: Dict[str, Any] | None = None):
        self.config = config or {}
        self.logger = _logger
        self._alpaca = AlpacaExecutor()

    @staticmethod
    def _is_sports(opportunity: Dict[str, Any]) -> bool:
        """Sports opportunities carry odds, not a tradeable symbol."""
        kind = str(
            opportunity.get("asset_class")
            or opportunity.get("category")
            or opportunity.get("kind")
            or opportunity.get("domain")
            or ""
        ).lower()
        if kind in {"sports", "sport", "sports_betting", "sportsbet", "sportsbook"}:
            return True
        return "buy_odds" in opportunity or "sell_odds" in opportunity

    def execute_arbitrage(self, opportunity: Dict[str, Any], dry_run: bool | None = None) -> Dict[str, Any]:
        """Execute or simulate an arbitrage opportunity. Uses trial mode from Settings when dry_run is None."""
        # Sports is a demo feed. It must never reach an execution endpoint, even
        # with trial mode off: there is no order to place, only odds to compare.
        if self._is_sports(opportunity):
            self.logger.info("Orchestrator: refused a sports opportunity (demo only)")
            return {
                "success": False,
                "sports_demo": True,
                "message": "Sports is demo only. No order was sent.",
            }
        use_dry = dry_run if dry_run is not None else get_trial_mode()
        self.logger.info("Orchestrator: execute_arbitrage (stub, trial_mode=%s, dry_run=%s)", get_trial_mode(), use_dry)
        if use_dry:
            # Trial-mode latency simulator: assume real-world delay before fills.
            latency_ms = int(get_arbitrage_settings().get("trial_latency_ms", 200))
            time.sleep(max(0, latency_ms) / 1000.0)
            return {
                "success": False,
                "dry_run": use_dry,
                "trial_mode": get_trial_mode(),
                "message": "Simulated – no real order (trial mode on). Includes latency simulation.",
            }

        # Live execution path (paper brokerage)
        mode = (self.config.get("execution_mode") or "alpaca_paper").lower()
        if mode.startswith("alpaca"):
            if not self._alpaca.is_ready():
                return {"success": False, "mode": mode, "message": "Alpaca not configured. Add keys in Settings."}
            symbol = (opportunity.get("asset") or opportunity.get("symbol") or "").strip()
            notional = float(opportunity.get("notional_usd") or opportunity.get("amount_usd") or 0.0)
            side = (opportunity.get("side") or "buy").lower()
            if not symbol or notional <= 0:
                return {
                    "success": False,
                    "mode": mode,
                    "message": "Missing symbol/notional for Alpaca execution. Provide `asset` (e.g. AAPL) and `notional_usd`.",
                }
            try:
                order = self._alpaca.place_order(AlpacaOrderRequest(symbol=symbol, notional_usd=notional, side=side))
                return {"success": True, "mode": mode, "order": order}
            except Exception as e:
                return {"success": False, "mode": mode, "message": str(e)}

        return {"success": False, "mode": mode, "message": "Execution mode not supported yet."}

    def get_status(self) -> Dict[str, Any]:
        """Return orchestrator status."""
        return {"status": "idle", "message": "Orchestrator stub"}
