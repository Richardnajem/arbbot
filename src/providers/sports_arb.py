"""Sports arbitrage aggregator (surebets) from multiple free/no-key sources."""

from __future__ import annotations

import logging
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Iterable, List, Tuple

from src.models.opportunity import Opportunity
from src.providers.base import BaseProvider

from .sports_sources.base import EventOdds, OutcomeOdds
from .sports_sources.bovada import BovadaSource
from .sports_sources.espn import EspnSource
from .sports_sources.the_odds_api import TheOddsApiSource
from .sports_sources.api_stubs import (
    OddsApiIoSource,
    OddsPapiSource,
    SportsbookApiRapidApiSource,
    SportApisComSource,
    SportApiNetSource,
    ApiFootballSource,
)

_logger = logging.getLogger(__name__)


def _norm_team(s: str) -> str:
    return " ".join((s or "").lower().replace("&", "and").split())


class SportsArbProvider(BaseProvider):
    """Aggregates multiple sources and computes sports opportunities.

    Priority is true surebets (risk-free). If none are present for an event,
    we fall back to the best cross-book spread (not risk-free) so the user
    still sees high-variance opportunities to investigate.
    """

    def __init__(self, enabled_sources: List[str] | None = None, min_profit_percent: float = 0.25):
        self.min_profit_percent = min_profit_percent
        self.sources = self._build_sources(enabled_sources)

    def _build_sources(self, enabled: List[str] | None):
        all_sources = {
            "bovada": BovadaSource(),
            "bodog": BovadaSource("https://www.bodog.eu"),
            "es": EspnSource(),
            "the_odds_api": TheOddsApiSource(),
            "odds_api_io": OddsApiIoSource(),
            "oddspapi": OddsPapiSource(),
            "sportsbookapi_rapidapi": SportsbookApiRapidApiSource(),
            "sportapis_com": SportApisComSource(),
            "sportapi_net": SportApiNetSource(),
            "api_football": ApiFootballSource(),
        }
        if not enabled:
            return list(all_sources.values())
        out = []
        for k, src in all_sources.items():
            if k in enabled:
                out.append(src)
        return out or list(all_sources.values())

    def fetch_opportunities(self) -> List[Opportunity]:
        ts = datetime.now().isoformat()

        events: List[EventOdds] = []
        per_source_counts: Dict[str, int] = defaultdict(int)
        for src in self.sources:
            try:
                src_events = src.fetch_moneyline()
                events.extend(src_events)
                per_source_counts[src.get_name()] += len(src_events)
            except Exception as e:
                _logger.debug("Sports source failed (%s): %s", src.get_name(), e)

        if not events:
            return []

        # Group events by normalized teams + start_time bucket
        grouped: Dict[str, List[EventOdds]] = defaultdict(list)
        for e in events:
            key = self._event_key(e)
            grouped[key].append(e)

        opportunities: List[Opportunity] = []
        surebet_count = 0
        spread_only_count = 0
        for key, group in grouped.items():
            best = self._best_odds(group)
            if not best:
                continue

            computed = self._compute(best)
            is_surebet = computed is not None
            if is_surebet:
                profit_pct, stakes = computed
                surebet_count += 1
            else:
                # Fall back to spread-only opportunities: highest vs lowest odds
                odds = [v[1] for v in best.values()]
                low = min(odds)
                high = max(odds)
                if low <= 0 or high <= 0:
                    continue
                profit_pct = (high / low - 1.0) * 100.0
                stakes = {}
                spread_only_count += 1

            if profit_pct < self.min_profit_percent:
                continue

            # Build a display-friendly "event"
            sample = group[0]
            outcome_summary = ", ".join([f"{out}:{best[out][0]}@{best[out][1]:.2f}" for out in sorted(best.keys())])
            opportunities.append(
                Opportunity.from_sports_dict(
                    {
                        "event": f"{sample.home} vs {sample.away} ({sample.league})",
                        "buy_book": best[list(best.keys())[0]][0],
                        "sell_book": best[list(best.keys())[-1]][0],
                        "buy_odds": min(v[1] for v in best.values()),
                        "sell_odds": max(v[1] for v in best.values()),
                        "profit_percent": profit_pct,
                        "timestamp": ts,
                        "status": ("surebet" if is_surebet else "spread_only (not risk-free)") + f" ({outcome_summary})",
                        "raw": {
                            "best": best,
                            "stakes_percent": stakes,
                            "event_key": key,
                            "surebet": is_surebet,
                        },
                    }
                )
            )

        opportunities.sort(key=lambda o: o.net_profit_percent, reverse=True)
        return opportunities[:200]

    def _event_key(self, e: EventOdds) -> str:
        # Start time varies by format; bucket by date prefix to reduce mismatch.
        start = (e.start_time or "")[:10]
        return f"{e.sport}|{e.league}|{_norm_team(e.home)}|{_norm_team(e.away)}|{start}"

    def _best_odds(self, group: List[EventOdds]) -> Dict[str, Tuple[str, float]]:
        # outcome -> (source, odds)
        best: Dict[str, Tuple[str, float]] = {}
        for ev in group:
            for o in ev.moneyline:
                out = o.outcome
                if out not in ["home", "away", "draw"]:
                    continue
                cur = best.get(out)
                if cur is None or o.price_decimal > cur[1]:
                    best[out] = (ev.source, o.price_decimal)
        # need at least home/away
        if "home" not in best or "away" not in best:
            return {}
        return best

    def _compute(self, best: Dict[str, Tuple[str, float]]):
        inv_sum = 0.0
        for _, odds in best.values():
            if odds <= 1.0:
                return None
            inv_sum += 1.0 / odds
        if inv_sum >= 1.0:
            return None
        profit_pct = (1.0 / inv_sum - 1.0) * 100.0
        stakes = {out: (1.0 / odds) / inv_sum * 100.0 for out, (_, odds) in best.items()}
        return profit_pct, stakes

