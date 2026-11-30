@echo off
title Push ATMOQUANT to GitHub
echo ========================================================
echo        PUSHING ATMOQUANT TO GITHUB (himu2503)
echo ========================================================
echo.
cd /d "%~dp0"

echo Current remote:
git remote -v
echo.
echo Attempting to push to main branch...
git push -u origin main

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ========================================================
    echo  Notice: If permission was denied because another GitHub
    echo  account (sunritt) is saved on this PC, choose one:
    echo.
    echo  Option 1: Add 'sunritt' as a Collaborator on GitHub:
    echo     https://github.com/himu2503/ATMOQUANT/settings/access
    echo.
    echo  Option 2: Push using a GitHub Personal Access Token:
    echo     set /p TOKEN="Enter your GitHub Personal Access Token: "
    echo     git remote set-url origin https://%TOKEN%@github.com/himu2503/ATMOQUANT.git
    echo     git push -u origin main
    echo ========================================================
)

pause
