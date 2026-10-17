"""API key / integration status dialog."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QDialogButtonBox,
    QPushButton,
    QHBoxLayout,
    QApplication,
)
from PySide6.QtCore import Qt

from src.utils.settings_store import load_keys
from src.utils.metadata import get_status_description


KNOWN_KEYS = [
    ("stocks_finnhub", "Finnhub (stocks)"),
    ("stocks_twelve_data", "Twelve Data (stocks)"),
    ("stocks_fmp", "Financial Modeling Prep (stocks)"),
    ("stocks_alpha", "Alpha Vantage (stocks)"),
    ("sports_the_odds_api", "The Odds API (sports)"),
    ("sports_api_sports", "API-Sports (sports)"),
    ("sports_parlayapi", "ParlayAPI (sports)"),
    ("sports_therundown", "TheRundown (sports)"),
    ("sports_sportmonks", "Sportmonks (sports)"),
    ("sports_thesportsdb", "TheSportsDB (sports)"),
    ("sports_prophet_exchange", "Prophet Exchange"),
    ("sports_sportradar", "Sportradar (sandbox)"),
    ("sports_unabated", "Unabated API"),
    ("sports_the_racing_api", "The Racing API"),
    ("sports_oddsjam", "OddsJam trial"),
    ("sports_sports_game_odds", "Sports Game Odds"),
    ("sports_betfair_delayed", "Betfair API (delayed)"),
    ("sports_balldontlie", "BallDontLie (sports)"),
    ("stocks_rentcast", "RentCast (real estate)"),
    ("stocks_adzuna_app_id", "Adzuna app id"),
    ("stocks_adzuna_app_key", "Adzuna app key"),
    ("stocks_keepa", "Keepa (ecom)"),
    ("crypto_centrifuge_subgraph_url", "Centrifuge subgraph URL"),
    ("stocks_alpaca_api_key", "Alpaca API key"),
    ("stocks_alpaca_api_secret", "Alpaca API secret"),
    ("stocks_alpaca_base_url", "Alpaca base URL"),
    ("stocks_polygon", "Polygon.io (stocks)"),
    ("stocks_marketdata", "MarketData.app (stocks)"),
    ("stocks_iex_cloud", "IEX Cloud (stocks)"),
    ("stocks_marketstack", "Marketstack (stocks)"),
    ("stocks_tradier", "Tradier (stocks)"),
    ("stocks_questrade", "Questrade (stocks)"),
    ("stocks_api_ninjas", "API Ninjas (stocks)"),
    ("stocks_abstract_api", "Abstract API (stocks)"),
    ("stocks_fred", "St. Louis Fed FRED"),
    ("stocks_tiingo", "Tiingo (stocks)"),
    ("stocks_eodhd", "EODHD (stocks)"),
    ("stocks_cme_group", "CME Group API"),
    ("stocks_yfinance", "yfinance (optional local setup)"),
    ("crypto_coinmarketcap", "CoinMarketCap (crypto)"),
    ("crypto_coinstats", "CoinStats (crypto)"),
    ("crypto_coinpaprika", "CoinPaprika (crypto)"),
    ("crypto_coinapi", "CoinAPI (crypto)"),
    ("crypto_coingecko", "CoinGecko (crypto)"),
    ("crypto_ccxt", "CCXT (library)"),
    ("crypto_messari", "Messari (crypto)"),
    ("crypto_nownodes", "NOWNodes (crypto/web3)"),
    ("crypto_getblock", "GetBlock (crypto/web3)"),
    ("crypto_luzia", "Luzia API"),
    ("crypto_okx", "OKX API"),
    ("crypto_binance_spot", "Binance Spot API"),
    ("crypto_kraken_api", "Kraken API"),
    ("crypto_coinbase_advanced", "Coinbase Advanced"),
    ("crypto_bybit_v5", "Bybit V5"),
]


class ApiStatusDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("API Status")
        self.setMinimumSize(680, 420)

        layout = QVBoxLayout(self)
        self._keys = load_keys() or {}

        # Detect all API key slots: union of known slots + whatever exists locally.
        label_map = {k: v for k, v in KNOWN_KEYS}
        all_slots = sorted(set(list(label_map.keys()) + list(self._keys.keys())))

        total = len(all_slots)
        active = sum(1 for k in all_slots if self._keys.get(k))
        inactive = total - active
        layout.addWidget(QLabel(f"Total API slots detected: {total}  |  Active: {active}  |  Inactive: {inactive}"))

        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Key", "Integration", "Status", "Description"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setRowCount(total)
        for i, k in enumerate(all_slots):
            label = label_map.get(k, "")
            self.table.setItem(i, 0, QTableWidgetItem(k))
            self.table.setItem(i, 1, QTableWidgetItem(label))
            status = "ACTIVE" if self._keys.get(k) else "inactive (missing key)"
            item = QTableWidgetItem(status)
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(i, 2, item)
            desc = "Integration is configured and ready." if status == "ACTIVE" else get_status_description(status)
            d_item = QTableWidgetItem(desc)
            d_item.setFlags(d_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(i, 3, d_item)

        layout.addWidget(self.table, 1)

        btn_row = QHBoxLayout()
        copy_btn = QPushButton("Copy")
        copy_btn.clicked.connect(self._copy_to_clipboard)
        btn_row.addWidget(copy_btn)
        btn_row.addStretch(1)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        btns.rejected.connect(self.reject)
        btns.accepted.connect(self.accept)
        btn_row.addWidget(btns)
        layout.addLayout(btn_row)

    def _copy_to_clipboard(self):
        # Copy as TSV for easy paste into Excel/Sheets
        lines = ["key\tintegration\tstatus\tdescription"]
        for row in range(self.table.rowCount()):
            k = (self.table.item(row, 0).text() if self.table.item(row, 0) else "").strip()
            label = (self.table.item(row, 1).text() if self.table.item(row, 1) else "").strip()
            status = (self.table.item(row, 2).text() if self.table.item(row, 2) else "").strip()
            desc = (self.table.item(row, 3).text() if self.table.item(row, 3) else "").strip()
            lines.append(f"{k}\t{label}\t{status}\t{desc}")
        try:
            QApplication.clipboard().setText("\n".join(lines))
        except Exception:
            pass

