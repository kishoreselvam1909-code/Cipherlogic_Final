@echo off
title CipherLogic Server
echo Starting CipherLogic Web Application...
echo.

:: Ensure we are starting from the directory the bat file is in
cd /d "%~dp0"

:: Check if virtual environment exists
if not exist ".\.venv\Scripts\activate.bat" (
    echo Error: Virtual environment .venv not found!
    pause
    exit /b
)

:: Activate venv and run app
call ".\.venv\Scripts\activate.bat"
python app.py

:: Pause if it ever crashes/exits so you can read the error
pause
