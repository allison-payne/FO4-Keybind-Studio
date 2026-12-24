@echo off
title Fallout 4 Keybind Studio (Dev)
cd /d "%~dp0"
set "PY_EXE=python"
if exist ".venv\Scripts\python.exe" set "PY_EXE=.venv\Scripts\python.exe"

echo [Dev] Rebuilding snapshot from source...
"%PY_EXE%" keybinds_studio.py --snapshot-only
if errorlevel 1 (
    echo [Dev] Snapshot rebuild failed.
    pause
    exit /b 1
)

echo [Dev] Launching Fallout 4 Keybind Studio from source...
"%PY_EXE%" keybinds_studio.py %*
if errorlevel 1 pause
