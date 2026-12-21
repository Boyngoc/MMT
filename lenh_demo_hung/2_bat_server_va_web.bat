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
echo [2] BAT SERVER FASTAPI (CONG 8000) + WEB CLIENT (CONG 5500)
echo ========================================================================
echo Dang mo cua so 1: FastAPI Server (http://localhost:8000)...
start "MMT FastAPI Server (Port 8000)" cmd /k "cd /d "%~dp0.." && chcp 65001 >nul && "%PY%" -m uvicorn api.main:app --port 8000"

echo Dang mo cua so 2: Web Client (http://localhost:5500)...
start "MMT Web Client (Port 5500)" cmd /k "cd /d "%~dp0.." && chcp 65001 >nul && "%PY%" -m http.server 5500 --directory client"

echo Cho 3 giay de may chu nap xong du lieu roi mo trinh duyet...
timeout /t 3 /nobreak >nul
start "" "http://localhost:5500/index.html"
echo.
echo Da mo trang web. Giu nguyen 2 cua so moi bat trong suot luc Demo.
echo.
echo ========================================================================
echo    XONG.
echo ========================================================================
if /i not "%~1"=="nopause" pause
endlocal
