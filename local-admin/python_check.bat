@echo off
set "PY_CMD="
py -3 -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if not errorlevel 1 set "PY_CMD=py -3"
if defined PY_CMD exit /b 0
python -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if not errorlevel 1 set "PY_CMD=python"
if defined PY_CMD exit /b 0
echo Python 3.10 ou superior nao encontrado.
echo Instale pelo site oficial: https://www.python.org/downloads/windows/
echo Marque Add Python to PATH e tente novamente.
exit /b 1
