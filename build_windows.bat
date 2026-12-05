@echo off
setlocal
cd /d "%~dp0"

set "PYTHON=python"
if exist ".venv\Scripts\python.exe" set "PYTHON=.venv\Scripts\python.exe"

%PYTHON% -c "import sys; assert sys.version_info >= (3, 10), 'Python 3.10 or newer is required'"
if errorlevel 1 exit /b 1

%PYTHON% -c "import os, tkinter; root=tkinter.Tk(); root.withdraw(); root.destroy(); print('Tcl/Tk runtime OK')"
if errorlevel 1 (
  echo.
  echo A complete Tcl/Tk runtime is required. Install Python from python.org
  echo with the "Tcl/Tk and IDLE" feature enabled, then run this script again.
  exit /b 1
)

%PYTHON% -m pip install -r requirements-dev.txt
if errorlevel 1 exit /b 1

%PYTHON% -m PyInstaller --noconfirm --clean --windowed --name TouchMousePy --icon "assets\touchmousepy.ico" --add-data "assets;assets" --paths . run_touchmousepy.pyw
if errorlevel 1 exit /b 1

echo.
echo Build complete: dist\TouchMousePy\TouchMousePy.exe
