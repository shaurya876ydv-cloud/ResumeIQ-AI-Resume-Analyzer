@echo off
cd /d "%~dp0"
title ResumeIQ - AI Resume Analyzer
if not exist .venv\Scripts\python.exe (
  echo First run setup.bat to install the app requirements.
  pause
  exit /b 1
)
.venv\Scripts\python.exe app.py
if errorlevel 1 (
  echo.
  echo The app closed with an error. Copy the message above if you need help.
  pause
)
