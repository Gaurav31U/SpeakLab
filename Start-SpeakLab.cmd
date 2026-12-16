@echo off
cd /d "%~dp0"
"%LOCALAPPDATA%\SpeakLab\venv\Scripts\python.exe" server.py
if errorlevel 1 pause
