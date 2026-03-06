@echo off
chcp 65001 >nul 2>&1
setlocal
cd /d "%~dp0"

set "BACKEND_PORT=8000"
set "FRONTEND_PORT=5173"
set "BACKEND_URL=http://127.0.0.1:%BACKEND_PORT%"
set "FRONTEND_URL=http://127.0.0.1:%FRONTEND_PORT%"

echo =============================================
echo   SupportSense AI - Full Stack Starter
echo =============================================
echo Backend : %BACKEND_URL%
echo Frontend: %FRONTEND_URL%
echo.

echo [0/4] Clearing ports %BACKEND_PORT% and %FRONTEND_PORT%...
for /f "tokens=5" %%P in ('netstat -ano 2^>nul ^| findstr /R ":%BACKEND_PORT% .*LISTENING"') do (
  taskkill /PID %%P /F >nul 2>&1
)
for /f "tokens=5" %%P in ('netstat -ano 2^>nul ^| findstr /R ":%FRONTEND_PORT% .*LISTENING"') do (
  taskkill /PID %%P /F >nul 2>&1
)
echo [0/4] Ports cleared.
echo.

if not exist ".env" (
  echo [ERROR] .env file not found in project root.
  echo Create .env from .env.example and add keys.
  pause
  exit /b 1
)

if not exist "frontend\package.json" (
  echo [ERROR] frontend\package.json not found.
  pause
  exit /b 1
)

if not exist "frontend\node_modules" (
  echo [INFO] Installing frontend dependencies...
  pushd frontend
  call npm install
  if errorlevel 1 (
    popd
    echo [ERROR] npm install failed.
    pause
    exit /b 1
  )
  popd
)

echo [1/4] Starting backend on port %BACKEND_PORT%...
start "SupportSense Backend" /D "%~dp0" cmd /k "python app.py"

echo [2/4] Waiting for backend readiness...
set /a BTRIES=0
:wait_backend
python -c "import requests; requests.get('%BACKEND_URL%/api/health', timeout=2)" >nul 2>&1
if not errorlevel 1 goto backend_ready
set /a BTRIES+=1
if %BTRIES% GEQ 45 goto backend_fail
timeout /t 2 >nul
goto wait_backend

:backend_fail
echo [ERROR] Backend did not start on %BACKEND_URL%
echo Check the "SupportSense Backend" window for errors.
pause
exit /b 1

:backend_ready
echo [3/4] Backend is ready.
echo [4/4] Starting frontend on port %FRONTEND_PORT%...
start "SupportSense Frontend" /D "%~dp0frontend" cmd /k "npm run dev -- --host 127.0.0.1 --port %FRONTEND_PORT%"

echo Waiting for frontend readiness...
set /a FTRIES=0
:wait_frontend
powershell -NoProfile -Command "try { Invoke-WebRequest -UseBasicParsing '%FRONTEND_URL%' -TimeoutSec 2 ^| Out-Null; exit 0 } catch { exit 1 }" >nul 2>&1
if not errorlevel 1 goto frontend_ready
set /a FTRIES+=1
if %FTRIES% GEQ 45 goto frontend_fail
timeout /t 2 >nul
goto wait_frontend

:frontend_fail
echo [ERROR] Frontend did not start on %FRONTEND_URL%
echo Check the "SupportSense Frontend" window for errors.
pause
exit /b 1

:frontend_ready
echo.
echo [SUCCESS] Full stack is running.
echo Backend : %BACKEND_URL%
echo Frontend: %FRONTEND_URL%
echo.
start "" %FRONTEND_URL%
echo Close the Backend and Frontend terminal windows to stop services.
exit /b 0
