"""Metadata helpers for venues, statuses, and API providers."""

from __future__ import annotations

from typing import Dict


VENUE_INFO: Dict[str, Dict[str, str]] = {
    "binance": {"url": "https://www.binance.com/en/trade", "access": "API key optional for market data; required for trading."},
    "coinbase": {"url": "https://exchange.coinbase.com/trade", "access": "Coinbase Advanced account required for live orders."},
    "kraken": {"url": "https://pro.kraken.com/app/trade", "access": "Kraken account + API keys required for live orders."},
    "bybit": {"url": "https://www.bybit.com/trade/usdt", "access": "Bybit account and regional access rules apply."},
    "okx": {"url": "https://www.okx.com/trade-spot", "access": "OKX account required for trading APIs."},
    "yahoo": {"url": "https://finance.yahoo.com", "access": "Public delayed data, no API key required."},
    "stooq": {"url": "https://stooq.com", "access": "Public delayed data, no API key required."},
    "bovada": {"url": "https://www.bovada.lv/sports", "access": "Manual sportsbook account access required."},
    "bodog": {"url": "https://www.bodog.eu/sports", "access": "Manual sportsbook account access required."},
    "espn": {"url": "https://www.espn.com", "access": "Public lines feed; no account required."},
    "the odds api": {"url": "https://the-odds-api.com", "access": "API key required; sportsbook account still needed for execution."},
    "parlayapi": {"url": "https://parlayapi.com", "access": "API key required."},
    "therundown": {"url": "https://therundown.io", "access": "API key required."},
    "sportmonks": {"url": "https://www.sportmonks.com", "access": "API key required."},
    "api-sports": {"url": "https://www.api-sports.io", "access": "API key required."},
    "thesportsdb": {"url": "https://www.thesportsdb.com/api.php", "access": "Free tier/public endpoints available; premium key optional."},
    "prophet exchange": {"url": "https://www.prophetx.co", "access": "Manual exchange account access required."},
    "sportradar": {"url": "https://developer.sportradar.com", "access": "Sandbox/paid API key required."},
    "unabated": {"url": "https://unabated.com", "access": "Manual account + plan access required."},
    "the racing api": {"url": "https://www.theracingapi.com", "access": "API key required."},
    "oddsjam": {"url": "https://oddsjam.com", "access": "Manual account (trial/paid) required."},
    "sports game odds": {"url": "https://sportsgameodds.com", "access": "API key required."},
    "betfair": {"url": "https://developer.betfair.com", "access": "Betfair developer app key + exchange account required."},
}


STATUS_INFO: Dict[str, str] = {
    "live": "Live feed data. Opportunity may still fail due to fees, slippage, or latency.",
    "demo": "Demonstration output from a strategy model or stub provider.",
    "indicative (multi-source)": "Cross-source estimate from multiple market data feeds, not guaranteed executable.",
    "indicative (delayed)": "Delayed/indicative quote. Confirm with your broker/exchange before execution.",
    "requires_web3": "Requires wallet, on-chain gas, and manual smart contract permissions.",
    "requires_smart_contract": "Requires custom smart contract deployment/calls and manual approvals.",
    "inactive (missing key)": "This integration is configured but no API key is stored yet.",
}

