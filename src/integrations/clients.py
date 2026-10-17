"""API client helpers for ArbBot.

Coverage (per user request):
- CCXT library: used directly in providers (crypto/triangular/funding-rate/cex-dex).
- CoinGecko API
- Chainlink Price Feeds (stub; requires on-chain/web3)
- DefiLlama API
- Flashbots Relay API (stub/minimal; relay interaction is advanced)
- BLS.gov API
- Keepa / PriceZine (Keepa minimal; PriceZine left as stub)
- The Odds API / The-Odds-API (keyed; odds source exists elsewhere)
- Centrifuge Subgraph (GraphQL helper)
- Airbyte (OSS) (stub; typically server-side)
- SEC EDGAR API
- Alpha Vantage (keyed)
- Financial Modeling Prep (keyed)
- RWA.xyz API (keyed/unknown; stub)
- Aave / Morpho API (stub; varies by chain/provider)
- RentCast API (keyed)
- Adzuna API (keyed)
- FingerprintJS (OSS) (stub; normally frontend/browser)
- Finnhub (keyed)
- API-Sports (keyed)
- Twelve Data (keyed)
- BallDontLie (optional key; stats-focused)
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, Optional

from src.utils.http import safe_request
from src.utils.settings_store import get_key


def _keyed_get(url: str, key_slot: str, params: Optional[Dict[str, Any]] = None, headers: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    key = get_key(key_slot)
    if not key:
        return {}
    r = safe_request("GET", url, params=params or {}, headers=headers or {}, timeout=20)
    if not r or not r.ok:
        return {}
    try:
        return r.json() or {}
    except Exception:
        return {}


def coingecko_simple_price(coin_ids: Iterable[str], vs: str = "usd") -> Dict[str, Any]:
    """CoinGecko `/simple/price` (free; no key required)."""
    ids = ",".join([c for c in coin_ids if c])
    if not ids:
        return {}
    url = "https://api.coingecko.com/api/v3/simple/price"
    r = safe_request("GET", url, params={"ids": ids, "vs_currencies": vs}, timeout=10)
    if not r or not r.ok:
        return {}
    try:
        return r.json() or {}
    except Exception:
        return {}


def defillama_current_prices(coins: Iterable[str]) -> Dict[str, Any]:
    """DefiLlama `/prices/current` (no key required).

    `coins` format examples:
    - `coingecko:bitcoin`
    - `ethereum:0x...`
    """
    coins_str = ",".join([c for c in coins if c])
    if not coins_str:
        return {}
    url = "https://coins.llama.fi/prices/current/" + coins_str
    r = safe_request("GET", url, timeout=10)
    if not r or not r.ok:
        return {}
    try:
        return r.json() or {}
    except Exception:
        return {}


def bls_series(series_id: str, start_year: int | None = None, end_year: int | None = None) -> Dict[str, Any]:
    """BLS.gov v2 timeseries API (public; no key required for many endpoints)."""
    url = "https://api.bls.gov/publicAPI/v2/timeseries/data/"
    payload: Dict[str, Any] = {"seriesid": [series_id]}
    if start_year:
        payload["startyear"] = str(start_year)
    if end_year:
        payload["endyear"] = str(end_year)
    r = safe_request("POST", url, json=payload, timeout=15)
    if not r or not r.ok:
        return {}
    try:
        return r.json() or {}
    except Exception:
        return {}


def sec_edgar_company_tickers() -> Dict[str, Any]:
    """SEC EDGAR company tickers map (no key required; requires User-Agent)."""
    url = "https://www.sec.gov/files/company_tickers.json"
    headers = {"User-Agent": "ArbBot/1.0 (research; contact: local)"}  # SEC requires UA
    r = safe_request("GET", url, headers=headers, timeout=20)
    if not r or not r.ok:
        return {}
    try:
        return r.json() or {}
    except Exception:
        return {}


def alpha_vantage_quote(symbol: str) -> Dict[str, Any]:
    """Alpha Vantage quote (requires key stored as `stocks_alpha`)."""
    key = get_key("stocks_alpha")
    if not key:
        return {}
    url = "https://www.alphavantage.co/query"
    r = safe_request("GET", url, params={"function": "GLOBAL_QUOTE", "symbol": symbol, "apikey": key}, timeout=15)
    if not r or not r.ok:
        return {}
    try:
        return r.json() or {}
    except Exception:
        return {}


def finnhub_quote(symbol: str) -> Dict[str, Any]:
    """Finnhub quote (requires key stored as `stocks_finnhub`)."""
    key = get_key("stocks_finnhub")
    if not key:
        return {}
    url = "https://finnhub.io/api/v1/quote"
    r = safe_request("GET", url, params={"symbol": symbol, "token": key}, timeout=15)
    if not r or not r.ok:
        return {}
    try:
        return r.json() or {}
    except Exception:
        return {}


def twelve_data_price(symbol: str) -> Dict[str, Any]:
    """Twelve Data price (requires key stored as `stocks_twelve_data`)."""
    key = get_key("stocks_twelve_data")
    if not key:
        return {}
    url = "https://api.twelvedata.com/price"
    r = safe_request("GET", url, params={"symbol": symbol, "apikey": key}, timeout=15)
    if not r or not r.ok:
        return {}
    try:
        return r.json() or {}
    except Exception:
        return {}


def fmp_quote(symbol: str) -> Dict[str, Any]:
    """Financial Modeling Prep quote (requires key stored as `stocks_fmp`)."""
    key = get_key("stocks_fmp")
    if not key:
        return {}
    url = f"https://financialmodelingprep.com/api/v3/quote/{symbol}"
    r = safe_request("GET", url, params={"apikey": key}, timeout=15)
    if not r or not r.ok:
        return {}
    try:
        return r.json() or {}
    except Exception:
        return {}


def the_odds_api_odds(sport_key: str, regions: str = "us", markets: str = "h2h") -> Dict[str, Any]:
    """The Odds API (requires key stored as `sports_the_odds_api`)."""
    key = get_key("sports_the_odds_api")
    if not key:
        return {}
    url = f"https://api.the-odds-api.com/v4/sports/{sport_key}/odds/"
    r = safe_request(
        "GET",
        url,
        params={"apiKey": key, "regions": regions, "markets": markets, "oddsFormat": "decimal"},
        timeout=20,
    )
    if not r or not r.ok:
        return {}
    try:
        return {"data": r.json() or []}
    except Exception:
        return {}


def api_sports_events(endpoint: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """API-Sports (requires key stored as `sports_api_sports`)."""
    key = get_key("sports_api_sports")
    if not key:
        return {}
    url = "https://v3.football.api-sports.io/" + endpoint.lstrip("/")
    headers = {"x-apisports-key": key}
    r = safe_request("GET", url, headers=headers, params=params or {}, timeout=20)
    if not r or not r.ok:
        return {}
    try:
        return r.json() or {}
    except Exception:
        return {}


def balldontlie(path: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """BallDontLie (stats; optional key depending on plan). Store as `sports_balldontlie` if used."""
    key = get_key("sports_balldontlie")
    url = "https://api.balldontlie.io/v1/" + path.lstrip("/")
    headers = {"Authorization": key} if key else {}
    r = safe_request("GET", url, headers=headers, params=params or {}, timeout=20)
    if not r or not r.ok:
        return {}
    try:
        return r.json() or {}
    except Exception:
        return {}


def rentcast(path: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """RentCast (requires key stored as `stocks_rentcast`)."""
    key = get_key("stocks_rentcast")
    if not key:
        return {}
    url = "https://api.rentcast.io/v1/" + path.lstrip("/")
    headers = {"X-Api-Key": key}
    r = safe_request("GET", url, headers=headers, params=params or {}, timeout=20)
    if not r or not r.ok:
        return {}
    try:
        return r.json() or {}
    except Exception:
        return {}


def adzuna(path: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Adzuna Jobs API (requires app_id/app_key; store as `stocks_adzuna_app_id` + `stocks_adzuna_app_key`)."""
    app_id = get_key("stocks_adzuna_app_id")
    app_key = get_key("stocks_adzuna_app_key")
    if not app_id or not app_key:
        return {}
    url = "https://api.adzuna.com/v1/api/" + path.lstrip("/")
    p = dict(params or {})
    p["app_id"] = app_id
    p["app_key"] = app_key
    r = safe_request("GET", url, params=p, timeout=20)
    if not r or not r.ok:
        return {}
    try:
        return r.json() or {}
    except Exception:
        return {}


