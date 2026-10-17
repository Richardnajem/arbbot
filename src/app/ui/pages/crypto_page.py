"""Crypto arbitrage page – all crypto strategies in one tab."""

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
from src.providers.crypto import CryptoArbProvider
from src.providers.triangular import TriangularArbProvider
from src.providers.funding_rate import FundingRateProvider
from src.providers.cex_dex import CexDexProvider
from src.providers.flash_loan import FlashLoanProvider
from src.providers.volatility import CryptoVolatilityArbProvider
from src.providers.stub_providers import (
    StablecoinPegProvider,
    RwaAtomicSwapsProvider,
    LstLrtLoopingProvider,
    MevBoostedStakingProvider,
    CashCarryBasisProvider,
    PrivateCreditProvider,
    CollateralizedLendingProvider,
)
from ..search_bar import SearchBar
from ..opportunity_table import OpportunityTable
from ..theme import ACCENT, ACCENT_HOVER, BG_CARD, BORDER, TEXT_MUTED, TEXT
from src.utils.settings_store import get_arbitrage_settings


# Strategy config: (key, label, description, provider_class)
CRYPTO_STRATEGIES = [
    ("cross_exchange", "Cross-Exchange", "CEX price differences (Binance, Kraken)", CryptoArbProvider),
    ("triangular", "Triangular", "3-leg arbitrage (BTC→ETH→USDT)", TriangularArbProvider),
    ("funding_rate", "Funding Rate Arb", "Long/short funding rate spread", FundingRateProvider),
    ("cex_dex", "CEX-DEX Basis", "Centralized vs DEX spread", CexDexProvider),
    ("volatility", "Volatility Arb", "Realized vol ranking (indicative)", CryptoVolatilityArbProvider),
    ("stablecoin_peg", "Stablecoin Peg Arb", "USDC/USDT/Dai depeg", StablecoinPegProvider),
    ("flash_loan", "Flash Loans", "DeFi atomic arbitrage (Aave, dYdX)", FlashLoanProvider),
    ("rwa_atomic", "RWA Atomic Swaps", "Tokenized real-world assets", RwaAtomicSwapsProvider),
    ("private_credit", "Private Credit", "DeFi institutional credit", PrivateCreditProvider),
    ("collateralized", "Collateralized Lending", "Aave/Compound rate spread", CollateralizedLendingProvider),
    ("lst_lrt", "LST-LRT Looping", "stETH, ezETH restaking", LstLrtLoopingProvider),
    ("mev_staking", "MEV-Boosted Staking", "Flashbots + validator", MevBoostedStakingProvider),
    ("cash_carry", "Cash & Carry (Basis)", "Spot vs futures basis", CashCarryBasisProvider),
]


