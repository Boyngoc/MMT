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
echo [8] KIEM THU CA BIEN (KHACH LA, HANG 0 LUOT MUA, BANG RONG) ^& API THAT
echo ========================================================================
powershell -NoProfile -Command "try { $r = Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8000/health' -TimeoutSec 1; exit 0 } catch { exit 1 }" >nul 2>&1
if !errorlevel!==0 (
    echo --^> Phat hien Server cong 8000 dang Online: chay du 6/6 test API that.
    set "MMT_API_URL=http://127.0.0.1:8000"
) else (
    echo --^> Server cong 8000 chua bat: chay 5 test ca bien + SQLite.
    set "MMT_API_URL="
)
echo Lenh: %PY% tests/test_integration_and_edges.py
echo ------------------------------------------------------------------------
"%PY%" tests/test_integration_and_edges.py
echo.
echo ========================================================================
echo    XONG.
echo ========================================================================
if /i not "%~1"=="nopause" pause
endlocal
