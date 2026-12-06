import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("INTENTIQ_HOME", str(tmp_path / "home"))
    return tmp_path


@pytest.fixture
def db(home):
    from intentiq.core.database import Database
    return Database(home / "test.db")
