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
echo [3] HANG MOI #461 (0 LUOT MUA) -^> TIM TOP-10 KHACH HANG TIEM NANG
echo ========================================================================
echo Lenh: %PY% -m src.rec_newitem --mode recommend_users --item-id 461 --top-k 10
echo ------------------------------------------------------------------------
"%PY%" -m src.rec_newitem --mode recommend_users --item-id 461 --top-k 10
echo.
echo ========================================================================
echo    XONG.
echo ========================================================================
if /i not "%~1"=="nopause" pause
endlocal
