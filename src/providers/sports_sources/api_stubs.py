"""Stub sports odds sources for API-based providers. Return [] until implemented."""

from __future__ import annotations

import logging
from typing import List

from src.utils.settings_store import get_key

from .base import EventOdds, SportsOddsSource

_logger = logging.getLogger(__name__)


def _stub_fetch(key_name: str, source_label: str) -> List[EventOdds]:
    if not get_key(key_name):
        _logger.debug("%s: no API key configured", source_label)
        return []
    _logger.debug("%s: stub not yet implemented", source_label)
    return []


class OddsApiIoSource(SportsOddsSource):
    """Odds-API.io – stub; add key in Settings (sports_odds_api_io)."""
    def get_name(self) -> str:
        return "Odds-API.io"
    def fetch_moneyline(self) -> List[EventOdds]:
        return _stub_fetch("sports_odds_api_io", "Odds-API.io")


class OddsPapiSource(SportsOddsSource):
    """OddsPapi – stub; add key in Settings (sports_oddspapi)."""
    def get_name(self) -> str:
        return "OddsPapi"
    def fetch_moneyline(self) -> List[EventOdds]:
        return _stub_fetch("sports_oddspapi", "OddsPapi")


class SportsbookApiRapidApiSource(SportsOddsSource):
    """SportsbookAPI (RapidAPI) – stub; add key in Settings (sports_sportsbookapi_rapidapi)."""
    def get_name(self) -> str:
        return "SportsbookAPI(RapidAPI)"
    def fetch_moneyline(self) -> List[EventOdds]:
        return _stub_fetch("sports_sportsbookapi_rapidapi", "SportsbookAPI(RapidAPI)")


class SportApisComSource(SportsOddsSource):
    """SportAPIs.com – stub; add key in Settings (sports_sportapis_com)."""
    def get_name(self) -> str:
        return "SportAPIs.com"
    def fetch_moneyline(self) -> List[EventOdds]:
        return _stub_fetch("sports_sportapis_com", "SportAPIs.com")


class SportApiNetSource(SportsOddsSource):
    """SportsBetApi (sportapi.net) – stub; add key in Settings (sports_sportapi_net)."""
    def get_name(self) -> str:
        return "SportsBetApi(sportapi.net)"
    def fetch_moneyline(self) -> List[EventOdds]:
        return _stub_fetch("sports_sportapi_net", "SportsBetApi(sportapi.net)")


class ApiFootballSource(SportsOddsSource):
    """API-Football (api-football.com) – stub; add key in Settings (sports_api_football)."""
    def get_name(self) -> str:
        return "API-Football"
    def fetch_moneyline(self) -> List[EventOdds]:
        return _stub_fetch("sports_api_football", "API-Football")
