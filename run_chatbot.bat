@echo off
chcp 65001 >nul 2>&1
setlocal
cd /d "%~dp0"

echo ==========================================
echo   SupportSense AI - Backend Chat Runner
echo ==========================================
echo.

if not exist ".env" (
  echo [ERROR] .env file not found.
  echo Create .env from .env.example and add API keys:
  echo GROQ_API_KEY, HF_API_KEY, PINECONE_API_KEY
  echo.
  pause
  exit /b 1
)

echo [1/3] Starting backend server...
start "SupportSense Backend" /D "%~dp0" python app.py

echo [2/3] Waiting for server to become ready (up to 60s)...
set /a TRIES=0

:waitloop
python -c "import requests; requests.get('http://127.0.0.1:8000/', timeout=2)" >nul 2>&1
if not errorlevel 1 goto :server_ready
set /a TRIES+=1
if %TRIES% GEQ 30 goto :server_fail
timeout /t 2 >nul
goto :waitloop

:server_fail
echo [ERROR] Backend did not start on http://127.0.0.1:8000
echo Check the backend window for errors and API keys.
pause
exit /b 1

:server_ready
echo [3/3] Backend is running.
echo.
python chat_client.py

echo.
echo Exiting chat client. Backend is still running in the other window.
echo Close the "SupportSense Backend" window when done.
pause
exit /b 0
