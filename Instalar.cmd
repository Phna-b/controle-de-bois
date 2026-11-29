@echo off
cd /d "%~dp0"
py -3 --version >nul 2>&1
if errorlevel 1 (
 echo Instale Python 3 para Windows de python.org antes de continuar.
 pause
 exit /b 1
)
set "DEST=%LOCALAPPDATA%\BoviMax\app"
if /i not "%~dp0"=="%DEST%\" (
 robocopy "%~dp0." "%DEST%" /E /XD __pycache__ /XF *.sqlite3 >nul
 if errorlevel 8 exit /b 1
)
powershell -NoProfile -Command "$w=New-Object -ComObject WScript.Shell; $s=$w.CreateShortcut([Environment]::GetFolderPath('Desktop')+'\Controle de bois.lnk'); $s.TargetPath=Join-Path $env:LOCALAPPDATA 'BoviMax\app\Iniciar.cmd'; $s.WorkingDirectory=Join-Path $env:LOCALAPPDATA 'BoviMax\app'; $s.Save()"
cd /d "%DEST%"
if not exist vendor\carbon.css py -3 prepare.py
 echo Instalacao concluida. Use o atalho Controle de bois. Se houve falha no download, execute Preparar_dependencias.cmd na pasta instalada.
pause
