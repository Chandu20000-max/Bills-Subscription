@echo off
cd /d "%~dp0"
echo Starting BillWise - Subscription and Bills Reminder...
if not exist ".venv\Scripts\python.exe" (
    echo Virtual environment not found! Creating .venv...
    python -m venv .venv
    if errorlevel 1 (
        echo Failed to create virtual environment. Please ensure Python 3.10+ is installed.
        pause
        exit /b 1
    )
    echo Installing required dependencies...
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)
".venv\Scripts\python.exe" -m streamlit run app.py
pause
