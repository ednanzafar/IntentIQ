from __future__ import annotations

from PySide6.QtWidgets import QScrollArea, QVBoxLayout, QWidget

from intentiq.ui.context import AppContext
from intentiq.ui.widgets import Card, label


class BasePage(QWidget):
    """A page that re-reads its data from the database whenever the project or its data changes."""

    def __init__(self, ctx: AppContext, title: str, subtitle: str = ""):
        super().__init__()
        self.ctx = ctx
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)
        inner = QWidget()
        scroll.setWidget(inner)
        self.layout_ = QVBoxLayout(inner)
        self.layout_.setContentsMargins(32, 8, 32, 32)
        self.layout_.setSpacing(18)
        self.layout_.addWidget(label(title, "h1"))
        if subtitle:
            self.layout_.addWidget(label(subtitle, "muted"))
        ctx.project_changed.connect(lambda *_: self.refresh())
        ctx.data_changed.connect(self.refresh)

    def refresh(self) -> None:  # overridden
        pass


class PhasePage(BasePage):
    """Honest placeholder for a module that is scheduled for a later build phase."""

    def __init__(self, ctx, title: str, subtitle: str, phase: int, scope: list[str]):
        super().__init__(ctx, title, subtitle)
        card = Card()
        card.body.addWidget(label(f"Scheduled for Phase {phase}", "h2"))
        card.body.addWidget(label("This module is not implemented yet, so it has no controls. "
                                  "It will cover:", "muted", wrap=True))
        for s in scope:
            card.body.addWidget(label("•  " + s, wrap=True))
        self.layout_.addWidget(card)
        self.layout_.addStretch()
