@echo off
setlocal
cd /d "%~dp0"
call "%~dp0python_check.bat"
if errorlevel 1 goto fail
%PY_CMD% -m unittest discover -s tests -v
set "RESULT=%ERRORLEVEL%"
pause
exit /b %RESULT%
:fail
pause
exit /b 1
