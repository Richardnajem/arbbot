"""Quick test script to verify ArbBot components work."""
import sys
from pathlib import Path

# Add project root to path
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root))

def test_imports():
    """Test all critical imports."""
    print("Testing imports...")
    try:
        from src.models.opportunity import Opportunity, OpportunityCategory
        from src.providers.crypto import CryptoArbProvider
        from src.providers.stocks import StocksArbProvider
        from src.providers.sports import SportsSurebetProvider
        from src.utils.settings_store import load_keys, save_keys
        print("[OK] All imports successful")
        return True
    except Exception as e:
        print(f"[FAIL] Import failed: {e}")
        return False

def test_providers():
    """Test provider initialization."""
    print("\nTesting providers...")
    try:
        from src.providers.crypto import CryptoArbProvider
        from src.providers.stocks import StocksArbProvider
        from src.providers.sports import SportsSurebetProvider
        crypto = CryptoArbProvider()
        stocks = StocksArbProvider()
        sports = SportsSurebetProvider()
        print("[OK] All providers initialized")
        return True
    except Exception as e:
        print(f"[FAIL] Provider init failed: {e}")
        return False

def test_models():
    """Test opportunity model."""
    print("\nTesting models...")
    try:
        from src.models.opportunity import Opportunity
        d = {
            "pair": "BTC/USDT",
            "buy_exchange": "binance",
            "sell_exchange": "kraken",
            "buy_price": 50000,
            "sell_price": 50100,
            "net_profit_percent": 0.2,
            "spread_percent": 0.2,
            "timestamp": "2026-01-01T12:00:00",
        }
        opp = Opportunity.from_crypto_dict(d)
        assert opp.asset == "BTC/USDT"
        assert opp.buy_venue == "binance"
        print("[OK] Model conversion works")
        return True
    except Exception as e:
        print(f"[FAIL] Model test failed: {e}")
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("ArbBot Component Tests")
    print("=" * 50)
    
    results = [
        test_imports(),
        test_providers(),
        test_models(),
    ]
    
    print("\n" + "=" * 50)
    if all(results):
        print("[SUCCESS] All tests passed!")
        sys.exit(0)
    else:
        print("[FAILURE] Some tests failed")
        sys.exit(1)
