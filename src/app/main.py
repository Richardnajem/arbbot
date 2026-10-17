"""ArbBot desktop application entry point."""

import os
import sys
from pathlib import Path

# Resolve root: use extraction dir when frozen (PyInstaller), else project root
if getattr(sys, "frozen", False):
    root = Path(sys._MEIPASS)
else:
    root = Path(__file__).resolve().parent.parent.parent
if str(root) not in sys.path:
    sys.path.insert(0, str(root))
os.chdir(root)

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QCoreApplication

from src.app.ui.main_window import MainWindow
from src.app.ui.theme import apply_dark_theme
from src.utils.logger import setup_logger
from src.utils.error_reporter import install_global_exception_hooks

# Log next to exe when frozen, else in project logs/
if getattr(sys, "frozen", False):
    log_dir = Path(sys.executable).parent / "logs"
else:
    log_dir = root / "logs"
log_dir.mkdir(parents=True, exist_ok=True)
_log_file = str(log_dir / "arbbot.log")
os.environ["ARBBOT_LOG_FILE"] = _log_file
setup_logger("arbbot", log_file=_log_file)
install_global_exception_hooks("arbbot")


def main():
    QCoreApplication.setApplicationName("ArbBot")
    app = QApplication(sys.argv)
    apply_dark_theme(app)
    win = MainWindow()
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
