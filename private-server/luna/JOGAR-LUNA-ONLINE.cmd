@echo off
cd /d "%~dp0"
echo S1 Luna - presenca publica. O servidor recebe nome, classe, nivel, mapa e posicao.
echo O progresso fica no computador. Para jogar offline use ABRIR-CLIENTE-LOCAL.cmd.
if not exist "offline-bootstrap\data\account.sqlite3" (
    python offline-bootstrap\prepare.py
    if errorlevel 1 (
        pause
        exit /b 1
    )
)
python -u offline-bootstrap\run.py --monitor --luna-url https://luna-s1.corporacaow1capital.workers.dev
if errorlevel 1 pause
