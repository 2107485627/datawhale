@echo off
setlocal
cd /d "%~dp0"
docker info >nul 2>&1
if errorlevel 1 docker desktop start --timeout 120
docker compose up -d --build --wait
if errorlevel 1 (
    echo Check Docker Desktop and the error above. Run docker compose logs for details.
    pause
    exit /b 1
)
if not defined WEB_PORT set WEB_PORT=8080
echo Open http://127.0.0.1:%WEB_PORT%/login
pause
