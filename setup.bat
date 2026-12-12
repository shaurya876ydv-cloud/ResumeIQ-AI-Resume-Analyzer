@echo off
cd /d "%~dp0"
title ResumeIQ - Setup
set "PY="
where py >nul 2>nul && set "PY=py"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY goto no_python

echo ========================================
echo        ResumeIQ - First-time setup
echo ========================================
echo.
%PY% -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)"
if errorlevel 1 goto old_python

echo Creating a virtual environment...
%PY% -m venv .venv
if errorlevel 1 goto failed
echo Installing required libraries...
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo.
echo Setup completed. Double-click run.bat to open ResumeIQ.
pause
exit /b 0

:no_python
echo Python 3.10 or newer was not found.
echo Install it from https://www.python.org/downloads/ and tick "Add Python to PATH".
pause
exit /b 1

:old_python
echo Python 3.10 or newer is required. Install a newer version and run setup.bat again.
pause
exit /b 1

:failed
echo.
echo Setup could not finish. Check your internet connection and Python installation, then run setup.bat again.
pause
exit /b 1
