# IntentIQ — SEO Intelligence Studio

Windows desktop app (Python 3.11+/PySide6) for keyword clustering, intent analysis and content planning.
**Status: Phase 1 of 7 complete** (architecture, database, Platinum White UI shell, file import).

## Run (development)
```
pip install -r requirements.txt
python -m intentiq            # launches the app
python -m pytest tests -q     # 38 tests
python tools/make_samples.py  # regenerates the synthetic files in samples/
```
Data lives in `%APPDATA%\IntentIQ` (Linux: `~/.local/share/IntentIQ`; override with `INTENTIQ_HOME`).

## Layout
```
intentiq/config.py            constants, data paths
intentiq/core/database.py     SQLite schema, sessions, online backups
intentiq/core/projects.py     project CRUD + duplicate (copies raw + keyword layers)
intentiq/core/importer.py     parsing, encodings, delimiters, column detection, mapping, persistence
intentiq/core/stats.py        dashboard figures (computed from stored data only)
intentiq/ui/tokens.py         Platinum White design tokens  |  theme.py  central QSS (tokens only)
intentiq/ui/main_window.py    header, top bar, collapsible sidebar, page stack
intentiq/ui/pages/            overview, import (Files/Preview/Cleaning/Explorer), settings, phase pages
tests/                        importer, projects, theme tokens/contrast, UI smoke tests
```

## What works in Phase 1
- Projects: create, open, duplicate, rename, delete (confirmed); everything autosaves; reopens last project.
- Import: multiple files at once (drag-and-drop or dialog); CSV/TSV/XLSX/XLS; UTF-8, UTF-8 BOM, UTF-16, cp1252,
  `sep=` lines; comma/semicolon/tab/pipe delimiters; blank and malformed rows; numbers like `1,200`, `1.234,56`, `2.5K`.
- Auto-detection of keyword, volume, KD, CPC, intent, parent topic, traffic potential, country, SERP features, URL;
  tool detection (Ahrefs, SEMrush, GKP, Ubersuggest, KeywordTool.io, GSC); manual mapping; per-sheet selection; preview before import.
- Raw-data layer + keyword layer. Every non-blank source row becomes exactly one keyword record (valid or invalid + reason).
- Explorer tab (virtualized, searchable), Preview tab (original rows), Overview figures computed from real data.

## Decisions and limitations (read these)
- **Missing/unparseable volume is stored as unknown (NULL), never 0.** Ranges (`1K–10K`) and bounds (`<10`) are not
  converted into invented numbers. A file without a volume column imports with a warning rather than being blocked.
- GSC "Impressions" can be mapped to volume only with an explicit warning; impressions are not search volume.
- Overview counts each keyword once (case-insensitive) with its **highest** volume across files, never a sum.
  Real normalization/dedup/alias history is Phase 2.
- Header pill shows **"Model not installed"**: no embedding model is bundled yet, so it will not claim "Offline ready".
- Not built yet (their sidebar pages say so and have no fake controls): clustering, buyer intelligence, market research,
  content planner, architecture, linking, cannibalization, export, Serper.dev, settings tabs other than Storage/Privacy.
  "Analyze keywords" is disabled until Phase 3.
- Focus rings: QSS cannot draw an offset ring, so focus is a 2 px Charcoal border (white inner ring on primary buttons).
- Amber text token darkened from the mockup's approximate `#9A6A1F` to `#8F6119` to reach WCAG AA (4.8:1) on its tint.
- Only run on Linux/offscreen so far. **No Windows EXE has been built or tested**; packaging is Phase 7.
- `samples/` holds small synthetic files with made-up volumes for trying the importer; they are not real data.
