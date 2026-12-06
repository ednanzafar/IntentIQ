from __future__ import annotations

import logging
import sys

from PySide6.QtWidgets import QApplication

from intentiq.config import APP_NAME, logs_dir
from intentiq.core.database import Database
from intentiq.ui import theme
from intentiq.ui.context import AppContext
from intentiq.ui.main_window import MainWindow
from intentiq.ui.project_dialogs import NewProjectDialog


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(filename=logs_dir() / "intentiq.log", level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    app = QApplication(argv if argv is not None else sys.argv)
    app.setApplicationName(APP_NAME)
    theme.install(app)
    db = Database()
    try:
        db.backup()
    except Exception:
        logging.getLogger("intentiq").exception("Startup backup failed")
    ctx = AppContext(db)
    pid = ctx.projects.last_opened()
    if not ctx.projects.get(pid):
        existing = ctx.projects.list()
        if existing:
            pid = existing[0]["id"]
        else:
            dlg = NewProjectDialog()
            vals = dlg.values() if dlg.exec() else {"name": "Untitled project"}
            pid = ctx.projects.create(**vals)
    win = MainWindow(ctx)
    ctx.open_project(pid)
    win.show()
    return app.exec()
