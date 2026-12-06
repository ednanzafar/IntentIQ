"""Keyword file import: parsing, column detection, mapping and persistence (raw layer + keyword layer).

Nothing is dropped silently: every non-blank source row is stored in `raw_rows` and produces exactly
one `keywords` row, either 'imported' or 'invalid' (with a note explaining why). Blank rows are
counted per file.
"""
from __future__ import annotations

import csv
import io
import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable, Iterable

from intentiq.core.database import Database

csv.field_size_limit(2**27)

SUPPORTED_EXTENSIONS = {".csv", ".tsv", ".xlsx", ".xlsm", ".xls"}
FIELDS = ["keyword", "volume", "difficulty", "cpc", "intent", "parent_topic",
          "traffic_potential", "country", "serp_features", "ranking_url"]
FIELD_LABELS = {
    "keyword": "Keyword", "volume": "Search volume", "difficulty": "Keyword difficulty", "cpc": "CPC",
    "intent": "Search intent", "parent_topic": "Parent topic", "traffic_potential": "Traffic potential",
    "country": "Country", "serp_features": "SERP features", "ranking_url": "Existing ranking URL",
}
NUMERIC_FIELDS = {"volume", "difficulty", "cpc", "traffic_potential"}


class ImportFileError(Exception):
    pass


# --------------------------------------------------------------------------- parsing
@dataclass
class ParsedSheet:
    name: str
    columns: list[str] = field(default_factory=list)
    rows: list[list[str]] = field(default_factory=list)
    row_nums: list[int] = field(default_factory=list)
    malformed: list[tuple[int, list[str], str]] = field(default_factory=list)
    blank_rows: int = 0
    warnings: list[str] = field(default_factory=list)

    @property
    def is_empty(self) -> bool:
        return not self.columns


@dataclass
class ParsedFile:
    path: str
    filename: str
    encoding: str
    delimiter: str
    sheets: list[ParsedSheet]


def detect_encoding(raw: bytes) -> tuple[str, str]:
    """Return (encoding, decoded text). Handles UTF-8 (+BOM), UTF-16, cp1252, latin-1."""
    if raw.startswith(b"\xef\xbb\xbf"):
        return "utf-8-sig", raw.decode("utf-8-sig", errors="replace")
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return "utf-16", raw.decode("utf-16", errors="replace")
    sample = raw[:4096]
    if sample and sample.count(b"\x00") / len(sample) > 0.3:
        enc = "utf-16-le" if sample[1:2] == b"\x00" else "utf-16-be"
        return enc, raw.decode(enc, errors="replace")
    for enc in ("utf-8", "cp1252"):
        try:
            return enc, raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return "latin-1", raw.decode("latin-1")


def detect_delimiter(text: str) -> str:
    lines = [ln for ln in text.splitlines()[:30] if ln.strip()]
    if lines and lines[0].lower().startswith("sep=") and len(lines[0]) >= 5:
        return lines[0][4]
    best, best_score = ",", (0.0, 0)
    for d in (",", "\t", ";", "|"):
        try:
            counts = [len(r) for r in csv.reader(lines[:15], delimiter=d)]
        except csv.Error:
            continue
        if not counts or counts[0] < 2:
            continue
        score = (sum(c == counts[0] for c in counts) / len(counts), counts[0])
        if score > best_score:
            best, best_score = d, score
    return best


def _clean_headers(cells: list[str]) -> list[str]:
    cells = [str(c).strip() for c in cells]
    while cells and not cells[-1]:
        cells.pop()
    out, seen = [], {}
    for i, c in enumerate(cells, 1):
        name = c or f"column_{i}"
        if name in seen:
            seen[name] += 1
            name = f"{name} ({seen[name]})"
        else:
            seen[name] = 1
        out.append(name)
    return out


def _build_sheet(name: str, rows: Iterable[tuple[int, list[str]]]) -> ParsedSheet:
    sheet = ParsedSheet(name)
    for rownum, cells in rows:
        cells = ["" if c is None else str(c) for c in cells]
        if all(not c.strip() for c in cells):
            sheet.blank_rows += 1
            continue
        if not sheet.columns:
            sheet.columns = _clean_headers(cells)
            continue
        n = len(sheet.columns)
        if len(cells) > n:
            if any(c.strip() for c in cells[n:]):
                sheet.malformed.append((rownum, cells, f"{len(cells)} fields found, {n} expected"))
                continue
            cells = cells[:n]
        elif len(cells) < n:
            cells += [""] * (n - len(cells))
        sheet.rows.append(cells)
        sheet.row_nums.append(rownum)
    return sheet


