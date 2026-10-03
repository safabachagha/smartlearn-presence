@echo off
title SmartLearn Presence -- Lanceur Global
color 0B

echo =======================================================================
echo     SMARTLEARN PRESENCE -- LANCEMENT DE TOUS LES SERVICES
echo =======================================================================
echo.

cd /d "%~dp0"

:: 1. Trouver l'adresse IP WiFi reelle (192.168.1.x)
set "LOCAL_IP=192.168.1.19"
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"192.168.1."') do (
    set "LOCAL_IP=%%a"
    goto :ip_found
)
:ip_found
set "LOCAL_IP=%LOCAL_IP: =%"

echo [*] Adresse IP WiFi detectee : %LOCAL_IP%
echo.

:: 2. Demarrage du Backend FastAPI (Port 8000) en premier
echo [1/3] Demarrage du Backend FastAPI (Port 8000)...
echo       (Chargement des modeles, ChromaDB et base de donnees...)
start "SmartLearn [1] - Backend FastAPI" cmd /k "title Backend FastAPI (Port 8000) && color 0E && .\venv\Scripts\activate.bat && python -m uvicorn backend.app:app --host 0.0.0.0 --port 8000 --reload"

:: Pause de 6 secondes
timeout /t 6 /nobreak > nul

:: 3. Demarrage de l'AI Engine (Port 8001)
echo [2/3] Demarrage de l'AI Engine (Port 8001)...
start "SmartLearn [2] - AI Engine" cmd /k "title AI Engine ML (Port 8001) && color 0D && .\venv\Scripts\activate.bat && python -m uvicorn ai_engine.api:app --host 0.0.0.0 --port 8001 --reload"

:: Pause de 3 secondes
timeout /t 3 /nobreak > nul

:: 4. Demarrage du Frontend React (Port 5173)
echo [3/3] Demarrage du Frontend React (Port 5173)...
start "SmartLearn [3] - Frontend React" cmd /k "title Frontend React (Port 5173) && color 0A && cd frontend && npm run dev -- --host"

echo.
echo =======================================================================
echo   TOUS LES SERVICES SONT EN COURS D'EXECUTION !
echo =======================================================================
echo.
echo   [PC]        Ouvrez : http://localhost:5173
echo   [Telephone] Ouvrez : http://%LOCAL_IP%:5173
echo.
echo =======================================================================
echo.
pause
