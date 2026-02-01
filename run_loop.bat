@echo off
REM giffgaff Batch Automation Script - Windows Launcher
REM 
REM Usage:
REM   run_loop.bat              - Default (5 loops, 3 concurrent)
REM   run_loop.bat -n 10        - 10 loops
REM   run_loop.bat -n 0         - Infinite loop
REM   run_loop.bat -c 5         - 5 concurrent
REM   run_loop.bat --help       - Show help

echo.
echo ========================================
echo   giffgaff Batch Automation Script
echo ========================================
echo.

REM Set UTF-8 encoding for emoji support
set PYTHONIOENCODING=utf-8
chcp 65001 >nul 2>&1

REM Check if .venv exists
if exist ".venv\Scripts\python.exe" (
    echo Using virtual environment...
    .venv\Scripts\python.exe run_loop.py %*
) else (
    echo [!] Virtual environment not found, using system Python...
    python run_loop.py %*
)

REM Pause to see results
echo.
pause