API_INFO: Dict[str, Dict[str, str]] = {
    "stocks_finnhub": {"name": "Finnhub", "url": "https://finnhub.io", "access": "API key required"},
    "stocks_twelve_data": {"name": "Twelve Data", "url": "https://twelvedata.com", "access": "API key required"},
    "stocks_alpaca_api_key": {"name": "Alpaca Markets", "url": "https://alpaca.markets", "access": "API key + secret required"},
    "stocks_yfinance": {"name": "yfinance", "url": "https://pypi.org/project/yfinance", "access": "Local library install; no key"},
    "stocks_alpha": {"name": "Alpha Vantage", "url": "https://www.alphavantage.co", "access": "API key required"},
    "stocks_polygon": {"name": "Polygon.io", "url": "https://polygon.io", "access": "API key required"},
    "stocks_marketdata": {"name": "MarketData.app", "url": "https://www.marketdata.app", "access": "API key required"},
    "stocks_fmp": {"name": "Financial Modeling Prep", "url": "https://financialmodelingprep.com", "access": "API key required"},
    "stocks_iex_cloud": {"name": "IEX Cloud", "url": "https://iexcloud.io", "access": "API key required"},
    "stocks_cme_group": {"name": "CME Group API", "url": "https://www.cmegroup.com/market-data.html", "access": "Entitlement/account required"},
    "stocks_marketstack": {"name": "Marketstack", "url": "https://marketstack.com", "access": "API key required"},
    "stocks_tradier": {"name": "Tradier", "url": "https://developer.tradier.com", "access": "API token + brokerage account"},
    "stocks_questrade": {"name": "Questrade", "url": "https://www.questrade.com/api", "access": "OAuth app + account required"},
    "stocks_api_ninjas": {"name": "API Ninjas", "url": "https://api-ninjas.com", "access": "API key required"},
    "stocks_abstract_api": {"name": "Abstract API", "url": "https://www.abstractapi.com", "access": "API key required"},
    "stocks_fred": {"name": "St. Louis Fed FRED", "url": "https://fred.stlouisfed.org/docs/api/fred/", "access": "API key required"},
    "stocks_tiingo": {"name": "Tiingo", "url": "https://www.tiingo.com", "access": "API key required"},
    "stocks_eodhd": {"name": "EODHD", "url": "https://eodhistoricaldata.com", "access": "API key required"},
    "crypto_coinmarketcap": {"name": "CoinMarketCap", "url": "https://coinmarketcap.com/api", "access": "API key required"},
    "crypto_coinstats": {"name": "CoinStats", "url": "https://coinstats.app/api-docs", "access": "API key required"},
    "crypto_coinpaprika": {"name": "CoinPaprika", "url": "https://api.coinpaprika.com", "access": "Public endpoints available"},
    "crypto_binance_spot": {"name": "Binance Spot API", "url": "https://developers.binance.com/docs/binance-spot-api-docs", "access": "Key required for trading"},
    "crypto_kraken_api": {"name": "Kraken API", "url": "https://docs.kraken.com/api", "access": "Key required for private endpoints"},
    "crypto_coinbase_advanced": {"name": "Coinbase Advanced", "url": "https://docs.cdp.coinbase.com/advanced-trade/docs/welcome", "access": "API credentials required"},
    "crypto_bybit_v5": {"name": "Bybit V5", "url": "https://bybit-exchange.github.io/docs/v5/intro", "access": "API key required"},
    "crypto_okx": {"name": "OKX API", "url": "https://www.okx.com/docs-v5/en", "access": "API key required"},
    "crypto_nownodes": {"name": "NOWNodes", "url": "https://nownodes.io", "access": "API key required"},
    "crypto_getblock": {"name": "GetBlock", "url": "https://getblock.io/docs", "access": "API key required"},
    "crypto_luzia": {"name": "Luzia API", "url": "https://www.luzia.com", "access": "Access details vary by plan"},
    "crypto_coinapi": {"name": "CoinAPI", "url": "https://www.coinapi.io", "access": "API key required"},
    "crypto_coingecko": {"name": "CoinGecko", "url": "https://www.coingecko.com/en/api", "access": "Public/pro API tiers"},
    "crypto_messari": {"name": "Messari", "url": "https://messari.io/api", "access": "API key may be required by plan"},
    "crypto_ccxt": {"name": "CCXT Library", "url": "https://github.com/ccxt/ccxt", "access": "Python library; exchange keys optional"},
    "sports_the_odds_api": {"name": "The Odds API", "url": "https://the-odds-api.com", "access": "API key required"},
    "sports_parlayapi": {"name": "ParlayAPI", "url": "https://parlayapi.com", "access": "API key required"},
    "sports_therundown": {"name": "TheRundown", "url": "https://therundown.io", "access": "API key required"},
    "sports_sportmonks": {"name": "Sportmonks", "url": "https://www.sportmonks.com", "access": "API key required"},
    "sports_api_sports": {"name": "API-SPORTS", "url": "https://www.api-sports.io", "access": "API key required"},
    "sports_thesportsdb": {"name": "TheSportsDB", "url": "https://www.thesportsdb.com/api.php", "access": "Free/public and premium options"},
    "sports_prophet_exchange": {"name": "Prophet Exchange", "url": "https://www.prophetx.co", "access": "Manual account required"},
    "sports_sportradar": {"name": "Sportradar (Sandbox)", "url": "https://developer.sportradar.com", "access": "Sandbox key required"},
    "sports_unabated": {"name": "Unabated API", "url": "https://unabated.com", "access": "Plan/account required"},
    "sports_the_racing_api": {"name": "The Racing API", "url": "https://www.theracingapi.com", "access": "API key required"},
    "sports_oddsjam": {"name": "OddsJam (Trial)", "url": "https://oddsjam.com", "access": "Trial/paid account required"},
    "sports_sports_game_odds": {"name": "Sports Game Odds", "url": "https://sportsgameodds.com", "access": "API key required"},
    "sports_betfair_delayed": {"name": "Betfair API (Delayed)", "url": "https://developer.betfair.com", "access": "Developer key + account required"},
}


def get_venue_info(name: str) -> Dict[str, str]:
    key = (name or "").strip().lower()
    return VENUE_INFO.get(key, {"url": "", "access": "Manual verification required for this venue."})


def get_status_description(status: str) -> str:
    key = (status or "").strip().lower()
    return STATUS_INFO.get(key, "Status not classified yet. Validate market depth and execution path manually.")
