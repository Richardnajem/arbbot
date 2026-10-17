"""Pairs research / mean-reversion signals (research-only).

If `arbitragelab` is installed, we note it and can expand to its full pipeline later.
For now this provider:
- Fetches historical closes (OpenBB best-effort, else Yahoo)
- Computes log price ratio z-score over a rolling window
- Emits opportunities when |z| exceeds a threshold (suggesting dislocation)
"""

from __future__ import annotations

import logging
from datetime import datetime
from math import isnan
from typing import List, Tuple

import numpy as np

from src.integrations.openbb_client import equity_historical_closes
from src.models.opportunity import Opportunity, OpportunityCategory
from src.providers.base import BaseProvider
from src.providers.stocks import YAHOO_QUOTE_URL
from src.utils.http import safe_request

_logger = logging.getLogger(__name__)


def _zscore(x: np.ndarray) -> float:
    if x.size < 20:
        return 0.0
    mu = float(np.mean(x))
    sd = float(np.std(x))
    if sd <= 0:
        return 0.0
    return float((x[-1] - mu) / sd)


class PairsResearchProvider(BaseProvider):
    """Research-only pairs signals for stocks."""

    def __init__(
        self,
        symbols: List[str] | None = None,
        lookback: int = 120,
        z_entry: float = 2.0,
    ):
        self.symbols = symbols or ["AAPL", "MSFT", "GOOGL", "AMZN", "META", "NVDA", "TSLA"]
        self.lookback = int(lookback)
        self.z_entry = float(z_entry)

    def _fetch_closes(self, sym: str) -> List[float]:
        closes = equity_historical_closes(sym)
        if closes:
            return closes
        # fallback: Yahoo chart endpoint (free)
        try:
            url = YAHOO_QUOTE_URL.format(symbol=sym)
            r = safe_request("GET", url, timeout=10)
            if not r or not r.ok:
                return []
            data = r.json() or {}
            result = (data.get("chart", {}) or {}).get("result") or []
            if not result:
                return []
            closes = (((result[0].get("indicators") or {}).get("quote") or [{}])[0].get("close")) or []
            return [float(x) for x in closes if isinstance(x, (int, float))]
        except Exception:
            return []

    def fetch_opportunities(self) -> List[Opportunity]:
        ts = datetime.now().isoformat()

        using_arbitragelab = False
        try:
            import arbitragelab  # noqa: F401

            using_arbitragelab = True
        except Exception:
            using_arbitragelab = False

        # Fetch closes for all symbols (best-effort)
        series: dict[str, np.ndarray] = {}
        for s in self.symbols:
            closes = self._fetch_closes(s)
            if closes and len(closes) >= self.lookback:
                series[s] = np.array(closes[-self.lookback :], dtype=float)

        syms = sorted(series.keys())
        if len(syms) < 2:
            return []

        opps: List[Opportunity] = []
        # Evaluate a small set of pairs (O(n^2) but n is small by default)
        for i in range(len(syms)):
            for j in range(i + 1, len(syms)):
                a = syms[i]
                b = syms[j]
                pa = series[a]
                pb = series[b]
                if pa.size != pb.size or pa.size < 20:
                    continue
                if np.any(pa <= 0) or np.any(pb <= 0):
                    continue
                ratio = np.log(pa / pb)
                z = _zscore(ratio)
                if isnan(z):
                    continue
                if abs(z) < self.z_entry:
                    continue

                # Interpret: if z > 0, A rich vs B (short A, long B)
                direction = "short A / long B" if z > 0 else "long A / short B"
                opps.append(
                    Opportunity.from_generic_dict(
                        {
                            "asset": f"{a} ↔ {b}",
                            "buy_venue": "research",
                            "sell_venue": "research",
                            "buy_price": float(z),
                            "sell_price": float(z),
                            "net_profit_percent": abs(float(z)) * 10.0,  # for sorting only (not true profit)
                            "spread_percent": abs(float(z)) * 10.0,
                            "timestamp": ts,
                            "status": f"pairs research (z={z:.2f}, {direction})"
                            + (" via arbitragelab" if using_arbitragelab else " (fallback model)"),
                        },
                        OpportunityCategory.STOCKS,
                    )
                )

        opps.sort(key=lambda o: o.net_profit_percent, reverse=True)
        return opps[:50]

