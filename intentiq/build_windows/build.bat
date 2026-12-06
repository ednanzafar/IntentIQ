@echo off
REM Run from the project root on Windows 10/11 (64-bit) with Python 3.11 installed and on PATH.
setlocal
cd /d "%~dp0\.."
python -m venv .venv-build || goto :fail
call .venv-build\Scripts\activate.bat
python -m pip install --upgrade pip || goto :fail
pip install -r requirements.txt pillow pyinstaller || goto :fail
set QT_QPA_PLATFORM=offscreen
python -m pytest tests -q || goto :fail
set QT_QPA_PLATFORM=
python tools\make_icon.py || goto :fail
pyinstaller --noconfirm --clean --distpath dist --workpath build_tmp build_windows\IntentIQ.spec || goto :fail
echo.
echo Built: dist\IntentIQ\IntentIQ.exe   (distribute the whole dist\IntentIQ folder, or zip it)
echo Optional installer: install Inno Setup 6, then run: iscc build_windows\installer.iss
exit /b 0
:fail
echo BUILD FAILED
exit /b 1
