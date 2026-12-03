@echo off
title Transponder AI - Backend (FastAPI)
cd /d "%~dp0backend"
echo === Backend API: http://localhost:8000/docs ===
python -m uvicorn app.main:app --port 8000
pause
