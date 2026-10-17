"""Quick live check: run all arbitrage providers and print counts. Run from project root: python scripts/test_arbitrage_live.py"""

import os
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
if str(root) not in sys.path:
    sys.path.insert(0, str(root))
os.chdir(root)

try:
    # Ensure Windows console doesn't crash on unicode output
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
except Exception:
    pass


def main():
    print("ArbBot – live arbitrage check\n")

    # Crypto
    try:
        from src.providers.crypto import CryptoArbProvider
        provider = CryptoArbProvider()
        opps = provider.fetch_opportunities()
        print(f"  Crypto:  {len(opps)} opportunities")
        for o in opps[:2]:
            print(f"    - {o.asset}: {o.buy_venue} -> {o.sell_venue}  net {o.net_profit_percent:.2f}%")
    except Exception as e:
        print(f"  Crypto:  ERROR – {e}")

    # Stocks
    try:
        from src.providers.stocks import StocksArbProvider
        provider = StocksArbProvider(symbols=["AAPL", "MSFT", "GOOGL"])
        opps = provider.fetch_opportunities()
        print(f"  Stocks:  {len(opps)} opportunities")
        for o in opps[:2]:
            print(f"    - {o.asset}: {o.buy_venue} -> {o.sell_venue}  net {o.net_profit_percent:.2f}%")
    except Exception as e:
        print(f"  Stocks:  ERROR – {e}")

    # Sports
    try:
        from src.providers.sports_arb import SportsArbProvider
        provider = SportsArbProvider(enabled_sources=["bovada", "es"], min_profit_percent=0.1)
        opps = provider.fetch_opportunities()
        print(f"  Sports:  {len(opps)} surebets")
        for o in opps[:2]:
            print(f"    – {o.asset[:50]}...  net {o.net_profit_percent:.2f}%")
    except Exception as e:
        print(f"  Sports:  ERROR – {e}")

    print("\nDone.")


if __name__ == "__main__":
    main()
