@echo off
title Transponder AI - Frontend (Web)
cd /d "%~dp0frontend"
echo === Application web: http://localhost:5173 ===
start "" "http://localhost:5173"
npm run dev
pause
