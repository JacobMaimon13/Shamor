@echo off
cd /d "%~dp0"
py -3.12 --version >nul 2>&1
if errorlevel 1 (
  echo Install Python 3.12 64-bit from https://www.python.org/downloads/ first.
  echo Include the Python launcher during installation.
  pause
  exit /b 1
)
py -3.12 -m venv .venv
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo Setup complete. Open Start-Windows.bat and install a model in the app.
echo Optional terminal fallback: .venv\Scripts\python.exe setup_model.py
pause
exit /b 0
:failed
echo Setup failed. Check the error above. No private content was used.
pause
exit /b 1
