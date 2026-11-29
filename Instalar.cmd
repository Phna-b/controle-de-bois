@echo off
cd /d "%~dp0"
py -3 --version >nul 2>&1
if errorlevel 1 (
 echo Instale Python 3 para Windows de python.org antes de continuar.
 pause
 exit /b 1
)
py -3 -c "import tkinter" >nul 2>&1
if errorlevel 1 (
 echo Instale Python com suporte Tcl/Tk.
 pause
 exit /b 1
)
py -3 -c "import socket,sys; s=socket.socket(); sys.exit(1 if s.connect_ex(('127.0.0.1',8765))==0 else 0)"
if errorlevel 1 (
 echo Encerre o servidor anterior antes de instalar.
 pause
 exit /b 1
)
set "DEST=%LOCALAPPDATA%\BoviMax\app"
if /i not "%~dp0"=="%DEST%\" (
 robocopy "%~dp0." "%DEST%" /E /XD __pycache__ /XF *.sqlite3 >nul
 if errorlevel 8 exit /b 1
)
powershell -NoProfile -Command "$w=New-Object -ComObject WScript.Shell; $s=$w.CreateShortcut([Environment]::GetFolderPath('Desktop')+'\Controle de bois.lnk'); $py=(& py -3 -c 'import sys; print(sys.executable)').Trim(); $s.TargetPath=Join-Path (Split-Path $py) 'pythonw.exe'; $s.Arguments=[char]34+(Join-Path $env:LOCALAPPDATA 'BoviMax\app\updater.py')+[char]34; $s.WorkingDirectory=Join-Path $env:LOCALAPPDATA 'BoviMax\app'; $s.Save()"
if errorlevel 1 exit /b 1
cd /d "%DEST%"
if not exist vendor\carbon.css py -3 prepare.py
 echo Instalacao concluida. Use o atalho Controle de bois. Se houve falha no download, execute Preparar_dependencias.cmd na pasta instalada.
pause
