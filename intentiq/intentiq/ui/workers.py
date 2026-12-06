from __future__ import annotations

import logging
import threading

from PySide6.QtCore import QThread, Signal

log = logging.getLogger("intentiq")


class TaskThread(QThread):
    """Runs fn(progress, cancelled) off the UI thread."""
    progress = Signal(str)
    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(self, fn, parent=None):
        super().__init__(parent)
        self._fn = fn
        self._cancel = threading.Event()

    def cancel(self):
        self._cancel.set()

    def run(self):
        try:
            self.succeeded.emit(self._fn(self.progress.emit, self._cancel.is_set))
        except Exception as exc:  # reported to the UI, full trace goes to the log
            log.exception("Background task failed")
            self.failed.emit(str(exc))
