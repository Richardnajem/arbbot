"""ESPN public odds/lines feed (no API key).

Note: ESPN typically provides one set of odds/lines, not multiple books.
We still include it as an extra free signal/source.
"""

from __future__ import annotations

import logging
from typing import List, Optional

from src.utils.http import safe_request

from .base import EventOdds, OutcomeOdds, SportsOddsSource

_logger = logging.getLogger(__name__)


class EspnSource(SportsOddsSource):
    def get_name(self) -> str:
        return "ESPN"

    def fetch_moneyline(self) -> List[EventOdds]:
        feeds = [
            ("football", "nfl", "NFL"),
            ("basketball", "nba", "NBA"),
            ("hockey", "nhl", "NHL"),
            ("soccer", "eng.1", "EPL"),
            ("tennis", "atp", "ATP"),
        ]
        out: List[EventOdds] = []
        for sport, league, league_name in feeds:
            url = f"https://site.api.espn.com/apis/v2/sports/{sport}/{league}/scoreboard"
            r = safe_request("GET", url, timeout=12, headers={"Accept": "application/json"})
            if not r or not r.ok:
                continue
            try:
                data = r.json()
            except Exception:
                continue
            out.extend(self._parse_scoreboard(data, sport, league_name))
        return out

    def _parse_scoreboard(self, data, sport: str, league: str) -> List[EventOdds]:
        res: List[EventOdds] = []
        events = data.get("events", []) if isinstance(data, dict) else []
        for ev in events:
            try:
                event_id = str(ev.get("id", ""))
                start = ev.get("date", "")
                comps = (ev.get("competitions") or [])
                if not comps:
                    continue
                comp = comps[0]
                competitors = comp.get("competitors") or []
                if len(competitors) < 2:
                    continue
                home_team = next((c for c in competitors if c.get("homeAway") == "home"), competitors[0])
                away_team = next((c for c in competitors if c.get("homeAway") == "away"), competitors[1])
                home = ((home_team.get("team") or {}).get("displayName") or "")
                away = ((away_team.get("team") or {}).get("displayName") or "")

                odds = self._extract_moneyline(comp)
                if not odds:
                    continue
                res.append(
                    EventOdds(
                        source=self.get_name(),
                        sport=sport,
                        league=league,
                        event_id=event_id,
                        start_time=start,
                        home=home,
                        away=away,
                        moneyline=odds,
                    )
                )
            except Exception as e:
                _logger.debug("ESPN parse error: %s", e)
        return res

    def _extract_moneyline(self, comp) -> Optional[List[OutcomeOdds]]:
        odds = comp.get("odds") or []
        if not odds:
            return None
        o0 = odds[0]  # first provider/line
        # ESPN odds often uses American odds strings; we convert if present.
        home_american = o0.get("homeMoneyLine")
        away_american = o0.get("awayMoneyLine")
        if home_american is None or away_american is None:
            return None
        try:
            h_dec = self._american_to_decimal(float(home_american))
            a_dec = self._american_to_decimal(float(away_american))
            return [
                OutcomeOdds("home", h_dec),
                OutcomeOdds("away", a_dec),
            ]
        except Exception:
            return None

    def _american_to_decimal(self, american: float) -> float:
        if american == 0:
            return 0.0
        if american > 0:
            return 1.0 + (american / 100.0)
        return 1.0 + (100.0 / abs(american))

