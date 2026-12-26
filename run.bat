@echo off
rem JhansaCheck launcher. Author: Aviyansh Manchanda
cd /d "%~dp0"
set PY=py -3
%PY% --version >nul 2>&1 || set PY=python
%PY% --version >nul 2>&1 || (echo Python 3.12 or newer is not installed. Get it from python.org & pause & exit /b 1)
if not exist .venv (echo Setting up, first run only... & %PY% -m venv .venv || (pause & exit /b 1))
.venv\Scripts\python -m pip install -q --disable-pip-version-check -r requirements.txt || (echo Install failed. Check your internet connection. & pause & exit /b 1)
.venv\Scripts\python run.py
pause
