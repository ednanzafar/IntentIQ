import pytest

from intentiq.core.projects import ProjectManager
from tests.test_importer import counts, run_import, write


def test_crud_and_persistence(db, home):
    pm = ProjectManager(db)
    pid = pm.create(" CapCut ", "capcut mod apk", "Pakistan", "Urdu", "Blog")
    p = pm.get(pid)
    assert p["name"] == "CapCut" and p["country"] == "Pakistan" and p["min_volume"] == 0
    pm.update(pid, min_volume=150, seed_keyword="x")
    pm.rename(pid, "Renamed")
    from intentiq.core.database import Database
    reopened = ProjectManager(Database(db.path)).get(pid)   # survives "restart"
    assert reopened["name"] == "Renamed" and reopened["min_volume"] == 150
    with pytest.raises(ValueError):
        pm.create("  ")
    with pytest.raises(ValueError):
        pm.update(pid, bogus=1)
    pm.update(pid, min_volume=-5)
    assert pm.get(pid)["min_volume"] == 0


def test_duplicate_copies_data_independently(db, home):
    pm = ProjectManager(db)
    pid = pm.create("orig")
    run_import(db, pid, write(home / "a.csv", "Keyword,Volume\na,1\n,2\n"))
    new = pm.duplicate(pid)
    assert pm.get(new)["name"] == "orig (copy)"
    assert counts(db, new) == counts(db, pid) == (2, 2)
    with db.session() as c:
        bad = c.execute("SELECT COUNT(*) FROM keywords k LEFT JOIN raw_rows r ON r.id=k.raw_row_id "
                        "JOIN import_files f ON f.id=k.file_id WHERE k.project_id=? AND (r.id IS NULL OR r.file_id<>k.file_id)", (new,)).fetchone()[0]
        assert bad == 0
    pm.delete(pid)
    assert pm.get(pid) is None and counts(db, new) == (2, 2)


def test_last_opened_and_backup(db):
    pm = ProjectManager(db)
    a, b = pm.create("a"), pm.create("b")
    pm.set_last_opened(a)
    pm.set_last_opened(b)
    assert pm.last_opened() == b
    pm.delete(b)
    assert pm.last_opened() is None
    for _ in range(7):
        path = db.backup(keep=5)
    assert path.exists() and len(list(path.parent.glob("intentiq-*.db"))) == 5
