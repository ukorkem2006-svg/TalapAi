@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if not errorlevel 1 (
  py check_meta.py
) else (
  python check_meta.py
)
echo.
pause
