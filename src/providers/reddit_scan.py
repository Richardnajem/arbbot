"""Reddit scanning for opportunity leads (free via RSS; no auth).

This is *lead generation*, not executable arb detection:
- Pulls recent posts from selected subreddits
- Filters by keywords
"""

from __future__ import annotations

import logging
import re
from datetime import datetime
from typing import Iterable, List

from src.models.opportunity import Opportunity, OpportunityCategory
from src.providers.base import BaseProvider
from src.utils.http import safe_request

_logger = logging.getLogger(__name__)


def _extract_titles_from_rss(xml_text: str) -> List[str]:
    # quick + safe: regex titles from RSS items (avoid heavy parsers)
    titles = re.findall(r"<title><!\[CDATA\[(.*?)\]\]></title>", xml_text, flags=re.IGNORECASE | re.DOTALL)
    # First <title> is feed title; drop it
    if titles:
        titles = titles[1:]
    return [re.sub(r"\s+", " ", t).strip() for t in titles if t and t.strip()]


class RedditOpportunitiesProvider(BaseProvider):
    def __init__(
        self,
        subreddits: Iterable[str] | None = None,
        keywords: Iterable[str] | None = None,
    ):
        self.subreddits = list(subreddits or ["CryptoCurrency", "cryptomarkets", "stocks", "options", "Sportsbook"])
        self.keywords = [k.lower() for k in (keywords or ["arbitrage", "arb", "mispriced", "spread", "odds", "funding", "basis"])]

    def fetch_opportunities(self) -> List[Opportunity]:
        ts = datetime.now().isoformat()
        opps: List[Opportunity] = []
        for sub in self.subreddits:
            try:
                url = f"https://www.reddit.com/r/{sub}/new/.rss"
                r = safe_request("GET", url, headers={"User-Agent": "ArbBot/1.0"}, timeout=15)
                if not r or not r.ok or not r.text:
                    continue
                titles = _extract_titles_from_rss(r.text)
                for t in titles[:60]:
                    low = t.lower()
                    if not any(k in low for k in self.keywords):
                        continue
                    # keep it short in the table
                    asset = (t[:90] + "…") if len(t) > 90 else t
                    opps.append(
                        Opportunity.from_generic_dict(
                            {
                                "asset": asset,
                                "buy_venue": f"reddit:r/{sub}",
                                "sell_venue": "manual research",
                                "buy_price": 0.0,
                                "sell_price": 0.0,
                                "net_profit_percent": 0.0,
                                "spread_percent": 0.0,
                                "timestamp": ts,
                                "status": "lead – reddit keyword match (not validated)",
                            },
                            OpportunityCategory.GENERIC,
                        )
                    )
            except Exception as e:
                _logger.error("Reddit scan failed for r/%s: %s", sub, e)
        return opps[:200]

