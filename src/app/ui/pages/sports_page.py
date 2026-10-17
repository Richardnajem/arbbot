"""Sports arbitrage dashboard – Surebets, Matched Betting, VIP, Early Payout, Account Farming."""

from PySide6.QtWidgets import (
    QVBoxLayout,
    QHBoxLayout,
    QWidget,
    QPushButton,
    QLabel,
    QCheckBox,
    QGroupBox,
    QDoubleSpinBox,
    QSpinBox,
    QSplitter,
    QPlainTextEdit,
    QFrame,
    QButtonGroup,
    QScrollArea,
)
from PySide6.QtCore import Signal, QThread, Qt, QTimer

from src.models.opportunity import Opportunity
from src.providers.sports_arb import SportsArbProvider
from src.providers.stub_providers import (
    MatchedBettingProvider,
    VipLoyaltyArbProvider,
    EarlyPayoutHedgeProvider,
    AccountFarmingProvider,
)
from src.utils.settings_store import load_settings, save_settings
from ..search_bar import SearchBar
from ..opportunity_table import OpportunityTable
from ..theme import ACCENT, ACCENT_HOVER, BG_CARD, BORDER, TEXT_MUTED, TEXT


SPORTS_STRATEGIES = [
    ("surebets", "Surebets (Book ↔ Book)", "Cross-book arbitrage", SportsArbProvider),
    ("matched_betting", "Matched Betting", "Bonus vs exchange hedge", MatchedBettingProvider),
    ("vip_loyalty", "VIP Loyalty Arbitrage", "Rebate vs standard odds", VipLoyaltyArbProvider),
    ("early_payout", "Early Payout Hedge", "Early cash-out vs hold", EarlyPayoutHedgeProvider),
    ("account_farming", "Account Farming", "Sign-up bonus EV", AccountFarmingProvider),
]


class FetchSportsWorker(QThread):
    finished = Signal(list)
    error = Signal(str)

    def __init__(self, provider_class, provider_kwargs=None):
        super().__init__()
        self.provider_class = provider_class
        self.provider_kwargs = provider_kwargs or {}

    def run(self):
        try:
            provider = self.provider_class(**self.provider_kwargs)
            opps = provider.fetch_opportunities()
            self.finished.emit(opps)
        except Exception as e:
            self.error.emit(str(e))


