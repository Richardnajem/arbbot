"""Search and filter bar widget."""

from PySide6.QtWidgets import (
    QWidget,
    QHBoxLayout,
    QLineEdit,
    QLabel,
    QDoubleSpinBox,
    QComboBox,
)
from PySide6.QtCore import Signal


# Column keys for "Sort by" dropdown (must match OpportunityTable.COLUMNS)
SORT_OPTIONS = [
    ("net_profit_percent", "Net Profit %"),
    ("category", "Category"),
    ("asset", "Asset"),
    ("buy_venue", "Buy Venue"),
    ("sell_venue", "Sell Venue"),
    ("spread_percent", "Spread %"),
    ("buy_price", "Buy Price"),
    ("sell_price", "Sell Price"),
    ("timestamp", "Timestamp"),
]


class SearchBar(QWidget):
    """Reusable search and filter bar."""

    search_changed = Signal(str)
    min_profit_changed = Signal(float)
    sort_changed = Signal(str, bool)  # column_key, descending

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        layout.addWidget(QLabel("Search:"))
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Filter by asset or venue...")
        self.search_input.setToolTip("Type asset, buy venue, or sell venue text to filter rows.")
        self.search_input.setMinimumWidth(180)
        self.search_input.textChanged.connect(self.search_changed.emit)
        layout.addWidget(self.search_input)

        layout.addSpacing(16)
        layout.addWidget(QLabel("Min Profit %:"))
        self.min_profit_spin = QDoubleSpinBox()
        self.min_profit_spin.setRange(0.0, 100.0)
        self.min_profit_spin.setDecimals(2)
        self.min_profit_spin.setSingleStep(0.1)
        self.min_profit_spin.setValue(0.0)
        self.min_profit_spin.setToolTip("Hide any opportunity below this net profit %.") 
        self.min_profit_spin.valueChanged.connect(self.min_profit_changed.emit)
        layout.addWidget(self.min_profit_spin)

        layout.addSpacing(12)
        layout.addWidget(QLabel("Sort by:"))
        self.sort_combo = QComboBox()
        for _key, label in SORT_OPTIONS:
            self.sort_combo.addItem(label, _key)
        self.sort_combo.setToolTip("Sort rows by selected field (highest values first).")
        self.sort_combo.currentIndexChanged.connect(self._emit_sort)
        layout.addWidget(self.sort_combo)

        layout.addStretch(1)

    def _emit_sort(self):
        key = self.sort_combo.currentData()
        if key:
            self.sort_changed.emit(key, True)  # descending by default (best profit first)
