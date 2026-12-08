@echo off
setlocal
cd /d "%~dp0"

if not exist "backend\.venv\Scripts\python.exe" (
    echo Create the local environment with: python -m venv backend/.venv
    echo Then install dependencies with: backend\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
    exit /b 1
)

"backend\.venv\Scripts\python.exe" -m backend.app
