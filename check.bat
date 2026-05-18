@echo off
REM Run the module diagnostics using the project's venv (where YOLO + dlib live).
setlocal

cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] .venv not found. Run run.bat once to create it.
    exit /b 1
)

".venv\Scripts\python.exe" check_modules.py
endlocal