def _cell(v) -> str:
    try:
        import pandas as pd
        if pd.isna(v):
            return ""
    except (TypeError, ValueError):
        pass
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


def parse_file(path: str | Path, sheets: list[str] | None = None) -> ParsedFile:
    path = Path(path)
    ext = path.suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ImportFileError(f"Unsupported file type: {ext or 'no extension'}")
    if not path.is_file():
        raise ImportFileError("File not found.")
    try:
        if ext in {".csv", ".tsv"}:
            enc, text = detect_encoding(path.read_bytes())
            delim = detect_delimiter(text)
            if ext == ".tsv" and delim == ",":
                delim = "\t"
            if text.lower().startswith("sep=") or text.lower().lstrip().startswith("sep="):
                text = text.split("\n", 1)[1] if "\n" in text else ""
            reader = csv.reader(io.StringIO(text, newline=""), delimiter=delim)
            errors: list[str] = []

            def gen():
                try:
                    for cells in reader:
                        yield reader.line_num, cells
                except csv.Error as exc:
                    errors.append(f"Parsing stopped at line {reader.line_num}: {exc}")

            sheet = _build_sheet("", gen())
            sheet.warnings += errors
            return ParsedFile(str(path), path.name, enc, delim, [sheet])
        import pandas as pd
        xl = pd.ExcelFile(path)
        parsed = []
        for sn in xl.sheet_names:
            if sheets is not None and sn not in sheets:
                continue
            df = xl.parse(sn, header=None, dtype=object)
            rows = ((i + 1, [_cell(v) for v in r]) for i, r in enumerate(df.itertuples(index=False, name=None)))
            parsed.append(_build_sheet(str(sn), rows))
        return ParsedFile(str(path), path.name, "excel", "", parsed)
    except ImportFileError:
        raise
    except Exception as exc:  # corrupt file, missing xlrd, password protection, ...
        raise ImportFileError(f"Could not read file: {exc}") from exc


# --------------------------------------------------------------------------- numbers
_EMPTY = {"", "-", "--", "—", "n/a", "na", "nan", "null", "none"}


def parse_number(value) -> tuple[float | None, str | None]:
    """Return (number, problem). problem is None when parsed, 'empty' when blank, else a reason."""
    if value is None:
        return None, "empty"
    t = str(value).strip().replace("\u00a0", " ").replace("\u202f", " ")
    if t.lower() in _EMPTY:
        return None, "empty"
    if t[0] in "<>≤≥~" or re.search(r"(?<=[\dkKmM])\s*[–—-]\s*(?=\d)", t) or re.search(r"\bto\b", t, re.I):
        return None, f"range or bound '{t}' is not a single value"
    t = re.sub(r"[^\d.,\-kKmM]", "", t)
    mult = 1.0
    if t and t[-1] in "kKmM":
        mult = 1_000.0 if t[-1] in "kK" else 1_000_000.0
        t = t[:-1]
    if not re.search(r"\d", t):
        return None, f"'{value}' is not numeric"
    if "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
    elif "," in t:
        t = t.replace(",", "") if re.fullmatch(r"-?\d{1,3}(,\d{3})+", t) else t.replace(",", ".")
    elif t.count(".") > 1:
        t = t.replace(".", "")
    try:
        return float(t) * mult, None
    except ValueError:
        return None, f"'{value}' is not numeric"


