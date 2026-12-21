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
echo [7] KIEM THU TU DONG 7 DO DO DANH GIA ^& SQLITE SCHEMA (4 TEST)
echo ========================================================================
echo Lenh: %PY% tests/test_hung_modules.py
echo ------------------------------------------------------------------------
"%PY%" tests/test_hung_modules.py
echo.
echo ========================================================================
echo    XONG.
echo ========================================================================
if /i not "%~1"=="nopause" pause
endlocal
