"""All strategies page – merged opportunities across all categories."""

from PySide6.QtWidgets import QVBoxLayout, QHBoxLayout, QWidget, QPushButton, QLabel, QCheckBox, QSpinBox
from PySide6.QtCore import Signal, QThread, QTimer

from src.models.opportunity import Opportunity
from src.providers.all_opportunities import AllOpportunitiesProvider
from ..search_bar import SearchBar
from ..opportunity_table import OpportunityTable
from ..theme import TEXT_MUTED


class FetchAllWorker(QThread):
    finished = Signal(list)
    error = Signal(str)

    def run(self):
        try:
            opps = AllOpportunitiesProvider().fetch_opportunities()
            self.finished.emit(opps)
        except Exception as e:
            self.error.emit(str(e))


class AllPage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._worker = None
        self._auto_timer = QTimer(self)
        self._auto_timer.setSingleShot(False)
        self._auto_timer.timeout.connect(self._on_refresh)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        self.search_bar = SearchBar(self)
        self.table = OpportunityTable(self)
        self.search_bar.search_changed.connect(self.table.set_filter_text)
        self.search_bar.min_profit_changed.connect(self.table.set_min_profit)
        self.search_bar.sort_changed.connect(self.table.sort_by_column_key)
        layout.addWidget(self.search_bar)

        toolbar = QHBoxLayout()
        self.refresh_btn = QPushButton("Scan All")
        self.refresh_btn.setProperty("class", "primary")
        self.refresh_btn.setMinimumWidth(110)
        self.refresh_btn.clicked.connect(self._on_refresh)
        self.refresh_btn.setToolTip("Run all providers and merge results into one table.")

        self.auto_refresh = QCheckBox("Auto")
        self.auto_refresh.setToolTip("Automatically re-run all strategy scans at the selected interval.")
        self.interval_sec = QSpinBox()
        self.interval_sec.setRange(5, 300)
        self.interval_sec.setValue(20)
        self.interval_sec.setToolTip("Seconds between automatic scans when Auto is enabled.")
        self.auto_refresh.setChecked(True)

        self.status_label = QLabel("Click Scan All to run every strategy.")
        self.status_label.setStyleSheet(f"color: {TEXT_MUTED};")

        toolbar.addWidget(self.refresh_btn)
        toolbar.addWidget(self.auto_refresh)
        toolbar.addWidget(QLabel("Interval (s)"))
        toolbar.addWidget(self.interval_sec)
        toolbar.addWidget(self.status_label)
        toolbar.addStretch(1)
        layout.addLayout(toolbar)
        layout.addWidget(self.table, 1)

        self.auto_refresh.stateChanged.connect(self._on_auto_changed)
        self.interval_sec.valueChanged.connect(self._on_interval_changed)
        self._on_auto_changed()
        QTimer.singleShot(250, self._on_refresh)

    def _on_refresh(self):
        if self._worker and self._worker.isRunning():
            return
        self.status_label.setText("Scanning…")
        self.refresh_btn.setEnabled(False)
        self._worker = FetchAllWorker()
        self._worker.finished.connect(self._on_finished)
        self._worker.error.connect(self._on_error)
        self._worker.start()

    def _on_finished(self, opps: list[Opportunity]):
        self.table.set_opportunities(opps)
        self.status_label.setText(f"Loaded {len(opps)} opportunities (all strategies).")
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
        if self.auto_refresh.isChecked():
            self._auto_timer.start(int(self.interval_sec.value()) * 1000)

