@echo off
cd /d "%~dp0"
python -u offline-bootstrap\run.py --monitor
if errorlevel 1 pause