class FetchCryptoWorker(QThread):
    """Background worker for crypto strategy fetch."""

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
    """Clickable strategy card for crypto strategies."""

    def __init__(self, key: str, label: str, description: str, parent=None):
        super().__init__(parent)
        self._key = key
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(64)
        self.setMinimumWidth(130)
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
                    background: rgba(46, 160, 67, 0.25);
                    border: 2px solid {ACCENT};
                    border-radius: 12px;
                    padding: 12px 16px;
                    text-align: left;
                    font-weight: 600;
                    color: {TEXT};
                }}
                QPushButton:hover {{
                    background: rgba(46, 160, 67, 0.35);
                    border-color: {ACCENT_HOVER};
                }}
            """)
        else:
            self.setStyleSheet(f"""
                QPushButton {{
                    background: {BG_CARD};
                    border: 1px solid {BORDER};
                    border-radius: 12px;
                    padding: 12px 16px;
                    text-align: left;
                    font-weight: 500;
                    color: {TEXT_MUTED};
                }}
                QPushButton:hover {{
                    background: #21262d;
                    border-color: {TEXT_MUTED};
                    color: {TEXT};
                }}
            """)


class CryptoPage(QWidget):
    """Crypto tab – strategy selector + table for all crypto arbitrage types."""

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

        # Strategy selector – horizontal scroll of cards
        strategy_frame = QFrame()
        strategy_frame.setObjectName("strategySelector")
        strategy_frame.setStyleSheet("QFrame#strategySelector { background: transparent; border: none; }")
        strategy_layout = QHBoxLayout(strategy_frame)
        strategy_layout.setContentsMargins(0, 0, 0, 0)
        strategy_layout.setSpacing(10)

        self._strategy_group = QButtonGroup(self)
        self._strategy_group.setExclusive(True)

        for key, label, desc, _ in CRYPTO_STRATEGIES:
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
        scroll.setMaximumHeight(100)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        layout.addWidget(scroll)

        # Search bar
        self.table = OpportunityTable(self)
        self.search_bar = SearchBar(self)
        self.search_bar.search_changed.connect(self._on_search_changed)
        self.search_bar.min_profit_changed.connect(self._on_min_profit_changed)
        self.search_bar.sort_changed.connect(self.table.sort_by_column_key)
        layout.addWidget(self.search_bar)

        # Toolbar
        toolbar = QHBoxLayout()
        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.setProperty("class", "primary")
        self.refresh_btn.setMinimumWidth(100)
        self.refresh_btn.clicked.connect(self._on_refresh)
        self.refresh_btn.setToolTip("Run the selected crypto strategy now.")

        self.auto_refresh = QCheckBox("Auto")
        self.auto_refresh.setToolTip("Automatically refresh crypto opportunities.")
        self.interval_sec = QSpinBox()
        self.interval_sec.setRange(5, 300)
        self.interval_sec.setValue(int(get_arbitrage_settings().get("crypto_scan_interval_sec", 10)))
        self.interval_sec.setToolTip("Seconds between automatic crypto refreshes.")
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

        # Select first strategy by default
        self._strategy_buttons["cross_exchange"].setChecked(True)
        self._current_strategy = "cross_exchange"

        self.auto_refresh.stateChanged.connect(self._on_auto_changed)
        self.interval_sec.valueChanged.connect(self._on_interval_changed)
        self._on_auto_changed()
        QTimer.singleShot(250, self._on_refresh)

    def _on_strategy_selected(self, key: str):
        self._current_strategy = key
        label = next((l for k, l, _, _ in CRYPTO_STRATEGIES if k == key), key)
        self.status_label.setText(f"Strategy: {label}. Click Refresh to load.")

    def _on_search_changed(self, text: str):
        self.table.set_filter_text(text)

    def _on_min_profit_changed(self, val: float):
        self.table.set_min_profit(val)

    def _on_refresh(self):
        if self._worker and self._worker.isRunning():
            return
        provider_class = next((p for k, _, _, p in CRYPTO_STRATEGIES if k == self._current_strategy), CryptoArbProvider)
        self.status_label.setText("Fetching…")
        self.refresh_btn.setEnabled(False)
        self._worker = FetchCryptoWorker(provider_class)
        self._worker.finished.connect(self._on_finished)
        self._worker.error.connect(self._on_error)
        self._worker.start()

    def _on_auto_changed(self):
        if self.auto_refresh.isChecked():
            self._auto_timer.start(int(self.interval_sec.value()) * 1000)
        else:
            self._auto_timer.stop()

    def _on_interval_changed(self):
        if self.auto_refresh.isChecked():
            self._auto_timer.start(int(self.interval_sec.value()) * 1000)

    def _on_finished(self, opps: list[Opportunity]):
        self.table.set_opportunities(opps)
        label = next((l for k, l, _, _ in CRYPTO_STRATEGIES if k == self._current_strategy), self._current_strategy)
        self.status_label.setText(f"Loaded {len(opps)} {label} opportunities")
        self.refresh_btn.setEnabled(True)

    def _on_error(self, msg: str):
        self.table.set_opportunities([])
        self.status_label.setText(f"Error: {msg}")
        self.refresh_btn.setEnabled(True)
