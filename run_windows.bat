@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\pythonw.exe" (
  start "Touch Mouse Py" ".venv\Scripts\pythonw.exe" "run_touchmousepy.pyw" %*
) else (
  start "Touch Mouse Py" pythonw.exe "run_touchmousepy.pyw" %*
)
