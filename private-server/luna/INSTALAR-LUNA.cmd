@echo off
setlocal
cd /d "%~dp0"
python -c "import sys, tkinter; sys.exit(sys.version_info < (3,11))" >nul 2>&1
if errorlevel 1 (
    echo Instale Python 3.11 ou superior para Windows com Tcl/Tk e Python no PATH.
    pause
    exit /b 1
)
if "%~1"=="" (
    python install.py
) else (
    python install.py "%~1"
)
if errorlevel 1 (
    pause
    exit /b 1
)
pause
