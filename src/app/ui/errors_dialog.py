"""UI dialog to display recent error logs."""

from __future__ import annotations

import os

from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QLabel,
    QPlainTextEdit,
    QDialogButtonBox,
    QPushButton,
    QHBoxLayout,
    QApplication,
 )

from src.utils.error_reporter import get_recent_errors


class ErrorsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Recent Errors")
        self.setMinimumSize(760, 520)

        layout = QVBoxLayout(self)

        log_file = os.environ.get("ARBBOT_LOG_FILE", "")
        hint = "Showing recent ERROR logs captured in-app."
        if log_file:
            hint += f" Full log: {log_file}"
        layout.addWidget(QLabel(hint))

        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        layout.addWidget(self.text, 1)

        btn_row = QHBoxLayout()
        copy_btn = QPushButton("Copy")
        copy_btn.clicked.connect(self._copy_to_clipboard)
        btn_row.addWidget(copy_btn)
        btn_row.addStretch(1)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        btns.rejected.connect(self.reject)
        btns.accepted.connect(self.accept)
        btn_row.addWidget(btns)
        layout.addLayout(btn_row)

        self.refresh()

    def refresh(self):
        events = get_recent_errors(limit=250)
        if not events:
            self.text.setPlainText("No recent errors captured.")
            return
        lines = []
        for e in events:
            lines.append(f"[{e.ts}] {e.level} {e.logger} - {e.message}")
        self.text.setPlainText("\n".join(lines))

    def _copy_to_clipboard(self):
        try:
            QApplication.clipboard().setText(self.text.toPlainText())
        except Exception:
            pass

