"""Main window with only Crypto, Stocks, and Sports Betting tabs."""

from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QTabWidget,
    QPushButton,
    QHBoxLayout,
    QDialog,
    QDialogButtonBox,
    QLabel,
    QFrame,
    QGraphicsDropShadowEffect,
)
from PySide6.QtGui import QColor, QIcon, QPixmap, QPainter, QFont
from PySide6.QtCore import Qt

from src.utils.settings_store import get_trial_mode
from src.app.ui.theme import BG_CARD, BORDER, TEXT, ACCENT  # theme colors for consistent styling
from .errors_dialog import ErrorsDialog
from .api_status_dialog import ApiStatusDialog
from .strategy_test_dialog import StrategyTestDialog
from .lean_dialog import LeanDialog
from .venue_access_dialog import VenueAccessDialog
from .pages.all_page import AllPage
from .pages.crypto_page import CryptoPage
from .pages.reddit_page import RedditPage
from .pages.stocks_page import StocksPage
from .pages.sports_page import SportsPage
from .pages.settings_page import SettingsPage


class MainWindow(QMainWindow):
    """ArbBot main window: only Crypto, Stocks, Sports Betting (3 tabs). Settings in dialog."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("ArbBot")
        # App icon (shows in titlebar/taskbar)
        icon_pix = self._make_r_logo_pixmap(128)
        if not icon_pix.isNull():
            self.setWindowIcon(QIcon(icon_pix))
        self.setMinimumSize(880, 640)
        self.resize(960, 720)
        self.menuBar().setVisible(False)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)

        # Top header bar – modern flat design
        header = QFrame()
        header.setObjectName("mainHeader")
        header.setStyleSheet(f"""
            QFrame#mainHeader {{
                background: {BG_CARD};
                border-bottom: 1px solid {BORDER};
            }}
        """)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(24, 16, 24, 16)

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(16)
        shadow.setOffset(0, 2)
        shadow.setColor(QColor(0, 0, 0, 80))
        header.setGraphicsEffect(shadow)
        # Title + logo
        pix = self._make_r_logo_pixmap(28)
        if not pix.isNull():
            logo = QLabel()
            logo.setPixmap(pix)
            header_layout.addWidget(logo)

        title = QLabel("ArbBot")
        title.setStyleSheet("font-size: 20pt; font-weight: 700; color: #f0f4f8; letter-spacing: -0.5px;")
        header_layout.addWidget(title)
        header_layout.addStretch(1)
        errors_btn = QPushButton("Errors")
        errors_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        errors_btn.clicked.connect(self._open_errors_dialog)
        errors_btn.setToolTip("Open recent application/runtime errors.")
        header_layout.addWidget(errors_btn)
        test_btn = QPushButton("Test Strategy")
        test_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        test_btn.clicked.connect(self._open_test_strategy_dialog)
        test_btn.setToolTip("Run a single strategy simulation with step-by-step output.")
        header_layout.addWidget(test_btn)
        api_btn = QPushButton("API Status")
        api_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        api_btn.clicked.connect(self._open_api_status_dialog)
        api_btn.setToolTip("View configured API keys and integration status details.")
        header_layout.addWidget(api_btn)
        venue_btn = QPushButton("Venue Access")
        venue_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        venue_btn.clicked.connect(self._open_venue_access_dialog)
        venue_btn.setToolTip("Open links to buy/sell venues and manual access requirements.")
        header_layout.addWidget(venue_btn)
        exit_btn = QPushButton("Emergency Exit")
        exit_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        exit_btn.clicked.connect(self._emergency_exit)
        exit_btn.setToolTip("Panic button for future live execution shutdown.")
        header_layout.addWidget(exit_btn)
        lean_btn = QPushButton("LEAN")
        lean_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        lean_btn.clicked.connect(self._open_lean_dialog)
        lean_btn.setToolTip("Open LEAN backtesting connection dialog.")
        header_layout.addWidget(lean_btn)
        settings_btn = QPushButton("Settings & API Keys")
        settings_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        settings_btn.clicked.connect(self._open_settings_dialog)
        settings_btn.setToolTip("Open settings, strategy parameters, and API key editor.")
        header_layout.addWidget(settings_btn)
        layout.addWidget(header)

        # Tab content area with padding
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(16, 16, 16, 16)
        tabs = QTabWidget()
        tabs.addTab(AllPage(), "All")
        tabs.addTab(CryptoPage(), "Crypto")
        tabs.addTab(StocksPage(), "Stocks")
        tabs.addTab(SportsPage(), "Sports Betting")
        tabs.addTab(RedditPage(), "Reddit")
        content_layout.addWidget(tabs)
        layout.addWidget(content)

        self._update_status()

    def _make_r_logo_pixmap(self, size: int) -> QPixmap:
        """Create a simple 'R' logo pixmap without external assets."""
        if size <= 0:
            return QPixmap()
        pix = QPixmap(size, size)
        pix.fill(Qt.GlobalColor.transparent)

        p = QPainter(pix)
        try:
            p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            # Background rounded square
            bg = QColor("#0f172a")  # dark slate
            fg = QColor("#10b981")  # emerald
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(bg)
            r = int(size * 0.22)
            p.drawRoundedRect(0, 0, size, size, r, r)

            # Letter R
            f = QFont("Segoe UI", int(size * 0.62))
            f.setBold(True)
            p.setFont(f)
            p.setPen(fg)
            p.drawText(pix.rect(), Qt.AlignmentFlag.AlignCenter, "R")
        finally:
            p.end()
        return pix

    def _update_status(self):
        if get_trial_mode():
            self.statusBar().showMessage("Trial mode: ON – using fake money (no real orders)")
        else:
            self.statusBar().showMessage("Live mode – real orders enabled (use with caution)")

    def _open_settings_dialog(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("Settings & API Keys")
        dlg.setMinimumSize(720, 560)
        dlg.resize(900, 640)
        layout = QVBoxLayout(dlg)
        settings_page = SettingsPage()
        settings_page.keys_changed.connect(self._update_status)
        layout.addWidget(settings_page)
        ok = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        ok.accepted.connect(dlg.accept)
        layout.addWidget(ok)
        dlg.exec()
        self._update_status()

    def _open_errors_dialog(self):
        dlg = ErrorsDialog(self)
        dlg.exec()

    def _open_api_status_dialog(self):
        dlg = ApiStatusDialog(self)
        dlg.exec()

    def _open_test_strategy_dialog(self):
        dlg = StrategyTestDialog(self)
        dlg.exec()

    def _open_venue_access_dialog(self):
        dlg = VenueAccessDialog(self)
        dlg.exec()

    def _emergency_exit(self):
        # Placeholder: execution engine is not live yet; still provides a one-click "panic" UX.
        from PySide6.QtWidgets import QMessageBox

        QMessageBox.warning(
            self,
            "Emergency Exit",
            "Emergency Exit triggered.\n\nLive execution is not enabled yet, so this only stops/simulates. "
            "When real execution is implemented, this will liquidate both sides of a broken arb.",
        )

    def _open_lean_dialog(self):
        dlg = LeanDialog(self)
        dlg.exec()
