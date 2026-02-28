@echo off
echo ========================================
echo Simple Virtual Mouse Pointer - Launcher
echo ========================================
echo.

REM Try virtual environment first, fall back to system Python
if exist venv\Scripts\python.exe (
    echo Activating virtual environment...
    call venv\Scripts\activate
    python virtual_mouse_simple.py
) else (
    echo Virtual environment not found - using system Python...
    python virtual_mouse_simple.py
)

echo.
echo Note: This version uses OpenCV-based hand detection (no MediaPipe required).
echo.
echo Application closed.
pause
