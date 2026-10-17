"""UI dialog for configuring and running QuantConnect LEAN externally."""

from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import Signal, QThread
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QPlainTextEdit,
    QApplication,
    QMessageBox,
)

from src.integrations.lean_runner import run_lean
from src.utils.settings_store import load_settings, save_settings


class _LeanWorker(QThread):
    done = Signal(str)

    def __init__(self, cmd: str, workdir: str):
        super().__init__()
        self.cmd = cmd
        self.workdir = workdir

    def run(self):
        res = run_lean(self.cmd, self.workdir, timeout_sec=300)
        text = f"success={res.success} exit_code={res.exit_code}\n\n{res.output}"
        self.done.emit(text)


class LeanDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("QuantConnect LEAN (External Runner)")
        self.setMinimumSize(920, 560)

        self._worker = None

        layout = QVBoxLayout(self)
        s = load_settings()

        row1 = QHBoxLayout()
        row1.addWidget(QLabel("Workdir:"))
        self.workdir = QLineEdit(str(s.get("lean.workdir", "")))
        self.workdir.setPlaceholderText(r"C:\path\to\lean (or your project)")
        row1.addWidget(self.workdir, 1)
        layout.addLayout(row1)

        row2 = QHBoxLayout()
        row2.addWidget(QLabel("Command:"))
        self.cmd = QLineEdit(str(s.get("lean.command", "")))
        self.cmd.setPlaceholderText("Example: lean backtest 'MyAlgorithm'  (or a docker/dotnet command)")
        row2.addWidget(self.cmd, 1)
        layout.addLayout(row2)

        btns = QHBoxLayout()
        self.run_btn = QPushButton("Run")
        self.run_btn.setProperty("class", "primary")
        self.run_btn.clicked.connect(self._run)
        btns.addWidget(self.run_btn)

        self.save_btn = QPushButton("Save")
        self.save_btn.clicked.connect(self._save)
        btns.addWidget(self.save_btn)

        self.copy_btn = QPushButton("Copy")
        self.copy_btn.clicked.connect(self._copy)
        btns.addWidget(self.copy_btn)
        btns.addStretch(1)
        layout.addLayout(btns)

        self.out = QPlainTextEdit()
        self.out.setReadOnly(True)
        layout.addWidget(self.out, 1)

    def _save(self):
        s = load_settings()
        s["lean.workdir"] = self.workdir.text().strip()
        s["lean.command"] = self.cmd.text().strip()
        save_settings(s)
        QMessageBox.information(self, "Saved", "LEAN runner settings saved.")

    def _run(self):
        if self._worker and self._worker.isRunning():
            return
        cmd = self.cmd.text().strip()
        workdir = self.workdir.text().strip()
        self.out.setPlainText("Running…")
        self.run_btn.setEnabled(False)
        self._worker = _LeanWorker(cmd, workdir)
        self._worker.done.connect(self._on_done)
        self._worker.start()

    def _on_done(self, text: str):
        self.out.setPlainText(text)
        self.run_btn.setEnabled(True)

    def _copy(self):
        QApplication.clipboard().setText(self.out.toPlainText())

