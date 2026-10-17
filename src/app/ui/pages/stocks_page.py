"""Stocks arbitrage page – all stock strategies in one tab."""

from PySide6.QtWidgets import (
    QVBoxLayout,
    QHBoxLayout,
    QWidget,
    QPushButton,
    QLabel,
    QFrame,
    QButtonGroup,
    QScrollArea,
    QCheckBox,
    QSpinBox,
)
from PySide6.QtCore import Signal, QThread, Qt, QTimer

from src.models.opportunity import Opportunity
from src.providers.stocks import StocksArbProvider
from src.providers.stub_providers import (
    IpoArbitrageProvider,
    MergerArbitrageProvider,
    EtfSpotArbProvider,
    IndexReconstitutionProvider,
    EtfNavArbitrageProvider,
    DualListingAdrProvider,
    RentalArbitrageProvider,
    InventoryArbProvider,
    AdSpendArbProvider,
    LaborArbitrageProvider,
)
from src.providers.volatility import StocksVolatilityArbProvider
from ..search_bar import SearchBar
from ..opportunity_table import OpportunityTable
from ..theme import ACCENT, ACCENT_HOVER, BG_CARD, BORDER, TEXT_MUTED, TEXT
from src.utils.settings_store import load_settings, save_settings


STOCKS_STRATEGIES = [
    ("cross_venue", "Cross-Venue", "Yahoo vs Stooq price spread", StocksArbProvider),
    ("volatility", "Volatility Arb", "Realized vol ranking (indicative)", StocksVolatilityArbProvider),
    ("ipo", "IPO Arbitrage", "Gray market vs listing", IpoArbitrageProvider),
    ("merger", "Merger Arbitrage", "Acquirer/target spread", MergerArbitrageProvider),
    ("etf_spot", "ETF-Spot Arb", "ETF vs underlying", EtfSpotArbProvider),
    ("index_recon", "Index Reconstitution", "S&P add/remove", IndexReconstitutionProvider),
    ("etf_nav", "ETF-NAV Arbitrage", "Premium/discount to NAV", EtfNavArbitrageProvider),
    ("dual_listing", "Dual Listing / ADR", "ADR vs local exchange", DualListingAdrProvider),
    ("rental", "Rental Arbitrage", "Lease vs sublease spread", RentalArbitrageProvider),
    ("inventory", "Inventory Arb", "Wholesale vs retail", InventoryArbProvider),
    ("ad_spend", "Ad-Spend Arb", "CPM spread across networks", AdSpendArbProvider),
    ("labor", "Labor Arbitrage", "Staffing rate spread", LaborArbitrageProvider),
]


class FetchStocksWorker(QThread):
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
        self._key = key
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(56)
        self.setMinimumWidth(110)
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


class StocksPage(QWidget):
    """Stocks tab – strategy selector + table."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._worker = None
        self._auto_timer = QTimer(self)
        self._auto_timer.setSingleShot(False)
        self._auto_timer.timeout.connect(self._on_refresh)
        self._strategy_buttons: dict[str, StrategyCard] = {}
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(0, 0, 0, 0)

        strategy_frame = QFrame()
        strategy_frame.setObjectName("strategySelector")
        strategy_frame.setStyleSheet("QFrame#strategySelector { background: transparent; border: none; }")
        strategy_layout = QHBoxLayout(strategy_frame)
        strategy_layout.setContentsMargins(0, 0, 0, 0)
        strategy_layout.setSpacing(10)

        self._strategy_group = QButtonGroup(self)
        self._strategy_group.setExclusive(True)

        for key, label, desc, _ in STOCKS_STRATEGIES:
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
        layout.addWidget(scroll)

        self.table = OpportunityTable(self)
        self.search_bar = SearchBar(self)
        self.search_bar.search_changed.connect(self._on_search_changed)
        self.search_bar.min_profit_changed.connect(self._on_min_profit_changed)
        self.search_bar.sort_changed.connect(self.table.sort_by_column_key)
        layout.addWidget(self.search_bar)

        toolbar = QHBoxLayout()
        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.setProperty("class", "primary")
        self.refresh_btn.setMinimumWidth(100)
        self.refresh_btn.clicked.connect(self._on_refresh)
        self.refresh_btn.setToolTip("Run the selected stocks strategy now.")

        self.auto_refresh = QCheckBox("Auto")
        self.auto_refresh.setToolTip("Automatically refresh stocks opportunities.")
        self.interval_sec = QSpinBox()
        self.interval_sec.setRange(10, 600)
        s = load_settings()
        self.interval_sec.setValue(int(s.get("stocks.interval_sec", 60)))
        self.interval_sec.setToolTip("Seconds between automatic stock refreshes.")
        self.auto_refresh.setChecked(True)

        self.status_label = QLabel("Select a strategy above, then click Refresh")
        self.status_label.setStyleSheet(f"color: {TEXT_MUTED};")
        toolbar.addWidget(self.refresh_btn)
        toolbar.addWidget(self.auto_refresh)
        toolbar.addWidget(QLabel("Interval (s)"))
        toolbar.addWidget(self.interval_sec)
        toolbar.addWidget(self.status_label)
        toolbar.addStretch(1)
        layout.addLayout(toolbar)
        layout.addWidget(self.table)

        self._strategy_buttons["cross_venue"].setChecked(True)
        self._current_strategy = "cross_venue"

        self.auto_refresh.stateChanged.connect(self._on_auto_changed)
        self.interval_sec.valueChanged.connect(self._on_interval_changed)
        self._on_auto_changed()
        QTimer.singleShot(250, self._on_refresh)

    def _on_strategy_selected(self, key: str):
        self._current_strategy = key
        label = next((l for k, l, _, _ in STOCKS_STRATEGIES if k == key), key)
        self.status_label.setText(f"Strategy: {label}. Click Refresh to load.")

    def _on_search_changed(self, text: str):
        self.table.set_filter_text(text)

    def _on_min_profit_changed(self, val: float):
        self.table.set_min_profit(val)

    def _on_refresh(self):
        if self._worker and self._worker.isRunning():
            return
        provider_class = next((p for k, _, _, p in STOCKS_STRATEGIES if k == self._current_strategy), StocksArbProvider)
        self.status_label.setText("Fetching…")
        self.refresh_btn.setEnabled(False)
        self._worker = FetchStocksWorker(provider_class)
        self._worker.finished.connect(self._on_finished)
        self._worker.error.connect(self._on_error)
        self._worker.start()

    def _on_finished(self, opps: list[Opportunity]):
        self.table.set_opportunities(opps)
        label = next((l for k, l, _, _ in STOCKS_STRATEGIES if k == self._current_strategy), self._current_strategy)
        self.status_label.setText(f"Loaded {len(opps)} {label} opportunities")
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
        s = load_settings()
        s["stocks.interval_sec"] = int(self.interval_sec.value())
        save_settings(s)
        if self.auto_refresh.isChecked():
            self._auto_timer.start(int(self.interval_sec.value()) * 1000)
