@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
cd /d "%~dp0.."
set "PYTHONIOENCODING=utf-8"
if exist "%~dp0..\.venv\Scripts\python.exe" (
    set "PY=%~dp0..\.venv\Scripts\python.exe"
) else (
    set "PY=python"
)
echo ========================================================================
echo [1] CHUAN BI 3 BO DU LIEU ^& NAP CSDL SQLITE 8 BANG
echo ========================================================================
echo --^> Chay: %PY% experiments/prepare_data.py
"%PY%" experiments/prepare_data.py
echo.
echo --^> Chay: %PY% experiments/seed_data.py
"%PY%" experiments/seed_data.py
echo.
echo ========================================================================
echo    XONG.
echo ========================================================================
if /i not "%~1"=="nopause" pause
endlocal
