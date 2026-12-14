"""The sports tab is demo only: no execution path may send an order for it."""

import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
if str(root) not in sys.path:
    sys.path.insert(0, str(root))

from src.trading.orchestrator import TradingOrchestrator


def test_sports_opportunity_is_refused_even_in_live_mode(monkeypatch):
    orch = TradingOrchestrator({"execution_mode": "alpaca_paper"})
    called = {"order": 0}

    def fake_place(*_args, **_kwargs):
        called["order"] += 1
        return {"id": "should-not-happen"}

    monkeypatch.setattr(orch._alpaca, "place_order", fake_place)
    out = orch.execute_arbitrage(
        {
            "event": "Team A vs Team B",
            "buy_book": "Bookmaker A",
            "sell_book": "Bookmaker B",
            "buy_odds": 2.1,
            "sell_odds": 2.2,
            "asset_class": "sports",
        },
        dry_run=False,
    )
    assert out["success"] is False
    assert out["sports_demo"] is True
    assert called["order"] == 0


def test_odds_alone_mark_it_as_sports():
    orch = TradingOrchestrator()
    out = orch.execute_arbitrage({"\u0062uy_odds": 1.9, "sell_odds": 2.0}, dry_run=False)
    assert out["success"] is False
    assert out["sports_demo"] is True
