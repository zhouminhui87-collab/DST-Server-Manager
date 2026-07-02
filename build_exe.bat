@echo off
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Creating Python 3.12 virtual environment...
    py -V:3.12 -m venv .venv
)

echo Installing requirements...
".venv\Scripts\python.exe" -m pip install -r requirements.txt

echo Building Windows application...
".venv\Scripts\pyinstaller.exe" ^
    --noconfirm ^
    --clean ^
    --windowed ^
    --name DSTServerManager ^
    app.py

echo.
echo Build finished.
echo Application:
echo dist\DSTServerManager\DSTServerManager.exe
pause
