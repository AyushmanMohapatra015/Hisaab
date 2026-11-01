@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" scripts\prepare_deployment.py
set "hisaab_check_result=%errorlevel%"
pause
exit /b %hisaab_check_result%
