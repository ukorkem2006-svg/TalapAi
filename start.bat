@echo off
setlocal
cd /d "%~dp0"
title Abiturient Chatbot
set "PYTHON_EXE="
set "PYTHON_ARGS="
if exist "%~dp0.venv\Scripts\python.exe" set "PYTHON_EXE=%~dp0.venv\Scripts\python.exe"
if not defined PYTHON_EXE where py >nul 2>nul && (set "PYTHON_EXE=py" & set "PYTHON_ARGS=-3")
if not defined PYTHON_EXE where python >nul 2>nul && set "PYTHON_EXE=python"
if not defined PYTHON_EXE (
  echo Python табылмады. Python 3.9 немесе жаңасын орнатыңыз.
  echo https://www.python.org/downloads/
  pause
  exit /b 1
)
"%PYTHON_EXE%" %PYTHON_ARGS% run_dev.py
if errorlevel 1 (
  echo.
  echo Қате шықты. Жоғарыдағы хабарламаны оқыңыз.
)
pause