# --------------------------------------------------------------------------- detection
SYNONYMS = {
    "keyword": ["keyword", "keywords", "keyword phrase", "query", "queries", "top queries", "search term",
                "search terms", "search query", "term", "phrase", "kw"],
    "volume": ["volume", "search volume", "sv", "avg monthly searches", "monthly searches",
               "monthly search volume", "monthly volume", "vol"],
    "difficulty": ["kd", "keyword difficulty", "difficulty", "seo difficulty", "kd score", "keyword difficulty index"],
    "cpc": ["cpc", "cpc usd", "avg cpc", "cost per click", "cpc us"],
    "intent": ["intent", "search intent", "intents", "keyword intents", "keyword intent"],
    "parent_topic": ["parent topic", "parent keyword"],
    "traffic_potential": ["traffic potential", "tp", "potential traffic"],
    "country": ["country", "country code", "location", "region", "database"],
    "serp_features": ["serp features", "serp feature"],
    "ranking_url": ["url", "current url", "ranking url", "landing page", "page url", "current url inside"],
}
_SKIP_TOKENS = {"trend", "change", "history", "yoy", "difference", "diff", "mom", "parent"}


def _norm(h: str) -> list[str]:
    return re.sub(r"[^a-z0-9]+", " ", h.lower()).split()


@dataclass
class Detection:
    mapping: dict[str, str | None]
    source_tool: str
    warnings: list[str] = field(default_factory=list)


def detect_source_tool(columns: list[str]) -> str:
    h = {" ".join(_norm(c)) for c in columns}
    if "avg monthly searches" in h:
        return "Google Keyword Planner"
    if "parent topic" in h or "traffic potential" in h or ("kd" in h and "volume" in h):
        return "Ahrefs"
    if "seo difficulty" in h or "paid difficulty" in h:
        return "Ubersuggest"
    if "competitive density" in h or "keyword intents" in h or ("keyword difficulty" in h and "search volume" in h):
        return "SEMrush"
    if "search volume" in h and "trend" in h:
        return "KeywordTool.io"
    if ({"top queries", "query"} & h) and "clicks" in h and "impressions" in h:
        return "Google Search Console"
    return "Custom spreadsheet"


def detect_columns(sheet: ParsedSheet) -> Detection:
    cols = sheet.columns
    tokens = [_norm(c) for c in cols]
    cands = []
    for field_name, syns in SYNONYMS.items():
        for syn in syns:
            st = syn.split()
            for i, ht in enumerate(tokens):
                if ht == st:
                    cands.append((3, len(syn), field_name, i))
                elif set(st) <= set(ht) and not (set(ht) & _SKIP_TOKENS):
                    cands.append((2, len(syn), field_name, i))
    cands.sort(key=lambda c: (-c[0], -c[1], c[3]))
    mapping: dict[str, str | None] = {f: None for f in FIELDS}
    used: set[int] = set()
    for _, _, f, i in cands:
        if mapping[f] is None and i not in used:
            mapping[f] = cols[i]
            used.add(i)
    warnings: list[str] = []
    tool = detect_source_tool(cols)
    if mapping["volume"] is None:
        for i, ht in enumerate(tokens):
            if ht == ["impressions"] and i not in used:
                mapping["volume"] = cols[i]
                used.add(i)
                warnings.append("Search volume was mapped to 'Impressions'. Impressions are not search volume; "
                                "use them only as a rough demand signal.")
                break
    if mapping["keyword"] is None:
        best, best_frac = None, 0.0
        for i, c in enumerate(cols):
            if i in used:
                continue
            vals = [r[i].strip() for r in sheet.rows[:200] if r[i].strip()]
            if not vals:
                continue
            frac = sum(parse_number(v)[0] is None for v in vals) / len(vals)
            if frac >= 0.8 and frac > best_frac:
                best, best_frac = c, frac
        if best:
            mapping["keyword"] = best
            warnings.append(f"Keyword column was guessed from its content ('{best}'). Please verify it.")
    if mapping["keyword"] is None:
        warnings.append("No keyword column detected. Select one manually.")
    if mapping["volume"] is None:
        warnings.append("No search volume column detected. Rows will be imported without volume "
                        "(volume stays unknown, never zero), so volume filters and demand totals are limited.")
    return Detection(mapping, tool, warnings)


# --------------------------------------------------------------------------- persistence
@dataclass
class SheetSelection:
    parsed_file: ParsedFile
    sheet: ParsedSheet
    mapping: dict[str, str | None]
    source_tool: str = "Custom spreadsheet"


@dataclass
class ImportResult:
    file_id: int
    filename: str
    sheet: str
    raw_rows: int
    valid: int
    invalid: int
    blank: int


