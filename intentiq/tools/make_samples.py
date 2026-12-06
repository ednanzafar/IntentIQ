"""Generates tiny SYNTHETIC sample files for trying the importer. Volumes are made-up test numbers,
not real search data, and must never be treated as market research."""
from pathlib import Path
import pandas as pd

out = Path(__file__).resolve().parents[1] / "samples"
out.mkdir(exist_ok=True)
rows = [("capcut mod apk", 12100, 40, 0.35), ("capcut premium apk", 3600, 38, 0.30), ("capcut old version", 2400, 25, None),
        ("capcut for pc", 9900, 35, 0.20), ("capcut no watermark", 5400, 30, 0.15), ("CapCut without watermark", 1900, 30, 0.15)]
pd.DataFrame(rows, columns=["Keyword", "Volume", "KD", "CPC"]).to_csv(out / "sample_ahrefs_style.csv", index=False)
pd.DataFrame([(k, v, d, c, "Informational") for k, v, d, c in rows], columns=["Keyword", "Search Volume", "Keyword Difficulty", "CPC (USD)", "Intent"]) \
    .to_csv(out / "sample_semrush_style.tsv", index=False, sep="\t", encoding="utf-8-sig")
with pd.ExcelWriter(out / "sample_multi_sheet.xlsx") as xw:
    pd.DataFrame(rows[:3], columns=["Keyword", "Volume", "KD", "CPC"]).to_excel(xw, sheet_name="Apk keywords", index=False)
    pd.DataFrame(rows[3:], columns=["Search term", "Avg. monthly searches", "Difficulty", "CPC"]).to_excel(xw, sheet_name="Other", index=False)
print("samples written to", out)
