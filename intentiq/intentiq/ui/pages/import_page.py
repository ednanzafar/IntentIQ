from __future__ import annotations

import json
from pathlib import Path

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QFileDialog, QHBoxLayout, QHeaderView, QLineEdit,
                               QMessageBox, QProgressDialog, QTableView, QTableWidget, QTableWidgetItem, QTabWidget,
                               QWidget, QVBoxLayout)

from intentiq.core import importer as imp
from intentiq.ui.import_dialog import ImportReviewDialog
from intentiq.ui.pages.base import BasePage
from intentiq.ui.widgets import Card, DropZone, button, chip, label
from intentiq.ui.workers import TaskThread

PAGE = 500
EXPLORER_COLS = ["Keyword", "Volume", "KD", "CPC", "Source intent", "Country", "File", "Status"]


class ExplorerModel(QAbstractTableModel):
    """Virtualized keyword table: rows are pulled from SQLite 500 at a time as the view scrolls."""

    def __init__(self, db):
        super().__init__()
        self.db, self.project_id, self.search, self.status = db, None, "", "all"
        self.rows: list[tuple] = []
        self.total = 0

    def _where(self):
        sql, args = "k.project_id=?", [self.project_id]
        if self.search:
            sql += " AND k.original LIKE ?"
            args.append(f"%{self.search}%")
        if self.status != "all":
            sql += " AND k.status=?"
            args.append(self.status)
        return sql, args

    def reload(self, project_id, search="", status="all"):
        self.beginResetModel()
        self.project_id, self.search, self.status = project_id, search, status
        self.rows = []
        if project_id is not None:
            sql, args = self._where()
            with self.db.session() as c:
                self.total = c.execute(f"SELECT COUNT(*) FROM keywords k WHERE {sql}", args).fetchone()[0]
        else:
            self.total = 0
        self.endResetModel()

    def canFetchMore(self, parent=QModelIndex()):
        return not parent.isValid() and len(self.rows) < self.total

    def fetchMore(self, parent=QModelIndex()):
        sql, args = self._where()
        with self.db.session() as c:
            new = [tuple(r) for r in c.execute(
                f"SELECT k.original,k.volume,k.difficulty,k.cpc,k.intent,k.country,f.filename,k.status,k.note "
                f"FROM keywords k JOIN import_files f ON f.id=k.file_id WHERE {sql} "
                f"ORDER BY (k.volume IS NULL), k.volume DESC, k.id LIMIT ? OFFSET ?", [*args, PAGE, len(self.rows)])]
        if new:
            self.beginInsertRows(QModelIndex(), len(self.rows), len(self.rows) + len(new) - 1)
            self.rows += new
            self.endInsertRows()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(EXPLORER_COLS)

    def headerData(self, s, o, role=Qt.DisplayRole):
        if o == Qt.Horizontal and role == Qt.DisplayRole:
            return EXPLORER_COLS[s]
        return None

    def data(self, idx, role=Qt.DisplayRole):
        r = self.rows[idx.row()]
        c = idx.column()
        if role == Qt.DisplayRole:
            v = r[c]
            if c == 7:
                return "Valid" if v == "imported" else "Invalid"
            if v is None:
                return "" if c != 1 else "unknown"
            if c == 1:
                return f"{v:,.0f}"
            if c in (2, 3):
                return f"{v:,.2f}".rstrip("0").rstrip(".")
            return v
        if role == Qt.TextAlignmentRole and c in (1, 2, 3):
            return int(Qt.AlignRight | Qt.AlignVCenter)
        if role == Qt.ToolTipRole and r[8]:
            return r[8]
        if role == Qt.FontRole and c == 0:
            f = QFont()
            f.setBold(True)
            return f
        return None


