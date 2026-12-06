from __future__ import annotations

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QTabWidget, QWidget, QVBoxLayout

from intentiq import __version__
from intentiq.config import data_dir
from intentiq.ui.pages.base import BasePage
from intentiq.ui.widgets import Card, button, label

LATER = {
    "General": (2, "Default country/language, interface preferences."),
    "Clustering": (3, "Strictness levels, similarity thresholds, locked-cluster behaviour."),
    "Scoring": (3, "Buyer Score modifier weights and content priority weighting."),
    "API": (4, "Serper.dev key (stored in the OS credential vault), budgets, caching, connection test."),
}


class SettingsPage(BasePage):
    def __init__(self, ctx):
        super().__init__(ctx, "Settings & API", "Application, storage and privacy settings.")
        tabs = QTabWidget()
        for name, (phase, text) in LATER.items():
            w = QWidget()
            lay = QVBoxLayout(w)
            lay.setContentsMargins(0, 8, 0, 0)
            c = Card()
            c.body.addWidget(label(f"Scheduled for Phase {phase}", "h2"))
            c.body.addWidget(label(text + " No settings exist here yet.", "muted", wrap=True))
            lay.addWidget(c)
            lay.addStretch()
            tabs.addTab(w, name)
        # Storage
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 8, 0, 0)
        c = Card()
        c.body.addWidget(label("Local storage", "h2"))
        self.paths = label("", wrap=True)
        c.body.addWidget(self.paths)
        c.body.addWidget(label("Projects save automatically after every change. A database backup is made each time the "
                               "application starts (the 5 newest are kept).", "muted", wrap=True))
        b = button("Open data folder", "secondary", "folder")
        b.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(data_dir()))))
        c.body.addWidget(b)
        lay.addWidget(c)
        lay.addStretch()
        tabs.addTab(w, "Storage")
        # Privacy
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 8, 0, 0)
        c = Card()
        c.body.addWidget(label("Privacy", "h2"))
        c.body.addWidget(label("Keyword files are processed locally. Nothing is uploaded and there is no telemetry or "
                               "background data collection. The optional Serper.dev integration (Phase 4) will transmit "
                               "selected search queries to Serper.dev only after you enable it and confirm.", "muted", wrap=True))
        c.body.addWidget(label(f"IntentIQ {__version__}", "small"))
        lay.addWidget(c)
        lay.addStretch()
        tabs.addTab(w, "Privacy")
        self.layout_.addWidget(tabs, 1)
        self.refresh()

    def refresh(self):
        db = self.ctx.db.path
        size = db.stat().st_size / 1_048_576 if db.exists() else 0
        self.paths.setText(f"Data folder: {data_dir()}\nDatabase: {db}  ({size:.1f} MB)")
