@echo off
cd /d "%~dp0"
echo S1 Luna - login individual, personagem e progresso online.
echo Nome, classe, nivel e posicao ficam visiveis na mesma cena.
python -u offline-bootstrap\run.py --monitor --luna-url https://luna-s1.corporacaow1capital.workers.dev
if errorlevel 1 pause
