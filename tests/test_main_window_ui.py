"""Basic UI tests for the main window tabs.

These are lightweight smoke tests that run without an actual display.  They
ensure the main window exposes the expected tabs and labels.

Run via pytest (e.g. ``python -m pytest tests/test_main_window_ui.py -v``).
"""

import pytest
from PySide6.QtWidgets import QApplication, QTabWidget


@pytest.fixture(scope="session", autouse=True)
def qapp():
    """Ensure a single QApplication exists for all tests."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_main_window_has_expected_tabs(qapp):
    from src.app.ui.main_window import MainWindow

    win = MainWindow()
    # locate the tab widget and inspect its contents
    tabs: QTabWidget = win.findChild(QTabWidget)
    assert tabs is not None, "Main window should contain a QTabWidget"
    assert tabs.count() == 5, "There should be exactly five tabs"

    labels = [tabs.tabText(i) for i in range(tabs.count())]
    assert labels == ["All", "Crypto", "Stocks", "Sports Betting", "Reddit"]
