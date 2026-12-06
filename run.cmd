@echo off
cd /d "%~dp0"
py -3 main.py %*
set "RC=%ERRORLEVEL%"
if "%~1"=="" pause
exit /b %RC%
