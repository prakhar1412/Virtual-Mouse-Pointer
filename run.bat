@echo off
echo ========================================
echo Virtual Mouse Pointer - Launcher
echo ========================================
echo.

REM Try virtual environment first, fall back to system Python
if exist venv\Scripts\python.exe (
    echo Activating virtual environment...
    call venv\Scripts\activate
    python virtual_mouse.py
) else (
    echo Virtual environment not found - using system Python...
    python virtual_mouse.py
)

echo.
echo Application closed.
pause
