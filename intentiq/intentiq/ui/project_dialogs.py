from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QDialog, QFormLayout, QHBoxLayout, QInputDialog, QLineEdit, QMessageBox, QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QComboBox, QAbstractItemView, QHeaderView)

from intentiq.config import COUNTRIES, LANGUAGES, WEBSITE_TYPES
from intentiq.ui.context import AppContext
from intentiq.ui.widgets import button, label


class NewProjectDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("New project")
        self.setMinimumWidth(460)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 24, 24, 24)
        lay.setSpacing(14)
        lay.addWidget(label("New project", "h2"))
        form = QFormLayout()
        form.setSpacing(10)
        self.name = QLineEdit()
        self.name.setPlaceholderText("e.g. CapCut site")
        self.seed = QLineEdit()
        self.seed.setPlaceholderText("e.g. CapCut Mod APK")
        self.country = QComboBox()
        self.country.addItems(COUNTRIES)
        self.language = QComboBox()
        self.language.addItems(LANGUAGES)
        self.wtype = QComboBox()
        self.wtype.addItems(WEBSITE_TYPES)
        for text, w in [("Project name", self.name), ("Main seed keyword", self.seed), ("Target country", self.country),
                        ("Target language", self.language), ("Website type", self.wtype)]:
            form.addRow(text, w)
        lay.addLayout(form)
        self.error = label("", "error")
        lay.addWidget(self.error)
        row = QHBoxLayout()
        row.addStretch()
        cancel = button("Cancel", "secondary")
        ok = button("Create project", "primary")
        ok.setDefault(True)
        cancel.clicked.connect(self.reject)
        ok.clicked.connect(self._accept)
        row.addWidget(cancel)
        row.addWidget(ok)
        lay.addLayout(row)

    def _accept(self):
        if not self.name.text().strip():
            self.error.setText("Please enter a project name.")
            self.name.setFocus()
            return
        self.accept()

    def values(self) -> dict:
        return dict(name=self.name.text(), seed_keyword=self.seed.text(), country=self.country.currentText(),
                    language=self.language.currentText(), website_type=self.wtype.currentText())


class ProjectManagerDialog(QDialog):
    """New, open, duplicate, rename, delete."""
    project_opened = Signal(int)

    def __init__(self, ctx: AppContext, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        self.setWindowTitle("Projects")
        self.setMinimumSize(720, 440)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 24, 24, 24)
        lay.setSpacing(14)
        lay.addWidget(label("Projects", "h2"))
        lay.addWidget(label("Projects are saved automatically as you work.", "muted"))
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Name", "Seed keyword", "Country", "Last modified"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.doubleClicked.connect(lambda *_: self._open())
        lay.addWidget(self.table, 1)
        row = QHBoxLayout()
        for text, icon_name, fn in [("New", "plus", self._new), ("Duplicate", None, self._duplicate),
                                    ("Rename", None, self._rename), ("Delete", "trash", self._delete)]:
            b = button(text, "secondary", icon_name)
            b.clicked.connect(fn)
            row.addWidget(b)
        row.addStretch()
        close = button("Close", "tertiary")
        close.clicked.connect(self.accept)
        opn = button("Open project", "primary")
        opn.clicked.connect(self._open)
        row.addWidget(close)
        row.addWidget(opn)
        lay.addLayout(row)
        self._reload()

    def _reload(self, select: int | None = None):
        self._projects = self.ctx.projects.list()
        self.table.setRowCount(len(self._projects))
        for r, p in enumerate(self._projects):
            for c, v in enumerate([p["name"], p["seed_keyword"], p["country"], p["updated_at"].replace("T", " ")]):
                self.table.setItem(r, c, QTableWidgetItem(v))
            if p["id"] == (select or self.ctx.project_id):
                self.table.selectRow(r)

    def _selected(self) -> dict | None:
        rows = self.table.selectionModel().selectedRows()
        return self._projects[rows[0].row()] if rows else None

    def _new(self):
        dlg = NewProjectDialog(self)
        if dlg.exec():
            pid = self.ctx.projects.create(**dlg.values())
            self._reload(pid)
            self.project_opened.emit(pid)
            self.accept()

    def _open(self):
        p = self._selected()
        if p:
            self.project_opened.emit(p["id"])
            self.accept()

    def _duplicate(self):
        p = self._selected()
        if p:
            self._reload(self.ctx.projects.duplicate(p["id"]))

    def _rename(self):
        p = self._selected()
        if not p:
            return
        name, ok = QInputDialog.getText(self, "Rename project", "Project name:", text=p["name"])
        if ok and name.strip():
            self.ctx.projects.rename(p["id"], name)
            if p["id"] == self.ctx.project_id:
                self.ctx.project_changed.emit(p["id"])
            self._reload(p["id"])

    def _delete(self):
        p = self._selected()
        if not p:
            return
        if len(self._projects) == 1:
            QMessageBox.information(self, "Delete project", "You cannot delete the only project. Create another one first.")
            return
        box = QMessageBox(QMessageBox.Warning, "Delete project",
                          f"Delete “{p['name']}” and all of its imported keywords?\nThis cannot be undone.",
                          QMessageBox.Yes | QMessageBox.Cancel, self)
        box.setDefaultButton(QMessageBox.Cancel)
        if box.exec() != QMessageBox.Yes:
            return
        self.ctx.projects.delete(p["id"])
        if p["id"] == self.ctx.project_id:
            remaining = self.ctx.projects.list()
            self.ctx.open_project(remaining[0]["id"])
        self._reload()
