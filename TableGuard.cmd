@echo off
setlocal
cd /d "%~dp0"
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
"%PY%" -c "import tkinter,viewer,queue_window"
if errorlevel 1 (
  echo Check Python and Tk, then run the setup steps in START.md.
  pause
  exit /b 1
)
if /i "%~1"=="--check" (
  "%PY%" queue_smoke.py
  exit /b
)
"%PY%" viewer.py
if errorlevel 1 pause
