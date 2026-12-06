"""Dashboard figures, always computed from the stored project data."""
from __future__ import annotations

from intentiq.core.database import Database

_ACTIVE = ("k.project_id=? AND k.status='imported' AND (k.volume IS NULL OR k.volume>=?)")


def overview_stats(db: Database, project_id: int, min_volume: int) -> dict:
    with db.session() as con:
        files = con.execute("SELECT COUNT(*) c FROM import_files WHERE project_id=?", (project_id,)).fetchone()["c"]
        raw = con.execute("SELECT COALESCE(SUM(raw_rows),0) c FROM import_files WHERE project_id=?", (project_id,)).fetchone()["c"]
        valid = con.execute("SELECT COUNT(*) c FROM keywords WHERE project_id=? AND status='imported'", (project_id,)).fetchone()["c"]
        invalid = con.execute("SELECT COUNT(*) c FROM keywords WHERE project_id=? AND status='invalid'", (project_id,)).fetchone()["c"]
        unique_all = con.execute(
            "SELECT COUNT(DISTINCT lower(trim(original))) c FROM keywords WHERE project_id=? AND status='imported'",
            (project_id,)).fetchone()["c"]
        # Unique keywords (case/whitespace-insensitive) passing the minimum volume; the per-keyword volume is the
        # MAX across files, never a sum, so the same keyword in several exports is not double counted.
        row = con.execute(
            f"SELECT COUNT(*) n, COALESCE(SUM(v),0) total FROM (SELECT MAX(k.volume) v FROM keywords k "
            f"WHERE {_ACTIVE} GROUP BY lower(trim(k.original)))", (project_id, min_volume)).fetchone()
        unknown = con.execute(
            "SELECT COUNT(DISTINCT lower(trim(original))) c FROM keywords k WHERE k.project_id=? AND k.status='imported' "
            "AND k.volume IS NULL", (project_id,)).fetchone()["c"]
    return {"files": files, "raw_rows": raw, "valid_rows": valid, "invalid_rows": invalid,
            "unique_keywords": unique_all, "active_keywords": row["n"], "search_demand": int(row["total"]),
            "unknown_volume_keywords": unknown}