def import_sheet(db: Database, project_id: int, sel: SheetSelection,
                 progress: Callable[[str], None] | None = None) -> ImportResult:
    pf, sheet, mapping = sel.parsed_file, sel.sheet, sel.mapping
    if not mapping.get("keyword"):
        raise ImportFileError("A keyword column must be mapped before importing.")
    idx = {f: sheet.columns.index(c) for f, c in mapping.items() if c and c in sheet.columns}
    if "keyword" not in idx:
        raise ImportFileError("The mapped keyword column does not exist in this sheet.")
    label = pf.filename + (f" [{sheet.name}]" if sheet.name else "")
    valid = invalid = 0
    with db.session() as con:
        file_id = con.execute(
            "INSERT INTO import_files(project_id,filename,path,sheet,source_tool,encoding,delimiter,columns_json,"
            "mapping_json,blank_rows,imported_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (project_id, pf.filename, pf.path, sheet.name, sel.source_tool, pf.encoding, pf.delimiter,
             json.dumps(sheet.columns), json.dumps(mapping), sheet.blank_rows,
             datetime.now().isoformat(timespec="seconds"))).lastrowid

        def store(row_num, raw: dict, values: dict, status: str, note: str | None):
            raw_id = con.execute("INSERT INTO raw_rows(file_id,row_num,data_json) VALUES(?,?,?)",
                                 (file_id, row_num, json.dumps(raw, ensure_ascii=False))).lastrowid
            con.execute(
                "INSERT INTO keywords(project_id,file_id,raw_row_id,original,volume,difficulty,cpc,intent,"
                "parent_topic,traffic_potential,country,serp_features,ranking_url,status,note)"
                " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (project_id, file_id, raw_id, values.get("keyword", ""), values.get("volume"),
                 values.get("difficulty"), values.get("cpc"), values.get("intent"), values.get("parent_topic"),
                 values.get("traffic_potential"), values.get("country"), values.get("serp_features"),
                 values.get("ranking_url"), status, note))

        for n, (row_num, cells) in enumerate(zip(sheet.row_nums, sheet.rows), 1):
            raw = dict(zip(sheet.columns, cells))
            values: dict = {}
            notes: list[str] = []
            for f, i in idx.items():
                text = cells[i].strip()
                if f in NUMERIC_FIELDS:
                    num, problem = parse_number(text)
                    values[f] = num
                    if problem and problem != "empty":
                        notes.append(f"{FIELD_LABELS[f]}: {problem}")
                else:
                    values[f] = text or None
            values["keyword"] = cells[idx["keyword"]]
            if not values["keyword"].strip():
                store(row_num, raw, values, "invalid", "Empty keyword")
                invalid += 1
            else:
                store(row_num, raw, values, "imported", "; ".join(notes) or None)
                valid += 1
            if progress and n % 5000 == 0:
                progress(f"{label}: {n:,} of {len(sheet.rows):,} rows")
        for row_num, cells, reason in sheet.malformed:
            raw = dict(zip(sheet.columns, cells))
            raw["__extra_fields__"] = cells[len(sheet.columns):]
            store(row_num, raw, {"keyword": cells[idx["keyword"]] if idx["keyword"] < len(cells) else ""},
                  "invalid", f"Malformed record: {reason}")
            invalid += 1
        total = valid + invalid
        con.execute("UPDATE import_files SET raw_rows=?, valid_rows=?, invalid_rows=? WHERE id=?",
                    (total, valid, invalid, file_id))
    return ImportResult(file_id, pf.filename, sheet.name, total, valid, invalid, sheet.blank_rows)


def import_selections(db: Database, project_id: int, selections: list[SheetSelection],
                      progress: Callable[[str], None] | None = None,
                      cancelled: Callable[[], bool] | None = None) -> list[ImportResult]:
    results = []
    for sel in selections:
        if cancelled and cancelled():
            break
        results.append(import_sheet(db, project_id, sel, progress))
    return results


def delete_import(db: Database, file_id: int) -> None:
    with db.session() as con:
        con.execute("DELETE FROM import_files WHERE id=?", (file_id,))


def already_imported(db: Database, project_id: int) -> set[tuple[str, str]]:
    with db.session() as con:
        return {(r["path"], r["sheet"]) for r in
                con.execute("SELECT path, sheet FROM import_files WHERE project_id=?", (project_id,))}
