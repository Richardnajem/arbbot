"""Settings and API Keys page."""

from PySide6.QtWidgets import (
    QVBoxLayout,
    QWidget,
    QLabel,
    QLineEdit,
    QPushButton,
    QFormLayout,
    QGroupBox,
    QMessageBox,
    QCheckBox,
    QSpinBox,
    QDoubleSpinBox,
    QScrollArea,
    QFrame,
    QTextBrowser,
)
from PySide6.QtCore import Signal

from src.utils.settings_store import (
    load_keys,
    save_keys,
    load_settings,
    save_settings,
    get_trial_mode,
    set_trial_mode,
    get_arbitrage_settings,
    save_arbitrage_settings,
)
from src.utils.metadata import API_INFO

# Optional API keys: many providers work without keys (free public data)
PROVIDERS = [
    "crypto_binance",
    "crypto_coinbase",
    "crypto_kraken",
    "crypto_kucoin",
    "crypto_bybit",
    "crypto_flashbots_relay",
    "crypto_centrifuge_subgraph_url",
    "crypto_rwa_xyz",
    "stocks_alpha",
    "stocks_finnhub",
    "stocks_twelve_data",
    "stocks_fmp",
    "stocks_polygon",
    "stocks_keepa",
    "stocks_rentcast",
    "stocks_adzuna_app_id",
    "stocks_adzuna_app_key",
    "stocks_alpaca_api_key",
    "stocks_alpaca_api_secret",
    "stocks_alpaca_base_url",
    "stocks_yfinance",
    "stocks_marketdata",
    "stocks_iex_cloud",
    "stocks_cme_group",
    "stocks_marketstack",
    "stocks_tradier",
    "stocks_questrade",
    "stocks_api_ninjas",
    "stocks_abstract_api",
    "stocks_fred",
    "stocks_tiingo",
    "stocks_eodhd",
    "sports_the_odds_api",
    "sports_api_sports",
    "sports_balldontlie",
    "sports_odds_api_io",
    "sports_oddspapi",
    "sports_sportsbookapi_rapidapi",
    "sports_sportapis_com",
    "sports_sportapi_net",
    "sports_api_football",
    "sports_parlayapi",
    "sports_therundown",
    "sports_sportmonks",
    "sports_thesportsdb",
    "sports_prophet_exchange",
    "sports_sportradar",
    "sports_unabated",
    "sports_the_racing_api",
    "sports_oddsjam",
    "sports_sports_game_odds",
    "sports_betfair_delayed",
    "crypto_coinmarketcap",
    "crypto_coinstats",
    "crypto_coinpaprika",
    "crypto_binance_spot",
    "crypto_kraken_api",
    "crypto_coinbase_advanced",
    "crypto_bybit_v5",
    "crypto_okx",
    "crypto_nownodes",
    "crypto_getblock",
    "crypto_luzia",
    "crypto_coinapi",
    "crypto_messari",
    "crypto_coingecko",
    "crypto_ccxt",
]
CRYPTO_KEYS = [p for p in PROVIDERS if p.startswith("crypto_")]
STOCKS_KEYS = [p for p in PROVIDERS if p.startswith("stocks_")]
SPORTS_KEYS = [p for p in PROVIDERS if p.startswith("sports_")]


