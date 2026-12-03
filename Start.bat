@echo off
cd /d "%~dp0"
title LoL Shop Advisor

rem --- 1) Python is already installed: start the advisor ---
py -3 -c "import tkinter" >nul 2>nul && (py -3 shop_advisor.py %* & goto end)
python -c "import tkinter" >nul 2>nul && (python shop_advisor.py %* & goto end)
if exist "%LOCALAPPDATA%\Programs\Python\Launcher\py.exe" ("%LOCALAPPDATA%\Programs\Python\Launcher\py.exe" -3 shop_advisor.py %* & goto end)

rem --- 2) Python is missing: offer to install it (free, official version) ---
echo.
echo   Python est necessaire pour lancer le conseiller (gratuit).
echo   Python is needed to run the advisor (free).
echo.
choice /c ON /n /m "   Installer Python maintenant ? / Install Python now? [O = oui/yes, N = non/no] "
if errorlevel 2 goto manual
winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
if errorlevel 1 goto manual
if exist "%LOCALAPPDATA%\Programs\Python\Launcher\py.exe" ("%LOCALAPPDATA%\Programs\Python\Launcher\py.exe" -3 shop_advisor.py %* & goto end)
if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" ("%LOCALAPPDATA%\Programs\Python\Python312\python.exe" shop_advisor.py %* & goto end)
echo   Python est installe : relance Start.bat.  /  Python is installed: run Start.bat again.
goto end

:manual
echo.
echo   Installe Python depuis la page qui s'ouvre (coche "Add python.exe to PATH"), puis relance Start.bat.
echo   Install Python from the page that opens (tick "Add python.exe to PATH"), then run Start.bat again.
start "" https://www.python.org/downloads/

:end
pause
