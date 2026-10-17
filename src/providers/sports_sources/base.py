"""Sports odds sources (no-key where possible).

These sources fetch public data and can be brittle (site changes, rate limits).
Each source should fail fast, return [] on issues, and provide a health status.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass(frozen=True)
class OutcomeOdds:
    outcome: str  # e.g. "home", "away", "draw"
    price_decimal: float


@dataclass(frozen=True)
class EventOdds:
    source: str  # bookmaker/source name
    sport: str
    league: str
    event_id: str
    start_time: str  # iso if possible
    home: str
    away: str
    # Moneyline outcomes in decimal odds. For 2-way markets: home/away. For 3-way: home/draw/away.
    moneyline: List[OutcomeOdds]


class SportsOddsSource:
    """Base interface for odds sources."""

    def get_name(self) -> str:
        return self.__class__.__name__

    def fetch_moneyline(self) -> List[EventOdds]:
        """Return a list of EventOdds (moneyline only)."""
        raise NotImplementedError

