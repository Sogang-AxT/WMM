@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title WMM - Local app server
set "PY="
py -3 -c "import sys; assert sys.version_info >= (3,10)" >nul 2>&1
if not errorlevel 1 set "PY=py -3"
if not defined PY (
  python -c "import sys; assert sys.version_info >= (3,10)" >nul 2>&1
  if not errorlevel 1 set "PY=python"
)
if not defined PY goto nopython
if not exist browser_app.py goto missing
%PY% -c "import serial" >nul 2>&1
if errorlevel 1 (
  echo Installing pyserial for USB hardware. Internet required for first install.
  %PY% -m pip install --user --disable-pip-version-check pyserial
  if errorlevel 1 echo USB package install failed. Screen mode is still available.
)
%PY% -u browser_app.py
if errorlevel 1 goto failed
exit /b 0
:missing
echo Extract the entire ZIP first.
goto failed
:nopython
echo Python 3.10 or newer required.
:failed
echo Startup failed. Capture this window.
pause
exit /b 1
