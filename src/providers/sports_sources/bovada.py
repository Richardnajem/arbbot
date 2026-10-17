"""Bovada public odds feed (no API key).

Endpoint pattern (public JSON):
  https://www.bovada.lv/services/sports/event/v2/events/A/description/{sport}/{league}

This is unofficial and may change.
"""

from __future__ import annotations

import json
import logging
from typing import List, Optional

from src.utils.http import safe_request

from .base import EventOdds, OutcomeOdds, SportsOddsSource

_logger = logging.getLogger(__name__)


class BovadaSource(SportsOddsSource):
    def __init__(self, base_url: str = "https://www.bovada.lv"):
        self.base_url = base_url.rstrip("/")

    def get_name(self) -> str:
        return f"Bovada({self.base_url.replace('https://', '')})"

    def fetch_moneyline(self) -> List[EventOdds]:
        # Keep it focused: a few popular leagues by default.
        feeds = [
            ("football", "nfl", "NFL"),
            ("basketball", "nba", "NBA"),
            ("hockey", "nhl", "NHL"),
            ("soccer", "soccer", "Soccer"),
            ("tennis", "tennis", "Tennis"),
        ]
        out: List[EventOdds] = []
        total_events = 0
        common_headers = {
            "Accept": "application/json",
            # Some CDNs/endpoints are picky about User-Agent; use a browser-like string.
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) ArbBot/1.0",
        }
        for sport_slug, league_slug, league_name in feeds:
            url = f"{self.base_url}/services/sports/event/v2/events/A/description/{sport_slug}/{league_slug}"
            # Bovada/Bodog are frequently blocked by region and may hard-close
            # connections, so we keep retries low for efficiency.
            r = safe_request("GET", url, timeout=10, retries=1, headers=common_headers)
            if not r or not r.ok:
                continue
            try:
                data = r.json()
            except Exception:
                try:
                    data = json.loads(r.text)
                except Exception:
                    continue
            parsed = self._parse_events(data, sport_slug, league_name)
            out.extend(parsed)
            total_events += len(parsed)

        # region agent log
        try:
            import json as _json
            import time as _t

            _log_path = r"c:\Users\richa\OneDrive\Desktop\AI\ArbBot\debug-797db3.log"
            with open(_log_path, "a", encoding="utf-8") as _f:
                _f.write(
                    _json.dumps(
                        {
                            "sessionId": "797db3",
                            "runId": "run1-initial",
                            "hypothesisId": "H2",
                            "location": "src/providers/sports_sources/bovada.py:fetch_moneyline",
                            "message": "bovada_fetch_summary",
                            "data": {
                                "base_url": self.base_url,
                                "total_events": total_events,
                            },
                            "timestamp": int(_t.time() * 1000),
                        }
                    )
                    + "\n"
                )
        except Exception:
            pass
        # endregion
        return out

    def _parse_events(self, data, sport: str, league: str) -> List[EventOdds]:
        results: List[EventOdds] = []
        # The response is typically a list of "events" groups. We defensively walk common shapes.
        groups = data if isinstance(data, list) else [data]
        for g in groups:
            events = g.get("events") if isinstance(g, dict) else None
            if not isinstance(events, list):
                continue
            for ev in events:
                try:
                    competitors = ev.get("competitors", [])
                    if len(competitors) < 2:
                        continue
                    home = competitors[0].get("name", "")
                    away = competitors[1].get("name", "")
                    start = ev.get("startTime") or ev.get("startTimeEpoch") or ""
                    event_id = str(ev.get("id") or ev.get("eventId") or f"{home}_vs_{away}_{start}")

                    # Moneyline is usually under displayGroups/markets/outcomes
                    ml = self._extract_moneyline(ev)
                    if not ml:
                        continue
                    results.append(
                        EventOdds(
                            source=self.get_name(),
                            sport=sport,
                            league=league,
                            event_id=event_id,
                            start_time=str(start),
                            home=home,
                            away=away,
                            moneyline=ml,
                        )
                    )
                except Exception as e:
                    _logger.debug("Bovada parse error: %s", e)
                    continue
        return results

    def _extract_moneyline(self, ev) -> Optional[List[OutcomeOdds]]:
        display_groups = ev.get("displayGroups") or []
        for dg in display_groups:
            markets = dg.get("markets") or []
            for m in markets:
                desc = (m.get("description") or m.get("key") or "").lower()
                # Match common moneyline labels
                if "moneyline" not in desc and "match winner" not in desc and "to win" not in desc:
                    continue
                outcomes = m.get("outcomes") or []
                parsed: List[OutcomeOdds] = []
                for o in outcomes:
                    name = (o.get("description") or o.get("name") or "").lower()
                    price = o.get("price") or {}
                    dec = price.get("decimal")
                    if dec is None:
                        # Sometimes 'price' is a number-like string
                        try:
                            dec = float(price)
                        except Exception:
                            dec = None
                    if not dec:
                        continue
                    if "draw" in name or "tie" in name:
                        outcome = "draw"
                    elif any(x in name for x in ["home", "1"]) and "away" not in name:
                        outcome = "home"
                    elif any(x in name for x in ["away", "2"]):
                        outcome = "away"
                    else:
                        # Fall back to mapping by team names not available here; keep raw label.
                        outcome = name[:24] or "outcome"
                    parsed.append(OutcomeOdds(outcome=outcome, price_decimal=float(dec)))
                # For 2-way markets require home/away. For 3-way allow draw too.
                if len(parsed) >= 2:
                    return parsed
        return None

