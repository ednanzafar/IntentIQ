from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QGridLayout, QHBoxLayout, QLineEdit, QProgressBar, QSpinBox, QTableWidget, QToolButton,
                               QWidget, QVBoxLayout, QHeaderView)

from intentiq.config import DASHBOARD_TAGLINE
from intentiq.core.stats import overview_stats
from intentiq.ui.pages.base import BasePage
from intentiq.ui.widgets import Card, button, label

STAGES = ["Awareness", "Consideration", "Decision", "Acquisition"]


def fmt(n) -> str:
    return f"{int(n):,}"


class OverviewPage(BasePage):
    def __init__(self, ctx):
        super().__init__(ctx, "Search Intelligence", DASHBOARD_TAGLINE)
        # 1. Seed keyword card
        seed = Card()
        seed.body.addWidget(label("Main seed keyword", "section"))
        row = QHBoxLayout()
        row.setSpacing(12)
        self.seed = QLineEdit()
        self.seed.setPlaceholderText("e.g. CapCut Mod APK")
        self.seed.setAccessibleName("Main seed keyword")
        self.min_vol = QSpinBox()
        self.min_vol.setRange(0, 100_000_000)
        self.min_vol.setGroupSeparatorShown(True)
        self.min_vol.setButtonSymbols(QSpinBox.NoButtons)
        self.min_vol.setFixedWidth(130)
        self.min_vol.setAccessibleName("Minimum search volume")
        self.analyze = button("Analyze keywords", "primary", "arrow", trailing=True)
        self.analyze.setEnabled(False)
        self.analyze.setToolTip("Clustering and intent analysis are built in Phase 3. "
                                "Import keyword files first; the figures below update automatically.")
        row.addWidget(self.seed, 1)
        row.addWidget(label("Min. volume", "muted"))
        row.addWidget(self.min_vol)
        row.addWidget(self.analyze)
        seed.body.addLayout(row)
        self.layout_.addWidget(seed)
        self.seed.editingFinished.connect(lambda: self._save(seed_keyword=self.seed.text().strip()))
        self.min_vol.editingFinished.connect(lambda: self._save(min_volume=self.min_vol.value()))

        # 2. Summary cards
        grid = QGridLayout()
        grid.setSpacing(16)
        self.stat = {}
        for i, (key, title, note) in enumerate([
                ("active", "Active keywords", ""), ("buyer", "Buyer opportunities", "Calculated in Phase 3"),
                ("demand", "Search demand", ""), ("content", "Content opportunities", "Generated in Phase 5")]):
            c = Card(spacing=6)
            c.body.addWidget(label(title, "section"))
            v = label("—", "stat")
            c.body.addWidget(v)
            n = label(note, "small", wrap=True)
            c.body.addWidget(n)
            grid.addWidget(c, 0, i)
            self.stat[key] = (v, n)
        self.layout_.addLayout(grid)

        # 3. Journey + 4. Top buyer opportunities
        journey = Card()
        journey.body.addWidget(label("Customer journey distribution", "h2"))
        self.journey_note = label("Journey stages are assigned by the intent engine in Phase 3, so no distribution "
                                  "is shown yet. Nothing is estimated here.", "small", wrap=True)
        journey.body.addWidget(self.journey_note)
        for s in STAGES:
            r = QHBoxLayout()
            name = label(s)
            name.setFixedWidth(120)
            bar = QProgressBar()
            bar.setRange(0, 100)
            bar.setValue(0)
            bar.setTextVisible(False)
            r.addWidget(name)
            r.addWidget(bar, 1)
            r.addWidget(label("—", "muted"))
            journey.body.addLayout(r)
        self.layout_.addWidget(journey)

        top = Card()
        top.body.addWidget(label("Top buyer opportunities", "h2"))
        t = QTableWidget(0, 3)
        t.setHorizontalHeaderLabels(["Keyword", "Volume", "Buyer score"])
        t.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        t.verticalHeader().hide()
        t.setMaximumHeight(110)
        top.body.addWidget(t)
        top.body.addWidget(label("Buyer scores need intent classification (Phase 3). They will be labeled as "
                                 "buyer-intent estimates, not guaranteed revenue.", "small", wrap=True))
        self.layout_.addWidget(top)

        # Detailed statistics (collapsible)
        self.toggle = QToolButton()
        self.toggle.setText("Detailed statistics")
        self.toggle.setCheckable(True)
        self.toggle.setArrowType(Qt.RightArrow)
        self.toggle.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.toggle.setStyleSheet("QToolButton { border: none; font-weight: 600; }")
        self.layout_.addWidget(self.toggle)
        self.detail = Card()
        self.detail_labels = {}
        g = QGridLayout()
        for i, (k, text) in enumerate([("files", "Imported files / sheets"), ("raw_rows", "Imported rows (non-blank)"),
                                       ("valid_rows", "Valid keyword rows"), ("invalid_rows", "Invalid records"),
                                       ("unique_keywords", "Unique keywords (case-insensitive)"),
                                       ("unknown_volume_keywords", "Unique keywords without volume")]):
            g.addWidget(label(text, "muted"), i, 0)
            v = label("—")
            g.addWidget(v, i, 1, alignment=Qt.AlignRight)
            self.detail_labels[k] = v
        self.detail.body.addLayout(g)
        self.detail.body.addWidget(label("Duplicate, cluster, cannibalization and SERP statistics appear here once "
                                         "their phases are built.", "small", wrap=True))
        self.detail.hide()
        self.toggle.toggled.connect(lambda on: (self.detail.setVisible(on),
                                                self.toggle.setArrowType(Qt.DownArrow if on else Qt.RightArrow)))
        self.layout_.addWidget(self.detail)
        self.layout_.addStretch()

    def _save(self, **fields):
        if self.ctx.project_id is not None and any(self.ctx.project.get(k) != v for k, v in fields.items()):
            self.ctx.update_project(**fields)
            self.ctx.data_changed.emit()

    def refresh(self):
        p = self.ctx.project
        if not p:
            return
        for w, v in ((self.seed, p["seed_keyword"]),):
            if not w.hasFocus():
                w.setText(v)
        if not self.min_vol.hasFocus():
            self.min_vol.setValue(p["min_volume"])
        s = overview_stats(self.ctx.db, p["id"], p["min_volume"])
        empty = s["valid_rows"] == 0
        self.stat["active"][0].setText("—" if empty else fmt(s["active_keywords"]))
        self.stat["active"][1].setText("Import a keyword file to begin." if empty else
                                       f"Unique keywords with volume ≥ {fmt(p['min_volume'])} or unknown volume.")
        self.stat["demand"][0].setText("—" if empty else fmt(s["search_demand"]))
        self.stat["demand"][1].setText("Estimated monthly searches, not traffic." if empty else
                                       "Estimated monthly searches (highest reported volume per keyword), not traffic.")
        self.stat["buyer"][0].setText("—")
        self.stat["content"][0].setText("—")
        for k, w in self.detail_labels.items():
            w.setText(fmt(s[k]))
