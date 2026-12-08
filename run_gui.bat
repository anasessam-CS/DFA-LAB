@echo off
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
    python dfa_gui.py
) else (
    py -3 dfa_gui.py
)
if errorlevel 1 pause
