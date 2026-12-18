@echo off
cd /d "%~dp0"
python offline-bootstrap\prepare.py
if errorlevel 1 (
    pause
    exit /b 1
)
call ABRIR-CLIENTE-LOCAL.cmd
