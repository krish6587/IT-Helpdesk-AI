@echo off
setlocal
cd /d "%~dp0"
set LOCAL_DEMO=true
set MONITOR_ENABLED=true
set DEMO_CONTROLS_ENABLED=true
set MONITOR_INTERVAL_SECONDS=5
start "Nexora API" /min /D "%CD%\backend" venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8001
set VITE_API_TARGET=http://127.0.0.1:8001
cd frontend
call npm.cmd run dev -- --host 127.0.0.1 --port 3001 --strictPort
