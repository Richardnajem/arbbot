"""Dialog to run a single strategy on-demand (testing)."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import Any, Dict, List, Type

from PySide6.QtCore import Signal, QThread
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QPlainTextEdit,
    QApplication,
    QDoubleSpinBox,
    QComboBox,
    QCheckBox,
    QWidget,
    QScrollArea,
    QFormLayout,
    QMessageBox,
    QTextBrowser,
)

from src.providers.all_opportunities import AllOpportunitiesProvider
from src.providers.crypto import CryptoArbProvider
from src.providers.stocks import StocksArbProvider
from src.providers.sports_arb import SportsArbProvider
from src.providers.volatility import CryptoVolatilityArbProvider, StocksVolatilityArbProvider
from src.providers.reddit_scan import RedditOpportunitiesProvider
from src.utils.settings_store import get_arbitrage_settings, get_trial_mode
from src.utils.metadata import get_status_description, get_venue_info

_logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class StrategyDef:
    label: str
    provider_cls: Type


STRATEGIES: List[StrategyDef] = [
    StrategyDef("All (merged)", AllOpportunitiesProvider),
    StrategyDef("Crypto: Cross-exchange", CryptoArbProvider),
    StrategyDef("Crypto: Volatility", CryptoVolatilityArbProvider),
    StrategyDef("Stocks: Cross-venue", StocksArbProvider),
    StrategyDef("Stocks: Volatility", StocksVolatilityArbProvider),
    StrategyDef("Sports: Surebets", SportsArbProvider),
    StrategyDef("Reddit: Leads", RedditOpportunitiesProvider),
]


class _Runner(QThread):
    done = Signal(str, str)  # text, json
    err = Signal(str)

    def __init__(self, selections: List[Dict[str, Any]], amount_usd: float):
        super().__init__()
        self.selections = selections
        self.amount_usd = float(amount_usd)

    def run(self):
        try:
            arb = get_arbitrage_settings()
            trial_latency_ms = int(arb.get("trial_latency_ms", 200))

            results: Dict[str, Any] = {
                "amount_usd": self.amount_usd,
                "trial_mode": bool(get_trial_mode()),
                "trial_latency_ms": trial_latency_ms,
                "strategies": [],
            }

            lines: List[str] = []
            lines.append(f"Amount: ${self.amount_usd:,.2f}")
            lines.append(f"Trial mode: {'ON' if get_trial_mode() else 'OFF'} (latency sim {trial_latency_ms}ms)")
            lines.append("")

            total_sim_profit = 0.0
            for sel in self.selections:
                label = str(sel["label"])
                weight = float(sel["weight"])
                provider_cls = sel["provider_cls"]
                alloc = self.amount_usd * weight / 100.0

                # Trial latency simulator (best-effort)
                if get_trial_mode() and trial_latency_ms > 0:
                    import time

                    time.sleep(trial_latency_ms / 1000.0)

                p = provider_cls()
                opps = p.fetch_opportunities() or []
                top = opps[0] if opps else None
                top_net = float(getattr(top, "net_profit_percent", 0.0)) if top else 0.0
                sim_profit = alloc * (top_net / 100.0) if top_net > 0 else 0.0
                total_sim_profit += sim_profit

                lines.append(f"== {label} ==")
                lines.append(f"Allocation: {weight:.1f}%  (${alloc:,.2f})")
                lines.append(f"Opportunities: {len(opps)}")
                if top:
                    lines.append(f"Top: {top.category.value} | {top.asset} | net {top.net_profit_percent:.2f}% | {top.status or ''}")
                    buy_info = get_venue_info(top.buy_venue)
                    sell_info = get_venue_info(top.sell_venue)
                    if buy_info.get("url"):
                        lines.append(f"Buy venue link: {buy_info['url']}")
                    lines.append(f"Buy access: {buy_info.get('access', 'Manual verification required.')}")
                    if sell_info.get("url"):
                        lines.append(f"Sell venue link: {sell_info['url']}")
                    lines.append(f"Sell access: {sell_info.get('access', 'Manual verification required.')}")
                    if top.status:
                        lines.append(f"Status details: {get_status_description(top.status)}")
                else:
                    lines.append("Top: (none)")
                lines.append(f"Simulated profit on allocation (top opp): ${sim_profit:,.2f}")
                lines.append("")

                results["strategies"].append(
                    {
                        "label": label,
                        "weight_percent": weight,
                        "allocation_usd": alloc,
                        "count": len(opps),
                        "top": (
                            {
                                "category": top.category.value,
                                "asset": top.asset,
                                "net_profit_percent": float(top.net_profit_percent),
                                "status": top.status,
                            }
                            if top
                            else None
                        ),
                        "simulated_profit_usd": sim_profit,
                    }
                )

            lines.append(f"TOTAL simulated profit (sum of allocations): ${total_sim_profit:,.2f}")
            results["total_simulated_profit_usd"] = total_sim_profit

            self.done.emit("\n".join(lines), json.dumps(results, indent=2))
        except Exception as e:
            _logger.error("Test strategy failed: %s", e)
            self.err.emit(str(e))


class StrategyTestDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Test Strategy")
        self.setMinimumSize(860, 540)

        self._worker = None
        self._last_json: str = ""

        layout = QVBoxLayout(self)
        guide = QTextBrowser()
        guide.setOpenExternalLinks(True)
        guide.setMaximumHeight(150)
        guide.setHtml(
            "<h3>How strategy test works</h3>"
            "<ol>"
            "<li>Select one or more strategies.</li>"
            "<li>Choose equal or custom capital allocation.</li>"
            "<li>Run test to fetch opportunities from each provider.</li>"
            "<li>The dialog estimates simulated P&amp;L from each top result.</li>"
            "<li>Use this as analysis only; live execution can differ.</li>"
            "</ol>"
        )
        layout.addWidget(guide)
        controls = QHBoxLayout()
        controls.addWidget(QLabel("USD Amount:"))
        self.amount = QDoubleSpinBox()
        self.amount.setRange(1.0, 1_000_000.0)
        self.amount.setDecimals(2)
        self.amount.setSingleStep(50.0)
        self.amount.setValue(250.0)
        self.amount.setToolTip("Total notional amount used for this simulation run.")
        controls.addWidget(self.amount)

        controls.addSpacing(12)
        controls.addWidget(QLabel("Allocation:"))
        self.alloc_mode = QComboBox()
        self.alloc_mode.addItem("Equal weight", "equal")
        self.alloc_mode.addItem("Custom % weights", "custom")
        self.alloc_mode.currentIndexChanged.connect(self._on_alloc_mode_changed)
        self.alloc_mode.setToolTip("Equal weight auto-splits. Custom mode lets you assign percentages.")
        controls.addWidget(self.alloc_mode)
        controls.addStretch(1)

        self.run_btn = QPushButton("Run")
        self.run_btn.setProperty("class", "primary")
        self.run_btn.clicked.connect(self._run)
        self.run_btn.setToolTip("Run selected strategies and compute simulated results.")
        controls.addWidget(self.run_btn)

        self.copy_btn = QPushButton("Copy")
        self.copy_btn.clicked.connect(self._copy)
        self.copy_btn.setToolTip("Copy human-readable output.")
        controls.addWidget(self.copy_btn)

        self.export_btn = QPushButton("Export JSON")
        self.export_btn.clicked.connect(self._export_json)
        self.export_btn.setToolTip("Copy structured JSON output.")
        controls.addWidget(self.export_btn)
        layout.addLayout(controls)

        # Strategy multi-select
        self._strategy_checks: List[tuple[QCheckBox, QDoubleSpinBox, StrategyDef]] = []
        strat_container = QWidget()
        form = QFormLayout(strat_container)
        form.setContentsMargins(0, 0, 0, 0)
        form.setHorizontalSpacing(12)
        form.setVerticalSpacing(6)

        for s in STRATEGIES:
            cb = QCheckBox(s.label)
            cb.setChecked(s.label == "All (merged)")
            cb.setToolTip(f"Include {s.label} in the current run.")
            cb.stateChanged.connect(self._on_selection_changed)
            w = QDoubleSpinBox()
            w.setRange(0.0, 100.0)
            w.setDecimals(1)
            w.setSingleStep(5.0)
            w.setValue(0.0)
            w.setEnabled(False)
            w.valueChanged.connect(self._on_weight_changed)
            form.addRow(cb, w)
            self._strategy_checks.append((cb, w, s))

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(strat_container)
        scroll.setMinimumHeight(170)
        layout.addWidget(QLabel("Select strategies to allocate into:"))
        layout.addWidget(scroll)

        self.out = QPlainTextEdit()
        self.out.setReadOnly(True)
        layout.addWidget(self.out, 1)

        self._on_alloc_mode_changed()

    def _selected_defs(self) -> List[StrategyDef]:
        out: List[StrategyDef] = []
        for cb, _w, s in self._strategy_checks:
            if cb.isChecked():
                out.append(s)
        return out

    def _on_alloc_mode_changed(self):
        custom = self.alloc_mode.currentData() == "custom"
        for cb, w, _s in self._strategy_checks:
            w.setEnabled(custom and cb.isChecked())
        self._recompute_weights()

    def _on_selection_changed(self):
        self._on_alloc_mode_changed()

    def _on_weight_changed(self):
        # Keep output informative even if weights don't sum to 100 yet.
        self._update_weight_hint()

    def _recompute_weights(self):
        selected = [t for t in self._strategy_checks if t[0].isChecked()]
        if not selected:
            self._update_weight_hint()
            return

        mode = self.alloc_mode.currentData()
        if mode == "equal":
            w = 100.0 / float(len(selected))
            for cb, spin, _s in self._strategy_checks:
                spin.blockSignals(True)
                spin.setValue(w if cb.isChecked() else 0.0)
                spin.blockSignals(False)
                spin.setEnabled(False)
        else:
            for cb, spin, _s in self._strategy_checks:
                spin.setEnabled(cb.isChecked())
                if not cb.isChecked() and spin.value() != 0.0:
                    spin.blockSignals(True)
                    spin.setValue(0.0)
                    spin.blockSignals(False)
        self._update_weight_hint()

    def _update_weight_hint(self):
        total = 0.0
        for cb, spin, _s in self._strategy_checks:
            if cb.isChecked():
                total += float(spin.value())
        if self.alloc_mode.currentData() == "custom":
            self.out.setPlaceholderText(f"Custom weights total: {total:.1f}% (should be 100%).")
        else:
            self.out.setPlaceholderText("")

    def _run(self):
        if self._worker and self._worker.isRunning():
            return
        selected = [t for t in self._strategy_checks if t[0].isChecked()]
        if not selected:
            QMessageBox.warning(self, "No strategies selected", "Select at least one strategy to run.")
            return

        mode = self.alloc_mode.currentData()
        weights = []
        for cb, spin, s in selected:
            weights.append(float(spin.value()))
        if mode == "custom":
            total = sum(weights)
            if abs(total - 100.0) > 0.01:
                QMessageBox.warning(self, "Weights must sum to 100%", f"Your selected weights sum to {total:.1f}%.")
                return

        selections = []
        for cb, spin, s in selected:
            selections.append({"label": s.label, "provider_cls": s.provider_cls, "weight": float(spin.value())})

        self.out.setPlainText("Running…")
        self._last_json = ""
        self.run_btn.setEnabled(False)
        self._worker = _Runner(selections, float(self.amount.value()))
        self._worker.done.connect(self._on_done)
        self._worker.err.connect(self._on_err)
        self._worker.start()

    def _on_done(self, text: str, json_text: str):
        self.out.setPlainText(text)
        self._last_json = json_text
        self.run_btn.setEnabled(True)

    def _on_err(self, msg: str):
        self.out.setPlainText(f"ERROR: {msg}")
        self._last_json = ""
        self.run_btn.setEnabled(True)

    def _copy(self):
        try:
            QApplication.clipboard().setText(self.out.toPlainText())
        except Exception:
            pass

    def _export_json(self):
        if not self._last_json:
            QMessageBox.information(self, "No JSON yet", "Run a test first to generate JSON output.")
            return
        QApplication.clipboard().setText(self._last_json)
        QMessageBox.information(self, "Copied", "JSON was copied to clipboard.")

