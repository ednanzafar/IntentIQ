"""Project CRUD. Duplicating a project copies its raw layer and keyword layer."""
from __future__ import annotations

from datetime import datetime

from intentiq.core.database import Database

_EDITABLE = {"name", "seed_keyword", "country", "language", "website_type", "min_volume"}


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


class ProjectManager:
    def __init__(self, db: Database):
        self.db = db

    def create(self, name: str, seed_keyword: str = "", country: str = "International",
               language: str = "English", website_type: str = "Niche website") -> int:
        name = name.strip()
        if not name:
            raise ValueError("Project name is required.")
        with self.db.session() as con:
            cur = con.execute(
                "INSERT INTO projects(name,seed_keyword,country,language,website_type,created_at,updated_at)"
                " VALUES(?,?,?,?,?,?,?)",
                (name, seed_keyword.strip(), country, language, website_type, _now(), _now()))
            return cur.lastrowid

    def list(self) -> list[dict]:
        with self.db.session() as con:
            return [dict(r) for r in con.execute("SELECT * FROM projects ORDER BY updated_at DESC, id DESC")]

    def get(self, project_id: int | None) -> dict | None:
        if project_id is None:
            return None
        with self.db.session() as con:
            row = con.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone()
            return dict(row) if row else None

    def update(self, project_id: int, **fields) -> None:
        bad = set(fields) - _EDITABLE
        if bad:
            raise ValueError(f"Unknown project fields: {sorted(bad)}")
        if "name" in fields and not str(fields["name"]).strip():
            raise ValueError("Project name is required.")
        if "min_volume" in fields:
            fields["min_volume"] = max(0, int(fields["min_volume"]))
        if not fields:
            return
        sets = ", ".join(f"{k}=?" for k in fields)
        with self.db.session() as con:
            con.execute(f"UPDATE projects SET {sets}, updated_at=? WHERE id=?",
                        (*fields.values(), _now(), project_id))

    def rename(self, project_id: int, name: str) -> None:
        self.update(project_id, name=name.strip())

    def touch(self, project_id: int) -> None:
        with self.db.session() as con:
            con.execute("UPDATE projects SET updated_at=? WHERE id=?", (_now(), project_id))

    def delete(self, project_id: int) -> None:
        with self.db.session() as con:
            con.execute("DELETE FROM projects WHERE id=?", (project_id,))
            row = con.execute("SELECT value FROM app_settings WHERE key='last_project'").fetchone()
            if row and row["value"] == str(project_id):
                con.execute("DELETE FROM app_settings WHERE key='last_project'")

    def duplicate(self, project_id: int) -> int:
        src = self.get(project_id)
        if not src:
            raise ValueError("Project not found.")
        with self.db.session() as con:
            cur = con.execute(
                "INSERT INTO projects(name,seed_keyword,country,language,website_type,min_volume,created_at,updated_at)"
                " VALUES(?,?,?,?,?,?,?,?)",
                (f"{src['name']} (copy)", src["seed_keyword"], src["country"], src["language"],
                 src["website_type"], src["min_volume"], _now(), _now()))
            new_pid = cur.lastrowid
            for f in con.execute("SELECT * FROM import_files WHERE project_id=?", (project_id,)).fetchall():
                nf = con.execute(
                    "INSERT INTO import_files(project_id,filename,path,sheet,source_tool,encoding,delimiter,"
                    "columns_json,mapping_json,raw_rows,valid_rows,invalid_rows,blank_rows,imported_at)"
                    " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (new_pid, f["filename"], f["path"], f["sheet"], f["source_tool"], f["encoding"],
                     f["delimiter"], f["columns_json"], f["mapping_json"], f["raw_rows"], f["valid_rows"],
                     f["invalid_rows"], f["blank_rows"], f["imported_at"])).lastrowid
                con.execute("INSERT INTO raw_rows(file_id,row_num,data_json) "
                            "SELECT ?,row_num,data_json FROM raw_rows WHERE file_id=? ORDER BY id", (nf, f["id"]))
                con.execute(
                    "INSERT INTO keywords(project_id,file_id,raw_row_id,original,volume,difficulty,cpc,intent,"
                    "parent_topic,traffic_potential,country,serp_features,ranking_url,status,note) "
                    "SELECT ?,?,(SELECT r2.id FROM raw_rows r2 WHERE r2.file_id=? AND r2.row_num=r1.row_num),"
                    "k.original,k.volume,k.difficulty,k.cpc,k.intent,k.parent_topic,k.traffic_potential,"
                    "k.country,k.serp_features,k.ranking_url,k.status,k.note "
                    "FROM keywords k LEFT JOIN raw_rows r1 ON r1.id=k.raw_row_id WHERE k.file_id=? ORDER BY k.id",
                    (new_pid, nf, nf, f["id"]))
            return new_pid

    # --- last opened project -------------------------------------------------
    def last_opened(self) -> int | None:
        with self.db.session() as con:
            row = con.execute("SELECT value FROM app_settings WHERE key='last_project'").fetchone()
        return int(row["value"]) if row else None

    def set_last_opened(self, project_id: int) -> None:
        with self.db.session() as con:
            con.execute("INSERT INTO app_settings(key,value) VALUES('last_project',?) "
                        "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (str(project_id),))
