"""The Odds API (the-odds-api.com) – requires API key, free tier available."""

from __future__ import annotations

import logging
from typing import List

from src.utils.http import safe_request
from src.utils.settings_store import get_key

from .base import EventOdds, OutcomeOdds, SportsOddsSource

_logger = logging.getLogger(__name__)

BASE = "https://api.the-odds-api.com/v4"


class TheOddsApiSource(SportsOddsSource):
    """Fetches odds from The Odds API (the-odds-api.com). Use oddsFormat=decimal."""

    def get_name(self) -> str:
        return "TheOddsAPI"

    def fetch_moneyline(self) -> List[EventOdds]:
        api_key = get_key("sports_the_odds_api")
        if not api_key:
            _logger.debug("The Odds API: no key configured")
            return []

        # Get in-season sports
        r = safe_request("GET", f"{BASE}/sports", params={"apiKey": api_key}, timeout=15)
        if not r or not r.ok:
            _logger.debug("The Odds API sports list failed: %s", r.status_code if r else "no response")
            return []
        try:
            sports = r.json()
        except Exception as e:
            _logger.debug("The Odds API sports parse failed: %s", e)
            return []

        # Only main leagues (avoid outrights and tiny leagues)
        sport_keys = [
            s["key"] for s in sports
            if isinstance(s, dict)
            and s.get("active") is True
            and s.get("has_outrights") is False
            and s.get("key") in (
                "americanfootball_nfl",
                "americanfootball_ncaaf",
                "basketball_nba",
                "basketball_ncaab",
                "icehockey_nhl",
                "soccer_epl",
                "soccer_usa_mls",
            )
        ][:6]  # limit to avoid quota

        out: List[EventOdds] = []
        for sport_key in sport_keys:
            r2 = safe_request(
                "GET",
                f"{BASE}/sports/{sport_key}/odds",
                params={
                    "apiKey": api_key,
                    "regions": "us",
                    "markets": "h2h",
                    "oddsFormat": "decimal",
                },
                timeout=12,
            )
            if not r2 or not r2.ok:
                continue
            try:
                events = r2.json()
            except Exception:
                continue
            sport_title = next((s.get("title", sport_key) for s in sports if s.get("key") == sport_key), sport_key)
            for ev in events:
                if not isinstance(ev, dict):
                    continue
                home_team = ev.get("home_team") or ""
                away_team = ev.get("away_team") or ""
                commence = ev.get("commence_time") or ""
                event_id = ev.get("id") or f"{sport_key}_{home_team}_{away_team}"
                for book in ev.get("bookmakers") or []:
                    book_name = book.get("title") or book.get("key") or "unknown"
                    for market in book.get("markets") or []:
                        if market.get("key") != "h2h":
                            continue
                        outcomes = market.get("outcomes") or []
                        ml: List[OutcomeOdds] = []
                        for o in outcomes:
                            name = (o.get("name") or "").strip()
                            price = float(o.get("price") or 0)
                            if name == home_team:
                                ml.append(OutcomeOdds("home", price))
                            elif name == away_team:
                                ml.append(OutcomeOdds("away", price))
                            else:
                                ml.append(OutcomeOdds("draw", price))
                        if ml:
                            out.append(
                                EventOdds(
                                    source=book_name,
                                    sport=sport_key,
                                    league=sport_title,
                                    event_id=event_id,
                                    start_time=commence,
                                    home=home_team,
                                    away=away_team,
                                    moneyline=ml,
                                )
                            )
                    break  # one market per book
        return out
