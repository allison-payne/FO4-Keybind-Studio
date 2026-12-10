@echo off
title Fallout 4 Keybind Live Studio
cd /d "%~dp0"
if exist "dist\FO4-Keybind-Studio.exe" (
    start "" "dist\FO4-Keybind-Studio.exe" %*
    exit /b 0
)
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" keybinds_studio.py %*
) else (
    python keybinds_studio.py %*
)
if errorlevel 1 pause