class StrategyCard(QPushButton):
    def __init__(self, key: str, label: str, description: str, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(56)
        self.setMinimumWidth(120)
        self.setText(f"{label}\n{description}")
        self.setToolTip(description)
        self.toggled.connect(self._on_toggled)
        self._update_style(False)

    def _on_toggled(self, checked: bool):
        self._update_style(checked)

    def _update_style(self, checked: bool):
        if checked:
            self.setStyleSheet(f"""
                QPushButton {{
                    background: rgba(16, 185, 129, 0.25);
                    border: 2px solid {ACCENT};
                    border-radius: 10px;
                    padding: 8px 12px;
                    text-align: left;
                    font-weight: 600;
                    color: {TEXT};
                }}
                QPushButton:hover {{ background: rgba(16, 185, 129, 0.35); border-color: {ACCENT_HOVER}; }}
            """)
        else:
            self.setStyleSheet(f"""
                QPushButton {{
                    background: {BG_CARD};
                    border: 1px solid {BORDER};
                    border-radius: 10px;
                    padding: 8px 12px;
                    text-align: left;
                    font-weight: 500;
                    color: {TEXT_MUTED};
                }}
                QPushButton:hover {{ background: #21262d; border-color: {TEXT_MUTED}; color: {TEXT}; }}
            """)


class SportsPage(QWidget):
    """Sports arbitrage tab – strategy selector + surebets sources + table."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._worker = None
        self._strategy_buttons: dict[str, StrategyCard] = {}
        self._auto_timer = QTimer(self)
        self._auto_timer.setSingleShot(False)
        self._auto_timer.timeout.connect(self._on_refresh)

        root = QVBoxLayout(self)

        # Strategy selector
        strategy_frame = QFrame()
        strategy_frame.setObjectName("strategySelector")
        strategy_frame.setStyleSheet("QFrame#strategySelector { background: transparent; border: none; }")
        strategy_layout = QHBoxLayout(strategy_frame)
        strategy_layout.setContentsMargins(0, 0, 0, 0)
        strategy_layout.setSpacing(10)

        self._strategy_group = QButtonGroup(self)
        self._strategy_group.setExclusive(True)

        for key, label, desc, _ in SPORTS_STRATEGIES:
            card = StrategyCard(key, label, desc)
            # clicked(bool) passes a parameter; keep `k` stable by accepting the arg.
            card.clicked.connect(lambda _checked=False, k=key: self._on_strategy_selected(k))
            self._strategy_group.addButton(card)
            self._strategy_buttons[key] = card
            strategy_layout.addWidget(card)

        strategy_layout.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidget(strategy_frame)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setMaximumHeight(90)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        root.addWidget(scroll)

        # Controls (for Surebets)
        top = QHBoxLayout()
        self.refresh_btn = QPushButton("Scan")
        self.refresh_btn.setToolTip("Run the selected sports strategy now.")
        self.auto_refresh = QCheckBox("Auto")
        self.auto_refresh.setToolTip("Automatically re-scan sports opportunities.")
        self.interval_sec = QSpinBox()
        self.interval_sec.setRange(5, 300)
        self.interval_sec.setValue(30)
        self.interval_sec.setToolTip("Seconds between automatic sports scans.")
        self.min_profit = QDoubleSpinBox()
        self.min_profit.setRange(0.0, 50.0)
        self.min_profit.setDecimals(2)
        self.min_profit.setSingleStep(0.10)
        self.min_profit.setValue(0.10)
        self.min_profit.setToolTip("Minimum expected edge required to show an opportunity.")

        self.refresh_btn.setProperty("class", "primary")
        self.refresh_btn.setMinimumWidth(100)
        top.addWidget(self.refresh_btn)
        top.addWidget(self.auto_refresh)
        top.addWidget(QLabel("Interval (s)"))
        top.addWidget(self.interval_sec)
        top.addSpacing(12)
        top.addWidget(QLabel("Min edge (%)"))
        top.addWidget(self.min_profit)
        top.addStretch(1)
        root.addLayout(top)

        # Source toggles (only relevant for Surebets)
        self.sources_box = QGroupBox("Sources (Surebets only; configure in Settings)")
        self.sources_box.setToolTip("Choose sportsbook/odds feeds used for surebet scans.")
        sources_layout = QVBoxLayout(self.sources_box)
        row1 = QHBoxLayout()
        self.src_bovada = QCheckBox("Bovada")
        self.src_bodog = QCheckBox("Bodog")
        self.src_espn = QCheckBox("ESPN")
        self.src_odds_api_io = QCheckBox("Odds-API.io")
        self.src_oddspapi = QCheckBox("OddsPapi")
        self.src_sportsbookapi_rapidapi = QCheckBox("SportsbookAPI")
        for w in [self.src_bovada, self.src_bodog, self.src_espn, self.src_odds_api_io, self.src_oddspapi, self.src_sportsbookapi_rapidapi]:
            row1.addWidget(w)
        row1.addStretch(1)
        sources_layout.addLayout(row1)
        row2 = QHBoxLayout()
        self.src_the_odds_api = QCheckBox("The Odds API")
        self.src_sportapis_com = QCheckBox("SportAPIs.com")
        self.src_sportapi_net = QCheckBox("SportsBetApi")
        self.src_api_football = QCheckBox("API-Football")
        for w in [self.src_the_odds_api, self.src_sportapis_com, self.src_sportapi_net, self.src_api_football]:
            row2.addWidget(w)
        row2.addStretch(1)
        sources_layout.addLayout(row2)
        self._load_settings_into_controls()
        root.addWidget(self.sources_box)

        self.status_label = QLabel("Select a strategy, then click Scan.")
        self.status_label.setStyleSheet(f"color: {TEXT_MUTED};")
        root.addWidget(self.status_label)

        self.table = OpportunityTable(self)
        self.search_bar = SearchBar(self)
        self.search_bar.search_changed.connect(self.table.set_filter_text)
        self.search_bar.min_profit_changed.connect(self.table.set_min_profit)
        self.search_bar.sort_changed.connect(self.table.sort_by_column_key)
        root.addWidget(self.search_bar)

        splitter = QSplitter(Qt.Orientation.Vertical)
        self.details = QPlainTextEdit()
        self.details.setReadOnly(True)
        self.details.setMinimumHeight(100)
        splitter.addWidget(self.table)
        splitter.addWidget(self.details)
        splitter.setStretchFactor(0, 4)
        splitter.setStretchFactor(1, 1)
        root.addWidget(splitter, 1)

        self.refresh_btn.clicked.connect(self._on_refresh)
        self.auto_refresh.stateChanged.connect(self._on_auto_changed)
        self.interval_sec.valueChanged.connect(self._on_interval_changed)
        self.table.itemSelectionChanged.connect(self._on_selection_changed)

        self._strategy_buttons["surebets"].setChecked(True)
        self._current_strategy = "surebets"
        # Enable auto-scanning by default, matching Crypto and Stocks tabs.
        self.auto_refresh.setChecked(True)
        self._on_auto_changed()
        QTimer.singleShot(250, self._on_refresh)

    def _on_strategy_selected(self, key: str):
        self._current_strategy = key
        self.sources_box.setVisible(key == "surebets")
        label = next((l for k, l, _, _ in SPORTS_STRATEGIES if k == key), key)
        self.status_label.setText(f"Strategy: {label}. Click Scan to load.")

    def _load_settings_into_controls(self):
        s = load_settings()
        # Default noisy/geo-blocked feeds to OFF unless explicitly enabled by user.
        self.src_bovada.setChecked(bool(s.get("sports.source.bovada", False)))
        self.src_bodog.setChecked(bool(s.get("sports.source.bodog", False)))
        self.src_espn.setChecked(bool(s.get("sports.source.espn", True)))
        self.src_odds_api_io.setChecked(bool(s.get("sports.source.odds_api_io", False)))
        self.src_oddspapi.setChecked(bool(s.get("sports.source.oddspapi", False)))
        self.src_sportsbookapi_rapidapi.setChecked(bool(s.get("sports.source.sportsbookapi_rapidapi", False)))
        self.src_the_odds_api.setChecked(bool(s.get("sports.source.the_odds_api", False)))
        self.src_sportapis_com.setChecked(bool(s.get("sports.source.sportapis_com", False)))
        self.src_sportapi_net.setChecked(bool(s.get("sports.source.sportapi_net", False)))
        self.src_api_football.setChecked(bool(s.get("sports.source.api_football", False)))
        self.interval_sec.setValue(int(s.get("sports.interval_sec", 30)))
        self.min_profit.setValue(float(s.get("sports.min_edge_percent", 0.25)))

    def _enabled_sources(self) -> list[str]:
        enabled = []
        if self.src_bovada.isChecked():
            enabled.append("bovada")
        if self.src_bodog.isChecked():
            enabled.append("bodog")
        if self.src_espn.isChecked():
            enabled.append("espn")
        if self.src_odds_api_io.isChecked():
            enabled.append("odds_api_io")
        if self.src_oddspapi.isChecked():
            enabled.append("oddspapi")
        if self.src_sportsbookapi_rapidapi.isChecked():
            enabled.append("sportsbookapi_rapidapi")
        if self.src_the_odds_api.isChecked():
            enabled.append("the_odds_api")
        if self.src_sportapis_com.isChecked():
            enabled.append("sportapis_com")
        if self.src_sportapi_net.isChecked():
            enabled.append("sportapi_net")
        if self.src_api_football.isChecked():
            enabled.append("api_football")
        return enabled

    def _get_provider_kwargs(self) -> dict:
        if self._current_strategy == "surebets":
            return {
                "enabled_sources": self._enabled_sources(),
                "min_profit_percent": float(self.min_profit.value()),
            }
        return {}

    def _on_refresh(self):
        if self._worker and self._worker.isRunning():
            return
        provider_class = next((p for k, _, _, p in SPORTS_STRATEGIES if k == self._current_strategy), SportsArbProvider)
        self.status_label.setText("Scanning…")
        self.refresh_btn.setEnabled(False)
        self._worker = FetchSportsWorker(provider_class, self._get_provider_kwargs())
        self._worker.finished.connect(self._on_finished)
        self._worker.error.connect(self._on_error)
        self._worker.start()

    def _on_finished(self, opps: list[Opportunity]):
        self.table.set_opportunities(opps)
        label = next((l for k, l, _, _ in SPORTS_STRATEGIES if k == self._current_strategy), self._current_strategy)
        self.status_label.setText(f"Found {len(opps)} {label} opportunities. Select a row for details.")
        self.refresh_btn.setEnabled(True)

    def _on_error(self, msg: str):
        self.table.set_opportunities([])
        self.status_label.setText(f"Error: {msg}")
        self.refresh_btn.setEnabled(True)

    def _on_auto_changed(self):
        if self.auto_refresh.isChecked():
            self._auto_timer.start(int(self.interval_sec.value()) * 1000)
        else:
            self._auto_timer.stop()

    def _on_interval_changed(self):
        # Persist interval so it matches Settings defaults.
        s = load_settings()
        s["sports.interval_sec"] = int(self.interval_sec.value())
        save_settings(s)
        if self.auto_refresh.isChecked():
            self._auto_timer.start(int(self.interval_sec.value()) * 1000)

    def _on_selection_changed(self):
        items = self.table.selectedItems()
        if not items:
            self.details.setPlainText("")
            return
        row = items[0].row()
        opp = self.table.get_opportunity(row)
        if not opp:
            self.details.setPlainText("")
            return
        raw = opp.raw or {}
        # SportsArbProvider nests best/stakes under raw.raw
        inner = raw.get("raw") or raw
        best = inner.get("best") or {}
        stakes = inner.get("stakes_percent") or {}
        lines = [f"{opp.asset}", f"Edge: {opp.net_profit_percent:.2f}%"]
        if best:
            lines.append("")
            lines.append("Best odds by outcome:")
            for out in sorted(best.keys()):
                src, odds = best[out]
                lines.append(f"  - {out}: {odds:.2f} @ {src}")
        if stakes:
            lines.append("")
            lines.append("Suggested stake split (% of total):")
            for out in sorted(stakes.keys()):
                lines.append(f"  - {out}: {stakes[out]:.1f}%")
        if not best and not stakes:
            lines.append("")
            lines.append(opp.status or "")
        self.details.setPlainText("\n".join(lines))
