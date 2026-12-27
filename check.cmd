@echo off
setlocal
cd /d "%SystemRoot%"
where.exe python.exe >nul 2>nul
if errorlevel 1 goto try_py
python.exe -I -B -X utf8 -c "import tomllib" >nul 2>nul
if errorlevel 1 goto try_py
python.exe -I -B -X utf8 "%~dp0tools\check.py"
goto done

:try_py
where.exe py.exe >nul 2>nul
if errorlevel 1 goto missing
py.exe -3 -I -B -X utf8 -c "import tomllib" >nul 2>nul
if errorlevel 1 goto missing
py.exe -3 -I -B -X utf8 "%~dp0tools\check.py"
goto done

:missing
echo Python 3.11+ is required for the optional checker. See README.md for manual steps.
pause
exit /b 1
:done
if errorlevel 1 (
    pause
    exit /b 1
)
exit /b 0
