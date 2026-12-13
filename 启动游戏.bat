@echo off
chcp 65001 >nul
cd /d "%~dp0"
py -3 bbq_art.py
if errorlevel 1 python bbq_art.py
pause
