

@echo off
REM Complete Ollama Setup and Tool Agent Launcher

echo.
echo ======================================
echo Ollama Setup ^& Tool Agent Launcher
echo ======================================
echo.

REM Run complete automated setup
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install_and_run.ps1"

pause
