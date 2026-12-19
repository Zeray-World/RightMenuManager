@echo off
setlocal
cd /d "%~dp0"
net session >nul 2>&1
if "%errorlevel%"=="0" (
    python start.py
) else (
    powershell -NoProfile -Command "Start-Process -FilePath 'python' -ArgumentList 'start.py' -Verb RunAs -WorkingDirectory '%CD%'"
)
endlocal
