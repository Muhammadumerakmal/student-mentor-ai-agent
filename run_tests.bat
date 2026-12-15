@echo off
REM Run the Student Mentor AI offline test suite on Windows.
cd /d "%~dp0"
.venv\Scripts\python.exe -m pytest -q
pause