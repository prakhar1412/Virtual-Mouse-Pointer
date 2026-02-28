@echo off
echo ========================================
echo Virtual Mouse Pointer - Installation
echo ========================================
echo.

echo Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.7 or higher from https://python.org
    pause
    exit /b 1
)

echo Python found! Creating virtual environment...
python -m venv venv

echo Activating virtual environment...
call venv\Scripts\activate

echo Upgrading pip...
python -m pip install --upgrade pip

echo Installing dependencies...
pip install -r requirements.txt

echo.
echo ========================================
echo Installation completed successfully!
echo ========================================
echo.
echo To run the Virtual Mouse Pointer:
echo 1. Activate the virtual environment: venv\Scripts\activate
echo 2. Run the program: python virtual_mouse.py
echo.
echo Or simply double-click the run.bat file!
echo.
pause
