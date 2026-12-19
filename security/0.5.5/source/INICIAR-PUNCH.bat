@echo off
setlocal
cd /d "%~dp0"
if exist "runtime\pythonw.exe" (
  start "" "runtime\pythonw.exe" main.py
  exit /b 0
)
set "VENV=%LOCALAPPDATA%\PunchClient\runtime-python"
if not exist "%VENV%\Scripts\python.exe" (
  where py >nul 2>nul
  if errorlevel 1 (
    python -m venv "%VENV%"
  ) else (
    py -3 -m venv "%VENV%"
  )
  if errorlevel 1 goto fail
)
"%VENV%\Scripts\python.exe" -c "import minecraft_launcher_lib,requests,PIL" >nul 2>nul
if errorlevel 1 (
  "%VENV%\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
  if errorlevel 1 goto fail
)
"%VENV%\Scripts\python.exe" main.py
if errorlevel 1 goto fail
exit /b 0
:fail
echo.
echo No se pudo iniciar PUNCH CLIENT. Comprueba Python 3.10 o superior e Internet.
pause
exit /b 1
