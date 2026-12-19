@echo off
title Incident Response Agent
cd /d "%~dp0"

echo ======================================
echo       INCIDENT RESPONSE AGENT
echo ======================================

if not exist ".env" (
    echo ERROR: .env file not found.
    echo Copy .env.example to .env and add your NEW Groq API key.
    pause
    exit /b 1
)

echo.
echo Starting Hindsight service...
docker compose up -d
if errorlevel 1 (
    echo ERROR: Docker could not start. Open Docker Desktop and try again.
    pause
    exit /b 1
)

if not exist "venv\Scripts\activate.bat" (
    echo Creating Python virtual environment...
    py -m venv venv
)
call venv\Scripts\activate.bat

echo Installing or updating Python dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt

echo.
echo Starting Streamlit...
streamlit run app.py
pause
