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
echo [5] KHACH HANG #1 -^> CHI LOC TOP-10 HANG MOI (--new-only)
echo ========================================================================
echo Lenh: %PY% -m src.rec_newitem --mode recommend_items --user-id 1 --top-k 10 --new-only
echo ------------------------------------------------------------------------
"%PY%" -m src.rec_newitem --mode recommend_items --user-id 1 --top-k 10 --new-only
echo.
echo ========================================================================
echo    XONG.
echo ========================================================================
if /i not "%~1"=="nopause" pause
endlocal