def keepa_product(params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Keepa Product API (requires key stored as `stocks_keepa`)."""
    key = get_key("stocks_keepa")
    if not key:
        return {}
    url = "https://api.keepa.com/product"
    p = dict(params or {})
    p["key"] = key
    r = safe_request("GET", url, params=p, timeout=30)
    if not r or not r.ok:
        return {}
    try:
        return r.json() or {}
    except Exception:
        return {}


def centrifuge_subgraph(query: str, variables: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Centrifuge Subgraph GraphQL helper (endpoint varies; store custom URL as setting if needed)."""
    # Default endpoint (best-effort). If this changes, override by setting a URL key.
    url = get_key("crypto_centrifuge_subgraph_url") or "https://api.thegraph.com/subgraphs/name/centrifuge/tinlake"
    r = safe_request("POST", url, json={"query": query, "variables": variables or {}}, timeout=20)
    if not r or not r.ok:
        return {}
    try:
        return r.json() or {}
    except Exception:
        return {}


# ---- Stubs / placeholders for advanced integrations ----

def chainlink_price_feeds_stub(*_args, **_kwargs) -> Dict[str, Any]:
    """Chainlink feeds require on-chain/web3 access; left as stub."""
    return {}


def flashbots_relay_stub(*_args, **_kwargs) -> Dict[str, Any]:
    """Flashbots relay interaction is advanced; left as stub."""
    return {}


def airbyte_stub(*_args, **_kwargs) -> Dict[str, Any]:
    """Airbyte is typically a separate service; left as stub."""
    return {}


def fingerprintjs_stub(*_args, **_kwargs) -> Dict[str, Any]:
    """FingerprintJS is normally browser-side; left as stub."""
    return {}


def rwaxyz_stub(*_args, **_kwargs) -> Dict[str, Any]:
    """RWA.xyz API varies by plan; left as stub (store key as `crypto_rwa_xyz`)."""
    return {}


def aave_morpho_stub(*_args, **_kwargs) -> Dict[str, Any]:
    """Aave/Morpho APIs vary by chain/provider; left as stub."""
    return {}


def pricezine_stub(*_args, **_kwargs) -> Dict[str, Any]:
    """Keepa/PriceZine: PriceZine left as stub (no stable public spec)."""
    return {}


def polygon_last_trade(symbol: str) -> Dict[str, Any]:
    key = get_key("stocks_polygon")
    if not key:
        return {}
    return _keyed_get(f"https://api.polygon.io/v2/last/trade/{symbol}", "stocks_polygon", params={"apiKey": key})


def marketstack_eod(symbol: str) -> Dict[str, Any]:
    key = get_key("stocks_marketstack")
    if not key:
        return {}
    return _keyed_get("http://api.marketstack.com/v1/eod", "stocks_marketstack", params={"access_key": key, "symbols": symbol})


def fred_series(series_id: str) -> Dict[str, Any]:
    key = get_key("stocks_fred")
    if not key:
        return {}
    return _keyed_get("https://api.stlouisfed.org/fred/series/observations", "stocks_fred", params={"series_id": series_id, "api_key": key, "file_type": "json"})


def tiingo_price(symbol: str) -> Dict[str, Any]:
    key = get_key("stocks_tiingo")
    if not key:
        return {}
    return _keyed_get(f"https://api.tiingo.com/tiingo/daily/{symbol}/prices", "stocks_tiingo", headers={"Authorization": f"Token {key}"})


def coinmarketcap_latest(symbol: str = "BTC") -> Dict[str, Any]:
    key = get_key("crypto_coinmarketcap")
    if not key:
        return {}
    return _keyed_get("https://pro-api.coinmarketcap.com/v1/cryptocurrency/quotes/latest", "crypto_coinmarketcap", params={"symbol": symbol}, headers={"X-CMC_PRO_API_KEY": key})


def coinstats_price(coin_id: str = "bitcoin") -> Dict[str, Any]:
    key = get_key("crypto_coinstats")
    if not key:
        return {}
    return _keyed_get(f"https://openapiv1.coinstats.app/coins/{coin_id}", "crypto_coinstats", headers={"X-API-KEY": key})


def coinpaprika_ticker(coin_id: str = "btc-bitcoin") -> Dict[str, Any]:
    return _keyed_get(f"https://api.coinpaprika.com/v1/tickers/{coin_id}", "crypto_coinpaprika")


def coinapi_symbol(symbol: str = "BITSTAMP_SPOT_BTC_USD") -> Dict[str, Any]:
    key = get_key("crypto_coinapi")
    if not key:
        return {}
    return _keyed_get(f"https://rest.coinapi.io/v1/exchangerate/{symbol}", "crypto_coinapi", headers={"X-CoinAPI-Key": key})