class ImportPage(BasePage):
    def __init__(self, ctx):
        super().__init__(ctx, "Import Keywords",
                         "Import one or more keyword exports (CSV, TSV, XLSX, XLS). Original data is never modified.")
        self.tabs = QTabWidget()
        self.layout_.addWidget(self.tabs, 1)
        self._build_files()
        self._build_preview()
        self._build_cleaning()
        self._build_explorer()
        self.layout_.setStretch(self.layout_.count() - 1, 1)

    # --------------------------------------------------------------- Files tab
    def _build_files(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.setSpacing(14)
        self.drop = DropZone("Drop keyword files here")
        self.drop.hint.setText("Ahrefs, SEMrush, Google Keyword Planner, Ubersuggest, KeywordTool.io, Search Console "
                               "or any custom spreadsheet · .csv .tsv .xlsx .xls")
        self.drop.files_dropped.connect(self.start_import)
        self.drop.browse.clicked.connect(self.browse)
        lay.addWidget(self.drop)
        self.msg = label("", "small", wrap=True)
        lay.addWidget(self.msg)
        self.files = QTableWidget(0, 8)
        self.files.setHorizontalHeaderLabels(["File", "Sheet", "Source", "Rows", "Valid", "Invalid", "Blank skipped", "Imported"])
        self.files.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.files.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.files.verticalHeader().hide()
        self.files.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        lay.addWidget(self.files, 1)
        row = QHBoxLayout()
        row.addStretch()
        self.remove = button("Remove selected import", "secondary", "trash")
        self.remove.clicked.connect(self.remove_selected)
        row.addWidget(self.remove)
        lay.addLayout(row)
        self.tabs.addTab(w, "Files")

    def browse(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Select keyword files", "",
                                                "Keyword files (*.csv *.tsv *.xlsx *.xls);;All files (*)")
        if paths:
            self.start_import(paths)

    def start_import(self, paths: list[str]):
        if self.ctx.project_id is None:
            return
        ok = [p for p in paths if Path(p).suffix.lower() in imp.SUPPORTED_EXTENSIONS]
        skipped = [Path(p).name for p in paths if p not in ok]
        if skipped:
            QMessageBox.warning(self, "Unsupported files", "These files were skipped (unsupported type):\n" + "\n".join(skipped))
        if not ok:
            return

        def parse_all(progress, cancelled):
            out = []
            for p in ok:
                if cancelled():
                    break
                progress(f"Reading {Path(p).name}…")
                try:
                    out.append((p, imp.parse_file(p), None))
                except imp.ImportFileError as e:
                    out.append((p, None, str(e)))
            return out

        self._run("Reading files…", parse_all, self._on_parsed)

    def _run(self, text, fn, done):
        dlg = QProgressDialog(text, "Cancel", 0, 0, self)
        dlg.setWindowTitle("IntentIQ")
        dlg.setWindowModality(Qt.WindowModal)
        dlg.setMinimumDuration(0)
        task = TaskThread(fn, self)
        task.progress.connect(dlg.setLabelText)
        dlg.canceled.connect(task.cancel)
        task.succeeded.connect(lambda r: (dlg.close(), done(r)))
        task.failed.connect(lambda e: (dlg.close(), QMessageBox.critical(self, "Import failed", e)))
        self._task, self._dlg = task, dlg
        task.start()
        dlg.show()

    def _on_parsed(self, parsed):
        if not parsed:
            return
        dlg = ImportReviewDialog(parsed, imp.already_imported(self.ctx.db, self.ctx.project_id), self)
        if not dlg.exec():
            return
        sels, db, pid = dlg.selections(), self.ctx.db, self.ctx.project_id
        self._run("Importing…", lambda progress, cancelled: imp.import_selections(db, pid, sels, progress, cancelled),
                  self._on_imported)

    def _on_imported(self, results):
        valid = sum(r.valid for r in results)
        invalid = sum(r.invalid for r in results)
        self.msg.setText(f"Imported {len(results)} sheet(s): {valid:,} valid keyword rows, {invalid:,} invalid records "
                         "(see the Explorer tab, Status filter).")
        self.ctx.projects.touch(self.ctx.project_id)
        self.ctx.data_changed.emit()

    def remove_selected(self):
        rows = self.files.selectionModel().selectedRows()
        if not rows:
            return
        fid = self._file_ids[rows[0].row()]
        name = self.files.item(rows[0].row(), 0).text()
        if QMessageBox.warning(self, "Remove import", f"Remove “{name}” and its keywords from this project?\n"
                               "The original file on disk is not touched.", QMessageBox.Yes | QMessageBox.Cancel,
                               QMessageBox.Cancel) == QMessageBox.Yes:
            imp.delete_import(self.ctx.db, fid)
            self.ctx.data_changed.emit()

    # --------------------------------------------------------------- Preview tab (raw layer)
    def _build_preview(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 8, 0, 0)
        row = QHBoxLayout()
        row.addWidget(label("Raw data of", "muted"))
        self.preview_file = QComboBox()
        self.preview_file.setMinimumWidth(320)
        self.preview_file.currentIndexChanged.connect(self._load_preview)
        row.addWidget(self.preview_file)
        row.addStretch()
        lay.addLayout(row)
        lay.addWidget(label("Shows the original rows exactly as read (first 200), before any mapping or cleaning.", "small"))
        self.preview = QTableWidget()
        self.preview.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.preview.verticalHeader().hide()
        lay.addWidget(self.preview, 1)
        self.tabs.addTab(w, "Preview")

    def _load_preview(self):
        fid = self.preview_file.currentData()
        self.preview.clear()
        self.preview.setRowCount(0)
        if fid is None:
            return
        with self.ctx.db.session() as c:
            cols = json.loads(c.execute("SELECT columns_json FROM import_files WHERE id=?", (fid,)).fetchone()[0])
            rows = c.execute("SELECT data_json FROM raw_rows WHERE file_id=? ORDER BY id LIMIT 200", (fid,)).fetchall()
        self.preview.setColumnCount(len(cols))
        self.preview.setHorizontalHeaderLabels(cols)
        self.preview.setRowCount(len(rows))
        for r, row in enumerate(rows):
            d = json.loads(row[0])
            for i, col in enumerate(cols):
                self.preview.setItem(r, i, QTableWidgetItem(str(d.get(col, ""))))
        self.preview.resizeColumnsToContents()

    # --------------------------------------------------------------- Cleaning tab
    def _build_cleaning(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 8, 0, 0)
        card = Card()
        card.body.addWidget(label("Scheduled for Phase 2", "h2"))
        card.body.addWidget(label("Normalization, exact/lexical/semantic de-duplication, alias history and volume-conflict "
                                  "resolution are not implemented yet. Imported keywords are currently stored exactly as read; "
                                  "the only consolidation applied is on the Overview page, where figures count each keyword "
                                  "once (case-insensitive) using its highest reported volume.", "muted", wrap=True))
        lay.addWidget(card)
        lay.addStretch()
        self.tabs.addTab(w, "Cleaning")

    # --------------------------------------------------------------- Explorer tab
    def _build_explorer(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 8, 0, 0)
        row = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search keywords…")
        self.search.setClearButtonEnabled(True)
        self.search.setMaximumWidth(360)
        self.status = QComboBox()
        self.status.addItem("All records", "all")
        self.status.addItem("Valid keywords", "imported")
        self.status.addItem("Invalid records", "invalid")
        self.count = label("", "small")
        row.addWidget(self.search)
        row.addWidget(self.status)
        row.addStretch()
        row.addWidget(self.count)
        lay.addLayout(row)
        self.model = ExplorerModel(self.ctx.db)
        self.view = QTableView()
        self.view.setModel(self.model)
        self.view.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.view.verticalHeader().hide()
        self.view.setShowGrid(False)
        self.view.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.view.horizontalHeader().setStretchLastSection(True)
        for col, width in ((0, 340), (1, 90), (2, 70), (3, 70), (4, 140), (5, 120), (6, 220)):
            self.view.setColumnWidth(col, width)
        lay.addWidget(self.view, 1)
        self.search.textChanged.connect(lambda *_: self._reload_explorer())
        self.status.currentIndexChanged.connect(lambda *_: self._reload_explorer())
        self.tabs.addTab(w, "Explorer")

    def _reload_explorer(self):
        self.model.reload(self.ctx.project_id, self.search.text().strip(), self.status.currentData())
        self.count.setText(f"{self.model.total:,} records")

    # --------------------------------------------------------------- refresh
    def refresh(self):
        pid = self.ctx.project_id
        if pid is None:
            return
        with self.ctx.db.session() as c:
            files = [dict(r) for r in c.execute("SELECT * FROM import_files WHERE project_id=? ORDER BY id", (pid,))]
        self._file_ids = [f["id"] for f in files]
        self.files.setRowCount(len(files))
        for r, f in enumerate(files):
            vals = [f["filename"], f["sheet"] or "—", f["source_tool"], f"{f['raw_rows']:,}", f"{f['valid_rows']:,}",
                    f"{f['invalid_rows']:,}", f"{f['blank_rows']:,}", f["imported_at"].replace("T", " ")]
            for c, v in enumerate(vals):
                it = QTableWidgetItem(v)
                if 3 <= c <= 6:
                    it.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.files.setItem(r, c, it)
        self.remove.setEnabled(bool(files))
        current = self.preview_file.currentData()
        self.preview_file.blockSignals(True)
        self.preview_file.clear()
        for f in files:
            self.preview_file.addItem(f["filename"] + (f" [{f['sheet']}]" if f["sheet"] else ""), f["id"])
        i = self.preview_file.findData(current)
        self.preview_file.setCurrentIndex(i if i >= 0 else 0)
        self.preview_file.blockSignals(False)
        self._load_preview()
        self._reload_explorer()
