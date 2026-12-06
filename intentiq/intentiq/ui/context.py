from __future__ import annotations

from PySide6.QtCore import QObject, Signal

from intentiq.core.database import Database
from intentiq.core.projects import ProjectManager


class AppContext(QObject):
    project_changed = Signal(int)   # a different project was opened, or its settings changed
    data_changed = Signal()         # keywords/files of the current project changed

    def __init__(self, db: Database):
        super().__init__()
        self.db = db
        self.projects = ProjectManager(db)
        self.project_id: int | None = None

    @property
    def project(self) -> dict | None:
        return self.projects.get(self.project_id)

    def open_project(self, project_id: int) -> None:
        self.project_id = project_id
        self.projects.set_last_opened(project_id)
        self.project_changed.emit(project_id)

    def update_project(self, **fields) -> None:
        self.projects.update(self.project_id, **fields)
        self.project_changed.emit(self.project_id)
