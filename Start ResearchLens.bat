@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
    if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m streamlit run app.py --server.address localhost --server.port 8501
if not errorlevel 1 exit /b 0
:fail
echo Check that Python 3.11 or 3.12 is installed and port 8501 is free.
pause
exit /b 1
