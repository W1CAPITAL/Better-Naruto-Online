@echo off
setlocal
cd /d "%~dp0"
py -3.11 -m venv .venv || exit /b 1
set "BNOPY=.venv\Scripts\python.exe"
"%BNOPY%" -m pip install -r requirements.txt || exit /b 1
"%BNOPY%" scripts\generate_assets.py || exit /b 1
"%BNOPY%" scripts\build_index.py || exit /b 1
"%BNOPY%" scripts\build_video.py || exit /b 1
"%BNOPY%" -m PyInstaller --noconfirm --clean --onefile --windowed --name BetterNarutoOnline --icon assets\app.ico --add-data "assets;assets" --add-data "central_br/br.json;central_br" --collect-all psutil launcher.py || exit /b 1
copy /y dist\BetterNarutoOnline.exe dist\BetterNarutoOnline-0.6.7-Play.exe >nul || exit /b 1
if exist "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" (
  "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer\BetterNarutoOnline.iss || exit /b 1
)
endlocal
