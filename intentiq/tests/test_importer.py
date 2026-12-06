import json

import pandas as pd
import pytest

from intentiq.core import importer as imp
from intentiq.core.projects import ProjectManager


def write(path, text, encoding="utf-8"):
    path.write_bytes(text.encode(encoding))
    return path


def run_import(db, pid, path, mapping=None, sheets=None):
    pf = imp.parse_file(path, sheets)
    sels = []
    for sh in pf.sheets:
        if sh.is_empty:
            continue
        det = imp.detect_columns(sh)
        sels.append(imp.SheetSelection(pf, sh, mapping or det.mapping, det.source_tool))
    return imp.import_selections(db, pid, sels)


def counts(db, pid):
    with db.session() as c:
        raw = c.execute("SELECT COUNT(*) n FROM raw_rows r JOIN import_files f ON f.id=r.file_id WHERE f.project_id=?", (pid,)).fetchone()["n"]
        kw = c.execute("SELECT COUNT(*) n FROM keywords WHERE project_id=?", (pid,)).fetchone()["n"]
    return raw, kw


# ---- numbers
@pytest.mark.parametrize("text,expected", [
    ("1,200", 1200), ("12,345,678", 12345678), ("1.234,56", 1234.56), ("1,234.56", 1234.56),
    ("2.5K", 2500), ("1.2M", 1_200_000), ("$1.25", 1.25), ("0", 0), ("1 200", 1200), ("3,5", 3.5),
])
def test_parse_number_ok(text, expected):
    assert imp.parse_number(text) == (pytest.approx(expected), None)


@pytest.mark.parametrize("text", ["", "-", "n/a", "<10", "1K - 10K", "abc"])
def test_parse_number_never_invents_values(text):
    assert imp.parse_number(text)[0] is None


# ---- encodings, delimiters, messy rows
def test_utf8_bom_and_blank_and_malformed_rows(db, home):
    pid = ProjectManager(db).create("p")
    f = write(home / "a.csv", "\ufeffKeyword,Volume,KD\ncapcut mod apk,\"12,100\",40\n\n,500,10\nbad,1,2,3,4\ncapcut pro,300,\n", "utf-8")
    res = run_import(db, pid, f)[0]
    assert (res.valid, res.invalid, res.blank) == (2, 2, 1)
    raw, kw = counts(db, pid)
    assert raw == kw == res.valid + res.invalid   # nothing silently disappears
    with db.session() as c:
        row = c.execute("SELECT * FROM keywords WHERE original='capcut mod apk'").fetchone()
        assert row["volume"] == 12100 and row["difficulty"] == 40
        assert c.execute("SELECT difficulty FROM keywords WHERE original='capcut pro'").fetchone()[0] is None
        notes = [r["note"] for r in c.execute("SELECT note FROM keywords WHERE status='invalid'")]
        assert any("Empty keyword" in n for n in notes) and any("Malformed" in n for n in notes)


def test_utf16_tab_ahrefs_style(db, home):
    pid = ProjectManager(db).create("p")
    text = "Keyword\tVolume\tKD\tParent Topic\ncapcut\t1000\t20\tcapcut\nvideo editor\t900\t30\tvideo editor\n"
    f = home / "ahrefs.csv"
    f.write_bytes(text.encode("utf-16"))
    pf = imp.parse_file(f)
    assert pf.encoding == "utf-16" and pf.delimiter == "\t"
    det = imp.detect_columns(pf.sheets[0])
    assert det.source_tool == "Ahrefs" and det.mapping["parent_topic"] == "Parent Topic"
    assert run_import(db, pid, f)[0].valid == 2


def test_semicolon_cp1252(db, home):
    f = write(home / "s.csv", "Suchbegriff;Suchvolumen\nschöne grüße;1.000\n", "cp1252")
    pf = imp.parse_file(f)
    assert pf.delimiter == ";" and pf.sheets[0].rows[0][0] == "schöne grüße"


def test_sep_directive_and_tsv_extension(home):
    f = write(home / "x.csv", "sep=;\nkeyword;volume\na;1\n")
    assert imp.parse_file(f).sheets[0].rows == [["a", "1"]]
    g = write(home / "y.tsv", "keyword\n a b \n")
    assert imp.parse_file(g).sheets[0].columns == ["keyword"]


# ---- column detection
def cols(*names):
    return imp.ParsedSheet("", list(names), [["x"] * len(names)])


def test_detect_semrush_gkp_gsc_custom():
    d = imp.detect_columns(cols("Keyword", "Intent", "Volume", "Keyword Difficulty", "CPC (USD)", "Competitive Density"))
    assert d.source_tool == "SEMrush"
    assert d.mapping["difficulty"] == "Keyword Difficulty" and d.mapping["cpc"] == "CPC (USD)" and d.mapping["keyword"] == "Keyword"
    d = imp.detect_columns(cols("Keyword", "Currency", "Avg. monthly searches", "Three month change", "Competition"))
    assert d.source_tool == "Google Keyword Planner" and d.mapping["volume"] == "Avg. monthly searches"
    d = imp.detect_columns(cols("Top queries", "Clicks", "Impressions", "CTR", "Position"))
    assert d.mapping["keyword"] == "Top queries" and d.mapping["volume"] == "Impressions"
    assert any("not search volume" in w for w in d.warnings)
    d = imp.detect_columns(cols("Phrase", "Searches/mo"))
    assert d.mapping["keyword"] == "Phrase"


