"""Import review: choose sheets, verify/override column mapping, preview before anything is stored."""
from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QDialog, QFormLayout, QHBoxLayout, QListWidget,
                               QListWidgetItem, QTableWidget, QTableWidgetItem, QVBoxLayout, QHeaderView)

from intentiq.core import importer as imp
from intentiq.ui.widgets import button, label

NONE = "— not mapped —"
PREVIEW_ROWS = 30


@dataclass
class Entry:
    pf: imp.ParsedFile
    sheet: imp.ParsedSheet
    detection: imp.Detection
    mapping: dict
    already: bool

    @property
    def title(self) -> str:
        t = self.pf.filename + (f"  ›  {self.sheet.name}" if self.sheet.name else "")
        return t + ("   (already imported)" if self.already else "")


class ImportReviewDialog(QDialog):
    def __init__(self, parsed: list[tuple[str, imp.ParsedFile | None, str | None]],
                 already: set[tuple[str, str]], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Review import")
        self.resize(1080, 700)
        self.entries: list[Entry] = []
        errors = []
        for path, pf, err in parsed:
            if pf is None:
                errors.append(f"{path.rsplit('/', 1)[-1]}: {err}")
                continue
            for sh in pf.sheets:
                if sh.is_empty:
                    continue
                det = imp.detect_columns(sh)
                self.entries.append(Entry(pf, sh, det, dict(det.mapping), (pf.path, sh.name) in already))

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(12)
        root.addWidget(label("Review import", "h2"))
        root.addWidget(label("Check the detected columns before anything is stored. The original file data is kept "
                             "unchanged in a separate raw-data layer.", "muted", wrap=True))
        if errors:
            e = label("Could not read:\n" + "\n".join(errors), "error", wrap=True)
            root.addWidget(e)
        body = QHBoxLayout()
        body.setSpacing(16)
        root.addLayout(body, 1)

        left = QVBoxLayout()
        self.list = QListWidget()
        self.list.setFixedWidth(280)
        for en in self.entries:
            it = QListWidgetItem(en.title)
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Unchecked if en.already else Qt.Checked)
            self.list.addItem(it)
        left.addWidget(label("Files and sheets", "section"))
        left.addWidget(self.list, 1)
        row = QHBoxLayout()
        a, n = button("Select all", "tertiary"), button("Select none", "tertiary")
        a.clicked.connect(lambda: self._check_all(True))
        n.clicked.connect(lambda: self._check_all(False))
        row.addWidget(a)
        row.addWidget(n)
        left.addLayout(row)
        body.addLayout(left)

        right = QVBoxLayout()
        self.info = label("", "muted", wrap=True)
        right.addWidget(self.info)
        form = QFormLayout()
        form.setSpacing(8)
        self.combos: dict[str, QComboBox] = {}
        for f in imp.FIELDS:
            cb = QComboBox()
            cb.setAccessibleName(imp.FIELD_LABELS[f])
            cb.currentIndexChanged.connect(lambda _i, f=f: self._mapping_changed(f))
            self.combos[f] = cb
            form.addRow(imp.FIELD_LABELS[f] + (" *" if f == "keyword" else ""), cb)
        right.addLayout(form)
        self.warn = label("", "small", wrap=True)
        right.addWidget(self.warn)
        right.addWidget(label("Preview (first 30 rows)", "section"))
        self.preview = QTableWidget()
        self.preview.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.preview.verticalHeader().hide()
        right.addWidget(self.preview, 1)
        body.addLayout(right, 1)

        foot = QHBoxLayout()
        self.summary = label("", "small")
        foot.addWidget(self.summary, 1)
        cancel = button("Cancel", "secondary")
        self.ok = button("Import", "primary")
        cancel.clicked.connect(self.reject)
        self.ok.clicked.connect(self.accept)
        foot.addWidget(cancel)
        foot.addWidget(self.ok)
        root.addLayout(foot)

        self.list.currentRowChanged.connect(self._show)
        self.list.itemChanged.connect(lambda *_: self._validate())
        if self.entries:
            self.list.setCurrentRow(0)
        self._validate()

    def _check_all(self, on: bool):
        for i in range(self.list.count()):
            self.list.item(i).setCheckState(Qt.Checked if on else Qt.Unchecked)

    def _show(self, row: int):
        if row < 0:
            return
        en = self.entries[row]
        sh = en.sheet
        self.info.setText(f"Detected source: {en.detection.source_tool}   ·   {len(sh.rows):,} rows"
                          f"   ·   encoding {en.pf.encoding}" + (f"   ·   delimiter {en.pf.delimiter!r}" if en.pf.delimiter else "")
                          + (f"   ·   {len(sh.malformed)} malformed" if sh.malformed else "")
                          + (f"   ·   {sh.blank_rows} blank rows skipped" if sh.blank_rows else ""))
        for f, cb in self.combos.items():
            cb.blockSignals(True)
            cb.clear()
            cb.addItems([NONE, *sh.columns])
            cb.setCurrentText(en.mapping.get(f) or NONE)
            cb.blockSignals(False)
        self._refresh_preview()

    def _mapping_changed(self, f: str):
        row = self.list.currentRow()
        if row < 0:
            return
        txt = self.combos[f].currentText()
        self.entries[row].mapping[f] = None if txt == NONE else txt
        self._refresh_preview()
        self._validate()

    def _refresh_preview(self):
        row = self.list.currentRow()
        en = self.entries[row]
        sh = en.sheet
        inv = {c: f for f, c in en.mapping.items() if c}
        self.preview.clear()
        self.preview.setColumnCount(len(sh.columns))
        self.preview.setHorizontalHeaderLabels(
            [c + (f"\n→ {imp.FIELD_LABELS[inv[c]]}" if c in inv else "") for c in sh.columns])
        rows = sh.rows[:PREVIEW_ROWS]
        self.preview.setRowCount(len(rows))
        for r, cells in enumerate(rows):
            for c, v in enumerate(cells):
                self.preview.setItem(r, c, QTableWidgetItem(v))
        self.preview.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.preview.resizeColumnsToContents()
        msgs = list(en.detection.warnings) if en.mapping == en.detection.mapping else []
        if not en.mapping.get("keyword"):
            msgs.append("Select a keyword column to import this sheet.")
        if not en.mapping.get("volume") and en.mapping != en.detection.mapping:
            msgs.append("No search volume column selected; volume will stay unknown (not zero).")
        msgs += sh.warnings
        self.warn.setText("\n".join(msgs))

    def _validate(self):
        chosen = [i for i in range(self.list.count()) if self.list.item(i).checkState() == Qt.Checked]
        missing = [i for i in chosen if not self.entries[i].mapping.get("keyword")]
        rows = sum(len(self.entries[i].sheet.rows) + len(self.entries[i].sheet.malformed) for i in chosen)
        self.ok.setEnabled(bool(chosen) and not missing)
        self.ok.setText(f"Import {len(chosen)} sheet{'s' if len(chosen) != 1 else ''}")
        self.summary.setText(f"{rows:,} rows selected" + (f"  ·  {len(missing)} sheet(s) need a keyword column" if missing else ""))

    def selections(self) -> list[imp.SheetSelection]:
        return [imp.SheetSelection(e.pf, e.sheet, e.mapping, e.detection.source_tool)
                for i, e in enumerate(self.entries) if self.list.item(i).checkState() == Qt.Checked]
