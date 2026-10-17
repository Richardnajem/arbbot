"""Sub-window for specific arbitrage verticals."""

from PySide6.QtWidgets import (
    QMainWindow,
    QTabWidget,
    QWidget,
    QVBoxLayout,
)


class SubWindow(QMainWindow):
    """Window for a specific arbitrage vertical (e.g. Crypto, Sports)."""

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"ArbBot - {title}")
        self.setMinimumSize(800, 600)
        self.resize(900, 700)
        
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        
    def add_page(self, page: QWidget, title: str):
        self.tabs.addTab(page, title)
