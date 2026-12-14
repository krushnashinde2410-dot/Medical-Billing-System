@echo off
title Aarogyam Medical Billing - JSON Data Importer
cd /d "%~dp0"

echo =====================================================================
echo   Aarogyam Medical Billing System - JSON Data Import Tool
echo =====================================================================
echo.
echo Importing Medicines, Batches, Customers, Bills, and Doctors from:
echo sample_medical_data.json
echo.

where python >nul 2>&1
if %ERRORLEVEL% equ 0 (
    python import_json_data.py "%~1"
) else (
    where py >nul 2>&1
    if %ERRORLEVEL% equ 0 (
        py import_json_data.py "%~1"
    ) else (
        echo [ERROR] Python not found in system PATH.
    )
)

echo.
pause
