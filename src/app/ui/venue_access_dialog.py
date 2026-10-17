"""Dialog listing venue links and manual access requirements."""

from __future__ import annotations

from PySide6.QtWidgets import QDialog, QVBoxLayout, QTextBrowser, QDialogButtonBox

from src.utils.metadata import VENUE_INFO


class VenueAccessDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Venue Links & Access Guide")
        self.setMinimumSize(760, 520)

        layout = QVBoxLayout(self)
        browser = QTextBrowser()
        browser.setOpenExternalLinks(True)
        rows = []
        for venue in sorted(VENUE_INFO.keys()):
            info = VENUE_INFO[venue]
            url = info.get("url", "")
            access = info.get("access", "Manual verification required.")
            link = f"<a href='{url}'>{url}</a>" if url else "(no public URL mapped)"
            rows.append(f"<li><b>{venue.title()}</b><br/>Link: {link}<br/>Access: {access}</li>")
        browser.setHtml(
            "<h2>Buy/Sell Venue Links</h2>"
            "<p>Use these links to open venue trading pages and review what requires manual account access.</p>"
            f"<ul>{''.join(rows)}</ul>"
        )
        layout.addWidget(browser)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        btns.rejected.connect(self.reject)
        btns.accepted.connect(self.accept)
        layout.addWidget(btns)
