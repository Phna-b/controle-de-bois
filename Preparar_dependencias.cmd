@echo off
cd /d "%~dp0"
py -3 prepare.py
if errorlevel 1 echo Falha na preparacao. Verifique a conexao e tente novamente.
pause
