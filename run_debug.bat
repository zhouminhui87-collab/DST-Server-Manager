@echo off
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Creating Python 3.12 virtual environment...
    py -V:3.12 -m venv .venv
)

echo Installing requirements...
".venv\Scripts\python.exe" -m pip install -r requirements.txt

echo.
echo Starting DST Server Manager in debug mode...
echo If an error occurs, this window will stay open.
echo.

".venv\Scripts\python.exe" app.py

echo.
echo Program exited with code %errorlevel%.
pause
