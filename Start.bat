@echo off
cd /d "%~dp0"
where py >nul 2>nul && (py shop_advisor.py %*) || (python shop_advisor.py %*)
pause
