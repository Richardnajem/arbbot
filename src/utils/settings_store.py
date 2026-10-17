"""Local API key storage. Not committed to git."""

import json
import sys
from pathlib import Path
from typing import Any, Dict

KEY_FILE = ".arbbot_secrets.json"
SETTINGS_FILE = ".arbbot_settings.json"

def _base_dir() -> Path:
    # When frozen, cwd may be the extraction dir; store next to the exe.
    if getattr(sys, "frozen", False):
        return Path(sys.executable).parent
    return Path.cwd()

def _secrets_path() -> Path:
    return _base_dir() / KEY_FILE


def _settings_path() -> Path:
    return _base_dir() / SETTINGS_FILE


def load_keys() -> Dict[str, str]:
    """Load API keys from local file. Returns empty dict if file missing."""
    p = _secrets_path()
    if not p.exists():
        return {}
    try:
        with open(p, "r") as f:
            data = json.load(f)
        return data.get("api_keys", {})
    except (json.JSONDecodeError, IOError):
        return {}


def save_keys(keys: Dict[str, str]) -> None:
    """Save API keys to local file. File is gitignored."""
    p = _secrets_path()
    data = {"api_keys": keys}
    with open(p, "w") as f:
        json.dump(data, f, indent=2)


def get_key(provider: str) -> str | None:
    return load_keys().get(provider)


def set_key(provider: str, value: str) -> None:
    keys = load_keys()
    keys[provider] = value
    save_keys(keys)


def remove_key(provider: str) -> None:
    keys = load_keys()
    keys.pop(provider, None)
    save_keys(keys)


def load_settings() -> Dict[str, Any]:
    """Load non-secret app settings from local file."""
    p = _settings_path()
    if not p.exists():
        return {}
    try:
        with open(p, "r") as f:
            return json.load(f) or {}
    except (json.JSONDecodeError, IOError):
        return {}


def save_settings(settings: Dict[str, Any]) -> None:
    """Save non-secret app settings locally."""
    p = _settings_path()
    with open(p, "w") as f:
        json.dump(settings, f, indent=2)


def get_setting(key: str, default: Any = None) -> Any:
    return load_settings().get(key, default)


def set_setting(key: str, value: Any) -> None:
    s = load_settings()
    s[key] = value
    save_settings(s)


def get_trial_mode() -> bool:
    """Trial mode = paper trading / fake money. Default True (no real orders)."""
    return bool(get_setting("trial_mode", True))


def set_trial_mode(enabled: bool) -> None:
    set_setting("trial_mode", enabled)


def get_arbitrage_settings() -> dict:
    """Min profit %, min spread %, include fees, etc. for finding opportunities."""
    s = load_settings()
    return {
        "min_profit_percent": float(s.get("arbitrage.min_profit_percent", 0.25)),
        "min_spread_percent": float(s.get("arbitrage.min_spread_percent", 0.2)),
        "include_fees": bool(s.get("arbitrage.include_fees", True)),
        "show_all_opportunities": bool(s.get("arbitrage.show_all_opportunities", True)),
        # Realism filters
        "sports_vig_percent": float(s.get("arbitrage.sports_vig_percent", 2.0)),
        "stocks_reg_fee_percent": float(s.get("arbitrage.stocks_reg_fee_percent", 0.05)),
        "stocks_bid_ask_spread_percent": float(s.get("arbitrage.stocks_bid_ask_spread_percent", 0.20)),
        "trial_latency_ms": int(s.get("arbitrage.trial_latency_ms", 200)),
        "crypto_scan_interval_sec": int(s.get("arbitrage.crypto_scan_interval_sec", 10)),
        # Crypto scanning realism vs speed knobs
        "crypto_use_websocket": bool(s.get("arbitrage.crypto_use_websocket", True)),
        "crypto_depth_check": bool(s.get("arbitrage.crypto_depth_check", False)),
        "crypto_orderbook_limit": int(s.get("arbitrage.crypto_orderbook_limit", 20)),
        "crypto_max_position_usd": float(s.get("arbitrage.crypto_max_position_usd", 250)),
        "crypto_min_depth_usd": float(s.get("arbitrage.crypto_min_depth_usd", 100)),
        "trading_pairs": s.get("arbitrage.trading_pairs") or [
            "BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT", "XRP/USDT", "ADA/USDT",
        ],
    }


def save_arbitrage_settings(settings: dict) -> None:
    s = load_settings()
    for k, v in settings.items():
        s[f"arbitrage.{k}"] = v
    save_settings(s)
