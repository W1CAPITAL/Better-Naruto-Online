@echo off
setlocal
cd /d "%~dp0"
call "%~dp0python_check.bat"
if errorlevel 1 goto fail
%PY_CMD% "%~dp0player.py"
pause
exit /b
:fail
pause
exit /b 1