def test_ahrefs_volume_not_confused_with_parent_or_global():
    d = imp.detect_columns(cols("Keyword", "Volume", "Global volume", "Parent Keyword", "Volume trend"))
    assert d.mapping["volume"] == "Volume" and d.mapping["parent_topic"] == "Parent Keyword"


def test_keyword_column_guessed_from_content():
    sh = imp.ParsedSheet("", ["A", "B"], [["capcut apk", "100"], ["video editor", "50"]])
    d = imp.detect_columns(sh)
    assert d.mapping["keyword"] == "A" and any("guessed" in w for w in d.warnings)


def test_manual_mapping(db, home):
    pid = ProjectManager(db).create("p")
    f = write(home / "m.csv", "Foo,Bar\nalpha beta,5\n")
    pf = imp.parse_file(f)
    det = imp.detect_columns(pf.sheets[0])
    sel = imp.SheetSelection(pf, pf.sheets[0], {**det.mapping, "keyword": "Foo", "volume": "Bar"})
    assert imp.import_selections(db, pid, [sel])[0].valid == 1
    with pytest.raises(imp.ImportFileError):
        imp.import_sheet(db, pid, imp.SheetSelection(pf, pf.sheets[0], {"keyword": None}))


def test_missing_volume_is_null_not_zero(db, home):
    pid = ProjectManager(db).create("p")
    run_import(db, pid, write(home / "k.csv", "Keyword,Volume\nalpha,\nbeta,<10\ngamma,7\n"))
    with db.session() as c:
        vols = {r["original"]: r["volume"] for r in c.execute("SELECT original, volume FROM keywords")}
        assert vols == {"alpha": None, "beta": None, "gamma": 7}
        assert "range or bound" in c.execute("SELECT note FROM keywords WHERE original='beta'").fetchone()[0]


# ---- Excel
def test_excel_multiple_sheets_and_selection(db, home):
    pid = ProjectManager(db).create("p")
    path = home / "multi.xlsx"
    with pd.ExcelWriter(path) as xw:
        pd.DataFrame({"Keyword": ["a", "b"], "Volume": [10, 20]}).to_excel(xw, sheet_name="Sheet A", index=False)
        pd.DataFrame({"Query": ["c"], "Search Volume": [30.0]}).to_excel(xw, sheet_name="Sheet B", index=False)
        pd.DataFrame().to_excel(xw, sheet_name="Empty", index=False)
    pf = imp.parse_file(path)
    assert [s.name for s in pf.sheets] == ["Sheet A", "Sheet B", "Empty"] and pf.sheets[2].is_empty
    only_b = imp.parse_file(path, sheets=["Sheet B"])
    assert [s.name for s in only_b.sheets] == ["Sheet B"]
    res = run_import(db, pid, path)
    assert sorted((r.sheet, r.valid) for r in res) == [("Sheet A", 2), ("Sheet B", 1)]
    with db.session() as c:
        assert c.execute("SELECT volume FROM keywords WHERE original='c'").fetchone()[0] == 30


def test_unsupported_and_corrupt(home):
    with pytest.raises(imp.ImportFileError):
        imp.parse_file(write(home / "a.pdf", "x"))
    with pytest.raises(imp.ImportFileError):
        imp.parse_file(write(home / "bad.xlsx", "not a zip"))


# ---- multi-file + raw layer
def test_multiple_files_keep_raw_layer_and_do_not_sum(db, home):
    pm = ProjectManager(db)
    pid = pm.create("p")
    run_import(db, pid, write(home / "1.csv", "Keyword,Volume,Extra\ncapcut,100,x\n"))
    run_import(db, pid, write(home / "2.csv", "Keyword,Volume\nCAPCUT ,120\n"))
    from intentiq.core.stats import overview_stats
    s = overview_stats(db, pid, 0)
    assert s["files"] == 2 and s["valid_rows"] == 2 and s["active_keywords"] == 1
    assert s["search_demand"] == 120          # MAX across files, not 220
    with db.session() as c:
        raw = json.loads(c.execute("SELECT data_json FROM raw_rows ORDER BY id LIMIT 1").fetchone()[0])
        assert raw == {"Keyword": "capcut", "Volume": "100", "Extra": "x"}
    assert overview_stats(db, pid, 110)["active_keywords"] == 1
    assert overview_stats(db, pid, 500)["active_keywords"] == 0


def test_delete_import_cascades(db, home):
    pid = ProjectManager(db).create("p")
    res = run_import(db, pid, write(home / "1.csv", "Keyword,Volume\na,1\n"))[0]
    imp.delete_import(db, res.file_id)
    assert counts(db, pid) == (0, 0)
    assert imp.already_imported(db, pid) == set()
