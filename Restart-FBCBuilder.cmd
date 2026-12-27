@echo off
rem Restart only this workspace's verified local FBC Builder portal.
setlocal
if exist "%~dp0.venv\Scripts\python.exe" (
    "%~dp0.venv\Scripts\python.exe" "%~dp0scripts\start_portal.py" --restart
) else (
    python "%~dp0scripts\start_portal.py" --restart
)
set "result=%errorlevel%"
if not "%result%"=="0" (
    echo.
    echo FBC Builder could not restart safely. Review the error above.
    pause
)
exit /b %result%
