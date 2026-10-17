"""Modern dark UI theme – refined typography, accent color, and spacing."""

from __future__ import annotations

from PySide6.QtGui import QPalette, QColor, QFont
from PySide6.QtWidgets import QApplication


# Palette – modern dark base with emerald accent
BG_DARK = "#0a0e14"
BG_CARD = "#131920"
BG_INPUT = "#1a222d"
BORDER = "#2a3544"
BORDER_FOCUS = "#3b82f6"
TEXT = "#f0f4f8"
TEXT_MUTED = "#94a3b8"
ACCENT = "#10b981"
ACCENT_HOVER = "#34d399"
LINK = "#60a5fa"
DANGER = "#f87171"


def apply_dark_theme(app: QApplication) -> None:
    """Apply a modern dark theme (GitHub-style with green accent)."""
    app.setStyle("Fusion")

    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(BG_DARK))
    palette.setColor(QPalette.WindowText, QColor(TEXT))
    palette.setColor(QPalette.Base, QColor(BG_INPUT))
    palette.setColor(QPalette.AlternateBase, QColor(BG_CARD))
    palette.setColor(QPalette.ToolTipBase, QColor(BG_CARD))
    palette.setColor(QPalette.ToolTipText, QColor(TEXT))
    palette.setColor(QPalette.Text, QColor(TEXT))
    palette.setColor(QPalette.Button, QColor(BG_CARD))
    palette.setColor(QPalette.ButtonText, QColor(TEXT))
    palette.setColor(QPalette.BrightText, QColor("#ffffff"))
    palette.setColor(QPalette.Link, QColor(LINK))
    palette.setColor(QPalette.Highlight, QColor(ACCENT))
    palette.setColor(QPalette.HighlightedText, QColor("#ffffff"))
    palette.setColor(QPalette.PlaceholderText, QColor(TEXT_MUTED))
    app.setPalette(palette)

    # Base font
    font = QFont("Segoe UI", 10)
    app.setFont(font)

    sheet = """
        QWidget {{
            font-family: "Inter", "Segoe UI", "SF Pro Display", system-ui, sans-serif;
            font-size: 10pt;
            color: {TEXT};
        }}

        QMainWindow {{
            background: {BG_DARK};
        }}

        /* Tabs – modern pill style */
        QTabWidget::pane {{
            border: 1px solid {BORDER};
            border-top: none;
            border-radius: 0 0 16px 16px;
            background: {BG_DARK};
            top: -1px;
            padding: 20px;
        }}

        QTabBar::tab {{
            background: transparent;
            color: {TEXT_MUTED};
            padding: 14px 24px;
            margin-right: 6px;
            min-width: 110px;
            font-weight: 600;
            font-size: 10.5pt;
            border-radius: 10px;
        }}

        QTabBar::tab:selected {{
            color: {TEXT};
            background: rgba(16, 185, 129, 0.2);
            border: 1px solid {ACCENT};
        }}

        QTabBar::tab:hover:!selected {{
            color: {TEXT};
            background: {BG_CARD};
        }}

        /* Buttons */
        QPushButton {{
            background: {BG_CARD};
            color: {TEXT};
            border: 1px solid {BORDER};
            border-radius: 8px;
            padding: 8px 16px;
            font-weight: 500;
        }}

        QPushButton:hover {{
            background: #21262d;
            border-color: {TEXT_MUTED};
        }}

        QPushButton:pressed {{
            background: {BG_INPUT};
        }}

        QPushButton:disabled {{
            color: {TEXT_MUTED};
            border-color: {BORDER};
        }}

        /* Primary-style button (e.g. Refresh, Save) */
        QPushButton[class="primary"] {{
            background: {ACCENT};
            border-color: {ACCENT};
            color: #fff;
        }}

        QPushButton[class="primary"]:hover {{
            background: {ACCENT_HOVER};
            border-color: {ACCENT_HOVER};
        }}

        /* Inputs */
        QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {{
            background: {BG_INPUT};
            color: {TEXT};
            border: 1px solid {BORDER};
            border-radius: 8px;
            padding: 8px 12px;
            selection-background-color: {ACCENT};
        }}

        QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
            border-color: {BORDER_FOCUS};
        }}

        QComboBox::drop-down {{
            border: none;
            padding-right: 8px;
        }}

        /* Group boxes – card style */
        QGroupBox {{
            border: 1px solid {BORDER};
            border-radius: 12px;
            margin-top: 14px;
            padding: 16px 16px 8px 16px;
            font-weight: 500;
        }}

        QGroupBox::title {{
            subcontrol-origin: margin;
            subcontrol-position: top left;
            left: 12px;
            padding: 0 8px;
            color: {TEXT_MUTED};
            font-size: 9pt;
        }}

        /* Table */
        QTableWidget {{
            background: {BG_DARK};
            gridline-color: {BORDER};
            border: 1px solid {BORDER};
            border-radius: 12px;
        }}

        QTableWidget::item {{
            padding: 10px 8px;
        }}

        QTableWidget::item:selected {{
            background: rgba(16, 185, 129, 0.2);
        }}

        QTableWidget::item:hover {{
            background: {BG_CARD};
        }}

        QHeaderView::section {{
            background: {BG_CARD};
            color: {TEXT_MUTED};
            border: none;
            border-bottom: 2px solid {BORDER};
            padding: 10px 8px;
            font-weight: 600;
        }}

        /* Scrollbars */
        QScrollBar:vertical {{
            background: {BG_DARK};
            width: 10px;
            margin: 0;
            border-radius: 5px;
        }}

        QScrollBar::handle:vertical {{
            background: {BORDER};
            min-height: 40px;
            border-radius: 5px;
        }}

        QScrollBar::handle:vertical:hover {{
            background: {TEXT_MUTED};
        }}

        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            height: 0;
        }}

        QScrollBar:horizontal {{
            background: {BG_DARK};
            height: 10px;
            margin: 0;
            border-radius: 5px;
        }}

        QScrollBar::handle:horizontal {{
            background: {BORDER};
            min-width: 40px;
            border-radius: 5px;
        }}

        QScrollBar::handle:horizontal:hover {{
            background: {TEXT_MUTED};
        }}

        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
            width: 0;
        }}

        /* Checkbox */
        QCheckBox {{
            spacing: 8px;
        }}

        QCheckBox::indicator {{
            width: 18px;
            height: 18px;
            border: 2px solid {BORDER};
            border-radius: 4px;
            background: {BG_INPUT};
        }}

        QCheckBox::indicator:checked {{
            background: {ACCENT};
            border-color: {ACCENT};
        }}

        QCheckBox::indicator:hover {{
            border-color: {TEXT_MUTED};
        }}

        /* Plain text edit */
        QPlainTextEdit {{
            background: {BG_INPUT};
            border: 1px solid {BORDER};
            border-radius: 8px;
            padding: 8px;
            color: {TEXT};
        }}

        /* Status bar */
        QStatusBar {{
            background: {BG_CARD};
            color: {TEXT_MUTED};
            border-top: 1px solid {BORDER};
            padding: 6px 12px;
        }}

        /* Dialog */
        QDialog {{
            background: {BG_DARK};
        }}

        QDialogButtonBox QPushButton {{
            min-width: 80px;
        }}
    """
    app.setStyleSheet(sheet.format(
        TEXT=TEXT, BG_DARK=BG_DARK, BORDER=BORDER, TEXT_MUTED=TEXT_MUTED,
        ACCENT=ACCENT, ACCENT_HOVER=ACCENT_HOVER, BG_CARD=BG_CARD,
        BG_INPUT=BG_INPUT, BORDER_FOCUS=BORDER_FOCUS,
    ))


def primary_button(button: "QPushButton") -> None:
    """Mark a button as primary (accent color). Use after creation."""
    try:
        button.setProperty("class", "primary")
        button.style().unpolish(button)
        button.style().polish(button)
    except Exception:
        pass
