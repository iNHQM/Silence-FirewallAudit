@echo off
cd /d "%~dp0"
py -3 -m pip install -r requirements.txt pyinstaller || exit /b 1
py -3 -m unittest discover -s tests -v || exit /b 1
py -3 -m PyInstaller --clean --onefile --name Silence-FirewallAudit main.py
