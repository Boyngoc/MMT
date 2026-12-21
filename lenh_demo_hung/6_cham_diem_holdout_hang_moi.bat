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
echo [6] CHAM DIEM HOLDOUT (GIAU LICH SU 30 MON CU GIA LAM HANG MOI)
echo ========================================================================
echo Lenh: %PY% -m src.rec_newitem --mode evaluate --top-k 10
echo ------------------------------------------------------------------------
"%PY%" -m src.rec_newitem --mode evaluate --top-k 10
echo.
echo ========================================================================
echo    XONG.
echo ========================================================================
if /i not "%~1"=="nopause" pause
endlocal