class SettingsPage(QWidget):
    """Settings / API Keys tab."""

    keys_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        inner = QWidget()
        layout = QVBoxLayout(inner)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(20)
        scroll.setWidget(inner)
        outer = QVBoxLayout(self)
        outer.addWidget(scroll)

        # Top title to make the settings screen clearer
        title = QLabel("Settings & API Keys")
        title.setStyleSheet("font-size: 20px; font-weight: 600; margin-bottom: 8px;")
        layout.addWidget(title)
        subtitle = QLabel("Configure trial mode, arbitrage scanning, sports scanners, and API keys.")
        subtitle.setToolTip("Hover each control for usage details and access requirements.")
        layout.addWidget(subtitle)
        api_ref = QTextBrowser()
        api_ref.setOpenExternalLinks(True)
        api_ref.setMaximumHeight(220)
        api_ref.setToolTip("Full catalog of supported APIs, links, and access requirements.")
        rows = []
        for key in sorted(API_INFO.keys()):
            meta = API_INFO[key]
            rows.append(
                f"<li><b>{meta['name']}</b> (<code>{key}</code>) - "
                f"<a href='{meta['url']}'>{meta['url']}</a><br/>Access: {meta['access']}</li>"
            )
        api_ref.setHtml("<h3>All APIs (Reference)</h3><ul>" + "".join(rows) + "</ul>")
        layout.addWidget(api_ref)

        # ---- Trial mode (fake money) ----
        trial_gb = QGroupBox("Trial mode (paper trading)")
        trial_layout = QVBoxLayout(trial_gb)
        self.trial_mode_cb = QCheckBox("Enable trial mode – use fake money only (no real orders)")
        self.trial_mode_cb.setToolTip("Recommended ON while testing. Turn OFF only when ready for live execution.")
        self.trial_mode_cb.setChecked(get_trial_mode())
        trial_layout.addWidget(self.trial_mode_cb)
        trial_layout.addWidget(QLabel("When enabled, the bot only simulates trades. Turn off only when you are ready for live execution."))
        layout.addWidget(trial_gb)

        # ---- Arbitrage optimization ----
        arb_gb = QGroupBox("Arbitrage & opportunity finding")
        arb_form = QFormLayout(arb_gb)
        self.arb_min_profit = QDoubleSpinBox()
        self.arb_min_profit.setRange(0.05, 50.0)
        self.arb_min_profit.setDecimals(2)
        self.arb_min_profit.setSingleStep(0.1)
        self.arb_min_spread = QDoubleSpinBox()
        self.arb_min_spread.setRange(0.05, 20.0)
        self.arb_min_spread.setDecimals(2)
        self.arb_min_spread.setSingleStep(0.05)
        self.arb_include_fees = QCheckBox()
        self.arb_include_fees.setChecked(True)
        self.arb_crypto_interval = QSpinBox()
        self.arb_crypto_interval.setRange(5, 120)
        self.arb_trading_pairs = QLineEdit()
        self.arb_trading_pairs.setPlaceholderText("BTC/USDT, ETH/USDT, SOL/USDT, ...")
        arb_form.addRow("Min profit % (general)", self.arb_min_profit)
        self.arb_min_profit.setToolTip("Minimum expected profit threshold before opportunities are shown.")
        arb_form.addRow("Min spread % (crypto)", self.arb_min_spread)
        self.arb_min_spread.setToolTip("Minimum spread required to keep crypto opportunities in results.")
        arb_form.addRow("Include fees in P&amp;L", self.arb_include_fees)
        self.arb_include_fees.setToolTip("When enabled, fee estimates are included in net profit.")
        arb_form.addRow("Crypto scan interval (s)", self.arb_crypto_interval)
        self.arb_crypto_interval.setToolTip("Seconds between automatic crypto scans.")
        arb_form.addRow("Crypto pairs (comma-separated)", self.arb_trading_pairs)
        self.arb_trading_pairs.setToolTip("Examples: BTC/USDT, ETH/USDT, SOL/USDT")
        layout.addWidget(arb_gb)
        save_arb_btn = QPushButton("Save arbitrage settings")
        save_arb_btn.clicked.connect(self._on_save_arbitrage)
        save_arb_btn.setToolTip("Save trial mode + arbitrage thresholds.")
        layout.addWidget(save_arb_btn)

        sports_gb = QGroupBox("Sports Arbitrage Scanner – Sources (enable & add API key below if required)")
        sports_form = QFormLayout(sports_gb)
        self.sports_src_bovada = QCheckBox("Enable")
        self.sports_src_bodog = QCheckBox("Enable")
        self.sports_src_espn = QCheckBox("Enable")
        self.sports_src_odds_api_io = QCheckBox("Enable")
        self.sports_src_oddspapi = QCheckBox("Enable")
        self.sports_src_sportsbookapi_rapidapi = QCheckBox("Enable")
        self.sports_src_the_odds_api = QCheckBox("Enable")
        self.sports_src_sportapis_com = QCheckBox("Enable")
        self.sports_src_sportapi_net = QCheckBox("Enable")
        self.sports_src_api_football = QCheckBox("Enable")
        self.sports_interval = QSpinBox()
        self.sports_interval.setRange(5, 300)
        self.sports_min_edge = QDoubleSpinBox()
        self.sports_min_edge.setRange(0.0, 50.0)
        self.sports_min_edge.setDecimals(2)
        self.sports_min_edge.setSingleStep(0.25)

        sports_form.addRow("Bovada (no-key)", self.sports_src_bovada)
        sports_form.addRow("Bodog (no-key)", self.sports_src_bodog)
        sports_form.addRow("ESPN lines (no-key)", self.sports_src_espn)
        sports_form.addRow("Odds-API.io", self.sports_src_odds_api_io)
        sports_form.addRow("OddsPapi", self.sports_src_oddspapi)
        sports_form.addRow("SportsbookAPI (RapidAPI)", self.sports_src_sportsbookapi_rapidapi)
        sports_form.addRow("The Odds API (the-odds-api.com)", self.sports_src_the_odds_api)
        sports_form.addRow("SportAPIs.com", self.sports_src_sportapis_com)
        sports_form.addRow("SportsBetApi (sportapi.net)", self.sports_src_sportapi_net)
        sports_form.addRow("API-Football (api-football.com)", self.sports_src_api_football)
        sports_form.addRow("Auto-refresh interval (s)", self.sports_interval)
        sports_form.addRow("Min edge (%)", self.sports_min_edge)
        layout.addWidget(sports_gb)
        layout.addWidget(QLabel("More listings: Sports APIs Directory (sportsapis.dev), Public Free Odds APIs (openpublicapis.com)"))

        save_sports_btn = QPushButton("Save sports settings")
        save_sports_btn.clicked.connect(self._on_save_sports)
        save_sports_btn.setToolTip("Save sportsbook source selections and thresholds.")
        layout.addWidget(save_sports_btn)

        # ---- API Keys (editable, grouped) ----
        layout.addWidget(QLabel("Edit API keys below. Leave blank to remove a key. Stored in .arbbot_secrets.json (local only)."))
        self._show_keys_cb = QCheckBox("Show API keys (uncheck to hide when not editing)")
        self._show_keys_cb.stateChanged.connect(self._toggle_show_keys)
        self._show_keys_cb.setToolTip("Reveal key values temporarily while editing.")
        layout.addWidget(self._show_keys_cb)
        self._inputs: dict[str, QLineEdit] = {}
        for title, key_list in [
            ("Crypto (Binance, Kraken, etc. – optional for public data)", CRYPTO_KEYS),
            ("Stocks (Alpha, Finnhub, Polygon – optional)", STOCKS_KEYS),
            ("Sports odds APIs (The Odds API, etc. – key required for most)", SPORTS_KEYS),
        ]:
            gb = QGroupBox(title)
            form = QFormLayout(gb)
            for p in key_list:
                le = QLineEdit()
                le.setPlaceholderText(f"{p}")
                le.setEchoMode(QLineEdit.EchoMode.Password)
                le.setToolTip("Paste API key/secret or endpoint value for this provider.")
                self._inputs[p] = le
                form.addRow(p, le)
            gb.setLayout(form)
            layout.addWidget(gb)
        save_btn = QPushButton("Save all changes")
        save_btn.setMinimumHeight(40)
        save_btn.clicked.connect(self._on_save_all)
        layout.addWidget(save_btn)
        layout.addStretch()
        self._load_current()
        self._load_sports()
        self._load_arbitrage()
        self._toggle_show_keys()

    def _load_current(self):
        keys = load_keys()
        for k, le in self._inputs.items():
            le.setText(keys.get(k, ""))

    def _toggle_show_keys(self):
        show = self._show_keys_cb.isChecked()
        for le in self._inputs.values():
            le.setEchoMode(QLineEdit.EchoMode.Normal if show else QLineEdit.EchoMode.Password)

    def _on_save(self):
        keys = load_keys()
        for k, le in self._inputs.items():
            v = le.text().strip()
            if v:
                keys[k] = v
            else:
                keys.pop(k, None)
        save_keys(keys)
        QMessageBox.information(self, "Saved", "API keys saved. Clear a field and save again to remove a key.")
        self.keys_changed.emit()

    def _load_arbitrage(self):
        arb = get_arbitrage_settings()
        self.arb_min_profit.setValue(arb["min_profit_percent"])
        self.arb_min_spread.setValue(arb["min_spread_percent"])
        self.arb_include_fees.setChecked(arb["include_fees"])
        self.arb_crypto_interval.setValue(arb["crypto_scan_interval_sec"])
        pairs = arb.get("trading_pairs") or []
        self.arb_trading_pairs.setText(", ".join(pairs) if isinstance(pairs, list) else str(pairs))

    def _on_save_arbitrage(self):
        set_trial_mode(self.trial_mode_cb.isChecked())
        pairs_str = self.arb_trading_pairs.text().strip()
        pairs = [p.strip() for p in pairs_str.split(",") if p.strip()] if pairs_str else []
        if not pairs:
            pairs = ["BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT", "XRP/USDT", "ADA/USDT"]
        save_arbitrage_settings({
            "min_profit_percent": self.arb_min_profit.value(),
            "min_spread_percent": self.arb_min_spread.value(),
            "include_fees": self.arb_include_fees.isChecked(),
            "crypto_scan_interval_sec": self.arb_crypto_interval.value(),
            "trading_pairs": pairs,
        })
        QMessageBox.information(self, "Saved", "Trial mode and arbitrage settings saved.")
        self.keys_changed.emit()

    def _load_sports(self):
        s = load_settings()
        self.sports_src_bovada.setChecked(bool(s.get("sports.source.bovada", True)))
        self.sports_src_bodog.setChecked(bool(s.get("sports.source.bodog", True)))
        self.sports_src_espn.setChecked(bool(s.get("sports.source.espn", True)))
        self.sports_src_odds_api_io.setChecked(bool(s.get("sports.source.odds_api_io", False)))
        self.sports_src_oddspapi.setChecked(bool(s.get("sports.source.oddspapi", False)))
        self.sports_src_sportsbookapi_rapidapi.setChecked(bool(s.get("sports.source.sportsbookapi_rapidapi", False)))
        self.sports_src_the_odds_api.setChecked(bool(s.get("sports.source.the_odds_api", False)))
        self.sports_src_sportapis_com.setChecked(bool(s.get("sports.source.sportapis_com", False)))
        self.sports_src_sportapi_net.setChecked(bool(s.get("sports.source.sportapi_net", False)))
        self.sports_src_api_football.setChecked(bool(s.get("sports.source.api_football", False)))
        self.sports_interval.setValue(int(s.get("sports.interval_sec", 30)))
        self.sports_min_edge.setValue(float(s.get("sports.min_edge_percent", 0.25)))

    def _on_save_sports(self):
        s = load_settings()
        s["sports.source.bovada"] = self.sports_src_bovada.isChecked()
        s["sports.source.bodog"] = self.sports_src_bodog.isChecked()
        s["sports.source.espn"] = self.sports_src_espn.isChecked()
        s["sports.source.odds_api_io"] = self.sports_src_odds_api_io.isChecked()
        s["sports.source.oddspapi"] = self.sports_src_oddspapi.isChecked()
        s["sports.source.sportsbookapi_rapidapi"] = self.sports_src_sportsbookapi_rapidapi.isChecked()
        s["sports.source.the_odds_api"] = self.sports_src_the_odds_api.isChecked()
        s["sports.source.sportapis_com"] = self.sports_src_sportapis_com.isChecked()
        s["sports.source.sportapi_net"] = self.sports_src_sportapi_net.isChecked()
        s["sports.source.api_football"] = self.sports_src_api_football.isChecked()
        s["sports.interval_sec"] = int(self.sports_interval.value())
        s["sports.min_edge_percent"] = float(self.sports_min_edge.value())
        save_settings(s)
        QMessageBox.information(self, "Saved", "Sports settings saved locally.")
        self.keys_changed.emit()

    def _on_save_all(self):
        """Save trial mode, arbitrage, sports settings, and all API keys in one action."""
        # Arbitrage + trial mode
        pairs_str = self.arb_trading_pairs.text().strip()
        pairs = [p.strip() for p in pairs_str.split(",") if p.strip()] if pairs_str else []
        if not pairs:
            pairs = ["BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT", "XRP/USDT", "ADA/USDT"]
        set_trial_mode(self.trial_mode_cb.isChecked())
        save_arbitrage_settings(
            {
                "min_profit_percent": self.arb_min_profit.value(),
                "min_spread_percent": self.arb_min_spread.value(),
                "include_fees": self.arb_include_fees.isChecked(),
                "crypto_scan_interval_sec": self.arb_crypto_interval.value(),
                "trading_pairs": pairs,
            }
        )

        # Sports settings
        s = load_settings()
        s["sports.source.bovada"] = self.sports_src_bovada.isChecked()
        s["sports.source.bodog"] = self.sports_src_bodog.isChecked()
        s["sports.source.espn"] = self.sports_src_espn.isChecked()
        s["sports.source.odds_api_io"] = self.sports_src_odds_api_io.isChecked()
        s["sports.source.oddspapi"] = self.sports_src_oddspapi.isChecked()
        s["sports.source.sportsbookapi_rapidapi"] = self.sports_src_sportsbookapi_rapidapi.isChecked()
        s["sports.source.the_odds_api"] = self.sports_src_the_odds_api.isChecked()
        s["sports.source.sportapis_com"] = self.sports_src_sportapis_com.isChecked()
        s["sports.source.sportapi_net"] = self.sports_src_sportapi_net.isChecked()
        s["sports.source.api_football"] = self.sports_src_api_football.isChecked()
        s["sports.interval_sec"] = int(self.sports_interval.value())
        s["sports.min_edge_percent"] = float(self.sports_min_edge.value())
        save_settings(s)

        # API keys
        keys = load_keys()
        for k, le in self._inputs.items():
            v = le.text().strip()
            if v:
                keys[k] = v
            else:
                keys.pop(k, None)
        save_keys(keys)

        QMessageBox.information(self, "Saved", "All settings and API keys saved.")
        self.keys_changed.emit()
