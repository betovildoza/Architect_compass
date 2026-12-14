@echo off
setlocal
set "COMPASS_ROOT=%~dp0"
if "%COMPASS_ROOT:~-1%"=="\" set "COMPASS_ROOT=%COMPASS_ROOT:~0,-1%"
set "COMPASS_PY="
if exist "%COMPASS_ROOT%\.venv\Scripts\python.exe" set "COMPASS_PY=%COMPASS_ROOT%\.venv\Scripts\python.exe"
if not defined COMPASS_PY if exist "%COMPASS_ROOT%\venv\Scripts\python.exe" set "COMPASS_PY=%COMPASS_ROOT%\venv\Scripts\python.exe"
if not defined COMPASS_PY for /f "delims=" %%P in ('where python 2^>nul ^| findstr /v /i /l "WindowsApps"') do if not defined COMPASS_PY set "COMPASS_PY=%%P"
if not defined COMPASS_PY (
    echo compass: no hay Python para correr Compass: ni .venv en la carpeta de Compass ni python en el PATH 1>&2
    exit /b 9009
)
"%COMPASS_PY%" "%COMPASS_ROOT%\compass.py" %*
