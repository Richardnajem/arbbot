"""Sports betting surebet provider - demo by default, key-based when configured."""

import logging
import random
from datetime import datetime
from typing import List

from ..models.opportunity import Opportunity
from .base import BaseProvider

_logger = logging.getLogger(__name__)

# Demo events for no-key mode
DEMO_EVENTS = [
    ("Team A vs Team B", "Soccer", [2.10, 2.05, 2.15]),
    ("Team C vs Team D", "Basketball", [1.95, 2.00, 1.98]),
    ("Match X vs Y", "Tennis", [2.20, 2.18, 2.25]),
]


class SportsSurebetProvider(BaseProvider):
    """Calculates surebets from multi-book odds. Demo feed by default."""

    def __init__(self, api_key: str | None = None):
        self.api_key = api_key

    def _compute_surebet(self, odds: List[float]) -> List[dict] | None:
        """Check if odds imply a surebet. Returns stake allocation or None."""
        if len(odds) < 2:
            return None
        inv_sum = sum(1 / o for o in odds)
        if inv_sum >= 1.0:
            return None
        profit_pct = (1 / inv_sum - 1) * 100
        stakes = [(1 / o) / inv_sum for o in odds]
        return [
            {"odds": o, "stake_pct": s * 100}
            for o, s in zip(odds, stakes)
        ]

    def _demo_opportunities(self) -> List[Opportunity]:
        """Generate demo surebets for UI testing."""
        opps: List[Opportunity] = []
        ts = datetime.now().isoformat()
        books = ["Bookmaker A", "Bookmaker B", "Bookmaker C"]
        for event, sport, base_odds in DEMO_EVENTS:
            # Slight random skew to sometimes create "surebet"
            odds = [o * (0.98 + random.random() * 0.06) for o in base_odds]
            result = self._compute_surebet(odds)
            if result:
                profit_pct = (1 / sum(1 / o for o in odds) - 1) * 100
                opps.append(
                    Opportunity.from_sports_dict(
                        {
                            "event": f"{event} ({sport})",
                            "buy_book": books[0],
                            "sell_book": books[1],
                            "buy_odds": odds[0],
                            "sell_odds": odds[1],
                            "profit_percent": profit_pct,
                            "timestamp": ts,
                            "status": "demo",
                        }
                    )
                )
            else:
                # Still show a "best spread" style opportunity for demo
                best = min(odds)
                worst = max(odds)
                if worst > best * 1.02:
                    opps.append(
                        Opportunity.from_sports_dict(
                            {
                                "event": f"{event} ({sport})",
                                "buy_book": books[odds.index(best)],
                                "sell_book": books[odds.index(worst)],
                                "buy_odds": best,
                                "sell_odds": worst,
                                "profit_percent": (worst / best - 1) * 100,
                                "timestamp": ts,
                                "status": "demo (no surebet)",
                            }
                        )
                    )
        return opps[:5]

    def fetch_opportunities(self) -> List[Opportunity]:
        if self.api_key:
            # TODO: integrate real odds API when key provided
            _logger.info("Sports API key set but real provider not yet wired")
        return self._demo_opportunities()
