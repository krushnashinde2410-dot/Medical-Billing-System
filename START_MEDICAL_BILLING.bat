@echo off
title Aarogyam Medical Billing & POS System (React.js + Python)
cd /d "%~dp0"

echo =====================================================================
echo    🏥  AAROGYAM MEDICAL BILLING & POS SYSTEM
echo    🚀  Full-Stack: React.js Frontend + Python Backend
echo =====================================================================
echo    Starting application server and opening web browser, please wait...
echo.

:: 1. Try standard python in PATH
where python >nul 2>&1
if %ERRORLEVEL% equ 0 (
    python app.py
    goto FINISH
)

:: 2. Try 'py' launcher
where py >nul 2>&1
if %ERRORLEVEL% equ 0 (
    py app.py
    goto FINISH
)

:: 3. Try direct Python314 / Python311 in Local AppData
if exist "%LOCALAPPDATA%\Programs\Python\Python314\python.exe" (
    "%LOCALAPPDATA%\Programs\Python\Python314\python.exe" app.py
    goto FINISH
)

if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" (
    "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" app.py
    goto FINISH
)

if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
    "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" app.py
    goto FINISH
)

echo [ERROR] Python could not be found automatically.
echo Please ensure Python 3 is installed and added to your system PATH.
echo.
pause
exit /b 1

:FINISH
if %ERRORLEVEL% neq 0 (
    echo.
    echo [ERROR] Application exited with error code %ERRORLEVEL%.
    pause
)
