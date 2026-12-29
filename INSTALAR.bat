@echo off
cd /d "%~dp0"
set "PY=py -3"
%PY% -c "" >nul 2>nul || set "PY=python"
%PY% -c "" >nul 2>nul || goto falta
%PY% instalar.py %*
pause
exit /b
:falta
echo Falta Python 3.12 o mas nuevo. Instalalo desde https://www.python.org/downloads/ y repite.
echo Python 3.12 or newer is missing. Install it from https://www.python.org/downloads/ and try again.
pause
