@echo off
cd /d "%~dp0"
set "PYTHON=%LOCALAPPDATA%\SpeakLab\venv\Scripts\python.exe"
if not exist "%PYTHON%" (
  py -3.12 -m venv "%LOCALAPPDATA%\SpeakLab\venv" || goto failed
)
"%PYTHON%" -m pip install -r requirements.txt || goto failed
"%PYTHON%" setup_models.py || goto failed
echo Setup complete. Run Start-SpeakLab.cmd to begin.
pause
exit /b 0
:failed
echo Setup failed. Check Python 3.12, disk space and internet access.
pause
exit /b 1
