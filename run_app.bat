@echo off
REM Start Student Mentor AI on Windows. Creates the virtual environment and
REM installs dependencies the first time it is run.
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    python -m venv .venv
    echo Installing dependencies...
    .venv\Scripts\python.exe -m pip install -r requirements.txt
)

if not exist ".env" (
    echo.
    echo WARNING: .env not found. Copy .env.example to .env and add your key.
    echo.
)

.venv\Scripts\python.exe -m streamlit run app.py