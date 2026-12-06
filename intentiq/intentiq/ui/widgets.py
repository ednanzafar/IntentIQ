"""Reusable Platinum White building blocks."""
from __future__ import annotations

from PySide6.QtCore import QPointF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPolygonF
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget)

from intentiq.ui import tokens as t
from intentiq.ui.icons import icon


def repolish(w: QWidget) -> None:
    w.style().unpolish(w)
    w.style().polish(w)


def label(text: str = "", role: str | None = None, wrap: bool = False) -> QLabel:
    lb = QLabel(text)
    if role:
        lb.setProperty("role", role)
    lb.setWordWrap(wrap)
    if role == "section":
        f = lb.font()
        f.setLetterSpacing(QFont.AbsoluteSpacing, 1.2)
        lb.setFont(f)
        lb.setText(text.upper())
    return lb


def button(text: str, variant: str = "secondary", icon_name: str | None = None, trailing: bool = False) -> QPushButton:
    b = QPushButton(text)
    b.setProperty("variant", variant)
    b.setCursor(Qt.PointingHandCursor)
    if icon_name:
        color = t.COLORS["surface"] if variant == "primary" else t.COLORS["text_secondary"]
        b.setIcon(icon(icon_name, color, 16))
        b.setIconSize(QSize(16, 16))
        if trailing:
            b.setLayoutDirection(Qt.RightToLeft)
    return b


def chip(text: str, kind: str) -> QLabel:
    lb = QLabel(text)
    lb.setProperty("chip", kind)
    lb.setAlignment(Qt.AlignCenter)
    return lb


def set_chip(lb: QLabel, text: str, kind: str) -> None:
    lb.setText(text)
    lb.setProperty("chip", kind)
    repolish(lb)


class Card(QFrame):
    def __init__(self, parent=None, padding: int = 20, spacing: int = 12):
        super().__init__(parent)
        self.setObjectName("Card")
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(padding, padding, padding, padding)
        self.body.setSpacing(spacing)


class LogoTile(QWidget):
    def __init__(self, size: int = 40, parent=None):
        super().__init__(parent)
        self.setFixedSize(size, size)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(t.COLORS["text_primary"]))
        p.drawRoundedRect(self.rect(), self.width() * 0.26, self.width() * 0.26)
        p.setBrush(QColor(t.COLORS["surface"]))
        c, h = self.width() / 2, self.width() * 0.24
        p.drawPolygon(QPolygonF([QPointF(c, c - h), QPointF(c + h, c), QPointF(c, c + h), QPointF(c - h, c)]))


def app_icon() -> QIcon:
    from PySide6.QtGui import QPixmap
    out = QIcon()
    for s in (16, 24, 32, 48, 64, 128, 256):
        pm = QPixmap(s, s)
        pm.fill(Qt.transparent)
        tile = LogoTile(s)
        tile.render(pm)
        out.addPixmap(pm)
    return out


class DropZone(QFrame):
    files_dropped = Signal(list)

    def __init__(self, text: str, parent=None):
        super().__init__(parent)
        self.setObjectName("DropZone")
        self.setAcceptDrops(True)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 24, 24, 24)
        lay.setAlignment(Qt.AlignCenter)
        ic = QLabel()
        ic.setPixmap(icon("upload", t.COLORS["text_secondary"], 28).pixmap(28, 28))
        ic.setAlignment(Qt.AlignCenter)
        lay.addWidget(ic)
        self.title = label(text, "h2")
        self.title.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.title)
        self.hint = label("", "small")
        self.hint.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.hint)
        self.browse = button("Browse files", "secondary", "folder")
        lay.addWidget(self.browse, alignment=Qt.AlignCenter)

    def _set_active(self, on: bool):
        self.setProperty("active", "true" if on else "false")
        repolish(self)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
            self._set_active(True)

    def dragLeaveEvent(self, _):
        self._set_active(False)

    def dropEvent(self, e):
        self._set_active(False)
        paths = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        if paths:
            self.files_dropped.emit(paths)


class ClickableCard(QFrame):
    clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("ProjectCard")
        self.setFocusPolicy(Qt.StrongFocus)
        self.setCursor(Qt.PointingHandCursor)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit()

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.clicked.emit()
        else:
            super().keyPressEvent(e)
