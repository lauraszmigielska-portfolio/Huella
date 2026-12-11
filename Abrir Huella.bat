@echo off
rem Doble clic para abrir la app. La primera vez instala lo necesario.
title Huella
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Preparando Huella por primera vez. Puede tardar unos minutos...
    python -m venv .venv || goto error
)
".venv\Scripts\python.exe" -c "import streamlit, altair, pandas, psutil, win32gui" 2>nul || (
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto error
)

".venv\Scripts\python.exe" -m huella
if errorlevel 1 goto error
exit /b 0

:error
echo.
echo No se ha podido abrir. Comprueba que tienes Python 3.11 o posterior instalado.
pause
exit /b 1
