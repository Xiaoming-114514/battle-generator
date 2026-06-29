@echo off
chcp 65001 >nul 2>&1
title Battle Generator

:: Get script directory (works even when double-clicked from elsewhere)
cd /d "%~dp0"

:: Try to find Python
set PYTHON=
for %%p in (python python3 py) do (
    where %%p >nul 2>&1
    if not errorlevel 1 (
        set PYTHON=%%p
        goto :found
    )
)

:: Try common install paths
for %%d in (
    "%LOCALAPPDATA%\Programs\Python\Python313"
    "%LOCALAPPDATA%\Programs\Python\Python312"
    "%LOCALAPPDATA%\Programs\Python\Python311"
    "%LOCALAPPDATA%\Programs\Python\Python310"
    "C:\Python313" "C:\Python312" "C:\Python311" "C:\Python310"
) do (
    if exist %%d\python.exe (
        set PYTHON=%%d\python.exe
        goto :found
    )
)

echo [ERROR] Python not found. Please install Python 3.10+
echo Download: https://www.python.org/downloads/
pause
exit /b 1

:found
echo [OK] Python found: %PYTHON%
echo Starting Battle Generator...
echo.
"%PYTHON%" start.py %*
if errorlevel 1 (
    echo.
    echo [ERROR] Startup failed. See messages above.
    pause
)
