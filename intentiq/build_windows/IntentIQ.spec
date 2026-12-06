# PyInstaller spec: one-directory, windowed build (recommended over one-file: faster start, no temp extraction).
from pathlib import Path
ROOT = Path(SPECPATH).parent

a = Analysis(
    [str(ROOT / "run_intentiq.py")],
    pathex=[str(ROOT)],
    datas=[(str(ROOT / "samples"), "samples")],
    hiddenimports=["PySide6.QtSvg", "openpyxl", "xlrd"],
    excludes=["tkinter", "matplotlib", "IPython", "pytest"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="IntentIQ", console=False,
          icon=str(ROOT / "build_windows" / "intentiq.ico"))
coll = COLLECT(exe, a.binaries, a.datas, name="IntentIQ")
