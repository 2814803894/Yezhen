@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
    if errorlevel 1 goto failed
)
set "PY=.venv\Scripts\python.exe"
"%PY%" -m pip install -r requirements-web.txt
if errorlevel 1 goto failed
"%PY%" scripts\prepare_demo.py
if errorlevel 1 goto failed
echo Open http://127.0.0.1:8765/ when the server is ready.
"%PY%" -m uvicorn webapp.app:app --host 127.0.0.1 --port 8765
if errorlevel 1 goto failed
exit /b 0
:failed
echo Startup failed. Check Python, dependencies and assets in README.md.
pause
exit /b 1
