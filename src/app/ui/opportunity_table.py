"""Shared opportunity table widget."""

from PySide6.QtWidgets import (
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
)
from PySide6.QtCore import Qt

from src.models.opportunity import Opportunity
from src.utils.metadata import get_status_description, get_venue_info


COLUMNS = [
    "category",
    "asset",
    "buy_venue",
    "sell_venue",
    "buy_price",
    "sell_price",
    "net_profit_percent",
    "spread_percent",
    "status",
    "timestamp",
]


class OpportunityTable(QTableWidget):
    """Table displaying arbitrage opportunities."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._all_opportunities: list[Opportunity] = []
        self._filtered_opportunities: list[Opportunity] = []
        self._filter_text = ""
        self._min_profit = 0.0

        self.setColumnCount(len(COLUMNS))
        self.setHorizontalHeaderLabels([c.replace("_", " ").title() for c in COLUMNS])
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.setAlternatingRowColors(True)
        self.setSortingEnabled(True)

    def set_opportunities(self, opportunities: list[Opportunity]):
        self._all_opportunities = opportunities
        self._apply_filters()

    def set_filter_text(self, text: str):
        self._filter_text = text.lower()
        self._apply_filters()

    def set_min_profit(self, value: float):
        self._min_profit = value
        self._apply_filters()

    def _apply_filters(self):
        self._filtered_opportunities = []
        for opp in self._all_opportunities:
            # Never show negative-profit opportunities
            if opp.net_profit_percent < 0:
                continue
            # Min profit check
            if opp.net_profit_percent < self._min_profit:
                continue
            
            # Search text check
            if self._filter_text:
                row_str = f"{opp.asset} {opp.buy_venue} {opp.sell_venue}".lower()
                if self._filter_text not in row_str:
                    continue
            
            self._filtered_opportunities.append(opp)
        
        self._refresh_display()

    def _refresh_display(self):
        self.setSortingEnabled(False)  # Disable while updating
        self.setRowCount(len(self._filtered_opportunities))
        for row, opp in enumerate(self._filtered_opportunities):
            r = opp.to_row()
            for col, key in enumerate(COLUMNS):
                val = r.get(key, "")
                item = QTableWidgetItem(str(val))
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if key in {"buy_venue", "sell_venue"}:
                    info = get_venue_info(str(val))
                    tip = f"Venue: {val}"
                    if info.get("url"):
                        tip += f"\nURL: {info['url']}"
                    tip += f"\nAccess: {info.get('access', '')}"
                    item.setToolTip(tip.strip())
                elif key == "status":
                    item.setToolTip(get_status_description(str(val)))
                # Set numeric sort keys using raw numeric values (not formatted strings)
                if key == "buy_price":
                    item.setData(Qt.ItemDataRole.EditRole, float(opp.buy_price))
                elif key == "sell_price":
                    item.setData(Qt.ItemDataRole.EditRole, float(opp.sell_price))
                elif key == "net_profit_percent":
                    item.setData(Qt.ItemDataRole.EditRole, float(opp.net_profit_percent))
                elif key == "spread_percent":
                    item.setData(Qt.ItemDataRole.EditRole, float(opp.spread_percent))
                self.setItem(row, col, item)
        self.setSortingEnabled(True)
        self.resizeColumnsToContents()

    def get_opportunity(self, row: int) -> Opportunity | None:
        if row < 0 or row >= len(self._filtered_opportunities):
            return None
        return self._filtered_opportunities[row]

    def sort_by_column_key(self, column_key: str, descending: bool = True):
        """Sort table by a column key (e.g. net_profit_percent, asset)."""
        if column_key not in COLUMNS:
            return
        col_index = COLUMNS.index(column_key)
        order = Qt.SortOrder.DescendingOrder if descending else Qt.SortOrder.AscendingOrder
        self.sortByColumn(col_index, order)
