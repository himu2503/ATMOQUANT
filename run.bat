@echo off
title ATMOQUANT Local Server
echo ========================================================
echo               STARTING ATMOQUANT SERVER
echo ========================================================
echo.
set PYTHON_PATH="C:\Users\SUNRIT GHOSH\AppData\Local\Python\bin\python.exe"

if exist %PYTHON_PATH% (
    %PYTHON_PATH% "%~dp0server.py"
) else (
    python "%~dp0server.py"
)

pause
